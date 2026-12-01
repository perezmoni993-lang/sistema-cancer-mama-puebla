import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import csv
import json
import numpy as np
import tensorflow as tf

from pathlib import Path
from collections import Counter

# =====================================
# CONFIGURACION
# =====================================

BASE = Path("/workspace")
CSV = BASE / "data/processed/breakhis_dividido.csv"
SALIDA = BASE / "ml/cnn/resultados"

IMG_SIZE = (160, 160)
BATCH_SIZE = 8
EPOCHS = 15
SEED = 42

SUBTIPOS = [
    "adenosis",
    "ductal_carcinoma",
    "fibroadenoma",
    "lobular_carcinoma",
    "mucinous_carcinoma",
    "papillary_carcinoma",
    "phyllodes_tumor",
    "tubular_adenoma"
]

tf.keras.utils.set_random_seed(SEED)
tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)

SALIDA.mkdir(parents=True, exist_ok=True)

print("TensorFlow:", tf.__version__)
print("Clases:", len(SUBTIPOS))

# =====================================
# CARGAR DATASET
# =====================================

with CSV.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

mapa = {nombre: i for i, nombre in enumerate(SUBTIPOS)}

for r in registros:
    if r["subtipo"] not in mapa:
        raise ValueError("Subtipo desconocido: " + r["subtipo"])

def obtener_datos(particion):
    seleccion = [
        r for r in registros
        if r["particion"] == particion
    ]

    rutas = [
        str(BASE / r["ruta_imagen"])
        for r in seleccion
    ]

    etiquetas = np.array(
        [mapa[r["subtipo"]] for r in seleccion],
        dtype=np.int32
    )

    return rutas, etiquetas

r_train, y_train = obtener_datos("entrenamiento")
r_val, y_val = obtener_datos("validacion")
r_test, y_test = obtener_datos("prueba")

for nombre, etiquetas in [
    ("Entrenamiento", y_train),
    ("Validacion", y_val),
    ("Prueba", y_test)
]:
    presentes = set(etiquetas.tolist())

    if presentes != set(range(len(SUBTIPOS))):
        raise ValueError(
            f"Faltan categorías en {nombre}"
        )

    print(f"\n{nombre}: {len(etiquetas)} imágenes")
    print(dict(Counter(etiquetas.tolist())))

# =====================================
# PREPROCESAMIENTO
# =====================================

def cargar_imagen(ruta, etiqueta):
    contenido = tf.io.read_file(ruta)

    imagen = tf.io.decode_png(
        contenido,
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
            len(rutas),
            seed=SEED,
            reshuffle_each_iteration=True
        )

    ds = ds.map(
        cargar_imagen,
        num_parallel_calls=2
    )

    ds = ds.batch(BATCH_SIZE)
    ds = ds.prefetch(1)

    return ds


train_ds = crear_dataset(r_train, y_train, True)
val_ds = crear_dataset(r_val, y_val)
test_ds = crear_dataset(r_test, y_test)

# =====================================
# PESOS DE CLASES
# =====================================

conteos = np.bincount(
    y_train,
    minlength=len(SUBTIPOS)
)

pesos = len(y_train) / (
    len(SUBTIPOS) * conteos
)

class_weights = {
    i: float(pesos[i])
    for i in range(len(SUBTIPOS))
}

print("\n===== PESOS DE CLASES =====")
for i, nombre in enumerate(SUBTIPOS):
    print(nombre, round(class_weights[i], 4))

# =====================================
# ARQUITECTURA CNN MULTICLASE
# =====================================

modelo = tf.keras.Sequential([
    tf.keras.layers.Input(
        shape=(160, 160, 3)
    ),

    tf.keras.layers.Conv2D(
        32, 3, padding="same", activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        64, 3, padding="same", activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.Conv2D(
        128, 3, padding="same", activation="relu"
    ),
    tf.keras.layers.MaxPooling2D(),

    tf.keras.layers.GlobalAveragePooling2D(),

    tf.keras.layers.Dense(
        128, activation="relu"
    ),

    tf.keras.layers.Dropout(0.4),

    tf.keras.layers.Dense(
        len(SUBTIPOS),
        activation="softmax"
    )
])

modelo.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

modelo.summary()

# =====================================
# CALLBACKS
# =====================================

ruta_modelo = SALIDA / "modelo_multiclase.keras"

callbacks = [
    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=4,
        restore_best_weights=True
    ),

    tf.keras.callbacks.ModelCheckpoint(
        filepath=str(ruta_modelo),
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

# =====================================
# ENTRENAMIENTO
# =====================================

print("\n===== INICIANDO CNN MULTICLASE =====")

historial = modelo.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks,
    verbose=1
)

# =====================================
# CARGAR MEJOR MODELO
# =====================================

mejor_modelo = tf.keras.models.load_model(
    ruta_modelo,
    compile=False
)

# =====================================
# EVALUACION FINAL
# =====================================

print("\n===== EVALUACION CON PRUEBA =====")

probabilidades = mejor_modelo.predict(
    test_ds,
    verbose=1
)

predicciones = np.argmax(
    probabilidades,
    axis=1
)

matriz = np.zeros(
    (len(SUBTIPOS), len(SUBTIPOS)),
    dtype=np.int64
)

for real, pred in zip(y_test, predicciones):
    matriz[real, pred] += 1

accuracy = float(
    np.mean(y_test == predicciones)
)

metricas_clases = []

for i, nombre in enumerate(SUBTIPOS):
    tp = int(matriz[i, i])
    fp = int(matriz[:, i].sum() - tp)
    fn = int(matriz[i, :].sum() - tp)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    metricas_clases.append({
        "subtipo": nombre,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "soporte": int(matriz[i, :].sum())
    })

precision_macro = float(np.mean([
    x["precision"] for x in metricas_clases
]))

recall_macro = float(np.mean([
    x["recall"] for x in metricas_clases
]))

f1_macro = float(np.mean([
    x["f1_score"] for x in metricas_clases
]))

print("\nAccuracy:", round(accuracy, 4))
print("Precision macro:", round(precision_macro, 4))
print("Recall macro:", round(recall_macro, 4))
print("F1 macro:", round(f1_macro, 4))

print("\nMATRIZ DE CONFUSION")
print(matriz)

# =====================================
# EXPORTAR RESULTADOS
# =====================================

metricas = {
    "modelo": "CNN multiclase BreakHis",
    "categorias": SUBTIPOS,
    "accuracy": accuracy,
    "precision_macro": precision_macro,
    "recall_macro": recall_macro,
    "f1_macro": f1_macro,
    "imagenes_entrenamiento": len(y_train),
    "imagenes_validacion": len(y_val),
    "imagenes_prueba": len(y_test),
    "tamano_imagen": "160x160",
    "batch_size": BATCH_SIZE,
    "epocas_ejecutadas": len(historial.history["loss"]),
    "observacion": "Resultados experimentales; evaluar limitaciones por paciente."
}

with open(
    SALIDA / "metricas_multiclase.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        metricas,
        f,
        indent=4,
        ensure_ascii=False
    )

with open(
    SALIDA / "matriz_confusion_multiclase.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:
    escritor = csv.writer(f)
    escritor.writerow(["Real / Predicho"] + SUBTIPOS)

    for nombre, fila in zip(SUBTIPOS, matriz):
        escritor.writerow([nombre] + fila.tolist())

with open(
    SALIDA / "reporte_multiclase.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:
    escritor = csv.DictWriter(
        f,
        fieldnames=metricas_clases[0].keys()
    )
    escritor.writeheader()
    escritor.writerows(metricas_clases)

with open(
    SALIDA / "historial_multiclase.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:
    escritor = csv.writer(f)
    escritor.writerow(["epoca", "loss", "accuracy",
                       "val_loss", "val_accuracy"])

    for i in range(len(historial.history["loss"])):
        escritor.writerow([
            i + 1,
            historial.history["loss"][i],
            historial.history["accuracy"][i],
            historial.history["val_loss"][i],
            historial.history["val_accuracy"][i]
        ])

with open(
    SALIDA / "clases_multiclase.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(
        mapa,
        f,
        indent=4,
        ensure_ascii=False
    )

print("\n===== ENTRENAMIENTO FINALIZADO =====")
print("Modelo:", ruta_modelo)
print("Métricas:", SALIDA / "metricas_multiclase.json")
print("Matriz:", SALIDA / "matriz_confusion_multiclase.csv")
print("Reporte:", SALIDA / "reporte_multiclase.csv")
