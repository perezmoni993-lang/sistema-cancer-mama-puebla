import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import json
import numpy as np
import pandas as pd
import tensorflow as tf

from pathlib import Path
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

# =====================================
# CONFIGURACION
# =====================================

tf.keras.utils.set_random_seed(42)

BASE = Path("/workspace")

CSV = BASE / "data/processed/breakhis_dividido.csv"
SALIDA = BASE / "ml/cnn/resultados"

IMG_SIZE = (160, 160)
BATCH_SIZE = 16
EPOCHS = 12

SALIDA.mkdir(parents=True, exist_ok=True)

print("TensorFlow:", tf.__version__)
print("Dispositivos:", tf.config.list_physical_devices("CPU"))

# =====================================
# CARGAR INVENTARIO
# =====================================

df = pd.read_csv(CSV)

def obtener_datos(particion):
    datos = df[df["particion"] == particion].copy()

    rutas = [
        str(BASE / ruta)
        for ruta in datos["ruta_imagen"]
    ]

    etiquetas = datos["etiqueta"].astype("int32").values

    return rutas, etiquetas

r_train, y_train = obtener_datos("entrenamiento")
r_val, y_val = obtener_datos("validacion")
r_test, y_test = obtener_datos("prueba")

print("\n===== DISTRIBUCION =====")
print("Entrenamiento:", len(r_train))
print("Validacion:", len(r_val))
print("Prueba:", len(r_test))

# =====================================
# CARGA Y PREPROCESAMIENTO
# =====================================

def cargar_imagen(ruta, etiqueta):
    imagen = tf.io.read_file(ruta)

    imagen = tf.io.decode_png(
        imagen,
        channels=3
    )

    imagen = tf.image.resize(
        imagen,
        IMG_SIZE
    )

    imagen = tf.cast(imagen, tf.float32) / 255.0

    return imagen, etiqueta


def crear_dataset(rutas, etiquetas, entrenamiento=False):

    ds = tf.data.Dataset.from_tensor_slices(
        (rutas, etiquetas)
    )

    if entrenamiento:
        ds = ds.shuffle(
            buffer_size=len(rutas),
            seed=42
        )

    ds = ds.map(
        cargar_imagen,
        num_parallel_calls=2
    )

    ds = ds.batch(BATCH_SIZE)
    ds = ds.prefetch(1)

    return ds


train_ds = crear_dataset(
    r_train, y_train, True
)

val_ds = crear_dataset(
    r_val, y_val
)

test_ds = crear_dataset(
    r_test, y_test
)

# =====================================
# PESOS PARA CLASES DESBALANCEADAS
# =====================================

pesos = compute_class_weight(
    class_weight="balanced",
    classes=np.array([0, 1]),
    y=y_train
)

class_weights = {
    0: float(pesos[0]),
    1: float(pesos[1])
}

print("\nPesos de clases:", class_weights)

# =====================================
# ARQUITECTURA CNN
# =====================================

modelo = tf.keras.Sequential([
    tf.keras.layers.Input(
        shape=(160, 160, 3)
    ),

    tf.keras.layers.Conv2D(
        32, 3, activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        64, 3, activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        128, 3, activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.GlobalAveragePooling2D(),

    tf.keras.layers.Dense(
        128, activation="relu"
    ),

    tf.keras.layers.Dropout(0.4),

    tf.keras.layers.Dense(
        1, activation="sigmoid"
    )
])

modelo.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),
    loss="binary_crossentropy",
    metrics=[
        "accuracy",
        tf.keras.metrics.Precision(name="precision"),
        tf.keras.metrics.Recall(name="recall")
    ]
)

modelo.summary()

# =====================================
# ENTRENAMIENTO
# =====================================

callbacks = [
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
        restore_best_weights=True
    ),

    tf.keras.callbacks.ModelCheckpoint(
        filepath=str(SALIDA / "mejor_modelo.keras"),
        monitor="val_loss",
        save_best_only=True
    ),

    tf.keras.callbacks.ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=2,
        min_lr=0.00001
    )
]

print("\n===== INICIANDO ENTRENAMIENTO =====")

historial = modelo.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks
)

# =====================================
# GUARDAR MODELO
# =====================================

mejor_modelo = tf.keras.models.load_model(
    SALIDA / "mejor_modelo.keras"
)

mejor_modelo.save(
    SALIDA / "modelo_breakhis.keras"
)

# =====================================
# EVALUACION FINAL
# =====================================

print("\n===== EVALUACION CON DATOS DE PRUEBA =====")

probabilidades = mejor_modelo.predict(
    test_ds,
    verbose=1
).ravel()

predicciones = (
    probabilidades >= 0.5
).astype(int)

accuracy = accuracy_score(
    y_test, predicciones
)

precision = precision_score(
    y_test, predicciones,
    zero_division=0
)

recall = recall_score(
    y_test, predicciones,
    zero_division=0
)

f1 = f1_score(
    y_test, predicciones,
    zero_division=0
)

matriz = confusion_matrix(
    y_test, predicciones
)

reporte = classification_report(
    y_test,
    predicciones,
    target_names=["Benigno", "Maligno"],
    output_dict=True,
    zero_division=0
)

print("\nAccuracy:", round(accuracy, 4))
print("Precision:", round(precision, 4))
print("Recall:", round(recall, 4))
print("F1-score:", round(f1, 4))

print("\nMatriz de confusion:")
print(matriz)

# =====================================
# EXPORTAR RESULTADOS
# =====================================

metricas = {
    "accuracy": float(accuracy),
    "precision": float(precision),
    "recall": float(recall),
    "f1_score": float(f1),
    "imagenes_entrenamiento": len(r_train),
    "imagenes_validacion": len(r_val),
    "imagenes_prueba": len(r_test),
    "tamano_imagen": "160x160",
    "epocas_ejecutadas": len(historial.history["loss"])
}

with open(
    SALIDA / "metricas.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metricas,
        f,
        indent=4,
        ensure_ascii=False
    )

pd.DataFrame(
    matriz,
    index=["Real_Benigno", "Real_Maligno"],
    columns=["Pred_Benigno", "Pred_Maligno"]
).to_csv(
    SALIDA / "matriz_confusion.csv"
)

pd.DataFrame(reporte).transpose().to_csv(
    SALIDA / "reporte_clasificacion.csv"
)

pd.DataFrame(historial.history).to_csv(
    SALIDA / "historial_entrenamiento.csv",
    index=False
)

print("\n===== ENTRENAMIENTO FINALIZADO =====")
print("Modelo:", SALIDA / "modelo_breakhis.keras")
print("Metricas:", SALIDA / "metricas.json")
print("Matriz:", SALIDA / "matriz_confusion.csv")
print("Reporte:", SALIDA / "reporte_clasificacion.csv")
