# Ticket: QA-as-a-Service — mejoras de contexto, trazabilidad y reportes

- **Estado**: completado
- **Historia de usuario**: Como QA engineer del proyecto, quiero que el repo tenga
  contexto versionado (`.context/`), trazabilidad de pruebas y reportes de regresión,
  para poder auditar calidad y que cualquier agente de IA trabaje con contexto real.
- **Módulos afectados**: `.context/product.md`, `.context/modules/*.md`, `docs/test-plan.md`,
  config de cobertura.

## Contexto / por qué

Aprendizaje del video "Cómo trabajo hoy como QA Engineer usando IA" (Saitest):
el valor no está solo en tener pruebas, sino en la **ingeniería de contexto**
(proyecto → módulo → ticket en markdown versionado), la **trazabilidad**
(historia ↔ criterios ↔ casos ↔ resultados), la **arquitectura de pruebas en
acciones reutilizables** y los **reportes con métricas** (cobertura + go/no-go).

## Criterios de aceptación

- [x] `AGENTS.md` en la raíz con comandos, convenciones y estructura de contexto.
- [x] `.context/product.md` (decisión de arquitectura: monolito, heurística, haversine).
- [x] `.context/modules/{vehicles,visits,routing}.md`.
- [x] `docs/test-plan.md` con historias de usuario, criterios y matriz de trazabilidad.
- [x] Cobertura habilitada en backend (pytest-cov) y frontend (vitest coverage).
- [x] Reporte de regresión con go/no-go en `.context/qa/regression-report.md`.

## Análisis de pruebas (sprint testing)

| Caso | Pasos | Resultado esperado | Resultado real | Estado |
|------|-------|--------------------|----------------|--------|
| Contexto legible | Leer AGENTS.md + .context/* | Describe el proyecto y decisiones | OK | ✅ |
| Trazabilidad | Cruzar stories del plan con archivos de test | 1:1 sin huérfanos | 5/5 historias | ✅ |
| Cobertura back | `pytest` (pytest-cov) | ≥ 85% | 99.14% (41/41) | ✅ |
| Cobertura front | `vitest run --coverage` | ≥ 80% líneas | 93.28% (33/33) | ✅ |
| Tipos | `npx tsc --noEmit` | 0 errores | 0 errores | ✅ |

## Notas / memoria de sesión

- Bug real descubierto al añadir tests de cobertura: `VisitImport` sobrescribía el mensaje
  de éxito con errores (perdía el conteo de importadas). Corregido componiendo el mensaje
  con `parts.join(' ')`.
- 75 pruebas totales (42 + 33) trazadas en `docs/test-plan.md`.
- Suites por foco: `@pytest.mark.smoke` (6 críticos), `@pytest.mark.slow` (rendimiento).
  Reportes HTML activados (htmlcov, coverage).
- Smoke de rendimiento: `routing/test_performance.py` (300 visitas en 0.69 s, umbral 2 s).
- Pipeline listo: `.github/workflows/qa.yml` (backend/frontend con gate y artefactos).
  Para activarlo: crear repo en GitHub, `git remote add`, push. No requiere login local.
- Próximo: candidato a skill de opencode que orqueste pytest + vitest
  (estilo "sprint testing" del video).
