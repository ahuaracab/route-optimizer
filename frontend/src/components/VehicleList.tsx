import { useState } from 'react'
import { Pagination } from './Pagination'
import type { Paginated, Vehicle } from '../types'

interface Props {
  data: Paginated<Vehicle>
  page: number
  pageSize?: number
  search: string
  onPageChange: (page: number) => void
  onSearch: (search: string) => void
  onDelete: (id: number) => void
}

export default function VehicleList({ data, page, pageSize = 10, search, onPageChange, onSearch, onDelete }: Props) {
  const [draft, setDraft] = useState(search)

  function handleSearch(event: React.FormEvent) {
    event.preventDefault()
    onSearch(draft)
  }

  if (data.count === 0) return <p>No hay vehículos registrados.</p>

  return (
    <section>
      <form className="search-bar" onSubmit={handleSearch}>
        <input
          type="search"
          placeholder="Buscar vehículo…"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          aria-label="Buscar vehículo"
        />
        <button type="submit">Buscar</button>
      </form>

      <table className="data-table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Capacidad</th>
            <th>Jornada</th>
            <th>Velocidad (km/h)</th>
            <th>Ubicación</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data.results.map((vehicle) => (
            <tr key={vehicle.id}>
              <td>{vehicle.name}</td>
              <td>
                {vehicle.capacity_kg} kg / {vehicle.capacity_l} L
              </td>
              <td>
                {vehicle.work_start}–{vehicle.work_end} · almuerzo {vehicle.lunch_start}–{vehicle.lunch_end}
              </td>
              <td>{vehicle.average_speed_kmh}</td>
              <td>
                {vehicle.latitude.toFixed(4)}, {vehicle.longitude.toFixed(4)}
              </td>
              <td>
                <button onClick={() => onDelete(vehicle.id)}>Eliminar</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <Pagination page={page} pageSize={pageSize} count={data.count} onChange={onPageChange} />
    </section>
  )
}
