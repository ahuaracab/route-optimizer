# Contexto del módulo: Routing (Optimización)

> Nivel módulo. Qué hace la feature y sus reglas. Leer junto a `.context/product.md`.

## Propósito

Dada una **fecha**, los vehículos y visitas **disponibles** ese día, repartir las visitas
entre los vehículos (por capacidad dual y cercanía al depósito), producir una **ruta
ordenada** por vehículo respetando ventanas horarias y jornada laboral, **persistirla** y
permitir su ciclo de vida (confirmar → completar/cancelar, entregar/fallar paradas).

## Algoritmo (heurística determinista)

### `routing/services.optimize_all(vehicles, visits) -> (routes, unassigned)`

1. **Asignación** (`_assign_visits`): visitas por prioridad desc (desempate `id` asc);
   para cada una, el vehículo disponible cuya capacidad restante alcance **en kg Y en
   litros** y cuyo depósito esté más cerca (desempate: más capacidad restante, luego `id`).
2. **Ruta por vehículo** (`optimize_route`): selección por prioridad dentro de la
   capacidad dual (`_select_visits` + `_fits_capacity`) y orden con **vecino más cercano**
   partiendo del depósito (`_order_nearest_neighbor_timed`).
3. **Horarios** (`_arrival_if_feasible`): se espera a la ventana de inicio; si el servicio
   cae en el almuerzo del vehículo se traslada a `lunch_end`; no se atiende tras el cierre
   de la ventana ni fuera de la jornada (`work_start`–`work_end`). Parada no factible → no
   entra a la ruta (queda en `unassigned`).
4. **Métricas** (`_compute_metrics`): `total_distance_km` = suma de legs haversine;
   `total_duration_minutes` = fin − inicio (incluye esperas); `start/end_minutes` desde 00:00.

Misma entrada → misma salida (determinista). Interfaz intercambiable por OR-Tools.

## Endpoints (router)

- `GET/POST /api/optimizations/` — listar / crear (body `{date, vehicle_ids, visit_ids}`).
- `GET/DELETE /api/optimizations/{id}/` — detalle (con `routes[].stops`) / eliminar.
- `POST /api/optimizations/{id}/confirm/` | `complete/` | `cancel/` — transiciones de estado.
- `POST /api/optimizations/{id}/stops/{stop_id}/deliver/` | `fail/` — resolver una parada.
- `GET /api/available/resources/?date=YYYY-MM-DD` — vehículos y visitas disponibles.
- ~~`POST /api/routes/optimize/`~~ y ~~`/optimize-all/`~~ — **eliminados**.

## Ciclo de vida y disponibilidad

- `Optimization.Status`: `pending → confirmed → completed | cancelled`.
- `RouteStop.Status`: `pending → delivered | failed`.
- Vehículo **ocupado** si tiene ruta pending/confirmed el día → no se ofrece.
- Visita **no disponible**: entregada (nunca más), con parada pending/confirmed el mismo
  día, o fallida el mismo día (reintentable solo desde el día siguiente).
- Persistencia: `Optimization` → `OptimizationRoute` (vehículo, métricas, horarios) →
  `RouteStop` (visita, sequence, arrival/departure, status, resolved_at).

## Reglas de negocio / validaciones

- Sin vehículos → `routes: []`, todas las visitas en `unassigned_visits`.
- Capacidad dual: una visita entra solo si no excede `capacity_kg` NI `capacity_l`.
- Fecha sin recurso disponible → no se crea ruta; la visita queda en `unassigned`.
- Sincronización cliente/UI: re-fetch tras `save()` en `_resolve_stop` (evita cache prefetch).

## Archivos clave

- `backend/routing/services.py`, `models.py`, `serializers.py`, `views.py`, `urls.py`
- Tests: `backend/routing/tests.py` (servicio + ciclo de vida), `test_optimize_api.py`
  (endpoints), `test_performance.py` (rendimiento, 300 visitas; espera `>100` stops).

## Deuda / mejoras futuras

- OR-Tools para óptimo con restricciones (el contrato ya lo permite).
- Replanificación parcial / re-optimización de no entregadas el mismo día.
