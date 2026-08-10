from dataclasses import dataclass, field

from visits.models import Visit

REQUIRED_COLUMNS = ["name", "latitude", "longitude"]


@dataclass
class ImportResult:
    created: int = 0
    errors: list = field(default_factory=list)


def import_visits_from_workbook(workbook):
    """Crea Visits a partir de un libro Excel. Devuelve un ImportResult."""
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    if not rows:
        raise ValueError("El archivo está vacío.")

    headers = [str(c).strip().lower() if c is not None else "" for c in rows[0]]
    missing = [col for col in REQUIRED_COLUMNS if col not in headers]
    if missing:
        raise ValueError(f"Faltan columnas requeridas: {', '.join(missing)}")

    col_index = {header: idx for idx, header in enumerate(headers)}
    result = ImportResult()
    has_data = False

    for raw_row in rows[1:]:
        if all(cell is None or str(cell).strip() == "" for cell in raw_row):
            continue

        has_data = True

        def cell(column):
            idx = col_index.get(column)
            if idx is None or idx >= len(raw_row):
                return None
            value = raw_row[idx]
            if isinstance(value, str):
                value = value.strip()
            return value if value not in ("", None) else None

        payload = {
            "name": cell("name"),
            "address": cell("address") or "",
            "latitude": cell("latitude"),
            "longitude": cell("longitude"),
            "service_time_minutes": cell("service_time_minutes") or 5,
            "priority": cell("priority") or 1,
            "weight_kg": cell("weight_kg") or 0.0,
            "volume_l": cell("volume_l") or 0.0,
            "time_window_start": cell("time_window_start"),
            "time_window_end": cell("time_window_end"),
        }

        serializer = _build_serializer(payload)
        if serializer is not None and serializer.is_valid():
            serializer.save()
            result.created += 1
        else:
            name = payload.get("name") or "fila sin nombre"
            detail = dict(serializer.errors) if serializer is not None else {"error": "filas inválidas"}
            result.errors.append({"name": name, "errors": detail})

    if not has_data:
        raise ValueError("El archivo no contiene filas de datos.")

    return result


def _build_serializer(payload):
    from visits.serializers import VisitSerializer

    return VisitSerializer(data=payload)
