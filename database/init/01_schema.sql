-- ==========================================
-- SISTEMA DE PREDICCION DE CANCER DE MAMA
-- ESTADO DE PUEBLA
-- ==========================================

CREATE TABLE IF NOT EXISTS fuentes_datos (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(200) NOT NULL,
    institucion VARCHAR(200),
    url TEXT,
    fecha_consulta DATE,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Datos estadísticos municipales
CREATE TABLE IF NOT EXISTS estadisticas_municipales (
    id SERIAL PRIMARY KEY,
    fuente_id INTEGER REFERENCES fuentes_datos(id),
    municipio VARCHAR(150) NOT NULL,
    anio INTEGER NOT NULL,
    indicador VARCHAR(200) NOT NULL,
    valor NUMERIC(15,4),
    unidad VARCHAR(100),
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Imágenes histopatológicas almacenadas en S3
CREATE TABLE IF NOT EXISTS imagenes_histopatologicas (
    id SERIAL PRIMARY KEY,
    nombre_archivo VARCHAR(255) NOT NULL,
    bucket_s3 VARCHAR(255),
    clave_s3 TEXT,
    etiqueta_real VARCHAR(100),
    particion VARCHAR(30),
    formato VARCHAR(20),
    ancho INTEGER,
    alto INTEGER,
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Registro de modelos de inteligencia artificial
CREATE TABLE IF NOT EXISTS modelos_ml (
    id SERIAL PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    version VARCHAR(50),
    arquitectura VARCHAR(100),
    ubicacion_s3 TEXT,
    metricas JSONB,
    estado VARCHAR(30) DEFAULT 'entrenado',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Resultados de clasificación de imágenes
CREATE TABLE IF NOT EXISTS predicciones_imagenes (
    id SERIAL PRIMARY KEY,
    imagen_id INTEGER REFERENCES imagenes_histopatologicas(id),
    modelo_id INTEGER REFERENCES modelos_ml(id),
    clase_predicha VARCHAR(100) NOT NULL,
    probabilidades JSONB,
    fecha_prediccion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para consultas
CREATE INDEX IF NOT EXISTS idx_estadisticas_anio
ON estadisticas_municipales(anio);

CREATE INDEX IF NOT EXISTS idx_estadisticas_municipio
ON estadisticas_municipales(municipio);

CREATE INDEX IF NOT EXISTS idx_predicciones_imagen
ON predicciones_imagenes(imagen_id);
