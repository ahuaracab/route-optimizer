# Test Plan — Delivery Route Planner

> Documento de gestión de pruebas (estilo ATP/ATR del flujo "sprint testing" con IA).
> Traza historias de usuario → criterios de aceptación → casos de prueba → resultados.

## Alcance

Regresión completa del producto: CRUD vehículos, CRUD visitas, importación Excel,
optimización de rutas y visualización en mapa. Incluye un **smoke de rendimiento**
(`@pytest.mark.slow`, 300 visitas < 2 s). Excluye: seguridad profunda (fuera del MVP).

## Estrategia

- **Shift-left**: cada historia se codifica después de escribir sus pruebas (TDD).
- **Pirámide**: unit (servicios/helpers) > component (React).
- **Priorización de automatización**: se automatiza todo lo que cubre un criterio de
  aceptación de riesgo alto o flujo principal de negocio (regla del video: no
  automatizar lo que no aporta valor).

## Historias de usuario y criterios de aceptación

| # | Historia | Criterios de aceptación |
|---|----------|-------------------------|
| US-1 | Como operador, quiero **crear y gestionar vehículos** para definir la flota. | Vehículo con nombre, capacidad ≥1, velocidad >0, lat/lng válidos. Listar, actualizar y eliminar. Validar campos obligatorios y rangos. |
| US-2 | Como operador, quiero **crear y gestionar visitas** para registrar destinos. | Visita con nombre y lat/lng válidos; servicio ≥1 min (default 5) y prioridad ≥1 (default 1). Listar, actualizar y eliminar. |
| US-3 | Como operador, quiero **importar visitas desde Excel** en lote. | Subir .xlsx/.xlsm; fila de encabezados esperada; crear todas las filas válidas; reportar filas inválidas sin abortar; rechazar archivo faltante, corrupto, extensión no permitida, sin columnas requeridas o sin datos. |
| US-4 | Como operador, quiero una **ruta optimizada** para un vehículo y sus visitas. | Entran las visitas de mayor prioridad hasta la capacidad; orden por vecino más cercano desde el depósito; métricas de distancia (km) y duración (min) correctas; determinista; errores 400 para vehículo/visita inexistente. |
| US-5 | Como operador, quiero **ver la ruta en un mapa** desde la web. | Seleccionar vehículo y visitas, generar ruta, ver métricas, orden de paradas y mapa con la ruta dibujada; mensaje de error si falla. |

## Matriz de trazabilidad (historia → casos → resultados)

| Historia | Archivos de prueba | Casos | Estado |
|----------|--------------------|------:|--------|
| US-1 | `backend/vehicles/tests.py` | 10 | ✅ PASS |
| US-2 | `backend/visits/tests.py` | 8 | ✅ PASS |
| US-3 | `backend/visits/test_import_visits.py` | 9 | ✅ PASS |
| US-4 | `backend/routing/tests.py` + `test_optimize_api.py` | 9 + 5 | ✅ PASS |
| US-5 | `frontend/src/components/RouteOptimizer.test.tsx` | 3 | ✅ PASS |
| Frontend (helpers/API) | `frontend/src/utils/geo.test.ts` + `api.test.ts` | 9 + 6 | ✅ PASS |
| US-1/2/3 (UI) | `VehicleForm`, `VehicleList`, `VisitForm`, `VisitImport`, `VisitList` `.test.tsx` | 2 + 2 + 2 + 3 + 2 | ✅ PASS |
| US-1..5 (shell) | `frontend/src/App.test.tsx` | 4 | ✅ PASS |
| US-4 (perf) | `backend/routing/test_performance.py` | 1 | ✅ PASS |

**Total: 42 pytest + 33 vitest = 75 pruebas.**

## Suites por foco (smoke / regresión)

- **Smoke (validación rápida, ~2 s)**: `cd backend && pytest -m smoke --cov-fail-under=0`
  (6 casos críticos marcados `@pytest.mark.smoke`).
- **Regresión completa (gate Go/No-Go)**: `pytest` (sin filtros) y `vitest run --coverage`.
  Es lo que corre el pipeline de GitHub Actions.
- **Rendimiento**: `cd backend && pytest -m slow --cov-fail-under=0` (marcado `@pytest.mark.slow`).
  El `--cov-fail-under=0` evita que el gate de cobertura falle al correr solo un subconjunto.

## Reportes generados

- `backend/htmlcov/` — cobertura HTML de pytest (se regenera en cada corrida).
- `frontend/coverage/` — cobertura HTML de Vitest.

## Resultados de ejecución (ATR — sprint actual)

| Sufite | Fecha | Resultado | Evidencia |
|--------|-------|-----------|-----------|
| Backend completo | ver `.context/qa/regression-report.md` | ✅ 42/42 | `cd backend && pytest` |
| Frontend unit/component | ver `.context/qa/regression-report.md` | ✅ 33/33 | `cd frontend && vitest run` |
| Rendimiento | ver `.context/qa/regression-report.md` | ✅ 1/1 (0.69 s) | `cd backend && pytest -m slow --cov-fail-under=0` |

## Go / No-Go

Criterio de salida para release: **100% de pruebas en verde** en backend y frontend,
y cobertura por encima del umbral (back ≥85%, front ≥80%).
Veredicto por sprint en `.context/qa/regression-report.md`.
