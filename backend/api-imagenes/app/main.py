from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from PIL import Image
from io import BytesIO
import os
import httpx

app = FastAPI(
    title="API de Imágenes - Cáncer de Mama Puebla",
    description="Servicio de gestión y validación de imágenes histopatológicas.",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)


@app.get("/")
def inicio():
    return {
        "proyecto": "Sistema de Predicción de Cáncer de Mama para Puebla",
        "servicio": "API de Imágenes",
        "estado": "Funcionando"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "servicio": "api-imagenes"
    }


@app.post("/validar-imagen")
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
# ANALISIS CON MODELO CNN
# =====================================

@app.post("/analizar-imagen")
async def analizar_imagen(archivo: UploadFile = File(...)):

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

    cnn_url = os.getenv("CNN_URL", "http://ml-cnn:8000")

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
            raise HTTPException(
                status_code=502,
                detail="El servicio CNN no pudo procesar la imagen"
            )

        return {
            "mensaje": "Análisis experimental completado",
            "nombre_archivo": archivo.filename,
            "resultado_cnn": respuesta.json(),
            "aviso": "Resultado experimental. No constituye un diagnóstico médico."
        }

    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="No fue posible conectar con el servicio CNN"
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
