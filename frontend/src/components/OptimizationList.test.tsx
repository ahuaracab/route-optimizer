import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import OptimizationList from './OptimizationList'
import { cancelOptimization, deleteOptimization, listOptimizations } from '../api'
import type { Optimization } from '../types'

vi.mock('../api', () => ({
  listOptimizations: vi.fn(),
  cancelOptimization: vi.fn(),
  deleteOptimization: vi.fn(),
}))

const visitBase = {
  address: 'Av. Providencia 123',
  latitude: -33.4489,
  longitude: -70.6693,
  service_time_minutes: 5,
  priority: 1,
  weight_kg: 10,
  volume_l: 10,
  time_window_start: null,
  time_window_end: null,
  created_at: '2026-08-08T12:00:00Z',
}

function optimizationFixture(status: Optimization['status'], id: number): Optimization {
  return {
    id,
    date: '2026-08-08',
    status,
    created_at: '2026-08-08T12:00:00Z',
    confirmed_at: status === 'confirmed' || status === 'completed' ? '2026-08-08T12:30:00Z' : null,
    completed_at: status === 'completed' ? '2026-08-08T13:00:00Z' : null,
    routes: [
      {
        id: id * 10 + 1,
        vehicle_id: 1,
        vehicle_name: 'Van Reparto 1',
        vehicle_latitude: -33.45,
        vehicle_longitude: -70.67,
        start_minutes: 480,
        end_minutes: 535,
        total_distance_km: 7.5,
        total_duration_minutes: 55,
        stops: [
          {
            id: id * 100 + 1,
            sequence: 1,
            visit: { id: 1, name: 'Cliente Aldo', ...visitBase },
            arrival_minutes: 490,
            departure_minutes: 500,
            status: 'pending',
            resolved_at: null,
          },
          {
            id: id * 100 + 2,
            sequence: 2,
            visit: { id: 2, name: 'Farmacia Centro', ...visitBase },
            arrival_minutes: 525,
            departure_minutes: 530,
            status: 'pending',
            resolved_at: null,
          },
        ],
      },
    ],
  }
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('OptimizationList', () => {
  it('muestra las optimizaciones agrupadas y permite expandir sus rutas', async () => {
    const user = userEvent.setup()
    vi.mocked(listOptimizations).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [optimizationFixture('pending', 1)],
    })

    render(<OptimizationList />)

    expect(await screen.findByText(/#1/)).toBeInTheDocument()
    expect(screen.getByText(/Pendiente/)).toBeInTheDocument()
    expect(screen.getByText(/1 ruta · 2 paradas/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: /#1/ }))
    expect(screen.getByText(/Van Reparto 1/)).toBeInTheDocument()
    expect(screen.getByText(/7.5 km/)).toBeInTheDocument()
    expect(screen.getByText('Cliente Aldo · 08:10 (Pendiente)')).toBeInTheDocument()
  })

  it('cancela una optimización pendiente y refresca', async () => {
    const user = userEvent.setup()
    vi.mocked(listOptimizations).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [optimizationFixture('pending', 1)],
    })
    vi.mocked(cancelOptimization).mockResolvedValue(optimizationFixture('cancelled', 1))

    render(<OptimizationList />)

    await user.click(await screen.findByRole('button', { name: 'Cancelar' }))

    expect(cancelOptimization).toHaveBeenCalledWith(1)
    expect(listOptimizations).toHaveBeenCalledTimes(2)
  })

  it('elimina una optimización y refresca la lista', async () => {
    const user = userEvent.setup()
    vi.mocked(listOptimizations).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [optimizationFixture('pending', 1)],
    })
    vi.mocked(deleteOptimization).mockResolvedValue(undefined)

    render(<OptimizationList />)

    await user.click(await screen.findByRole('button', { name: 'Eliminar' }))

    expect(deleteOptimization).toHaveBeenCalledWith(1)
    expect(listOptimizations).toHaveBeenCalledTimes(2)
  })

  it('muestra un mensaje cuando no hay optimizaciones', async () => {
    vi.mocked(listOptimizations).mockResolvedValue({
      count: 0,
      next: null,
      previous: null,
      results: [],
    })

    render(<OptimizationList />)

    expect(await screen.findByText(/no hay optimizaciones registradas/i)).toBeInTheDocument()
  })

  it('muestra un error si falla la carga', async () => {
    vi.mocked(listOptimizations).mockRejectedValue(new Error('No se pudieron cargar las optimizaciones.'))

    render(<OptimizationList />)

    expect(await screen.findByRole('alert')).toHaveTextContent(/no se pudieron cargar/i)
  })
})
