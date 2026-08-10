import type {
  AvailableResources,
  CreateOptimizationPayload,
  CreateOptimizationResult,
  ImportResult,
  Optimization,
  Paginated,
  Vehicle,
  VehiclePayload,
  Visit,
  VisitPayload,
} from './types'

const API_BASE = '/api'

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = init ? await fetch(url, init) : await fetch(url)
  if (!response.ok) {
    let detail = `Error ${response.status}`
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') detail = body.detail
      else if (typeof body.detail === 'object' && body.detail !== null) {
        detail = Object.values(body.detail).flat().join(', ')
      }
    } catch {
      // sin cuerpo JSON
    }
    throw new Error(detail)
  }
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

export interface ListParams {
  page?: number
  pageSize?: number
  search?: string
}

function toQuery(params?: ListParams): string {
  const searchParams = new URLSearchParams()
  if (params?.page) searchParams.set('page', String(params.page))
  if (params?.pageSize) searchParams.set('page_size', String(params.pageSize))
  if (params?.search) searchParams.set('search', params.search)
  const qs = searchParams.toString()
  return qs ? `?${qs}` : ''
}

export async function listVehicles(params?: ListParams): Promise<Paginated<Vehicle>> {
  return request<Paginated<Vehicle>>(`${API_BASE}/vehicles/${toQuery(params)}`)
}

export async function createVehicle(payload: VehiclePayload): Promise<Vehicle> {
  return request<Vehicle>(`${API_BASE}/vehicles/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function deleteVehicle(id: number): Promise<void> {
  return request<void>(`${API_BASE}/vehicles/${id}/`, { method: 'DELETE' })
}

export async function listVisits(params?: ListParams): Promise<Paginated<Visit>> {
  return request<Paginated<Visit>>(`${API_BASE}/visits/${toQuery(params)}`)
}

export async function createVisit(payload: VisitPayload): Promise<Visit> {
  return request<Visit>(`${API_BASE}/visits/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function deleteVisit(id: number): Promise<void> {
  return request<void>(`${API_BASE}/visits/${id}/`, { method: 'DELETE' })
}

export async function importVisits(file: File): Promise<ImportResult> {
  const formData = new FormData()
  formData.append('file', file)
  return request<ImportResult>(`${API_BASE}/visits/import/`, { method: 'POST', body: formData })
}

export async function listOptimizations(): Promise<Paginated<Optimization>> {
  return request<Paginated<Optimization>>(`${API_BASE}/optimizations/`)
}

export async function createOptimization(
  payload: CreateOptimizationPayload,
): Promise<CreateOptimizationResult> {
  return request<CreateOptimizationResult>(`${API_BASE}/optimizations/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

async function optimizationAction(id: number, action: string): Promise<Optimization> {
  return request<Optimization>(`${API_BASE}/optimizations/${id}/${action}/`, { method: 'POST' })
}

export async function confirmOptimization(id: number): Promise<Optimization> {
  return optimizationAction(id, 'confirm')
}

export async function completeOptimization(id: number): Promise<Optimization> {
  return optimizationAction(id, 'complete')
}

export async function cancelOptimization(id: number): Promise<Optimization> {
  return optimizationAction(id, 'cancel')
}

export async function deleteOptimization(id: number): Promise<void> {
  return request<void>(`${API_BASE}/optimizations/${id}/`, { method: 'DELETE' })
}

export async function resolveStop(
  optimizationId: number,
  stopId: number,
  action: 'deliver' | 'fail',
): Promise<Optimization> {
  return request<Optimization>(`${API_BASE}/optimizations/${optimizationId}/stops/${stopId}/${action}/`, {
    method: 'POST',
  })
}

export async function getAvailableResources(date: string): Promise<AvailableResources> {
  return request<AvailableResources>(`${API_BASE}/available/resources/?date=${encodeURIComponent(date)}`)
}
