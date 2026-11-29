import os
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
    os.getenv("MODEL_PATH", "/models/mejor_modelo.keras")
)

app = FastAPI(
    title="Servicio CNN - MamaCare Puebla",
    description="Servicio independiente de clasificación experimental de imágenes histopatológicas.",
    version="1.0.0"
)

modelo = None


# =====================================
# CARGAR MODELO
# =====================================

@app.on_event("startup")
def cargar_modelo():
    global modelo

    if not MODEL_PATH.exists():
        raise RuntimeError(
            f"No se encontró el modelo: {MODEL_PATH}"
        )

    modelo = tf.keras.models.load_model(
        MODEL_PATH,
        compile=False
    )

    print("Modelo CNN cargado correctamente.")
    print("Ubicación:", MODEL_PATH)


# =====================================
# ESTADO DEL SERVICIO
# =====================================

@app.get("/health")
def health():
    return {
        "status": "ok" if modelo is not None else "error",
        "servicio": "ml-cnn",
        "modelo_cargado": modelo is not None,
        "tamano_entrada": "160x160"
    }


# =====================================
# PREPROCESAMIENTO
# =====================================

def preparar_imagen(contenido):

    try:
        imagen_pil = Image.open(BytesIO(contenido))
        imagen_pil.verify()

        imagen = tf.io.decode_image(
            contenido,
            channels=3,
            expand_animations=False
        )

        imagen = tf.image.resize(
            imagen,
            IMG_SIZE
        )

        imagen = tf.cast(
            imagen,
            tf.float32
        ) / 255.0

        imagen = tf.expand_dims(
            imagen,
            axis=0
        )

        return imagen

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"No se pudo procesar la imagen: {error}"
        )


# =====================================
# PREDICCION CNN
# =====================================

@app.post("/predict")
async def predecir(archivo: UploadFile = File(...)):

    if modelo is None:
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

    probabilidad = float(
        modelo.predict(imagen, verbose=0)[0][0]
    )

    prediccion = (
        "maligno"
        if probabilidad >= 0.5
        else "benigno"
    )

    return {
        "servicio": "ml-cnn",
        "modelo": MODEL_PATH.name,
        "prediccion_experimental": prediccion,
        "probabilidad_malignidad": round(
            probabilidad, 6
        ),
        "probabilidad_benignidad": round(
            1.0 - probabilidad, 6
        ),
        "umbral": 0.5,
        "aviso": "Resultado experimental de investigación. No constituye un diagnóstico médico."
    }
