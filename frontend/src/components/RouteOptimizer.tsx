import { Fragment, useCallback, useEffect, useState } from 'react'
import { MapContainer, Marker, Polyline, Popup, TileLayer, useMap } from 'react-leaflet'
import {
  cancelOptimization,
  completeOptimization,
  confirmOptimization,
  createOptimization,
  getAvailableResources,
  resolveStop,
} from '../api'
import type { AvailableResources, Optimization, Visit } from '../types'
import { computeBounds, formatDistance, formatDuration } from '../utils/geo'

const QUITO_CENTER: [number, number] = [-0.180653, -78.467838]
const ROUTE_COLORS = ['#22d3ee', '#34d399', '#fbbf24', '#f97316', '#a78bfa', '#fb7185']

const STATUS_LABEL: Record<Optimization['status'], string> = {
  pending: 'Pendiente',
  confirmed: 'Confirmada',
  completed: 'Completada',
  cancelled: 'Cancelada',
}

function todayISO(): string {
  return new Date().toISOString().slice(0, 10)
}

function formatClock(minutes: number): string {
  const h = Math.floor(minutes / 60)
  const m = Math.round(minutes % 60)
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`
}

type LatLngBoundsTuple = [[number, number], [number, number]]

function FitBounds({ bounds }: { bounds: LatLngBoundsTuple | null }) {
  const map = useMap()
  useEffect(() => {
    if (!bounds) return
    const timer = setTimeout(() => {
      map.fitBounds(bounds, { padding: [20, 20] })
      map.invalidateSize()
    }, 100)
    return () => clearTimeout(timer)
  }, [bounds, map])
  return null
}

export default function RouteOptimizer() {
  const [date, setDate] = useState(todayISO())
  const [available, setAvailable] = useState<AvailableResources | null>(null)
  const [selectedVehicles, setSelectedVehicles] = useState<number[]>([])
  const [selectedVisits, setSelectedVisits] = useState<number[]>([])
  const [result, setResult] = useState<Optimization | null>(null)
  const [unassigned, setUnassigned] = useState<Visit[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  const loadAvailable = useCallback(async (day: string) => {
    setError(null)
    try {
      const resources = await getAvailableResources(day)
      setAvailable(resources)
      setSelectedVehicles(resources.vehicles.map((v) => v.id))
      setSelectedVisits(resources.visits.map((v) => v.id))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron cargar los recursos disponibles.')
    }
  }, [])

  useEffect(() => {
    void loadAvailable(date)
  }, [date, loadAvailable])

  const canOptimize = selectedVehicles.length > 0 && selectedVisits.length > 0

  function toggleList(
    id: number,
    list: number[],
    setter: (value: number[]) => void,
  ) {
    setter(list.includes(id) ? list.filter((item) => item !== id) : [...list, id])
  }

  async function handleOptimize() {
    setError(null)
    setLoading(true)
    try {
      const created = await createOptimization({
        date,
        vehicle_ids: selectedVehicles,
        visit_ids: selectedVisits,
      })
      setResult(created)
      setUnassigned(created.unassigned_visits ?? [])
      await loadAvailable(date)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo optimizar.')
    } finally {
      setLoading(false)
    }
  }

  async function runAction(fn: (id: number) => Promise<Optimization>) {
    if (!result) return
    setError(null)
    try {
      const updated = await fn(result.id)
      setResult(updated)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo actualizar la optimización.')
    }
  }

  const points = (result?.routes ?? []).flatMap((route) => [
    [route.vehicle_latitude, route.vehicle_longitude],
    ...route.stops.map((stop) => [stop.visit.latitude, stop.visit.longitude]),
  ]) as [number, number][]
  const bounds = computeBounds(points)

  return (
    <div>
      <div className="panel">
        <h2>Optimizador de rutas</h2>
        <p className="hint">
          Elige un día, selecciona los vehículos y visitas disponibles y genera las rutas planificadas.
        </p>

        <label>
          Día de la ruta
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>

        {available && (
          <fieldset>
            <legend>Vehículos disponibles</legend>
            {available.vehicles.map((vehicle) => (
              <label key={vehicle.id} className="check-row">
                <input
                  type="checkbox"
                  checked={selectedVehicles.includes(vehicle.id)}
                  onChange={() => toggleList(vehicle.id, selectedVehicles, setSelectedVehicles)}
                />
                {vehicle.name} ({vehicle.capacity_kg} kg / {vehicle.capacity_l} L)
              </label>
            ))}
            {available.vehicles.length === 0 && <p className="hint">No hay vehículos disponibles ese día.</p>}
          </fieldset>
        )}

        {available && (
          <fieldset>
            <legend>Visitas disponibles</legend>
            {available.visits.map((visit) => (
              <label key={visit.id} className="check-row">
                <input
                  type="checkbox"
                  checked={selectedVisits.includes(visit.id)}
                  onChange={() => toggleList(visit.id, selectedVisits, setSelectedVisits)}
                />
                {visit.name} ({visit.weight_kg} kg / {visit.volume_l} L)
              </label>
            ))}
            {available.visits.length === 0 && <p className="hint">No hay visitas disponibles ese día.</p>}
          </fieldset>
        )}

        <button type="button" onClick={handleOptimize} disabled={loading || !canOptimize}>
          {loading ? 'Optimizando…' : 'Optimizar'}
        </button>
        {!canOptimize && (
          <p className="hint">Selecciona al menos un vehículo y una visita para optimizar.</p>
        )}
      </div>

      {error && <p role="alert" className="error">{error}</p>}

      {result && (
        <section>
          <h3>Rutas optimizadas</h3>
          <p className="hint">
            Estado: <strong>{STATUS_LABEL[result.status]}</strong>
            {result.routes.length > 0 && (
              <>
                {' '}· Inicio depósito {formatClock(result.routes[0].start_minutes)} ·{' '}
                Fin estimado {formatClock(result.routes[0].end_minutes)}
              </>
            )}
          </p>

          <div className="actions-row">
            {result.status === 'pending' && (
              <button type="button" onClick={() => runAction(confirmOptimization)}>
                Confirmar
              </button>
            )}
            {result.status === 'confirmed' && (
              <button type="button" onClick={() => runAction(completeOptimization)}>
                Completar
              </button>
            )}
            {(result.status === 'pending' || result.status === 'confirmed') && (
              <button type="button" onClick={() => runAction(cancelOptimization)}>
                Cancelar
              </button>
            )}
          </div>

          {result.routes.map((route) => (
            <article key={route.id} className="route-card">
              <h4>{route.vehicle_name}</h4>
              <p>
                Distancia total: <strong>{formatDistance(route.total_distance_km)}</strong> · Duración:{' '}
                <strong>{formatDuration(route.total_duration_minutes)}</strong>
              </p>
              <ol className="stops-list">
                {route.stops.map((stop, stopIndex) => (
                  <li key={stop.id}>
                    {stopIndex + 1}. {stop.visit.name} · {formatClock(stop.arrival_minutes)} (
                    {stop.status === 'delivered' && 'Entregada'}
                    {stop.status === 'failed' && 'Fallida'}
                    {stop.status === 'pending' && 'Pendiente'})
                    {result.status === 'confirmed' && stop.status === 'pending' && (
                      <span className="stop-actions">
                        <button
                          type="button"
                          onClick={() => void runAction((id) => resolveStop(id, stop.id, 'deliver'))}
                        >
                          Entregar
                        </button>
                        <button
                          type="button"
                          onClick={() => void runAction((id) => resolveStop(id, stop.id, 'fail'))}
                        >
                          Fallar
                        </button>
                      </span>
                    )}
                  </li>
                ))}
              </ol>
            </article>
          ))}

          <div className="map-container">
            <MapContainer
              center={QUITO_CENTER}
              zoom={12}
              style={{ height: '100%', width: '100%' }}
            >
              <FitBounds bounds={bounds} />
              <TileLayer url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" />
              {result.routes.map((route, index) => {
                const color = ROUTE_COLORS[index % ROUTE_COLORS.length]
                const routePoints: [number, number][] = [
                  [route.vehicle_latitude, route.vehicle_longitude],
                  ...route.stops.map((stop) => [stop.visit.latitude, stop.visit.longitude] as [number, number]),
                ]
                return (
                  <Fragment key={route.id}>
                    <Polyline positions={routePoints} color={color} />
                    <Marker position={[route.vehicle_latitude, route.vehicle_longitude]}>
                      <Popup>Depósito: {route.vehicle_name}</Popup>
                    </Marker>
                    {route.stops.map((stop, stopIndex) => (
                      <Marker key={stop.id} position={[stop.visit.latitude, stop.visit.longitude]}>
                        <Popup>
                          {stopIndex + 1}. {stop.visit.name}
                        </Popup>
                      </Marker>
                    ))}
                  </Fragment>
                )
              })}
            </MapContainer>
          </div>
        </section>
      )}

      {result && result.routes.length === 0 && <p className="hint">No hay rutas que mostrar.</p>}

      {unassigned.length > 0 && (
        <p className="warning">
          {unassigned.length}{' '}
          {unassigned.length === 1 ? 'visita no fue asignada' : 'visitas no fueron asignadas'}{' '}
          por falta de capacidad en los vehículos.
        </p>
      )}
    </div>
  )
}
