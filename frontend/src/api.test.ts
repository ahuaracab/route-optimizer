import { afterEach, describe, expect, it, vi } from 'vitest'
import type { VehiclePayload, VisitPayload } from './types'
import {
  cancelOptimization,
  completeOptimization,
  confirmOptimization,
  createOptimization,
  createVehicle,
  createVisit,
  deleteVehicle,
  deleteVisit,
  getAvailableResources,
  importVisits,
  listOptimizations,
  listVehicles,
  listVisits,
  resolveStop,
} from './api'

const apiBase = '/api'

function mockFetchOnce(status: number, body: unknown) {
  const bodyString = body == null ? undefined : JSON.stringify(body)
  return vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
    new Response(bodyString, {
      status,
      headers: { 'Content-Type': 'application/json' },
    }),
  )
}

afterEach(() => {
  vi.restoreAllMocks()
})

describe('listVehicles', () => {
  it('pide GET /api/vehicles/ con paginación y búsqueda y devuelve el paginado', async () => {
    const fetchMock = mockFetchOnce(200, { count: 1, next: null, previous: null, results: [{ id: 1, name: 'Camión' }] })

    const data = await listVehicles({ page: 2, pageSize: 10, search: 'cam' })

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/vehicles/?page=2&page_size=10&search=cam`)
    expect(data.count).toBe(1)
    expect(data.results).toHaveLength(1)
    expect(data.results[0].name).toBe('Camión')
  })

  it('omite parámetros vacíos', async () => {
    const fetchMock = mockFetchOnce(200, { count: 0, next: null, previous: null, results: [] })

    await listVehicles()

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/vehicles/`)
  })
})

describe('createVehicle', () => {
  it('hace POST con el payload y devuelve el vehículo creado', async () => {
    const fetchMock = mockFetchOnce(201, { id: 2, name: 'Furgoneta' })
    const payload: VehiclePayload = {
      name: 'Furgoneta',
      capacity_kg: 1000,
      capacity_l: 800,
      average_speed_kmh: 45,
      latitude: -0.18,
      longitude: -78.46,
      work_start: '08:00',
      work_end: '18:00',
      lunch_start: '13:00',
      lunch_end: '14:00',
    }

    const created = await createVehicle(payload)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(`${apiBase}/vehicles/`)
    expect(init?.method).toBe('POST')
    expect(JSON.parse((init?.body as string) ?? '')).toEqual(payload)
    expect(created.id).toBe(2)
  })
})

describe('deleteVehicle', () => {
  it('hace DELETE al detalle', async () => {
    const fetchMock = mockFetchOnce(204, null)

    await deleteVehicle(7)

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/vehicles/7/`, { method: 'DELETE' })
  })
})

describe('listVisits', () => {
  it('pide GET /api/visits/ y devuelve el paginado', async () => {
    const fetchMock = mockFetchOnce(200, { count: 1, next: null, previous: null, results: [{ id: 1, name: 'Bodega Norte' }] })

    const data = await listVisits()

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/visits/`)
    expect(data.count).toBe(1)
  })
})

describe('createVisit', () => {
  it('hace POST con el payload y devuelve la visita creada', async () => {
    const fetchMock = mockFetchOnce(201, { id: 3, name: 'Bodega' })
    const payload: VisitPayload = {
      name: 'Bodega',
      address: 'Av. Amazonas',
      latitude: -0.18,
      longitude: -78.46,
      service_time_minutes: 10,
      priority: 2,
      weight_kg: 12.5,
      volume_l: 20,
      time_window_start: '09:00',
      time_window_end: '12:00',
    }

    const created = await createVisit(payload)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(`${apiBase}/visits/`)
    expect(JSON.parse((init?.body as string) ?? '')).toEqual(payload)
    expect(created.id).toBe(3)
  })
})

describe('deleteVisit', () => {
  it('hace DELETE al detalle', async () => {
    const fetchMock = mockFetchOnce(204, null)

    await deleteVisit(5)

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/visits/5/`, { method: 'DELETE' })
  })
})

describe('importVisits', () => {
  it('sube el archivo como multipart a /api/visits/import/', async () => {
    const fetchMock = mockFetchOnce(200, { created: 3, errors: [] })
    const file = new File(['contenido'], 'visitas.xlsx', {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })

    const result = await importVisits(file)

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(`${apiBase}/visits/import/`)
    expect(init?.method).toBe('POST')
    expect(init?.body).toBeInstanceOf(FormData)
    expect(result.created).toBe(3)
  })
})

describe('createOptimization', () => {
  it('hace POST con fecha y selección y devuelve la optimización creada', async () => {
    const fetchMock = mockFetchOnce(201, {
      id: 1,
      date: '2026-08-07',
      status: 'pending',
      created_at: '2026-08-07T00:00:00Z',
      confirmed_at: null,
      completed_at: null,
      routes: [],
      unassigned_visits: [],
    })

    const result = await createOptimization({ date: '2026-08-07', vehicle_ids: [1], visit_ids: [2, 3] })

    const [url, init] = fetchMock.mock.calls[0]
    expect(url).toBe(`${apiBase}/optimizations/`)
    expect(JSON.parse((init?.body as string) ?? '')).toEqual({
      date: '2026-08-07',
      vehicle_ids: [1],
      visit_ids: [2, 3],
    })
    expect(result.id).toBe(1)
    expect(result.unassigned_visits).toEqual([])
  })
})

describe('optimization actions', () => {
  const optimization = {
    id: 1,
    date: '2026-08-07',
    status: 'confirmed',
    created_at: '2026-08-07T00:00:00Z',
    confirmed_at: null,
    completed_at: null,
    routes: [],
  }

  it('confirma una optimización', async () => {
    const fetchMock = mockFetchOnce(200, optimization)

    const result = await confirmOptimization(1)

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/1/confirm/`, { method: 'POST' })
    expect(result.status).toBe('confirmed')
  })

  it('completa una optimización', async () => {
    const fetchMock = mockFetchOnce(200, optimization)

    await completeOptimization(1)

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/1/complete/`, { method: 'POST' })
  })

  it('cancela una optimización', async () => {
    const fetchMock = mockFetchOnce(200, optimization)

    await cancelOptimization(1)

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/1/cancel/`, { method: 'POST' })
  })

  it('resuelve una parada como entregada', async () => {
    const fetchMock = mockFetchOnce(200, optimization)

    await resolveStop(1, 42, 'deliver')

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/1/stops/42/deliver/`, { method: 'POST' })
  })

  it('resuelve una parada como fallida', async () => {
    const fetchMock = mockFetchOnce(200, optimization)

    await resolveStop(1, 42, 'fail')

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/1/stops/42/fail/`, { method: 'POST' })
  })
})

describe('listOptimizations', () => {
  it('pide GET /api/optimizations/ y devuelve el paginado', async () => {
    const fetchMock = mockFetchOnce(200, { count: 0, next: null, previous: null, results: [] })

    const data = await listOptimizations()

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/optimizations/`)
    expect(data.count).toBe(0)
  })
})

describe('getAvailableResources', () => {
  it('pide los recursos disponibles para una fecha', async () => {
    const fetchMock = mockFetchOnce(200, { vehicles: [], visits: [] })

    const data = await getAvailableResources('2026-08-07')

    expect(fetchMock).toHaveBeenCalledWith(`${apiBase}/available/resources/?date=2026-08-07`)
    expect(data.vehicles).toEqual([])
  })
})
