# AGENTS.md

Instrucciones de contexto para cualquier agente de IA (opencode, Cloud Code, Cursor, etc.) que trabaje en este repositorio. Lectura obligatoria antes de tocar código.

## Qué es este proyecto

**Delivery Route Planner** — plataforma estilo SimpliRoute para planificar entregas:
CRUD de vehículos (repartidores), CRUD de visitas (destinos con lat/lng), importación
masiva de visitas desde Excel y optimización de rutas (heurística determinista)
dibujadas sobre un mapa.

## Arquitectura (monolito, dos frentes desacoplados)

- `backend/` — Django 5.2 LTS + Django REST Framework, Python 3.13. API REST en `/api/`.
  Apps: `vehicles`, `visits`, `routing`.
- `frontend/` — React + Vite + TypeScript + Leaflet/OpenStreetMap. Proxy `/api` → `:8000`.
  Tests con Vitest + Testing Library.
- El front consume **solo** el API REST del backend.

## Decisiones de diseño (no cambiar sin actualizar `.context/`)

- **Monolito** deliberado (un dominio, un equipo). Ver `.context/product.md`.
- **Optimización**: `routing/services.optimize_all` implementa heurística determinista
  (selección por prioridad dentro de la capacidad dual kg/litros + vecino más cercano
  desde el depósito, respetando ventanas horarias y jornada/almuerzo), detrás de una
  firma intercambiable por OR-Tools. Distancia = haversine. Las rutas se **persisten**
  con ciclo de vida (pending→confirmed→completed/cancelled; stops delivered/failed).
- **TDD obligatorio**: red → green → refactor. Escribir la prueba que falle antes de implementar.

## Comandos

```bash
# Backend — tests (con cobertura; gate Go/No-Go ≥85%)
cd backend
.venv/Scripts/python.exe -m pytest

# Backend — smoke rápido (6 críticos; --cov-fail-under=0 evita el gate al correr subset)
cd backend
.venv/Scripts/python.exe -m pytest -m smoke --cov-fail-under=0

# Backend — rendimiento (300 visitas < 2 s; marcado @pytest.mark.slow)
cd backend
.venv/Scripts/python.exe -m pytest -m slow --cov-fail-under=0

# Frontend — unit/component tests (cobertura ≥80% líneas)
cd frontend
npx vitest run

# Typecheck frontend
cd frontend
npx tsc --noEmit

# Reportes HTML
backend/htmlcov/index.html          # cobertura pytest (abrir en navegador)
frontend/coverage/index.html        # cobertura vitest (abrir en navegador)
```

## Convenciones

- **Nada de comentarios** en el código salvo que el usuario los pida.
- Backend: pytest en `tests.py` o `test_*.py` por app (ojo: `test_*.py`, no `tests_import.py`).
  DRF: router + ModelViewSet + Serializer. Modelos con validators en los campos.
- Frontend: un test por utilidad/componente junto al archivo (`geo.test.ts`, `api.test.ts`).
  Componentes en `src/components/`. `react-leaflet` debe mockearse en tests unitarios.
- Toda decisión de producto/arquitectura se documenta en `.context/` (markdown versionado).
- No commitear secrets. `.env` y `.venv` están en `.gitignore`.

## Estructura de contexto (ingeniería de contexto)

- `.context/product.md` — visión del producto y decisiones de arquitectura (nivel proyecto).
- `.context/modules/*.md` — un archivo por app/feature (nivel módulo).
- `.context/tickets/*.md` — contexto por historia/tarea en curso (nivel ticket).
- `.context/qa/` — test plan, matriz de trazabilidad y reportes de regresión.
- `docs/test-plan.md` — historias de usuario → criterios de aceptación → casos → resultados.

Antes de implementar una feature: leer producto + módulo afectado + ticket. Si un ticket
no existe, crearlo en `.context/tickets/` documentando por qué se hace lo que se hace.
