import { useState } from 'react'
import { Pagination } from './Pagination'
import type { Paginated, Visit } from '../types'

interface Props {
  data: Paginated<Visit>
  page: number
  pageSize?: number
  search: string
  onPageChange: (page: number) => void
  onSearch: (search: string) => void
  onDelete: (id: number) => void
}

export default function VisitList({ data, page, pageSize = 10, search, onPageChange, onSearch, onDelete }: Props) {
  const [draft, setDraft] = useState(search)

  function handleSearch(event: React.FormEvent) {
    event.preventDefault()
    onSearch(draft)
  }

  if (data.count === 0) return <p>No hay visitas registradas.</p>

  return (
    <section>
      <form className="search-bar" onSubmit={handleSearch}>
        <input
          type="search"
          placeholder="Buscar visita…"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          aria-label="Buscar visita"
        />
        <button type="submit">Buscar</button>
      </form>

      <table className="data-table">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Dirección</th>
            <th>Servicio (min)</th>
            <th>Prioridad</th>
            <th>Carga</th>
            <th>Ventana</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {data.results.map((visit) => (
            <tr key={visit.id}>
              <td>{visit.name}</td>
              <td>{visit.address}</td>
              <td>{visit.service_time_minutes}</td>
              <td>{visit.priority}</td>
              <td>
                {visit.weight_kg} kg / {visit.volume_l} L
              </td>
              <td>
                {visit.time_window_start ? `${visit.time_window_start}–${visit.time_window_end ?? '∞'}` : '—'}
              </td>
              <td>
                <button onClick={() => onDelete(visit.id)}>Eliminar</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <Pagination page={page} pageSize={pageSize} count={data.count} onChange={onPageChange} />
    </section>
  )
}
