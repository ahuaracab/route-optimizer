import { useCallback, useEffect, useState } from 'react'
import { cancelOptimization, deleteOptimization, listOptimizations } from '../api'
import type { Optimization } from '../types'
import { formatDistance, formatDuration } from '../utils/geo'

const STATUS_LABEL: Record<Optimization['status'], string> = {
  pending: 'Pendiente',
  confirmed: 'Confirmada',
  completed: 'Completada',
  cancelled: 'Cancelada',
}

function formatClock(minutes: number): string {
  const h = Math.floor(minutes / 60)
  const m = Math.round(minutes % 60)
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
}

function formatDate(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString('es-CL', { year: 'numeric', month: 'short', day: 'numeric' })
}

export default function OptimizationList() {
  const [optimizations, setOptimizations] = useState<Optimization[]>([])
  const [error, setError] = useState<string | null>(null)
  const [expanded, setExpanded] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const data = await listOptimizations()
      setOptimizations(data.results)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron cargar las optimizaciones.')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  async function handleCancel(id: number) {
    setError(null)
    try {
      await cancelOptimization(id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo cancelar la optimización.')
    }
  }

  async function handleDelete(id: number) {
    setError(null)
    try {
      await deleteOptimization(id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo eliminar la optimización.')
    }
  }

  if (loading) return <p className="hint">Cargando optimizaciones…</p>

  return (
    <section>
      {error && <p role="alert" className="error">{error}</p>}

      {optimizations.length === 0 && <p>No hay optimizaciones registradas.</p>}

      <p className="hint">
        Las optimizaciones reservan vehículos y visitas para su día. Cancela o elimina una para liberarlos.
      </p>

      {optimizations.map((optimization) => {
        const stopCount = optimization.routes.reduce((sum, route) => sum + route.stops.length, 0)
        const isExpanded = expanded === optimization.id
        const cancellable = optimization.status === 'pending' || optimization.status === 'confirmed'

        return (
          <article key={optimization.id} className="route-card">
            <div className="optimization-row">
              <button
                type="button"
                className="optimization-toggle"
                onClick={() => setExpanded(isExpanded ? null : optimization.id)}
              >
                <strong>#{optimization.id}</strong> · {optimization.date} ·{' '}
                {STATUS_LABEL[optimization.status]}
                <span className="hint">
                  {' '}
                  · {optimization.routes.length} {optimization.routes.length === 1 ? 'ruta' : 'rutas'} ·{' '}
                  {stopCount} {stopCount === 1 ? 'parada' : 'paradas'}
                </span>
              </button>
              <span className="actions-row">
                {cancellable && (
                  <button type="button" onClick={() => handleCancel(optimization.id)}>
                    Cancelar
                  </button>
                )}
                <button type="button" onClick={() => handleDelete(optimization.id)}>
                  Eliminar
                </button>
              </span>
            </div>
            <p className="hint">
              Creada el {formatDate(optimization.created_at)}
            </p>

            {isExpanded && (
              <div className="optimization-detail">
                {optimization.routes.map((route) => (
                  <div key={route.id} className="route-detail">
                    <p>
                      <strong>{route.vehicle_name}</strong> ·{' '}
                      {formatDistance(route.total_distance_km)} ·{' '}
                      {formatDuration(route.total_duration_minutes)} · Inicio {formatClock(route.start_minutes)}{' '}
                      · Fin {formatClock(route.end_minutes)}
                    </p>
                    <ol className="stops-list">
                      {route.stops.map((stop) => (
                        <li key={stop.id}>
                          {stop.visit.name} · {formatClock(stop.arrival_minutes)} (
                          {stop.status === 'delivered' && 'Entregada'}
                          {stop.status === 'failed' && 'Fallida'}
                          {stop.status === 'pending' && 'Pendiente'})
                        </li>
                      ))}
                    </ol>
                  </div>
                ))}
              </div>
            )}
          </article>
        )
      })}
    </section>
  )
}
