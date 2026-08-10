import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import App from './App'
import { deleteVehicle, listOptimizations, listVehicles, listVisits } from './api'
import type { Paginated, Vehicle, Visit } from './types'

vi.mock('react-leaflet', () => ({
  MapContainer: ({ children }: { children: React.ReactNode }) => <div data-testid="map">{children}</div>,
  TileLayer: () => null,
  Marker: () => null,
  Popup: () => null,
  Polyline: () => null,
}))

vi.mock('./api', () => ({
  listVehicles: vi.fn(),
  listVisits: vi.fn(),
  listOptimizations: vi.fn(),
  createVehicle: vi.fn(),
  createVisit: vi.fn(),
  importVisits: vi.fn(),
  deleteVehicle: vi.fn(),
  deleteVisit: vi.fn(),
  deleteOptimization: vi.fn(),
  createOptimization: vi.fn(),
  getAvailableResources: vi.fn(),
  confirmOptimization: vi.fn(),
  completeOptimization: vi.fn(),
  cancelOptimization: vi.fn(),
  resolveStop: vi.fn(),
}))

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
  time_window_start: null,
  time_window_end: null,
  created_at: '2026-01-01T00:00:00Z',
}

function paginated<T>(results: T[]): Paginated<T> {
  return { count: results.length, next: null, previous: null, results }
}

afterEach(() => {
  vi.clearAllMocks()
})

describe('App', () => {
  it('carga vehículos y visitas al iniciar', async () => {
    vi.mocked(listVehicles).mockResolvedValue(paginated([vehicle]))
    vi.mocked(listVisits).mockResolvedValue(paginated([visit]))

    render(<App />)

    expect(await screen.findByRole('cell', { name: 'Camión 1' })).toBeInTheDocument()
    expect(listVehicles).toHaveBeenCalledWith({ page: 1, pageSize: 10, search: '' })
    expect(listVisits).toHaveBeenCalledWith({ page: 1, pageSize: 10, search: '' })
  })

  it('cambia de pestaña y muestra las secciones correspondientes', async () => {
    const user = userEvent.setup()
    vi.mocked(listVehicles).mockResolvedValue(paginated([]))
    vi.mocked(listVisits).mockResolvedValue(paginated([]))

    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Visitas' }))
    expect(screen.getByRole('heading', { name: 'Nueva visita' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Importar visitas desde Excel' })).toBeInTheDocument()

    await user.click(screen.getByRole('button', { name: 'Optimizar ruta' }))
    expect(screen.getByText(/elige un día/i)).toBeInTheDocument()
    expect(screen.getByLabelText('Día de la ruta')).toBeInTheDocument()
  })

  it('muestra la pestaña de optimizaciones', async () => {
    const user = userEvent.setup()
    vi.mocked(listVehicles).mockResolvedValue(paginated([]))
    vi.mocked(listVisits).mockResolvedValue(paginated([]))
    vi.mocked(listOptimizations).mockResolvedValue(paginated([]))

    render(<App />)

    await user.click(screen.getByRole('button', { name: 'Optimizaciones' }))

    expect(await screen.findByText(/no hay optimizaciones registradas/i)).toBeInTheDocument()
    expect(listOptimizations).toHaveBeenCalled()
  })

  it('elimina un vehículo y refresca la lista', async () => {
    const user = userEvent.setup()
    vi.mocked(listVehicles).mockResolvedValue(paginated([vehicle]))
    vi.mocked(listVisits).mockResolvedValue(paginated([]))
    vi.mocked(deleteVehicle).mockResolvedValue(undefined)

    render(<App />)

    await user.click(await screen.findByRole('button', { name: 'Eliminar' }))

    expect(deleteVehicle).toHaveBeenCalledWith(1)
    expect(listVehicles).toHaveBeenCalledTimes(2)
  })

  it('muestra un error global si falla la carga', async () => {
    vi.mocked(listVehicles).mockRejectedValue(new Error('Error de red'))
    vi.mocked(listVisits).mockResolvedValue(paginated([]))

    render(<App />)

    expect(await screen.findByRole('alert')).toHaveTextContent('Error de red')
  })
})
