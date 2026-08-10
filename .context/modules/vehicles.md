# Contexto del módulo: Vehicles

> Nivel módulo. Qué hace la feature y sus reglas. Leer junto a `.context/product.md`.

## Propósito

Gestionar la flota: cada vehículo representa un repartidor con su **capacidad dual**
(kg y litros), su **velocidad media** (para estimar tiempos), su **ubicación** (lat/lng
del depósito, punto de partida) y su **jornada laboral + almuerzo**.

## Contrato de datos

| Campo | Tipo | Reglas |
|-------|------|--------|
| `name` | string(120) | requerido |
| `capacity_kg` | float ≥ 0 | requerido |
| `capacity_l` | float ≥ 0 | requerido |
| `average_speed_kmh` | float ≥ 0.1 | default 40.0 |
| `latitude` | float ∈ [-90, 90] | requerido |
| `longitude` | float ∈ [-180, 180] | requerido |
| `work_start` | time | default 08:00 |
| `work_end` | time | default 18:00 |
| `lunch_start` | time | default 13:00 |
| `lunch_end` | time | default 14:00 |
| `created_at` | datetime | auto, solo lectura |

## Endpoints

`/api/vehicles/` — CRUD completo (GET list, POST, GET detail, PUT/PATCH, DELETE).
Paginado por DRF (PAGE_SIZE=10), respuesta `{count, next, previous, results}`.

## Reglas de negocio

- La capacidad dual (kg **y** litros) limita qué visitas entran en la ruta (módulo `routing`).
- El depósito = lat/lng del vehículo; es el punto 0 de la optimización.
- La jornada/almuerzo condiciona los horarios factibles de cada parada.
- Un vehículo con ruta pending/confirmed el día queda **ocupado** (no disponible).

## Archivos clave

- `backend/vehicles/models.py`, `serializers.py`, `views.py`, `urls.py`
- Tests: `backend/vehicles/tests.py` (incluye rechazo de capacidad negativa)

## Deuda / mejoras futuras

- Ninguna conocida. Posible evolución: campo `is_active`, franjas de almuerzo múltiples.
