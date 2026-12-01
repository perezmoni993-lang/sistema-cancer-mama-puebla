# MamaCare Puebla
## Sistema de Predicción y Análisis Experimental de Cáncer de Mama para el Estado de Puebla

### 1. Descripción del proyecto

MamaCare Puebla es una plataforma web académica que integra procesamiento de datos, análisis estadístico e inteligencia artificial para apoyar la investigación relacionada con el cáncer de mama en el estado de Puebla.

El sistema permite consultar información estadística, analizar imágenes histopatológicas mediante modelos de aprendizaje profundo y almacenar los resultados para su consulta posterior.

**Importante:** los resultados de los modelos son experimentales y no constituyen diagnósticos médicos.

### 2. Problemática

El cáncer de mama representa una problemática de salud pública. La disponibilidad de información estadística y herramientas computacionales de análisis puede contribuir a comprender mejor los datos y facilitar su consulta.

El proyecto utiliza información estadística de CNEGSR correspondiente a Puebla y el conjunto de imágenes histopatológicas BreakHis para desarrollar y evaluar modelos de clasificación.

### 3. Objetivo general

Desarrollar una plataforma web desplegada en AWS que integre procesamiento de información estadística, clasificación experimental de imágenes histopatológicas y almacenamiento de datos mediante servicios independientes.

### 4. Tecnologías utilizadas

- Python.
- FastAPI.
- TensorFlow y Keras.
- MobileNetV2.
- NumPy y Pillow.
- PostgreSQL.
- AWS EC2.
- AWS S3.
- Docker y Docker Compose.
- HTML, CSS y JavaScript.
- Nginx.

### 5. Arquitectura del sistema

El proyecto utiliza una arquitectura modular con servicios independientes:

1. Frontend: interfaz web para consultar información y realizar análisis.
2. API de estadísticas: servicio para consultar información estadística procesada.
3. API de imágenes: recibe imágenes, valida archivos, solicita predicciones y registra resultados.
4. CNN multiclase: clasifica imágenes en ocho categorías histopatológicas.
5. CNN binaria: clasifica imágenes en las categorías benigno y maligno.
6. PostgreSQL: almacena información de modelos, imágenes e historial de predicciones.
7. AWS S3: almacena modelos, resultados, conjuntos de datos y copias de imágenes analizadas.
8. Nginx: servidor web y punto de acceso a la aplicación.

Los servicios se administran mediante Docker Compose en una instancia Ubuntu EC2.

### 6. Modelos de Machine Learning

#### Modelo binario

- Arquitectura: CNN propia.
- Dataset: BreakHis.
- Entrada: 160 × 160 píxeles.
- Salida: benigno o maligno.
- Accuracy registrado: 84.44 %.

#### Modelo multiclase

- Arquitectura: MobileNetV2.
- Dataset: BreakHis.
- Entrada: 160 × 160 píxeles.
- Salida: ocho categorías histopatológicas.
- Accuracy registrado: 25.07 %.
- F1 Macro registrado: 0.2413.

Los modelos se mantienen como servicios independientes para conservar ambas modalidades de clasificación.

### 7. Categorías del modelo multiclase

1. Adenosis.
2. Carcinoma ductal.
3. Fibroadenoma.
4. Carcinoma lobulillar.
5. Carcinoma mucinoso.
6. Carcinoma papilar.
7. Tumor filoides.
8. Adenoma tubular.

### 8. Procesamiento y almacenamiento de datos

El proyecto contempla:

- Procesamiento de información estadística de CNEGSR.
- Preparación e inventario del conjunto BreakHis.
- División de datos para entrenamiento, validación y prueba.
- Entrenamiento y evaluación de modelos.
- Almacenamiento de resultados y artefactos en AWS S3.
- Registro de imágenes y predicciones en PostgreSQL.

Bucket utilizado:

`webserver-m4-bucket-2026`

Directorio principal:

`sistema-cancer-mama-puebla/`

### 9. Funcionalidades principales

- Consulta de información estadística.
- Carga y validación de imágenes JPG y PNG.
- Clasificación experimental binaria.
- Clasificación experimental multiclase.
- Visualización de probabilidades.
- Registro de predicciones.
- Historial de análisis.
- Consulta de modelos y sus métricas.
- Almacenamiento de imágenes en S3.
- Persistencia de información en PostgreSQL.

### 10. Endpoints principales

API de imágenes:

- `GET /health`
- `POST /validar-imagen`
- `POST /analizar-imagen`
- `GET /historial`
- `GET /modelos`

El endpoint de análisis permite seleccionar el modelo mediante el parámetro `modelo`:

- `binaria`
- `multiclase`

### 11. Estructura del proyecto

```text
sistema-cancer-mama-puebla/
│
├── backend/
│   ├── api-estadistica/
│   └── api-imagenes/
│
├── database/
│   └── init/
│
├── frontend/
│   ├── css/
│   ├── js/
│   └── index.html
│
├── infra/
│   └── docker/
│
├── ml/
│   ├── cnn/
│   │   ├── app/
│   │   ├── resultados/
│   │   ├── entrenar_cnn.py
│   │   ├── entrenar_cnn_multiclase.py
│   │   └── entrenar_mobilenetv2.py
│   │
│   └── estadistica/
│
├── data/
├── resultados/
├── backups/
├── .gitignore
└── README.md