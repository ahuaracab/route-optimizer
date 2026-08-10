# Reporte de regresión — Optimización time-aware persistente

- **Fecha**: 2026-08-07
- **Entorno**: Windows 11, Python 3.13 (`.venv`), Node/npm (frontend)
- **Comando de referencia**: `pytest` (backend) · `vitest run --coverage` (frontend) · `tsc --noEmit` (tipos)

## Resultados

| Sufite | Pruebas | Estado | Métrica adicional |
|--------|--------:|--------|-------------------|
| Backend pytest | 74/74 | ✅ PASS | Cobertura 96.27% (umbral ≥85%) |
| Frontend unit/component Vitest | 54/54 | ✅ PASS | Cobertura líneas 92.21% (umbral ≥80) |
| Rendimiento (`@pytest.mark.slow`) | 1/1 | ✅ PASS | 300 visitas; espera >100 stops por jornada |
| Smoke backend (`-m smoke`) | 6/6 | ✅ PASS | Subset crítico con `--cov-fail-under=0` |
| Typecheck TS | — | ✅ PASS | 0 errores |

## Reportes generados (artefactos)

- `backend/htmlcov/` — cobertura HTML de pytest.
- `frontend/coverage/` — cobertura HTML de Vitest.

## Cambios de este sprint (respecto a sprint previo)

- **Capacidad dual**: `Vehicle.capacity_kg/capacity_l` y `Visit.weight_kg/volume_l`
  (reemplazan capacidad en nº de entregas).
- **Ventanas horarias** en visitas (`time_window_start/end`) y **jornada + almuerzo**
  en vehículos (`work_start/work_end/lunch_start/lunch_end`).
- **Optimización persistente**: modelos `Optimization`/`OptimizationRoute`/`RouteStop`;
  ciclo de vida pending→confirmed→completed/cancelled y stops delivered/failed;
  vehículos/visitas disponibles por fecha vía `/api/available/resources/`.
- **Endpoints reemplazados**: `/api/routes/optimize*` → `/api/optimizations/*`
  (create/confirm/complete/cancel/deliver/fail). `OptimizationViewSet` permite DELETE.
- **Paginación global 10/pág** + buscador en listas de vehículos/visitas (frontend).
- **Frontend**: `RouteOptimizer` reescrito (selector de fecha, checkboxes de recursos,
  acciones de ciclo de vida, mapa multi-ruta, aviso de no asignadas); `Pagination.tsx`.
- Corregido `AttributeError: 'str' object has no attribute 'hour'`: `to_minutes` acepta
  `datetime.time` o `"HH:MM"` (defaults de Django llegan como string).
- Corregido stale data en `_resolve_stop`: re-fetch tras `save()`.

## Métricas objetivo vs alcanzadas

| Métrica | Objetivo | Alcanzado | Cumple |
|---------|----------|-----------|--------|
| Trazabilidad historia→prueba | 100% | 100% | ✅ |
| Cobertura backend | ≥85% | 96.27% | ✅ |
| Cobertura frontend (líneas) | ≥80% | 92.21% | ✅ |
| Rendimiento optimización | 300 visitas < 2 s | OK (time-aware, >100 stops/jornada) | ✅ |

## Veredicto Go / No-Go

**GO** — Suite completa en verde (74 + 54). Sin defectos abiertos conocidos.
Deuda documentada en `.context/modules/routing.md` (OR-Tools, replanificación parcial).
Firma QA: opencode.
