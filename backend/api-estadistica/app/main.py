from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any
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


# ==========================================
# ESQUEMAS PYDANTIC
# ==========================================

class IndicadorItem(BaseModel):
    municipio: str
    anio: int
    indicador: str
    valor: float | None
    unidad: str | None


class IndicadoresResponse(BaseModel):
    proyecto: str
    total_indicadores: int
    datos: list[IndicadorItem]


class CategoriaHistopatologica(BaseModel):
    municipio: str
    anio: int
    categoria: str
    casos: float
    porcentaje: float


class HistopatologiaResponse(BaseModel):
    entidad: str
    anio: int
    categorias: list[CategoriaHistopatologica]
    total_categorias: int


class TratamientoItem(BaseModel):
    municipio: str
    anio: int
    tratamiento: str
    casos: float | None


class TratamientosResponse(BaseModel):
    entidad: str
    anio: int
    tratamientos: list[TratamientoItem]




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

# ==========================================
# SQLALCHEMY ORM - MAMACARE PUEBLA
# ==========================================

import os
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    create_engine,
    Integer,
    String,
    Numeric,
    DateTime,
    select,
    text,
    desc,
    URL
)

from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker
)


# CONFIGURACION DE CONEXION

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["DB_USER"],
    password=os.environ["DB_PASSWORD"],
    host=os.environ["DB_HOST"],
    port=int(os.environ["DB_PORT"]),
    database=os.environ["DB_NAME"]
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


# BASE ORM

class Base(DeclarativeBase):
    pass


# MODELO DE LA TABLA EXISTENTE

class EstadisticaMunicipal(Base):

    __tablename__ = "estadisticas_municipales"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    fuente_id: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True
    )

    municipio: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    anio: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    indicador: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )

    valor: Mapped[Decimal | None] = mapped_column(
        Numeric(15, 4),
        nullable=True
    )

    unidad: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    creado_en: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True
    )


# ==========================================
# VERIFICACION DE BASE DE DATOS
# ==========================================

@app.get("/health/db", tags=["Estadisticas"])
def verificar_base_datos():

    try:
        with SessionLocal() as sesion:
            sesion.execute(text("SELECT 1"))

        return {
            "status": "ok",
            "database": "PostgreSQL",
            "orm": "SQLAlchemy",
            "mensaje": "Conexion establecida correctamente"
        }

    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Error de conexion con PostgreSQL: {str(error)}"
        )


# ==========================================
# INDICADORES MUNICIPALES
# ==========================================

@app.get("/indicadores", tags=["Estadisticas"], response_model=IndicadoresResponse)
def obtener_indicadores():

    try:
        with SessionLocal() as sesion:

            consulta = (
                select(EstadisticaMunicipal)
                .order_by(
                    EstadisticaMunicipal.anio,
                    EstadisticaMunicipal.id
                )
            )

            registros = sesion.scalars(consulta).all()

            datos = [
                {
                    "municipio": r.municipio,
                    "anio": r.anio,
                    "indicador": r.indicador,
                    "valor": float(r.valor) if r.valor is not None else None,
                    "unidad": r.unidad
                }
                for r in registros
            ]

        return {
            "proyecto": "MamaCare Puebla",
            "total_indicadores": len(datos),
            "datos": datos
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# ==========================================
# ANALISIS HISTOPATOLOGICO
# ==========================================

@app.get("/histopatologia", tags=["Estadisticas"], response_model=HistopatologiaResponse)
def obtener_histopatologia(anio: int = 2025):

    try:
        with SessionLocal() as sesion:

            consulta = (
                select(EstadisticaMunicipal)
                .where(
                    EstadisticaMunicipal.anio == anio,
                    EstadisticaMunicipal.indicador !=
                    "Total de registros reportados",
                    ~EstadisticaMunicipal.indicador.like(
                        "Plan de tratamiento:%"
                    )
                )
                .order_by(desc(EstadisticaMunicipal.valor))
            )

            registros = sesion.scalars(consulta).all()

            total = sum(
                (r.valor or Decimal("0"))
                for r in registros
            )

            datos = []

            for r in registros:

                porcentaje = (
                    float(r.valor * 100 / total)
                    if r.valor is not None and total != 0
                    else None
                )

                datos.append({
                    "municipio": r.municipio,
                    "anio": r.anio,
                    "categoria": r.indicador,
                    "casos": float(r.valor) if r.valor is not None else None,
                    "porcentaje": round(porcentaje, 2)
                    if porcentaje is not None else None
                })

        return {
            "entidad": "Puebla",
            "anio": anio,
            "categorias": datos,
            "total_categorias": len(datos)
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))


# ==========================================
# INFORMACION DE TRATAMIENTOS
# ==========================================

@app.get("/tratamientos", tags=["Estadisticas"], response_model=TratamientosResponse)
def obtener_tratamientos(anio: int = 2025):

    try:
        with SessionLocal() as sesion:

            consulta = (
                select(EstadisticaMunicipal)
                .where(
                    EstadisticaMunicipal.anio == anio,
                    EstadisticaMunicipal.indicador.like(
                        "Plan de tratamiento:%"
                    )
                )
                .order_by(desc(EstadisticaMunicipal.valor))
            )

            registros = sesion.scalars(consulta).all()

            datos = [
                {
                    "municipio": r.municipio,
                    "anio": r.anio,
                    "tratamiento": r.indicador,
                    "casos": float(r.valor) if r.valor is not None else None
                }
                for r in registros
            ]

        return {
            "entidad": "Puebla",
            "anio": anio,
            "tratamientos": datos
        }

    except Exception as error:
        raise HTTPException(status_code=500, detail=str(error))
