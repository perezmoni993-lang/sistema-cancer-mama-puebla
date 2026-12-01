from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.openapi.utils import get_openapi

app = FastAPI(
    title="API Estadística - Cáncer de Mama Puebla",
    description="Servicio para consultar y analizar indicadores estadísticos.",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)


@app.get("/")
def inicio():
    return {
        "proyecto": "Sistema de Predicción de Cáncer de Mama para Puebla",
        "servicio": "API Estadística",
        "estado": "Funcionando"
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "servicio": "api-estadistica"
    }


def generar_documentacion(idioma):
    if idioma == "es":
        titulo = "API Estadística - Cáncer de Mama Puebla"
        descripcion = "Servicio para consultar y analizar indicadores estadísticos del estado de Puebla."
        textos = {
            "/": ("Inicio", "Información general del sistema."),
            "/health": ("Estado del servicio", "Comprueba que la API esté funcionando.")
        }
    elif idioma == "en":
        titulo = "Statistics API - Breast Cancer Puebla"
        descripcion = "Service for consulting and analyzing statistical indicators from Puebla."
        textos = {
            "/": ("Home", "General information about the system."),
            "/health": ("Service health", "Checks whether the API is running.")
        }
    else:
        raise HTTPException(status_code=404, detail="Idioma no disponible")

    esquema = get_openapi(
        title=titulo,
        version="1.0.0",
        description=descripcion,
        routes=app.routes
    )

    for ruta, (resumen, detalle) in textos.items():
        esquema["paths"][ruta]["get"]["summary"] = resumen
        esquema["paths"][ruta]["get"]["description"] = detalle

    esquema["tags"] = [
        {"name": "default", "description": "Operaciones principales" if idioma == "es" else "Main operations"}
    ]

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
        "API Estadística - Español"
        if idioma == "es"
        else "Statistics API - English"
    )

    etiqueta = "Idioma:" if idioma == "es" else "Language:"
    espanol = "Español"
    ingles = "Inglés"

    selector = f"""
    <div style="
        background:#8F2856;
        padding:18px 28px;
        color:white;
        display:flex;
        justify-content:flex-end;
        align-items:center;
        gap:14px;
        font-family:Arial,sans-serif;
        border-bottom:5px solid #F5B6CE;
    ">
        <a href="/"
           style="
               margin-right:auto;
               display:inline-block;
               padding:11px 18px;
               background:#6A103F;
               color:white;
               text-decoration:none;
               font-weight:bold;
               border-radius:9px;
               border:1px solid #F5B6CE;
           ">
            {"← Volver a MamaCare Puebla" if idioma == "es" else "← Back to MamaCare Puebla"}
        </a>

        <label for="idioma"><b>{etiqueta}</b></label>
        <select id="idioma"
            onchange="window.location.href=this.value"
            style="
                padding:10px 14px;
                border-radius:8px;
                border:2px solid #F5B6CE;
                font-size:15px;
                cursor:pointer;
            ">
            <option value="/docs/es" {"selected" if idioma == "es" else ""}>{espanol}</option>
            <option value="/docs/en" {"selected" if idioma == "en" else ""}>English</option>
        </select>
    </div>
    """

    from fastapi.openapi.docs import get_swagger_ui_html

    html = get_swagger_ui_html(
        openapi_url=f"/api/estadistica/openapi-{idioma}.json",
        title=titulo
    )

    contenido = html.body.decode("utf-8")
    contenido = contenido.replace("<body>", "<body>" + selector)

    contenido = contenido.replace(
        "</head>",
        """
        <style>
        body { background: #FFF0F5 !important; }
        .swagger-ui .topbar { background: #8F2856 !important; }
        .swagger-ui .opblock.opblock-get {
            border-color: #D94F87 !important;
        }
        .swagger-ui .opblock.opblock-get .opblock-summary-method {
            background: #D94F87 !important;
        }
        .swagger-ui .btn.execute {
            background: #D94F87 !important;
            border-color: #8F2856 !important;
        }
        .swagger-ui .info .title { color: #8F2856; }
        </style>
        </head>
        """
    )

    return HTMLResponse(contenido)


@app.get("/docs", include_in_schema=False)
def docs():
    return pagina_swagger("es")


@app.get("/docs/{idioma}", include_in_schema=False)
def docs_idioma(idioma: str):
    return pagina_swagger(idioma)

# ==========================================
# CONSULTAS ESTADISTICAS - MAMACARE PUEBLA
# ==========================================

import os
import psycopg
from psycopg.rows import dict_row


def obtener_conexion():
    return psycopg.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        row_factory=dict_row
    )


@app.get("/health/db", tags=["Estadisticas"])
def verificar_base_datos():
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()

        return {
            "status": "ok",
            "database": "PostgreSQL",
            "mensaje": "Conexion establecida correctamente"
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Error de conexion con PostgreSQL: {str(error)}"
        )


@app.get("/indicadores", tags=["Estadisticas"])
def obtener_indicadores():
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        municipio,
                        anio,
                        indicador,
                        valor::float AS valor,
                        unidad
                    FROM estadisticas_municipales
                    ORDER BY anio, id
                """)

                datos = cursor.fetchall()

        return {
            "proyecto": "MamaCare Puebla",
            "total_indicadores": len(datos),
            "datos": datos
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/histopatologia", tags=["Estadisticas"])
def obtener_histopatologia(anio: int = 2025):
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        municipio,
                        anio,
                        indicador AS categoria,
                        valor::float AS casos,
                        ROUND(
                            valor * 100.0 /
                            NULLIF(SUM(valor) OVER (), 0),
                            2
                        )::float AS porcentaje
                    FROM estadisticas_municipales
                    WHERE anio = %s
                      AND indicador NOT IN (
                          'Total de registros reportados'
                      )
                      AND indicador NOT LIKE 'Plan de tratamiento:%%'
                    ORDER BY valor DESC
                """, (anio,))

                datos = cursor.fetchall()

        return {
            "entidad": "Puebla",
            "anio": anio,
            "categorias": datos,
            "total_categorias": len(datos)
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


@app.get("/tratamientos", tags=["Estadisticas"])
def obtener_tratamientos(anio: int = 2025):
    try:
        with obtener_conexion() as conexion:
            with conexion.cursor() as cursor:
                cursor.execute("""
                    SELECT
                        municipio,
                        anio,
                        indicador AS tratamiento,
                        valor::float AS casos
                    FROM estadisticas_municipales
                    WHERE anio = %s
                      AND indicador LIKE 'Plan de tratamiento:%%'
                    ORDER BY valor DESC
                """, (anio,))

                datos = cursor.fetchall()

        return {
            "entidad": "Puebla",
            "anio": anio,
            "tratamientos": datos
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
