# Ticket: Optimización time-aware persistente con capacidad dual

- **Estado**: completado
- **Historia de usuario**: Como operador logístico, quiero planificar rutas del día que
  respeten la capacidad real de mi flota (kg y litros), las ventanas horarias de cada
  visita y la jornada/almuerzo de cada repartidor, y que se **persistan** para poder
  confirmarlas, ejecutarlas (entregar/fallar paradas) y consultarlas después.
- **Módulos afectados**: `backend/vehicles`, `backend/visits`, `backend/routing`,
  `frontend/` (types, api, componentes, tests), `backend/scripts/generate_sample_xlsx.py`.

## Contexto / por qué

El sprint anterior dejó la optimización efímera (solo se devolvía al cliente, sin
persistir) y con capacidad en nº de entregas. La deuda documentada en
`.context/modules/routing.md` (persistencia, ventanas de tiempo, multi-vehículo) se
paga en este sprint: la plataforma pasa a ser una herramienta de **planificación del
día**, no solo de cálculo.

## Cambios principales

### Backend
- `Vehicle`: `capacity_kg`, `capacity_l` (reemplazan `capacity`), `work_start`,
  `work_end`, `lunch_start`, `lunch_end` (TimeField).
- `Visit`: `weight_kg`, `volume_l`, `time_window_start`, `time_window_end`.
- App `routing`: modelos `Optimization`, `OptimizationRoute`, `RouteStop` (persistencia).
- `routing/services.py`: heurística time-aware — selección por prioridad dentro de la
  capacidad dual; orden por vecino más cercano desde el depósito respetando ventanas,
  almuerzo (el servicio se traslada a `lunch_end`) y jornada; `to_minutes` acepta
  `datetime.time` o `"HH:MM"` (los defaults de Django llegan como string).
- Endpoints vía `DefaultRouter`:
  - `/api/optimizations/` (POST create + GET list), `/{id}/` (GET, DELETE),
    `/{id}/confirm/`, `/{id}/complete/`, `/{id}/cancel/`,
    `/{id}/stops/{stop_id}/deliver/`, `/{id}/stops/{stop_id}/fail/`.
  - `/api/available/resources/?date=YYYY-MM-DD` (vehículos + visitas disponibles).
  - **Eliminados**: `/api/routes/optimize/` y `/api/routes/optimize-all/`.
- Disponibilidad: vehículo ocupado si tiene ruta pending/confirmed ese día; entregadas
  nunca se re-planifican; fallidas reintentables solo desde el día siguiente; visitas
  con parada pending/confirmed el mismo día no se ofrecen.
- `config/pagination.py`: page_size global 10.
- `seed_demo.py` y `generate_sample_xlsx.py` actualizados (peso/volumen en el xlsx).

### Frontend
- `types.ts`/`api.ts` reescritos: contratos `Paginated<T>`, `Optimization`/`RouteStop`,
  llamadas a optimizaciones y disponibilidad.
- `RouteOptimizer.tsx` reescrito: selector de fecha, checkboxes de recursos disponibles,
  acciones Confirmar/Completar/Cancelar/Entregar/Fallar, mapa con polilíneas por ruta,
  aviso de visitas no asignadas.
- `VehicleList/VisitList`: paginación 10/pág + buscador; formularios con los campos nuevos.
- `Pagination.tsx` (nuevo).

## Criterios de aceptación

- [x] Backend suite completa en verde: 74 tests, cobertura 96.27% (gate ≥85%).
- [x] Frontend: tsc limpio, 54 tests Vitest, cobertura líneas 92.21% (gate ≥80%).
- [x] Optimización persistida; ciclo de vida pending→confirmed→completed/cancelled y
      stops delivered/failed verificados en `routing/tests.py`.

## Notas / memoria de sesión

- `MinValueValidator(0)` permite 0 → el test de validación usa `-1` para rechazo (400).
- `deliver-stop`/`fail-stop` reciben `stop_id` en la URL (no en el body).
- `_resolve_stop` re-fetcha la optimización tras `save()` para evitar la cache prefetch.
- `test_performance.py` espera `len(stops) > 100` (no 300): la heurística time-aware
  solo admite ~104 visitas dentro de una jornada.
- Vitest: usar matchers regex para texto fragmentado y `getAllByRole` para botones
  duplicados.
