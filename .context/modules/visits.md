# Contexto del módulo: Visits

> Nivel módulo. Qué hace la feature y sus reglas. Leer junto a `.context/product.md`.

## Propósito

Gestionar los destinos de entrega: cada visita tiene ubicación exacta, tiempo de
atención en sitio, prioridad, **carga física (kg y litros)** y **ventana horaria**
opcional. También permite **carga masiva desde Excel**.

## Contrato de datos

| Campo | Tipo | Reglas |
|-------|------|--------|
| `name` | string(120) | requerido |
| `address` | string(255) | opcional, default "" |
| `latitude` | float ∈ [-90, 90] | requerido |
| `longitude` | float ∈ [-180, 180] | requerido |
| `service_time_minutes` | int ≥ 1 | default 5 |
| `priority` | int ≥ 1 | default 1; mayor = más importante |
| `weight_kg` | float ≥ 0 | default 0 |
| `volume_l` | float ≥ 0 | default 0 |
| `time_window_start` | time \| null | opcional |
| `time_window_end` | time \| null | opcional |
| `created_at` | datetime | auto, solo lectura |

## Endpoints

- `/api/visits/` — CRUD completo.
- `/api/visits/import/` — POST multipart con campo `file` (.xlsx/.xlsm).

### Formato Excel (primera fila = encabezados)

```
name,address,latitude,longitude,service_time_minutes,priority,weight_kg,volume_l
```

Fila en blanco → se ignora. Celda vacía en `service_time_minutes`/`priority`/`weight_kg`/
`volume_l` → default. Fila inválida → se registra en `errors` **sin abortar** las válidas.

## Reglas de negocio

- La prioridad define cuáles visitas entran primero cuando la capacidad es limitada
  (ver módulo `routing`).
- `service_time_minutes` suma al tiempo total de la ruta; `weight_kg`/`volume_l` consumen
  la capacidad dual del vehículo.
- La ventana horaria restringe cuándo puede atenderse (espera si se llega antes, no se
  atiende si se llega después de `time_window_end`).
- Una visita **entregada** nunca se re-planifica; **fallida** se reintenta desde el día
  siguiente; con parada pending/confirmed el mismo día no se ofrece.

## Archivos clave

- `backend/visits/models.py`, `serializers.py`, `views.py`, `urls.py`, `services.py`
- Tests: `backend/visits/tests.py`, `backend/visits/test_import_visits.py`
- Generador de ejemplo: `backend/scripts/generate_sample_xlsx.py`

## Deuda / mejoras futuras

- Import por `.csv` (mismo servicio, distinto parser).
- Validar columnas duplicadas en el Excel (hoy gana la última).
