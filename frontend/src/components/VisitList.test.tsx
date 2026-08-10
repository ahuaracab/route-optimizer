import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VisitList from './VisitList'
import type { Paginated, Visit } from '../types'

const visit: Visit = {
  id: 1,
  name: 'Bodega Norte',
  address: 'Av. Amazonas',
  latitude: -0.18,
  longitude: -78.46,
  service_time_minutes: 10,
  priority: 2,
  weight_kg: 5,
  volume_l: 10,
  time_window_start: '09:00:00',
  time_window_end: '12:00:00',
  created_at: '2026-01-01T00:00:00Z',
}

function paginated<T>(results: T[]): Paginated<T> {
  return { count: results.length, next: null, previous: null, results }
}

const emptyPagination = paginated([])

const defaultProps = {
  page: 1,
  search: '',
  onPageChange: vi.fn(),
  onSearch: vi.fn(),
  onDelete: vi.fn(),
}

describe('VisitList', () => {
  it('muestra un mensaje cuando no hay visitas', () => {
    render(<VisitList data={emptyPagination} {...defaultProps} />)
    expect(screen.getByText('No hay visitas registradas.')).toBeInTheDocument()
  })

  it('lista las visitas con carga y ventana horaria, y permite eliminarlas', async () => {
    const user = userEvent.setup()
    const onDelete = vi.fn()

    render(<VisitList data={paginated([visit])} {...defaultProps} onDelete={onDelete} />)

    expect(screen.getByRole('cell', { name: 'Bodega Norte' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: 'Av. Amazonas' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '10' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '2' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '5 kg / 10 L' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '09:00:00–12:00:00' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Eliminar' }))

    expect(onDelete).toHaveBeenCalledWith(1)
  })

  it('muestra un guion cuando no hay ventana horaria', () => {
    const noWindow = { ...visit, time_window_start: null, time_window_end: null }

    render(<VisitList data={paginated([noWindow])} {...defaultProps} />)

    expect(screen.getByRole('cell', { name: '—' })).toBeInTheDocument()
  })

  it('ejecuta la búsqueda al enviar el formulario', async () => {
    const user = userEvent.setup()
    const onSearch = vi.fn()

    render(<VisitList data={paginated([visit])} {...defaultProps} onSearch={onSearch} />)

    await user.type(screen.getByRole('searchbox', { name: 'Buscar visita' }), 'bodega')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))

    expect(onSearch).toHaveBeenCalledWith('bodega')
  })
})
