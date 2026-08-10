# Contexto del proyecto

> Nivel proyecto (el más alto de la ingeniería de contexto). La IA debe leer esto
> antes de tocar código: explica de qué va el producto y POR QUÉ se tomaron las decisiones.

## Qué es

Plataforma estilo **SimpliRoute** para planificar entregas de última milla: una empresa
define sus vehículos (con ubicación de partida o depósito), carga sus visitas (destinos
con lat/lng), importa lotes desde Excel y obtiene una **ruta optimizada** que minimiza
distancia y tiempo, dibujada sobre un mapa.

## Problema que resuelve

Un repartidor tiene N destinos y un vehículo con una capacidad. ¿En qué orden visitarlos
y qué destinos atender para minimizar el tiempo total? Sin optimización, el orden es
arbitrario y se desperdician horas de conducción.

## Usuarios

- **Operador logístico**: crea vehículos y visitas, importa Excel, genera la ruta del día.

## Stack

| Capa | Tecnología | Por qué |
|------|-----------|---------|
| Backend | Django 5.2 LTS + DRF | LTS estable; DRF por defecto para REST; Python 3.13 verificado. Se bajó de Django 6.1 porque DRF 3.17 es incompatible con Django 6. |
| DB | SQLite (dev) | Cero configuración para desarrollo; intercambiable por Postgres en prod. |
| Frontend | React + Vite + TS + Leaflet | Mapa gratis sin API key (OpenStreetMap); Vite rápido; TS para contratos fuertes con el API. |
| Tests | pytest / Vitest | TDD en las 2 capas. |

## Decisiones de arquitectura

1. **Monolito** — un solo dominio logístico y un equipo pequeño. Microservicios = costo
   alto (ops, red, versionado) sin beneficio acá. Se separan `backend/` y `frontend/`
   pero se despliegan juntos; el front consume el API por HTTP.
2. **Optimización heurística determinista** (no OR-Tools aún) — misma entrada → misma
   salida (testeable), sin dependencias pesadas. Interfaz: `routing.services.optimize_all`.
   **Selección**: visitas de mayor prioridad hasta la **capacidad dual** (kg y litros).
   **Orden**: vecino más cercano desde el depósito. **Horarios**: respeta ventana de cada
   visita, almuerzo del vehículo y jornada laboral. Las rutas se **persisten** y pasan por
   un ciclo de vida (pending→confirmed→completed/cancelled; stops delivered/failed).
   Si un día se necesita óptimo real, se reemplaza el cuerpo de `optimize_all` por OR-Tools
   (MIT, gratis) sin tocar el contrato.
3. **Distancia = haversine** (esfera terrestre R=6371 km) — suficiente para rutas urbanas
   de última milla. No se usa matriz de Google (costo) ni datos de tráfico.
4. **Duración = viaje + servicio**: `distancia / velocidad_media * 60` más la suma de
   `service_time_minutes` de cada visita.

## Métricas objetivo (definición de calidad)

- Sin fugas de defectos en el flujo principal (crear vehículo/visita → importar → optimizar → mapa).
- Trazabilidad 100% entre historias de usuario y casos de prueba (ver `docs/test-plan.md`).
- Cobertura de línea ≥ 85% en backend y ≥ 80% en frontend.

## Estado actual

- Backend: CRUD Vehicles/Visits, import Excel, optimización **persistente** time-aware
  con capacidad dual y ventanas horarias, endpoints de disponibilidad y ciclo de vida.
  **74 tests** (incluye smoke de rendimiento).
- Frontend: tabs Vehículos/Visitas/Optimizar, formularios CRUD, importador, paginación
  + buscador, planificador por fecha con mapa multi-ruta. **54 unit/component**.
- Ver `AGENTS.md` para comandos y convenciones.
