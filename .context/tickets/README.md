# Tickets (nivel ticket de la ingeniería de contexto)

Cada historia/tarea en curso tiene un archivo aquí. Patrón a seguir:

```markdown
# Ticket: <ID o título corto>

- **Estado**: en_progreso / completado / bloqueado
- **Historia de usuario**: Como <rol>, quiero <capacidad> para <beneficio>.
- **Módulos afectados**: lista de .context/modules/*.md

## Contexto / por qué
<qué problema resuelve y por qué la solución elegida; decisiones descartadas>

## Criterios de aceptación
- [ ] criterio 1
- [ ] criterio 2

## Análisis de pruebas (sprint testing)
| Caso | Pasos | Resultado esperado | Resultado real | Estado |
|------|-------|--------------------|----------------|--------|

## Notas / memoria de sesión
<qué se aprendió, qué reanudar la próxima vez>
```

Regla: al retomar un ticket, leer primero su archivo. Si no existe, crearlo con el
"por qué" antes de tocar código.
