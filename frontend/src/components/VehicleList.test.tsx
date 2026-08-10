import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VehicleList from './VehicleList'
import type { Paginated, Vehicle } from '../types'

const vehicle: Vehicle = {
  id: 1,
  name: 'Camión 1',
  capacity_kg: 1000,
  capacity_l: 800,
  average_speed_kmh: 40,
  latitude: -0.180653,
  longitude: -78.467838,
  work_start: '08:00',
  work_end: '18:00',
  lunch_start: '13:00',
  lunch_end: '14:00',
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

describe('VehicleList', () => {
  it('muestra un mensaje cuando no hay vehículos', () => {
    render(<VehicleList data={emptyPagination} {...defaultProps} />)
    expect(screen.getByText('No hay vehículos registrados.')).toBeInTheDocument()
  })

  it('lista los vehículos con capacidad dual y jornada, y permite eliminarlos', async () => {
    const user = userEvent.setup()
    const onDelete = vi.fn()

    render(<VehicleList data={paginated([vehicle])} {...defaultProps} onDelete={onDelete} />)

    expect(screen.getByRole('cell', { name: 'Camión 1' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '1000 kg / 800 L' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '08:00–18:00 · almuerzo 13:00–14:00' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '40' })).toBeInTheDocument()
    expect(screen.getByRole('cell', { name: '-0.1807, -78.4678' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Eliminar' }))

    expect(onDelete).toHaveBeenCalledWith(1)
  })

  it('ejecuta la búsqueda al enviar el formulario', async () => {
    const user = userEvent.setup()
    const onSearch = vi.fn()

    render(<VehicleList data={paginated([vehicle])} {...defaultProps} onSearch={onSearch} />)

    await user.type(screen.getByRole('searchbox', { name: 'Buscar vehículo' }), 'cam')
    await user.click(screen.getByRole('button', { name: 'Buscar' }))

    expect(onSearch).toHaveBeenCalledWith('cam')
  })

  it('navega páginas cuando hay más de una', async () => {
    const user = userEvent.setup()
    const onPageChange = vi.fn()
    const data = paginated([vehicle])
    data.count = 25

    render(<VehicleList data={data} {...defaultProps} onPageChange={onPageChange} />)

    expect(screen.getByText('Página 1 de 3')).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: 'Siguiente' }))
    expect(onPageChange).toHaveBeenCalledWith(2)
  })
})
