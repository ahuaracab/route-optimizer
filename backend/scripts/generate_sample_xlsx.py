"""Genera un archivo .xlsx de ejemplo para probar la carga masiva de visitas.

Uso:
    python scripts/generate_sample_xlsx.py
    python scripts/generate_sample_xlsx.py --suffix 123 --out C:/tmp/fixture.xlsx
"""
import argparse
import openpyxl

ROWS = [
    ["Bodega La Floresta", "Av. 12 de Octubre y Cordero", -0.203394, -78.489748, 10, 2, 1, 1],
    ["Bodega El Ejido", "Av. Patria y 6 de Diciembre", -0.185446, -78.488043, 5, 3, 1, 1],
    ["Bodega Kennedy", "Av. Amazonas y Orellana", -0.193782, -78.480162, 15, 1, 1, 1],
    ["Bodega Carcelén", "Av. Galo Plaza Lasso", -0.104842, -78.492227, 5, 1, 1, 1],
    ["Bodega Quito Sur", "Av. Mariscal Sucre y Morán Valverde", -0.311848, -78.580328, 10, 2, 1, 1],
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--suffix", default="", help="Sufijo único para nombres idempotentes en E2E.")
    parser.add_argument("--out", default="sample_visits.xlsx", help="Ruta de salida del archivo.")
    args = parser.parse_args()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Visitas"
    ws.append(["name", "address", "latitude", "longitude", "service_time_minutes", "priority", "weight_kg", "volume_l"])
    for row in ROWS:
        name, address, lat, lon, service, priority, weight, volume = row
        ws.append([f"{name} {args.suffix}".strip(), address, lat, lon, service, priority, weight, volume])
    wb.save(args.out)
    print(f"Archivo generado: {args.out}")


if __name__ == "__main__":
    main()
