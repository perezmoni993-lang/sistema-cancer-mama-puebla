import os
import json
from io import BytesIO
from pathlib import Path

import numpy as np
import tensorflow as tf

from PIL import Image
from fastapi import FastAPI, UploadFile, File, HTTPException

# =====================================
# CONFIGURACION
# =====================================

IMG_SIZE = (160, 160)

MODEL_PATH = Path(
    os.getenv("MODEL_PATH", "/models/modelo_multiclase.keras")
)

CLASSES_PATH = Path(
    os.getenv("CLASSES_PATH", "/models/clases_multiclase.json")
)

app = FastAPI(
    title="Servicio CNN - MamaCare Puebla",
    description="Clasificación experimental multiclase de imágenes histopatológicas.",
    version="2.0.0"
)

modelo = None
clases = None

NOMBRES = {
    "adenosis": "Adenosis",
    "ductal_carcinoma": "Carcinoma ductal",
    "fibroadenoma": "Fibroadenoma",
    "lobular_carcinoma": "Carcinoma lobulillar",
    "mucinous_carcinoma": "Carcinoma mucinoso",
    "papillary_carcinoma": "Carcinoma papilar",
    "phyllodes_tumor": "Tumor filoides",
    "tubular_adenoma": "Adenoma tubular"
}


# =====================================
# CARGAR MODELO Y CATEGORIAS
# =====================================

@app.on_event("startup")
def cargar_modelo():
    global modelo, clases

    if not MODEL_PATH.exists():
        raise RuntimeError(f"No existe el modelo: {MODEL_PATH}")

    if not CLASSES_PATH.exists():
        raise RuntimeError(f"No existe el archivo: {CLASSES_PATH}")

    with CLASSES_PATH.open(encoding="utf-8") as f:
        mapa = json.load(f)

    clases = {
        int(indice): nombre
        for nombre, indice in mapa.items()
    }

    modelo = tf.keras.models.load_model(
        MODEL_PATH,
        compile=False
    )

    if modelo.output_shape[-1] != len(clases):
        raise RuntimeError("El número de salidas no coincide con las categorías")

    if set(clases.keys()) != set(range(len(clases))):
        raise RuntimeError("El mapa de categorías no es válido")

    print("Modelo CNN multiclase cargado correctamente.")
    print("Modelo:", MODEL_PATH)
    print("Categorías:", len(clases))


# =====================================
# ESTADO DEL SERVICIO
# =====================================

@app.get("/health")
def health():
    return {
        "status": "ok" if modelo is not None else "error",
        "servicio": "ml-cnn",
        "modelo_cargado": modelo is not None,
        "tipo": "multiclase",
        "numero_categorias": len(clases) if clases else 0,
        "tamano_entrada": "160x160"
    }


# =====================================
# PREPROCESAMIENTO
# =====================================

def preparar_imagen(contenido):
    try:
        imagen_pil = Image.open(BytesIO(contenido))
        imagen_pil.verify()

        imagen_pil = Image.open(BytesIO(contenido))
        imagen_pil = imagen_pil.convert("RGB")

        imagen = np.array(imagen_pil, dtype=np.float32)

        imagen = tf.image.resize(
            imagen,
            IMG_SIZE
        )

        # IMPORTANTE:
        # No dividir entre 255.
        # MobileNetV2 ya tiene Rescaling dentro del modelo.

        return tf.expand_dims(imagen, axis=0)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"No se pudo procesar la imagen: {error}"
        )
# =====================================
# PREDICCION MULTICLASE
# =====================================

@app.post("/predict")
async def predecir(archivo: UploadFile = File(...)):

    if modelo is None or clases is None:
        raise HTTPException(
            status_code=503,
            detail="El modelo CNN no está disponible."
        )

    if archivo.content_type not in [
        "image/jpeg",
        "image/png"
    ]:
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten imágenes JPG y PNG."
        )

    contenido = await archivo.read()

    if not contenido or len(contenido) > 10 * 1024 * 1024:
        raise HTTPException(
            status_code=400,
            detail="La imagen está vacía o supera los 10 MB."
        )

    imagen = preparar_imagen(contenido)

    probabilidades = modelo.predict(
        imagen,
        verbose=0
    )[0]

    indice = int(np.argmax(probabilidades))

    subtipo = clases[indice]
    confianza = float(probabilidades[indice])

    detalle = {
        nombre: round(float(probabilidades[i]), 6)
        for i, nombre in clases.items()
    }

    return {
        "servicio": "ml-cnn",
        "modelo": MODEL_PATH.name,
        "tipo_clasificacion": "multiclase",
        "prediccion_experimental": subtipo,
        "categoria": NOMBRES.get(subtipo, subtipo),
        "confianza": round(confianza, 6),
        "probabilidades": detalle,
        "numero_categorias": len(clases),
        "aviso": "Resultado experimental de investigación. No constituye un diagnóstico médico ni sustituye la valoración de un especialista."
    }
