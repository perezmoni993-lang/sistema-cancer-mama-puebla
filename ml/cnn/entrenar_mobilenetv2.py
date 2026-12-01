
import os
os.environ["TF_CPP_MIN_LOG_LEVEL"] = "2"

import csv
import json
import numpy as np
import tensorflow as tf

from pathlib import Path

# ==========================================
# CONFIGURACION
# ==========================================

BASE = Path("/workspace")

CSV = BASE / "data/processed/breakhis_dividido.csv"
SALIDA = BASE / "ml/cnn/resultados"

IMG_SIZE = (160, 160)
BATCH_SIZE = 8
EPOCHS = 12
SEED = 42

CLASES = [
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

print("=" * 50)
print("ENTRENAMIENTO MOBILENETV2 - MAMACARE PUEBLA")
print("=" * 50)

print("TensorFlow:", tf.__version__)
print("Categorias:", len(CLASES))

# ==========================================
# CARGAR DATASET
# ==========================================

if not CSV.exists():
    raise FileNotFoundError(f"No existe: {CSV}")

with CSV.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

mapa = {
    nombre: i
    for i, nombre in enumerate(CLASES)
}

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

for nombre, rutas, etiquetas in [
    ("ENTRENAMIENTO", r_train, y_train),
    ("VALIDACION", r_val, y_val),
    ("PRUEBA", r_test, y_test)
]:

    if not rutas:
        raise ValueError(f"Particion vacia: {nombre}")

    if set(etiquetas.tolist()) != set(range(8)):
        raise ValueError(f"Faltan categorias en {nombre}")

    print(f"{nombre}: {len(rutas)} imagenes")

# ==========================================
# PREPROCESAMIENTO
# ==========================================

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

    imagen = tf.cast(
        imagen,
        tf.float32
    )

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


train_ds = crear_dataset(
    r_train, y_train, True
)

val_ds = crear_dataset(
    r_val, y_val
)

test_ds = crear_dataset(
    r_test, y_test
)

# ==========================================
# PESOS DE CLASES
# ==========================================

conteos = np.bincount(
    y_train,
    minlength=len(CLASES)
)

if np.any(conteos == 0):
    raise ValueError("Existe una categoria sin imagenes")

pesos = len(y_train) / (
    len(CLASES) * conteos
)

class_weights = {
    i: float(pesos[i])
    for i in range(len(CLASES))
}

print("\n===== PESOS DE CLASES =====")

for i, clase in enumerate(CLASES):
    print(clase, round(class_weights[i], 4))

# ==========================================
# CARGAR MOBILENETV2
# ==========================================

print("\nCargando MobileNetV2 con ImageNet...")

base = tf.keras.applications.MobileNetV2(
    input_shape=(160, 160, 3),
    include_top=False,
    weights="imagenet"
)

# Congelar capas preentrenadas
base.trainable = False

# ==========================================
# CONSTRUIR CLASIFICADOR
# ==========================================

entrada = tf.keras.layers.Input(
    shape=(160, 160, 3)
)

# Normalizar pixeles de 0-255 a -1 y 1
x = tf.keras.layers.Rescaling(
    scale=1.0 / 127.5,
    offset=-1
)(entrada)

x = base(
    x,
    training=False
)

x = tf.keras.layers.GlobalAveragePooling2D()(x)

x = tf.keras.layers.Dropout(0.3)(x)

x = tf.keras.layers.Dense(
    128,
    activation="relu"
)(x)

x = tf.keras.layers.Dropout(0.3)(x)

salida = tf.keras.layers.Dense(
    len(CLASES),
    activation="softmax"
)(x)

modelo = tf.keras.Model(
    inputs=entrada,
    outputs=salida
)

modelo.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)

modelo.summary()

# ==========================================
# GUARDAR MEJOR MODELO
# ==========================================

ruta_modelo = (
    SALIDA / "modelo_mobilenetv2.keras"
)

callbacks = [

    tf.keras.callbacks.EarlyStopping(
        monitor="val_loss",
        patience=3,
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

# ==========================================
# ENTRENAMIENTO
# ==========================================

print("\n" + "=" * 50)
print("INICIANDO ENTRENAMIENTO")
print("=" * 50)

historial = modelo.fit(
    train_ds,
    validation_data=val_ds,
    epochs=EPOCHS,
    class_weight=class_weights,
    callbacks=callbacks,
    verbose=1
)

# ==========================================
# CARGAR MEJOR MODELO
# ==========================================

mejor_modelo = tf.keras.models.load_model(
    ruta_modelo,
    compile=False
)

# ==========================================
# EVALUACION
# ==========================================

print("\n===== EVALUACION FINAL =====")

probabilidades = mejor_modelo.predict(
    test_ds,
    verbose=1
)

predicciones = np.argmax(
    probabilidades,
    axis=1
)

matriz = np.zeros(
    (len(CLASES), len(CLASES)),
    dtype=np.int64
)

for real, pred in zip(y_test, predicciones):
    matriz[real, pred] += 1

accuracy = float(
    np.mean(y_test == predicciones)
)

reporte = []

for i, clase in enumerate(CLASES):

    tp = int(matriz[i, i])

    fp = int(matriz[:, i].sum() - tp)

    fn = int(matriz[i, :].sum() - tp)

    precision = (
        tp / (tp + fp)
        if tp + fp else 0.0
    )

    recall = (
        tp / (tp + fn)
        if tp + fn else 0.0
    )

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )

    reporte.append({
        "subtipo": clase,
        "precision": precision,
        "recall": recall,
        "f1_score": f1,
        "soporte": int(matriz[i, :].sum())
    })

precision_macro = float(np.mean([
    r["precision"] for r in reporte
]))

recall_macro = float(np.mean([
    r["recall"] for r in reporte
]))

f1_macro = float(np.mean([
    r["f1_score"] for r in reporte
]))

print("\nAccuracy:", round(accuracy, 4))
print("Precision macro:", round(precision_macro, 4))
print("Recall macro:", round(recall_macro, 4))
print("F1 macro:", round(f1_macro, 4))

print("\nMATRIZ DE CONFUSION")
print(matriz)

# ==========================================
# EXPORTAR METRICAS
# ==========================================

metricas = {
    "modelo": "MobileNetV2 BreakHis",
    "categorias": CLASES,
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
    "pesos_imagenet": True,
    "observacion": (
        "Clasificador experimental. "
        "No constituye diagnostico medico."
    )
}

with open(
    SALIDA / "metricas_mobilenetv2.json",
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        metricas,
        f,
        indent=4,
        ensure_ascii=False
    )

# Matriz de confusion

with open(
    SALIDA / "matriz_mobilenetv2.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:

    escritor = csv.writer(f)

    escritor.writerow(
        ["Real / Predicho"] + CLASES
    )

    for clase, fila in zip(CLASES, matriz):
        escritor.writerow(
            [clase] + fila.tolist()
        )

# Reporte por categoria

with open(
    SALIDA / "reporte_mobilenetv2.csv",
    "w",
    newline="",
    encoding="utf-8"
) as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=reporte[0].keys()
    )

    escritor.writeheader()
    escritor.writerows(reporte)

# ==========================================
# FINALIZACION
# ==========================================

print("\n" + "=" * 50)
print("ENTRENAMIENTO FINALIZADO")
print("=" * 50)

print("Modelo:", ruta_modelo)
print("Metricas:", SALIDA / "metricas_mobilenetv2.json")
print("Matriz:", SALIDA / "matriz_mobilenetv2.csv")
print("Reporte:", SALIDA / "reporte_mobilenetv2.csv")
