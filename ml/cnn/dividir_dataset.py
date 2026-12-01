import csv
import random
from pathlib import Path
from collections import defaultdict, Counter

ENTRADA = Path("data/processed/breakhis_inventario.csv")
SALIDA = Path("data/processed/breakhis_dividido.csv")

random.seed(42)

with ENTRADA.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

if not registros:
    raise ValueError("El inventario está vacío")

# Agrupar pacientes por subtipo histopatológico
grupos = defaultdict(set)

for r in registros:
    grupos[r["subtipo"]].add(r["paciente"])

asignaciones = {}

# Dividir pacientes dentro de cada subtipo
for subtipo, pacientes in sorted(grupos.items()):

    pacientes = sorted(pacientes)
    random.shuffle(pacientes)

    n = len(pacientes)

    if n < 3:
        raise ValueError(
            f"{subtipo} tiene menos de 3 pacientes"
        )

    n_val = max(1, round(n * 0.15))
    n_test = max(1, round(n * 0.15))
    n_train = n - n_val - n_test

    if n_train < 1:
        raise ValueError(
            f"No hay suficientes pacientes para {subtipo}"
        )

    for p in pacientes[:n_train]:
        asignaciones[p] = "entrenamiento"

    for p in pacientes[n_train:n_train+n_val]:
        asignaciones[p] = "validacion"

    for p in pacientes[n_train+n_val:]:
        asignaciones[p] = "prueba"

# Asignar partición a cada imagen
for r in registros:
    r["particion"] = asignaciones[r["paciente"]]

campos = list(registros[0].keys())

SALIDA.parent.mkdir(parents=True, exist_ok=True)

with SALIDA.open("w", newline="", encoding="utf-8") as f:
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(registros)

# Mostrar distribución
print("\n===== DISTRIBUCION MULTICLASE =====")
print("Total de imágenes:", len(registros))

for particion in ["entrenamiento", "validacion", "prueba"]:

    seleccion = [
        r for r in registros
        if r["particion"] == particion
    ]

    print(f"\n{particion.upper()}")
    print("Imágenes:", len(seleccion))

    print("Subtipos:")
    print(dict(Counter(
        r["subtipo"] for r in seleccion
    )))

    print("Pacientes:", len({
        r["paciente"] for r in seleccion
    }))

# Verificar ausencia de fuga de pacientes
por_paciente = defaultdict(set)

for r in registros:
    por_paciente[r["paciente"]].add(r["particion"])

assert all(
    len(particiones) == 1
    for particiones in por_paciente.values()
)

# Verificar que todos los subtipos estén en los tres conjuntos
for particion in ["entrenamiento", "validacion", "prueba"]:
    presentes = {
        r["subtipo"] for r in registros
        if r["particion"] == particion
    }

    assert presentes == set(grupos.keys()), (
        f"Faltan subtipos en {particion}"
    )

print("\nCORRECTO: los 8 subtipos están en los tres conjuntos.")
print("CORRECTO: ningún paciente aparece en varias particiones.")
print("Archivo generado:", SALIDA)
