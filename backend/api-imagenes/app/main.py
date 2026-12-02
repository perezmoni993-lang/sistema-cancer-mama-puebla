from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Any
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from PIL import Image
from io import BytesIO
import os
import httpx
import psycopg
import json
import uuid
import boto3

app = FastAPI(
    title="API de Imágenes - Cáncer de Mama Puebla",
    description="Servicio de gestión y validación de imágenes histopatológicas.",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)


# ==========================================
# ESQUEMAS PYDANTIC
# ==========================================

class HealthResponse(BaseModel):
    status: str
    servicio: str


class ValidacionImagenResponse(BaseModel):
    mensaje: str
    nombre: str
    formato: str
    ancho: int
    alto: int
    clasificacion: str


class ModeloItem(BaseModel):
    id: int
    nombre: str
    version: str
    arquitectura: str
    framework: str
    dataset: str
    tamano_entrada: str
    hash_sha256: str
    ruta_archivo: str
    categorias: list[str]
    metricas: dict[str, Any]
    estado: str
    fecha_registro: str | None


class ModelosResponse(BaseModel):
    proyecto: str
    total_modelos: int
    modelos: list[ModeloItem]


class PrediccionItem(BaseModel):
    id: int
    imagen: str
    clasificacion: str
    probabilidades: dict[str, float]
    modelo: str
    fecha: str | None


class HistorialResponse(BaseModel):
    proyecto: str
    total: int
    historial: list[PrediccionItem]




@app.get("/")
def inicio():
    return {
        "proyecto": "Sistema de Predicción de Cáncer de Mama para Puebla",
        "servicio": "API de Imágenes",
        "estado": "Funcionando"
    }


@app.get("/health", response_model=HealthResponse)
def health():
    return {
        "status": "ok",
        "servicio": "api-imagenes"
    }


@app.post("/validar-imagen", response_model=ValidacionImagenResponse)
async def validar_imagen(archivo: UploadFile = File(...)):
    if archivo.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten imágenes JPG y PNG"
        )

    contenido = await archivo.read()

    try:
        imagen = Image.open(BytesIO(contenido))
        imagen.verify()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="El archivo no es una imagen válida"
        )

    imagen = Image.open(BytesIO(contenido))

    return {
        "mensaje": "Imagen validada correctamente",
        "nombre": archivo.filename,
        "formato": imagen.format,
        "ancho": imagen.width,
        "alto": imagen.height,
        "clasificacion": "Pendiente de integrar modelo CNN"
    }




# =====================================
# PERSISTENCIA EN POSTGRESQL
# =====================================


def guardar_prediccion(nombre_archivo, contenido, resultado):

    with Image.open(BytesIO(contenido)) as imagen:
        formato = imagen.format
        ancho, alto = imagen.size

    tipo = resultado["tipo_clasificacion"]

    modelos = {
        "multiclase": ("MobileNetV2 BreakHis", "MobileNetV2"),
        "binaria": ("CNN BreakHis Binaria", "CNN propia")
    }

    if tipo not in modelos:
        raise ValueError("Tipo de modelo no reconocido")

    nombre_modelo, arquitectura = modelos[tipo]

    bucket = os.getenv("S3_BUCKET")
    region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

    if not bucket:
        raise RuntimeError("Falta configurar S3_BUCKET")

    extension = ".png" if formato == "PNG" else ".jpg"
    content_type = "image/png" if formato == "PNG" else "image/jpeg"

    clave_s3 = (
        f"sistema-cancer-mama-puebla/imagenes/"
        f"{tipo}/{uuid.uuid4().hex}{extension}"
    )

    s3 = boto3.client("s3", region_name=region)

    # Almacenar imagen original en S3
    s3.put_object(
        Bucket=bucket,
        Key=clave_s3,
        Body=contenido,
        ContentType=content_type
    )

    configuracion = {
        "host": os.getenv("DB_HOST", "postgres"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD")
    }

    try:
        with psycopg.connect(**configuracion) as conexion:
            with conexion.cursor() as cursor:

                cursor.execute("""
                    SELECT id FROM modelos_ml
                    WHERE nombre = %s AND version = %s
                    LIMIT 1
                """, (nombre_modelo, "1.0"))

                modelo = cursor.fetchone()

                if modelo:
                    modelo_id = modelo[0]
                else:
                    cursor.execute("""
                        INSERT INTO modelos_ml
                        (nombre, version, arquitectura, framework, estado)
                        VALUES (%s, %s, %s, %s, %s)
                        RETURNING id
                    """, (
                        nombre_modelo,
                        "1.0",
                        arquitectura,
                        "TensorFlow / Keras",
                        "entrenado"
                    ))
                    modelo_id = cursor.fetchone()[0]

                cursor.execute("""
                    INSERT INTO imagenes_histopatologicas
                    (nombre_archivo, formato, ancho, alto,
                     bucket_s3, clave_s3)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    (nombre_archivo or "imagen").replace("\\x00", "")[:255],
                    formato or "DESCONOCIDO",
                    ancho,
                    alto,
                    bucket,
                    clave_s3
                ))

                imagen_id = cursor.fetchone()[0]

                cursor.execute("""
                    INSERT INTO predicciones_imagenes
                    (imagen_id, modelo_id, clase_predicha, probabilidades)
                    VALUES (%s, %s, %s, %s::jsonb)
                    RETURNING id
                """, (
                    imagen_id,
                    modelo_id,
                    resultado["prediccion_experimental"],
                    json.dumps(resultado["probabilidades"])
                ))

                prediccion_id = cursor.fetchone()[0]

    except Exception:
        try:
            s3.delete_object(Bucket=bucket, Key=clave_s3)
        except Exception as error:
            print("Error al limpiar imagen S3:", error)
        raise

    return {
        "imagen_id": imagen_id,
        "modelo_id": modelo_id,
        "prediccion_id": prediccion_id,
        "bucket_s3": bucket,
        "clave_s3": clave_s3
    }


# =====================================
# ANALISIS CON MODELO CNN
# =====================================

@app.post("/analizar-imagen")
async def analizar_imagen(
    archivo: UploadFile = File(...),
    modelo: str = "multiclase"
):

    if modelo not in ["binaria", "multiclase"]:
        raise HTTPException(
            status_code=400,
            detail="Selecciona binaria o multiclase."
        )

    if archivo.content_type not in ["image/jpeg", "image/png"]:
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten imágenes JPG y PNG"
        )

    contenido = await archivo.read()

    if not contenido or len(contenido) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="Imagen vacía o superior a 10 MB"
        )

    try:
        imagen = Image.open(BytesIO(contenido))
        imagen.verify()
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="El archivo no es una imagen válida"
        )

    if modelo == "binaria":
        cnn_url = os.getenv(
            "CNN_BINARIA_URL",
            "http://ml-cnn-binaria:8000"
        )
    else:
        cnn_url = os.getenv(
            "CNN_URL",
            "http://ml-cnn:8000"
        )

    try:
        async with httpx.AsyncClient(timeout=120.0) as cliente:
            respuesta = await cliente.post(
                f"{cnn_url}/predict",
                files={
                    "archivo": (
                        archivo.filename or "imagen.png",
                        contenido,
                        archivo.content_type
                    )
                }
            )

        if respuesta.status_code != 200:
            print("ERROR CNN:", respuesta.text)
            raise HTTPException(
                status_code=502,
                detail="El servicio CNN no pudo procesar la imagen"
            )

        resultado_cnn = respuesta.json()

        if resultado_cnn.get("tipo_clasificacion") != modelo:
            raise HTTPException(
                status_code=502,
                detail="El servicio devolvió un tipo de clasificación inesperado."
            )

        registro = guardar_prediccion(
            archivo.filename or "imagen",
            contenido,
            resultado_cnn
        )

        return {
            "mensaje": "Análisis experimental completado y guardado",
            "nombre_archivo": archivo.filename,
            "resultado_cnn": resultado_cnn,
            "registro_base_datos": registro,
            "aviso": "Resultado experimental. No constituye un diagnóstico médico."
        }

    except psycopg.Error as error:
        print("ERROR POSTGRESQL:", error)
        raise HTTPException(
            status_code=503,
            detail="La CNN procesó la imagen, pero no fue posible guardar el análisis."
        )

    except httpx.HTTPError as error:
        print("ERROR CONEXION CNN:", error)
        raise HTTPException(
            status_code=503,
            detail="No fue posible conectar con el servicio CNN."
        )


# =====================================
# HISTORIAL DE PREDICCIONES
# =====================================


# =====================================
# TRAZABILIDAD DE MODELOS ML
# =====================================

@app.get("/modelos", tags=["Modelos"], response_model=ModelosResponse)
def obtener_modelos():

    configuracion = {
        "host": os.getenv("DB_HOST", "postgres"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD")
    }

    try:
        with psycopg.connect(**configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT id, nombre, version, arquitectura,
                           framework, dataset, tamano_entrada,
                           hash_sha256, ruta_archivo, categorias,
                           metricas, estado, creado_en
                    FROM modelos_ml
                    ORDER BY id
                """)
                filas = cursor.fetchall()

        modelos = []
        for f in filas:
            modelos.append({
                "id": f[0],
                "nombre": f[1],
                "version": f[2],
                "arquitectura": f[3],
                "framework": f[4],
                "dataset": f[5],
                "tamano_entrada": f[6],
                "hash_sha256": f[7],
                "ruta_archivo": f[8],
                "categorias": f[9],
                "metricas": f[10],
                "estado": f[11],
                "fecha_registro": f[12].isoformat() if f[12] else None
            })

        return {
            "proyecto": "MamaCare Puebla",
            "total_modelos": len(modelos),
            "modelos": modelos
        }

    except psycopg.Error as error:
        print("ERROR TRAZABILIDAD:", error)
        raise HTTPException(
            status_code=503,
            detail="No fue posible consultar la trazabilidad."
        )


@app.get("/historial", tags=["Historial"], response_model=HistorialResponse)
def obtener_historial():

    try:
        configuracion = {
            "host": os.getenv("DB_HOST", "postgres"),
            "port": int(os.getenv("DB_PORT", "5432")),
            "dbname": os.getenv("DB_NAME"),
            "user": os.getenv("DB_USER"),
            "password": os.getenv("DB_PASSWORD")
        }

        with psycopg.connect(**configuracion) as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        p.id,
                        i.nombre_archivo,
                        p.clase_predicha,
                        p.probabilidades,
                        m.nombre,
                        p.fecha_prediccion
                    FROM predicciones_imagenes p
                    INNER JOIN imagenes_histopatologicas i
                        ON p.imagen_id = i.id
                    INNER JOIN modelos_ml m
                        ON p.modelo_id = m.id
                    ORDER BY p.fecha_prediccion DESC
                    LIMIT 50
                """)

                filas = cursor.fetchall()

        registros = []

        for fila in filas:
            registros.append({
                "id": fila[0],
                "imagen": fila[1],
                "clasificacion": fila[2],
                "probabilidades": fila[3],
                "modelo": fila[4],
                "fecha": fila[5].isoformat() if fila[5] else None
            })

        return {
            "proyecto": "MamaCare Puebla",
            "total": len(registros),
            "historial": registros
        }

    except psycopg.Error as error:
        print("ERROR HISTORIAL:", error)
        raise HTTPException(
            status_code=503,
            detail="No fue posible consultar el historial."
        )


def generar_documentacion(idioma):

    traducciones = {
        "es": {
            "titulo": "API de Imágenes - Cáncer de Mama Puebla",
            "descripcion": "Servicio para validar y analizar imágenes histopatológicas mediante inteligencia artificial.",
            "operaciones": {
                "/": ("Inicio", "Página principal de la API de imágenes."),
                "/health": ("Estado del servicio", "Comprueba que la API de imágenes esté funcionando."),
                "/validar-imagen": ("Validar imagen", "Comprueba que una imagen JPG o PNG sea válida."),
                "/analizar-imagen": ("Analizar imagen con CNN", "Procesa una imagen histopatológica mediante el modelo de inteligencia artificial CNN y devuelve una clasificación experimental.")
            },
            "archivo": "Archivo de imagen JPG o PNG"
        },
        "en": {
            "titulo": "Image API - Breast Cancer Puebla",
            "descripcion": "Service for validating and analyzing histopathological images using artificial intelligence.",
            "operaciones": {
                "/": ("Home", "Main page of the image API."),
                "/health": ("Service status", "Checks whether the image API is running."),
                "/validar-imagen": ("Validate image", "Checks whether a JPG or PNG image is valid."),
                "/analizar-imagen": ("Analyze image with CNN", "Processes a histopathological image using the CNN artificial intelligence model and returns an experimental classification.")
            },
            "archivo": "JPG or PNG image file"
        }
    }

    if idioma not in traducciones:
        raise HTTPException(
            status_code=404,
            detail="Idioma no disponible"
        )

    textos = traducciones[idioma]

    esquema = get_openapi(
        title=textos["titulo"],
        version="1.0.0",
        description=textos["descripcion"],
        routes=app.routes
    )

    for ruta, metodos in textos["operaciones"].items():
        operaciones = esquema.get("paths", {}).get(ruta, {})

        for metodo, operacion in operaciones.items():
            if metodo.lower() in ["get", "post", "put", "delete"]:
                operacion["summary"] = metodos[0]
                operacion["description"] = metodos[1]

    for modelo in esquema.get("components", {}).get("schemas", {}).values():
        propiedades = modelo.get("properties", {})
        if "archivo" in propiedades:
            propiedades["archivo"]["title"] = textos["archivo"]

    return esquema


@app.get("/openapi-es.json", include_in_schema=False)
def openapi_es():
    return JSONResponse(generar_documentacion("es"))


@app.get("/openapi-en.json", include_in_schema=False)
def openapi_en():
    return JSONResponse(generar_documentacion("en"))


def pagina_swagger(idioma):

    if idioma not in ["es", "en"]:
        raise HTTPException(status_code=404, detail="Idioma no disponible")

    titulo = (
        "API de Imágenes - Español"
        if idioma == "es"
        else "Image API - English"
    )

    html = get_swagger_ui_html(
        openapi_url=f"/api/imagenes/openapi-{idioma}.json",
        title=titulo
    )

    contenido = html.body.decode("utf-8")

    selector = f"""
    <div style="
        background:#C2185B;
        padding:18px 25px;
        color:white;
        display:flex;
        justify-content:flex-end;
        align-items:center;
        gap:12px;
        font-family:Arial;
    ">
        <a class="volver-inicio" href="/">
            {"← Volver a MamaCare Puebla" if idioma == "es" else "← Back to MamaCare Puebla"}
        </a>

        <label for="idioma"><b>Idioma / Language:</b></label>
        <select id="idioma"
            onchange="window.location.href=this.value"
            style="
                padding:10px;
                border-radius:8px;
                border:2px solid #F8BBD0;
                cursor:pointer;
            ">
            <option value="/docs/es" {"selected" if idioma == "es" else ""}>Español</option>
            <option value="/docs/en" {"selected" if idioma == "en" else ""}>English</option>
        </select>
    </div>

    <style>
        body {{
            background-color: #FFF5F8;
        }}

        .swagger-ui .topbar {{
            background-color: #AD1457;
        }}

        .swagger-ui .info .title {{
            color: #AD1457;
        }}

        .swagger-ui .btn.execute {{
            background-color: #C2185B;
            border-color: #C2185B;
        }}

        .swagger-ui .opblock.opblock-post {{
            border-color: #E91E63;
            background: rgba(233, 30, 99, 0.05);
        }}

        .swagger-ui .opblock.opblock-post .opblock-summary {{
            border-color: #E91E63;
        }}

        .swagger-ui .btn {{
            border-radius: 8px;
        }}

        .volver-inicio {{
            color: white;
            text-decoration: none;
            font-weight: bold;
            background: #880E4F;
            padding: 11px 16px;
            border-radius: 8px;
            margin-right: auto;
        }}

        .volver-inicio:hover {{
            background: #6A103F;
        }}

        .swagger-ui .wrapper {{
            max-width: 100%;
            padding-left: 16px;
            padding-right: 16px;
        }}

        .swagger-ui .model-box,
        .swagger-ui .model-container {{
            max-width: 100%;
            overflow-wrap: anywhere;
        }}

        .swagger-ui .model-title,
        .swagger-ui .property {{
            overflow-wrap: anywhere;
            word-break: break-word;
        }}

        @media screen and (max-width: 600px) {{
            .swagger-ui .wrapper {{
                padding: 0 10px;
            }}

            .swagger-ui .info .title {{
                font-size: 27px;
                line-height: 1.2;
            }}

            .swagger-ui .opblock-summary {{
                flex-wrap: wrap;
                padding: 8px;
            }}

            .swagger-ui .opblock-summary-path {{
                overflow-wrap: anywhere;
                word-break: break-word;
            }}

            .swagger-ui .model-box,
            .swagger-ui .model-container {{
                overflow-x: auto;
            }}

            .swagger-ui table {{
                display: block;
                max-width: 100%;
                overflow-x: auto;
            }}

            .volver-inicio {{
                margin: 0 0 12px 0;
                font-size: 13px;
            }}

            body > div:first-child {{
                flex-wrap: wrap;
                padding: 14px !important;
            }}
        }}
\n    </style>
    """

    contenido = contenido.replace("<body>", "<body>" + selector)

    return HTMLResponse(contenido)


@app.get("/docs", include_in_schema=False)
def docs():
    return pagina_swagger("es")


@app.get("/docs/{idioma}", include_in_schema=False)
def docs_idioma(idioma: str):
    return pagina_swagger(idioma)
