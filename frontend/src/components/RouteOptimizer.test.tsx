import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import RouteOptimizer from './RouteOptimizer'
import {
  completeOptimization,
  confirmOptimization,
  createOptimization,
  getAvailableResources,
  resolveStop,
} from '../api'
import type { AvailableResources, Optimization } from '../types'

vi.mock('react-leaflet', () => ({
  MapContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="map">{children}</div>,
  TileLayer: () => null,
  Marker: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Popup: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  Polyline: () => null,
  useMap: () => ({ fitBounds: vi.fn(), invalidateSize: vi.fn() }),
}))

vi.mock('../api', () => ({
  getAvailableResources: vi.fn(),
  createOptimization: vi.fn(),
  confirmOptimization: vi.fn(),
  completeOptimization: vi.fn(),
  cancelOptimization: vi.fn(),
  resolveStop: vi.fn(),
}))

const resources: AvailableResources = {
  vehicles: [
    {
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
    },
  ],
  visits: [
    {
      id: 1,
      name: 'Bodega Norte',
      address: 'Av. Amazonas',
      latitude: -0.18,
      longitude: -78.46,
      service_time_minutes: 10,
      priority: 2,
      weight_kg: 5,
      volume_l: 10,
      time_window_start: null,
      time_window_end: null,
      created_at: '2026-01-01T00:00:00Z',
    },
    {
      id: 2,
      name: 'Bodega Sur',
      address: 'Av. 10 de Agosto',
      latitude: -0.22,
      longitude: -78.51,
      service_time_minutes: 5,
      priority: 1,
      weight_kg: 3,
      volume_l: 5,
      time_window_start: null,
      time_window_end: null,
      created_at: '2026-01-01T00:00:00Z',
    },
  ],
}

function optimizationFixture(status: Optimization['status']): Optimization {
  return {
    id: 1,
    date: '2026-01-01',
    status,
    created_at: '2026-01-01T00:00:00Z',
    confirmed_at: status === 'confirmed' || status === 'completed' ? '2026-01-01T01:00:00Z' : null,
    completed_at: status === 'completed' ? '2026-01-01T02:00:00Z' : null,
    routes: [
      {
        id: 1,
        vehicle_id: 1,
        vehicle_name: 'Camión 1',
        vehicle_latitude: -0.180653,
        vehicle_longitude: -78.467838,
        start_minutes: 480,
        end_minutes: 535,
        total_distance_km: 7.5,
        total_duration_minutes: 55,
        stops: [
          {
            id: 1,
            sequence: 1,
            visit: resources.visits[0],
            arrival_minutes: 490,
            departure_minutes: 500,
            status: 'pending',
            resolved_at: null,
          },
          {
            id: 2,
            sequence: 2,
            visit: resources.visits[1],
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

describe('RouteOptimizer', () => {
  it('carga los recursos disponibles del día y permite optimizar', async () => {
    const user = userEvent.setup()
    vi.mocked(getAvailableResources).mockResolvedValue(resources)
    vi.mocked(createOptimization).mockResolvedValue({
      ...optimizationFixture('pending'),
      unassigned_visits: [],
    })

    render(<RouteOptimizer />)

    expect(await screen.findByText(/Camión 1/)).toBeInTheDocument()
    expect(screen.getByText(/Bodega Norte/)).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Optimizar' }))

    expect(createOptimization).toHaveBeenCalledWith({
      date: expect.any(String),
      vehicle_ids: [1],
      visit_ids: [1, 2],
    })
    expect(await screen.findByRole('heading', { name: 'Rutas optimizadas' })).toBeInTheDocument()
    expect(await screen.findByText('7.5 km')).toBeInTheDocument()
    expect(screen.getByText('55 min')).toBeInTheDocument()
    const stopsList = await screen.findByRole('list')
    expect(stopsList).toHaveTextContent('1. Bodega Norte')
    expect(stopsList).toHaveTextContent('2. Bodega Sur')
    expect(screen.getByTestId('map')).toBeInTheDocument()
  })

  it('deshabilita el botón si no hay recursos seleccionados', async () => {
    vi.mocked(getAvailableResources).mockResolvedValue({ vehicles: [], visits: [] })

    render(<RouteOptimizer />)

    expect(await screen.findByRole('button', { name: 'Optimizar' })).toBeDisabled()
    expect(screen.getByText(/selecciona al menos un vehículo y una visita/i)).toBeInTheDocument()
  })

  it('confirma, completa y cancela la optimización', async () => {
    const user = userEvent.setup()
    vi.mocked(getAvailableResources).mockResolvedValue(resources)
    vi.mocked(createOptimization).mockResolvedValue({
      ...optimizationFixture('pending'),
      unassigned_visits: [],
    })
    vi.mocked(confirmOptimization).mockResolvedValue(optimizationFixture('confirmed'))
    vi.mocked(completeOptimization).mockResolvedValue(optimizationFixture('completed'))
    vi.mocked(resolveStop).mockResolvedValue(optimizationFixture('confirmed'))

    render(<RouteOptimizer />)

    await user.click(await screen.findByRole('button', { name: 'Optimizar' }))
    await screen.findByRole('heading', { name: 'Rutas optimizadas' })

    await user.click(screen.getByRole('button', { name: 'Confirmar' }))
    expect(confirmOptimization).toHaveBeenCalledWith(1)
    expect(await screen.findByText(/confirmada/i)).toBeInTheDocument()

    await user.click(screen.getAllByRole('button', { name: 'Entregar' })[0])
    expect(resolveStop).toHaveBeenCalledWith(1, 1, 'deliver')

    await user.click(screen.getByRole('button', { name: 'Completar' }))
    expect(completeOptimization).toHaveBeenCalledWith(1)
    expect(await screen.findByText(/completada/i)).toBeInTheDocument()
  })

  it('avisa cuando algunas visitas no se pudieron asignar', async () => {
    const user = userEvent.setup()
    vi.mocked(getAvailableResources).mockResolvedValue(resources)
    vi.mocked(createOptimization).mockResolvedValue({
      ...optimizationFixture('pending'),
      routes: [],
      unassigned_visits: [resources.visits[0]],
    })

    render(<RouteOptimizer />)

    await user.click(await screen.findByRole('button', { name: 'Optimizar' }))

    expect(await screen.findByText(/1 visita no fue asignada por falta de capacidad/i)).toBeInTheDocument()
  })

  it('muestra un mensaje de error si la optimización falla', async () => {
    const user = userEvent.setup()
    vi.mocked(getAvailableResources).mockResolvedValue(resources)
    vi.mocked(createOptimization).mockRejectedValue(new Error('No se pudo optimizar.'))

    render(<RouteOptimizer />)

    await user.click(await screen.findByRole('button', { name: 'Optimizar' }))

    expect(await screen.findByText(/no se pudo optimizar/i)).toBeInTheDocument()
  })
})
