# Delivery Route Planner

Plataforma estilo SimpliRoute para planificar entregas: define vehículos
(repartidores), visitas (destinos con lat/lng), importa visitas masivas desde
Excel y calcula rutas optimizadas que minimizan distancia y tiempo, dibujadas
sobre un mapa.

## Arquitectura

- **Monolito** con dos frentes desacoplados:
  - `backend/` — Django 5.2 LTS + Django REST Framework (Python 3.13). El front solo consume este API REST.
  - `frontend/` — React + Vite + TypeScript + Leaflet/OpenStreetMap (mapas gratis, sin API key).
- **Optimización**: heurística determinista (selección por prioridad dentro de la
  **capacidad dual** kg/litros + orden por vecino más cercano desde el depósito,
  respetando ventanas horarias y jornada/almuerzo del vehículo) tras la interfaz
  `routing/services.optimize_all`, intercambiable por OR-Tools. Las rutas se
  **persisten** (pending→confirmed→completed/cancelled; stops delivered/failed).
- **Distancia**: haversine (km). **Duración**: viaje (distancia / velocidad) + tiempos de servicio.

## TDD (Red-Green-Refactor)

1. Escribir la prueba que falla (`red`)
2. Implementar lo mínimo para que pase (`green`)
3. Refactorizar manteniendo verde

```bash
# Backend (pytest) — 80 tests (test_vrp bloqueado por ticket 2026-08-09-vrp-solver-regression)
cd backend
python -m pytest

# Frontend (vitest) — 54 tests
cd frontend
npx vitest run
```

## Correr el proyecto

```bash
# Backend
cd backend
python -m venv .venv
.venv\Scripts\activate            # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 8000   # API en http://127.0.0.1:8000

# Frontend (otra terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173 (proxy /api -> :8000)
```

## Configuración por entorno

El backend lee variables de entorno (valores por defecto = desarrollo local). Para
producción define al menos `DJANGO_SECRET_KEY` y `DJANGO_DEBUG=0`:

| Variable | Default (dev) | Descripción |
|----------|---------------|-------------|
| `DJANGO_SECRET_KEY` | clave dev en `settings.py` | Clave secreta de Django (obligatoria en producción) |
| `DJANGO_DEBUG` | `1` | `1` = debug on, `0` = debug off |
| `DJANGO_ALLOWED_HOSTS` | `*` | Hosts permitidos, separados por coma (ej. `app.example.com,www.example.com`) |
| `DJANGO_CORS_ALLOW_ALL` | `1` | `1` = permitir cualquier origen, `0` = restringir a la lista |
| `DJANGO_CORS_ALLOWED_ORIGINS` | *(vacío)* | Orígenes permitidos, separados por coma (ej. `https://app.example.com`) |
| `DJANGO_DB_NAME` | `backend/db.sqlite3` | Ruta al archivo SQLite |
| `ROUTING_OSRM` | `1` | `1` = OSRM, `0` = haversine directo |
| `ROUTING_OSRM_URL` | `https://router.project-osrm.org` | URL del servidor OSRM |
| `ROUTING_OSRM_TIMEOUT` | `5` | Timeout en segundos |
| `ROUTING_OSRM_MAX_NODES` | `100` | Máximo de nodos por petición OSRM |

## API principal

| Método | Ruta | Descripción |
|--------|------|-------------|
| CRUD | `/api/vehicles/` | Vehículos (repartidores): capacidad kg/l, jornada, almuerzo |
| CRUD | `/api/visits/` | Visitas (destinos): peso/volumen, ventana horaria |
| POST | `/api/visits/import/` | Carga masiva de visitas por Excel (multipart `file`) |
| GET | `/api/available/resources/?date=YYYY-MM-DD` | Vehículos y visitas disponibles para un día |
| CRUD | `/api/optimizations/` | Planificaciones persistentes del día |
| POST | `/api/optimizations/{id}/confirm\|complete\|cancel/` | Ciclo de vida de una planificación |
| POST | `/api/optimizations/{id}/stops/{stop_id}/deliver\|fail/` | Resolver paradas |

## Carga masiva por Excel

Formato (primera fila = encabezados):

```
name,address,latitude,longitude,service_time_minutes,priority,weight_kg,volume_l
```

Genera un archivo de ejemplo con:

```bash
cd backend
python scripts/generate_sample_xlsx.py   # crea sample_visits.xlsx
```

El endpoint devuelve `{"created": N, "errors": [{name, errors}]}`; las filas
inválidas se reportan sin abortar las válidas.
