# Ticket: Regresión del solver VRP en instancias pequeñas

- **Estado**: bloqueado
- **Historia de usuario**: Como usuario del planificador, quiero que el solver VRP
  devuelva rutas correctas y termine en tiempo acotado en instancias pequeñas, para
  que la suite pase y el gate de cobertura (≥85%) vuelva a ser go/no-go válido.
- **Módulos afectados**: `routing/vrp.py`, `routing/test_vrp.py`, `.context/modules/routing.md`

## Contexto / por qué

Descubierto el 2026-08-09 al validar la tarea de seguridad de `config/settings.py`
(secretos fuera del código). Al correr la suite completa, `routing/test_vrp.py` se
cuelga: los tests 1-2 fallan (el solver devuelve asignaciones que no coinciden con lo
esperado) y el test 3 (ventana horaria incompatible) no termina.

`git status` confirma que el bug es **pre-existente**: la tarea de seguridad solo tocó
`config/` y `README.md`; `routing/vrp.py` y `routing/test_vrp.py` no fueron modificados.

Causa probable en `vrp.solve()` (`routing/vrp.py:88`): el límite de tiempo
(`search_parameters.time_limit.seconds = 3`) solo se aplica cuando `node_count > 50`.
Para instancias pequeñas (2-6 nodos en los tests) el solver corre
`GUIDED_LOCAL_SEARCH` sin límite, lo que se comporta como un colgado, y el resultado
encontrado no coincide con la heurística esperada por los tests.

## Criterios de aceptación

- [ ] `solve()` aplica un límite de tiempo para todo tamaño de instancia (no solo >50 nodos).
- [ ] `routing/test_vrp.py` pasa completo (15 tests) en tiempo razonable.
- [ ] Suite completa + gate `--cov-fail-under=85` vuelve a ser go/no-go válido.
- [ ] Actualizar `.context/modules/routing.md` con la decisión (límite de búsqueda global).

## Análisis de pruebas (sprint testing)

| Caso | Pasos | Resultado esperado | Resultado real | Estado |
|------|-------|--------------------|----------------|--------|
| Capacidad acotada | `test_prioritizes_high_priority_when_capacity_binds` | Ruta ["alta"], sin asignar ["baja"] | Fallo (asignación distinta) | FAIL |
| Capacidad dual | `test_respects_dual_capacity` | 1 ruta con ≤2 kg, 1 sin asignar | Fallo | FAIL |
| Ventana incompatible | `test_reports_time_window_visit_unassigned_when_incompatible` | `routes == []`, sin asignar ["cerrada"] | Cuelga (GLS sin límite) | HANG |

## Notas / memoria de sesión

- Reproducción: `cd backend; .venv/Scripts/python.exe -m pytest routing/test_vrp.py --no-cov`.
- Subset que sí pasa (55 tests): `vehicles`, `visits`, `visits/test_import_visits.py`,
  `routing/test_optimize_api.py` y `config/test_env.py`.
- Pendiente de retomar: aplicar `time_limit` siempre y revisar por qué la solución del
  solver no coincide con la heurística en capacidad acotada.
