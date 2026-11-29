import csv
import random
from pathlib import Path
from collections import defaultdict, Counter

ENTRADA = Path("data/processed/breakhis_inventario.csv")
SALIDA = Path("data/processed/breakhis_dividido.csv")

random.seed(42)

with ENTRADA.open(encoding="utf-8") as f:
    registros = list(csv.DictReader(f))

# Agrupar pacientes por clase
grupos = defaultdict(set)

for r in registros:
    grupos[r["clase"]].add(r["paciente"])

asignaciones = {}

# Dividir pacientes de cada clase
for clase, pacientes in grupos.items():

    pacientes = sorted(pacientes)
    random.shuffle(pacientes)

    n = len(pacientes)

    n_train = round(n * 0.70)
    n_val = round(n * 0.15)

    for p in pacientes[:n_train]:
        asignaciones[p] = "entrenamiento"

    for p in pacientes[n_train:n_train+n_val]:
        asignaciones[p] = "validacion"

    for p in pacientes[n_train+n_val:]:
        asignaciones[p] = "prueba"

# Agregar partición a cada imagen
for r in registros:
    r["particion"] = asignaciones[r["paciente"]]

campos = list(registros[0].keys())

SALIDA.parent.mkdir(parents=True, exist_ok=True)

with SALIDA.open("w", newline="", encoding="utf-8") as f:
    escritor = csv.DictWriter(f, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(registros)

print("\n===== DIVISION DEL DATASET =====")

print("Total de imágenes:", len(registros))

for particion in ["entrenamiento", "validacion", "prueba"]:

    seleccion = [
        r for r in registros
        if r["particion"] == particion
    ]

    pacientes = {
        r["paciente"] for r in seleccion
    }

    print(f"\n{particion.upper()}")
    print("Imágenes:", len(seleccion))
    print("Pacientes:", len(pacientes))

    print("Clases:", dict(Counter(
        r["clase"] for r in seleccion
    )))

# Verificar que ningún paciente aparezca en dos particiones
por_paciente = defaultdict(set)

for r in registros:
    por_paciente[r["paciente"]].add(r["particion"])

assert all(
    len(particiones) == 1
    for particiones in por_paciente.values()
)

print("\nCORRECTO: no existe cruce de pacientes entre particiones.")
print("Archivo generado:", SALIDA)
