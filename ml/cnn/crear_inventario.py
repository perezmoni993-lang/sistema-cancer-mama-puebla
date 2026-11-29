from pathlib import Path
import csv
from collections import Counter

BASE = Path(
    "data/raw/breakhis/BreaKHis_v1/"
    "histology_slides/breast"
)

SALIDA = Path("data/processed/breakhis_inventario.csv")

registros = []

for clase in ["benign", "malignant"]:

    carpeta = BASE / clase / "SOB"

    etiqueta = 0 if clase == "benign" else 1

    for imagen in carpeta.rglob("*.png"):

        paciente = imagen.parent.parent.name
        subtipo = imagen.parent.parent.parent.name
        aumento = imagen.parent.name

        registros.append({
            "ruta_imagen": str(imagen),
            "clase": clase,
            "etiqueta": etiqueta,
            "subtipo": subtipo,
            "paciente": paciente,
            "aumento": aumento,
            "nombre_archivo": imagen.name
        })

SALIDA.parent.mkdir(parents=True, exist_ok=True)

campos = [
    "ruta_imagen",
    "clase",
    "etiqueta",
    "subtipo",
    "paciente",
    "aumento",
    "nombre_archivo"
]

with SALIDA.open("w", newline="", encoding="utf-8") as archivo:
    escritor = csv.DictWriter(archivo, fieldnames=campos)
    escritor.writeheader()
    escritor.writerows(registros)

print("\n===== INVENTARIO BREAKHIS =====")

print(f"Total de imágenes: {len(registros)}")

print("\nImágenes por clase:")
for clase, cantidad in Counter(
    r["clase"] for r in registros
).items():
    print(f"{clase}: {cantidad}")

print("\nImágenes por aumento:")
for aumento, cantidad in sorted(
    Counter(r["aumento"] for r in registros).items()
):
    print(f"{aumento}: {cantidad}")

print("\nPacientes identificados:")
for clase in ["benign", "malignant"]:
    pacientes = {
        r["paciente"]
        for r in registros
        if r["clase"] == clase
    }
    print(f"{clase}: {len(pacientes)}")

print(f"\nArchivo generado: {SALIDA}")
