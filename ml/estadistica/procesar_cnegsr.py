import csv
import json
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parents[2]

ENTRADA = BASE / "data/processed/cnegsr/casos_confirmados_Puebla_2025.csv"
SALIDA = BASE / "data/processed/cnegsr"
REPORTE = BASE / "resultados/cnegsr/reporte_calidad.json"

SALIDA.mkdir(parents=True, exist_ok=True)
REPORTE.parent.mkdir(parents=True, exist_ok=True)

if not ENTRADA.exists():
    raise FileNotFoundError(f"No existe: {ENTRADA}")

with ENTRADA.open(encoding="utf-8-sig", newline="") as archivo:
    lector = csv.DictReader(archivo)
    columnas = lector.fieldnames

    requeridas = [
        "entidad",
        "resultado_histopatologico",
        "plan_tratamiento"
    ]

    if not columnas or not all(c in columnas for c in requeridas):
        raise ValueError("Faltan columnas requeridas.")

    filas = list(lector)

if not filas:
    raise ValueError("El archivo está vacío.")

if any(f["entidad"].strip().casefold() != "puebla" for f in filas):
    raise ValueError("Se encontraron entidades distintas de Puebla.")

vacios = sum(
    1 for f in filas
    for c in requeridas
    if not (f.get(c) or "").strip()
)

if vacios:
    raise ValueError(f"Se encontraron {vacios} valores vacíos.")

histopatologia = Counter(
    f["resultado_histopatologico"].strip() for f in filas
)

tratamientos = Counter(
    f["plan_tratamiento"].strip() for f in filas
)

unicos = {
    tuple(f.get(c, "") for c in columnas)
    for f in filas
}

duplicados = len(filas) - len(unicos)

def guardar_resumen(nombre, datos):
    with (SALIDA / nombre).open(
        "w", encoding="utf-8-sig", newline=""
    ) as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["categoria", "casos", "porcentaje"])

        for categoria, cantidad in datos.most_common():
            escritor.writerow([
                categoria,
                cantidad,
                round(cantidad / len(filas) * 100, 2)
            ])

guardar_resumen("resumen_histopatologico.csv", histopatologia)
guardar_resumen("resumen_tratamientos.csv", tratamientos)

reporte = {
    "proyecto": "MamaCare Puebla",
    "fuente": "CNEGSR",
    "periodo": 2025,
    "entidad": "Puebla",
    "total_registros": len(filas),
    "categorias_histopatologicas": dict(histopatologia),
    "planes_tratamiento": dict(tratamientos),
    "filas_repetidas_exactamente": duplicados,
    "valores_vacios": vacios,
    "observaciones": [
        "Se conservaron los registros repetidos.",
        "Se conservó el valor original Primaro.",
        "No existe identificador individual de caso.",
        "La fuente no contiene edad, municipio ni fecha individual.",
        "Los resultados son descriptivos."
    ]
}

with REPORTE.open("w", encoding="utf-8") as archivo:
    json.dump(reporte, archivo, ensure_ascii=False, indent=4)

print("\n===================================")
print("       MAMACARE PUEBLA")
print("       ETL CNEGSR FINALIZADO")
print("===================================")
print("Entidad: Puebla")
print("Periodo: 2025")
print("Registros:", len(filas))
print("Categorias histopatologicas:", len(histopatologia))
print("Filas repetidas:", duplicados)
print("Valores vacios:", vacios)
print("\nArchivos generados:")
print("- resumen_histopatologico.csv")
print("- resumen_tratamientos.csv")
print("- reporte_calidad.json")
print("\nProceso completado correctamente.")
