export interface Vehicle {
  id: number
  name: string
  capacity_kg: number
  capacity_l: number
  average_speed_kmh: number
  latitude: number
  longitude: number
  work_start: string
  work_end: string
  lunch_start: string
  lunch_end: string
  created_at: string
}

export type VehiclePayload = Omit<Vehicle, 'id' | 'created_at'>

export interface Visit {
  id: number
  name: string
  address: string
  latitude: number
  longitude: number
  service_time_minutes: number
  priority: number
  weight_kg: number
  volume_l: number
  time_window_start: string | null
  time_window_end: string | null
  created_at: string
}

export type VisitPayload = Omit<Visit, 'id' | 'created_at'>

export interface Paginated<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}

export type OptimizationStatus = 'pending' | 'confirmed' | 'completed' | 'cancelled'
export type RouteStopStatus = 'pending' | 'delivered' | 'failed'

export interface RouteStop {
  id: number
  sequence: number
  visit: Visit
  arrival_minutes: number
  departure_minutes: number
  status: RouteStopStatus
  resolved_at: string | null
}

export interface OptimizationRoute {
  id: number
  vehicle_id: number
  vehicle_name: string
  vehicle_latitude: number
  vehicle_longitude: number
  start_minutes: number
  end_minutes: number
  total_distance_km: number
  total_duration_minutes: number
  stops: RouteStop[]
}

export interface Optimization {
  id: number
  date: string
  status: OptimizationStatus
  created_at: string
  confirmed_at: string | null
  completed_at: string | null
  routes: OptimizationRoute[]
}

export interface CreateOptimizationPayload {
  date: string
  vehicle_ids: number[]
  visit_ids: number[]
}

export interface CreateOptimizationResult extends Optimization {
  unassigned_visits: Visit[]
}

export interface AvailableResources {
  vehicles: Vehicle[]
  visits: Visit[]
}

export interface ImportResult {
  created: number
  errors: Array<{ name: string; errors: Record<string, string[]> }>
}
