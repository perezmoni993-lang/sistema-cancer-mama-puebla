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

CARPETA = (
    BASE / "ml/cnn/resultados/validacion_cruzada"
)

INTERNAS = CARPETA / "divisiones_internas"

SALIDA = Path("/experimentos")

MODELOS = SALIDA / "modelos"
MATRICES = SALIDA / "matrices_confusion"

IMG_SIZE = (160, 160)
BATCH_SIZE = 8
EPOCHS = 12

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

MODELOS.mkdir(parents=True, exist_ok=True)
MATRICES.mkdir(parents=True, exist_ok=True)

tf.config.threading.set_intra_op_parallelism_threads(2)
tf.config.threading.set_inter_op_parallelism_threads(2)

mapa = {c: i for i, c in enumerate(CLASES)}

# ==========================================
# LECTURA CSV
# ==========================================

def leer_csv(archivo):

    with archivo.open(
        encoding="utf-8-sig",
        newline=""
    ) as f:
        return list(csv.DictReader(f))


def obtener_datos(registros):

    rutas = []
    etiquetas = []
    pacientes = []

    for r in registros:

        clase = r["subtipo"]

        if clase not in mapa:
            raise ValueError(f"Clase desconocida: {clase}")

        rutas.append(
            str(BASE / r["ruta_imagen"])
        )

        etiquetas.append(mapa[clase])
        pacientes.append(r["paciente"])

    return (
        rutas,
        np.array(etiquetas, dtype=np.int32),
        pacientes
    )


# ==========================================
# DATASET TENSORFLOW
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
            seed=42,
            reshuffle_each_iteration=True
        )

    ds = ds.map(
        cargar_imagen,
        num_parallel_calls=2
    )

    ds = ds.batch(BATCH_SIZE)
    ds = ds.prefetch(1)

    return ds


# ==========================================
# ARQUITECTURA MOBILENETV2
# ==========================================

def construir_modelo():

    base = tf.keras.applications.MobileNetV2(
        input_shape=(160, 160, 3),
        include_top=False,
        weights="imagenet"
    )

    base.trainable = False

    entrada = tf.keras.layers.Input(
        shape=(160, 160, 3)
    )

    x = tf.keras.layers.Rescaling(
        scale=1.0 / 127.5,
        offset=-1
    )(entrada)

    x = base(x, training=False)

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
        entrada,
        salida
    )

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001
        ),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"]
    )

    return modelo


# ==========================================
# METRICAS
# ==========================================

def calcular_metricas(y_real, y_pred):

    matriz = np.zeros(
        (len(CLASES), len(CLASES)),
        dtype=np.int64
    )

    for real, pred in zip(y_real, y_pred):
        matriz[real, pred] += 1

    reporte = []

    for i, clase in enumerate(CLASES):

        tp = int(matriz[i, i])
        fp = int(matriz[:, i].sum() - tp)
        fn = int(matriz[i, :].sum() - tp)

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        reporte.append({
            "subtipo": clase,
            "precision": float(precision),
            "recall": float(recall),
            "f1_score": float(f1),
            "soporte": int(matriz[i, :].sum())
        })

    return {
        "accuracy": float(np.mean(y_real == y_pred)),
        "precision_macro": float(np.mean(
            [r["precision"] for r in reporte]
        )),
        "recall_macro": float(np.mean(
            [r["recall"] for r in reporte]
        )),
        "f1_macro": float(np.mean(
            [r["f1_score"] for r in reporte]
        )),
        "reporte": reporte,
        "matriz": matriz
    }


# ==========================================
# EJECUCION DE LOS TRES FOLDS
# ==========================================

resultados = []

print("=" * 60)
print("MAMACARE PUEBLA - VALIDACION CRUZADA")
print("MobileNetV2 - BreakHis")
print("=" * 60)

for fold in range(1, 4):

    print(f"\n{'=' * 50}")
    print(f"INICIANDO FOLD {fold}")
    print(f"{'=' * 50}")

    tf.keras.backend.clear_session()
    tf.keras.utils.set_random_seed(42 + fold)

    # Leer particiones internas
    train_reg = leer_csv(
        INTERNAS / f"fold_{fold}_entrenamiento.csv"
    )

    val_reg = leer_csv(
        INTERNAS / f"fold_{fold}_validacion.csv"
    )

    # Leer pacientes externos de prueba
    registros_fold = leer_csv(
        CARPETA / f"fold_{fold}.csv"
    )

    test_reg = [
        r for r in registros_fold
        if r["particion_cv"] == f"fold_{fold}_prueba"
    ]

    # Convertir datos
    r_train, y_train, p_train = obtener_datos(train_reg)
    r_val, y_val, p_val = obtener_datos(val_reg)
    r_test, y_test, p_test = obtener_datos(test_reg)

    # Verificaciones
    assert set(y_train) == set(range(8))
    assert set(y_val) == set(range(8))
    assert set(y_test) == set(range(8))

    assert not (set(p_train) & set(p_val))
    assert not (set(p_train) & set(p_test))
    assert not (set(p_val) & set(p_test))

    print("Entrenamiento:", len(y_train))
    print("Validacion:", len(y_val))
    print("Prueba:", len(y_test))
    print("Separacion de pacientes: CORRECTA")

    # Construir datasets
    train_ds = crear_dataset(
        r_train, y_train, True
    )

    val_ds = crear_dataset(
        r_val, y_val
    )

    test_ds = crear_dataset(
        r_test, y_test
    )

    # Pesos de clases
    conteos = np.bincount(
        y_train,
        minlength=8
    )

    pesos = len(y_train) / (8 * conteos)

    class_weights = {
        i: float(pesos[i])
        for i in range(8)
    }

    # Crear modelo
    modelo = construir_modelo()

    ruta_modelo = (
        MODELOS / f"mobilenetv2_fold_{fold}.keras"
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

    # Entrenamiento
    historial = modelo.fit(
        train_ds,
        validation_data=val_ds,
        epochs=EPOCHS,
        class_weight=class_weights,
        callbacks=callbacks,
        verbose=1
    )

    # Evaluar mejor modelo
    mejor = tf.keras.models.load_model(
        ruta_modelo,
        compile=False
    )

    probabilidades = mejor.predict(
        test_ds,
        verbose=1
    )

    predicciones = np.argmax(
        probabilidades,
        axis=1
    )

    metricas = calcular_metricas(
        y_test,
        predicciones
    )

    # Guardar matriz
    matriz = metricas.pop("matriz")

    with (
        MATRICES / f"matriz_fold_{fold}.csv"
    ).open("w", newline="", encoding="utf-8") as f:

        escritor = csv.writer(f)

        escritor.writerow(["Real / Predicho"] + CLASES)

        for i, clase in enumerate(CLASES):
            escritor.writerow(
                [clase] + matriz[i].tolist()
            )

    # Guardar reporte por subtipo
    with (
        SALIDA / f"reporte_fold_{fold}.csv"
    ).open("w", newline="", encoding="utf-8") as f:

        campos = list(metricas["reporte"][0].keys())

        escritor = csv.DictWriter(
            f,
            fieldnames=campos
        )

        escritor.writeheader()
        escritor.writerows(metricas["reporte"])

    resultado = {
        "fold": fold,
        "accuracy": metricas["accuracy"],
        "precision_macro": metricas["precision_macro"],
        "recall_macro": metricas["recall_macro"],
        "f1_macro": metricas["f1_macro"],
        "imagenes_entrenamiento": len(y_train),
        "imagenes_validacion": len(y_val),
        "imagenes_prueba": len(y_test),
        "pacientes_entrenamiento": len(set(p_train)),
        "pacientes_validacion": len(set(p_val)),
        "pacientes_prueba": len(set(p_test)),
        "epocas_ejecutadas": len(historial.history["loss"])
    }

    resultados.append(resultado)

    print("\nRESULTADOS FOLD", fold)

    for clave in [
        "accuracy",
        "precision_macro",
        "recall_macro",
        "f1_macro"
    ]:
        print(clave, round(metricas[clave], 4))

    del modelo, mejor, train_ds, val_ds, test_ds
    tf.keras.backend.clear_session()

# ==========================================
# RESUMEN FINAL
# ==========================================

campos = list(resultados[0].keys())

with (
    SALIDA / "metricas_por_fold.csv"
).open("w", newline="", encoding="utf-8") as f:

    escritor = csv.DictWriter(
        f,
        fieldnames=campos
    )

    escritor.writeheader()
    escritor.writerows(resultados)

metricas_finales = {}

for clave in [
    "accuracy",
    "precision_macro",
    "recall_macro",
    "f1_macro"
]:

    valores = [
        r[clave] for r in resultados
    ]

    metricas_finales[clave] = {
        "promedio": float(np.mean(valores)),
        "desviacion_estandar": float(
            np.std(valores, ddof=1)
        )
    }

resumen = {
    "proyecto": "MamaCare Puebla",
    "modelo": "MobileNetV2",
    "dataset": "BreakHis",
    "validacion": "StratifiedGroupKFold",
    "numero_folds": 3,
    "categorias": CLASES,
    "metricas_por_fold": resultados,
    "metricas_promedio": metricas_finales,
    "observacion": (
        "Evaluacion experimental por paciente. "
        "No constituye diagnostico medico."
    )
}

with (
    SALIDA / "resumen_validacion_cruzada.json"
).open("w", encoding="utf-8") as f:

    json.dump(
        resumen,
        f,
        ensure_ascii=False,
        indent=4
    )

print("\n" + "=" * 60)
print("VALIDACION CRUZADA FINALIZADA")
print("=" * 60)

for clave, valor in metricas_finales.items():

    print(
        clave,
        "Promedio:",
        round(valor["promedio"], 4),
        "Desviacion:",
        round(valor["desviacion_estandar"], 4)
    )

print("\nResultados guardados en:", SALIDA)
