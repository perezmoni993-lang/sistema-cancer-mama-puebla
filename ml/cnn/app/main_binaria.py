import os
from pathlib import Path
from io import BytesIO

import numpy as np
import tensorflow as tf

from PIL import Image
from fastapi import FastAPI, UploadFile, File, HTTPException

IMG_SIZE = (160, 160)

MODEL_PATH = Path(
    os.getenv("MODEL_PATH", "/models/modelo_breakhis.keras")
)

app = FastAPI(
    title="CNN Binaria - MamaCare Puebla",
    description="Clasificador experimental binario de imágenes histopatológicas.",
    version="1.0.0"
)

modelo = None


@app.on_event("startup")
def cargar_modelo():
    global modelo

    if not MODEL_PATH.exists():
        raise RuntimeError(f"No existe el modelo: {MODEL_PATH}")

    modelo = tf.keras.models.load_model(
        MODEL_PATH,
        compile=False
    )

    if modelo.output_shape[-1] != 1:
        raise RuntimeError(
            "El modelo no tiene una salida binaria sigmoid."
        )

    print("CNN binaria cargada correctamente.")
    print("Modelo:", MODEL_PATH)
    print("Entrada:", modelo.input_shape)
    print("Salida:", modelo.output_shape)


@app.get("/health")
def health():
    return {
        "status": "ok" if modelo is not None else "error",
        "servicio": "ml-cnn-binaria",
        "modelo_cargado": modelo is not None,
        "modelo": MODEL_PATH.name,
        "tipo": "binaria",
        "categorias": ["benigno", "maligno"],
        "tamano_entrada": "160x160"
    }


def preparar_imagen(contenido):
    try:
        imagen = Image.open(BytesIO(contenido))
        imagen.verify()

        imagen = Image.open(BytesIO(contenido))
        imagen = imagen.convert("RGB")

        imagen = np.array(imagen, dtype=np.float32)

        imagen = tf.image.resize(
            imagen,
            IMG_SIZE
        )

        # El modelo binario fue entrenado
        # normalizando las imágenes entre 0 y 1.
        imagen = imagen / 255.0

        return tf.expand_dims(imagen, axis=0)

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"No se pudo procesar la imagen: {error}"
        )


@app.post("/predict")
async def predecir(archivo: UploadFile = File(...)):

    if modelo is None:
        raise HTTPException(
            status_code=503,
            detail="El modelo binario no está disponible."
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
            detail="Imagen vacía o superior a 10 MB."
        )

    imagen = preparar_imagen(contenido)

    salida = modelo.predict(
        imagen,
        verbose=0
    )

    probabilidad_maligno = float(salida[0][0])

    if not np.isfinite(probabilidad_maligno):
        raise HTTPException(
            status_code=500,
            detail="El modelo produjo un resultado no válido."
        )

    probabilidad_maligno = float(
        np.clip(probabilidad_maligno, 0.0, 1.0)
    )

    probabilidad_benigno = 1.0 - probabilidad_maligno

    prediccion = (
        "maligno"
        if probabilidad_maligno >= 0.5
        else "benigno"
    )

    confianza = max(
        probabilidad_benigno,
        probabilidad_maligno
    )

    return {
        "servicio": "ml-cnn-binaria",
        "modelo": MODEL_PATH.name,
        "tipo_clasificacion": "binaria",
        "prediccion_experimental": prediccion,
        "categoria": prediccion.capitalize(),
        "confianza": round(confianza, 6),
        "probabilidades": {
            "benigno": round(probabilidad_benigno, 6),
            "maligno": round(probabilidad_maligno, 6)
        },
        "numero_categorias": 2,
        "aviso": (
            "Resultado experimental de investigación. "
            "No constituye un diagnóstico médico ni sustituye "
            "la valoración de un especialista."
        )
    }
