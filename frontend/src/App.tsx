import { useEffect, useState } from 'react'
import { deleteVehicle, deleteVisit, listVehicles, listVisits } from './api'
import OptimizationList from './components/OptimizationList'
import RouteOptimizer from './components/RouteOptimizer'
import VehicleForm from './components/VehicleForm'
import VehicleList from './components/VehicleList'
import VisitForm from './components/VisitForm'
import VisitImport from './components/VisitImport'
import VisitList from './components/VisitList'
import type { Paginated, Vehicle, Visit } from './types'

type Tab = 'vehicles' | 'visits' | 'routes' | 'optimizations'

const PAGE_SIZE = 10

export default function App() {
  const [tab, setTab] = useState<Tab>('vehicles')
  const [vehicles, setVehicles] = useState<Paginated<Vehicle>>({ count: 0, next: null, previous: null, results: [] })
  const [visits, setVisits] = useState<Paginated<Visit>>({ count: 0, next: null, previous: null, results: [] })
  const [vehiclePage, setVehiclePage] = useState(1)
  const [visitPage, setVisitPage] = useState(1)
  const [vehicleSearch, setVehicleSearch] = useState('')
  const [visitSearch, setVisitSearch] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function refreshVehicles() {
    try {
      const data = await listVehicles({ page: vehiclePage, pageSize: PAGE_SIZE, search: vehicleSearch })
      setVehicles(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron cargar los vehículos.')
    }
  }

  async function refreshVisits() {
    try {
      const data = await listVisits({ page: visitPage, pageSize: PAGE_SIZE, search: visitSearch })
      setVisits(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudieron cargar las visitas.')
    }
  }

  useEffect(() => {
    void refreshVehicles()
  }, [vehiclePage, vehicleSearch])

  useEffect(() => {
    void refreshVisits()
  }, [visitPage, visitSearch])

  async function handleDeleteVehicle(id: number) {
    await deleteVehicle(id)
    await refreshVehicles()
  }

  async function handleDeleteVisit(id: number) {
    await deleteVisit(id)
    await refreshVisits()
  }

  return (
    <div className="app">
      <header>
        <h1>Delivery Route Planner</h1>
      </header>

      <nav className="tabs">
        <button className={tab === 'vehicles' ? 'active' : ''} onClick={() => setTab('vehicles')}>
          Vehículos
        </button>
        <button className={tab === 'visits' ? 'active' : ''} onClick={() => setTab('visits')}>
          Visitas
        </button>
        <button className={tab === 'routes' ? 'active' : ''} onClick={() => setTab('routes')}>
          Optimizar ruta
        </button>
        <button className={tab === 'optimizations' ? 'active' : ''} onClick={() => setTab('optimizations')}>
          Optimizaciones
        </button>
      </nav>

      {error && <p role="alert" className="error">{error}</p>}

      {tab === 'vehicles' && (
        <>
          <VehicleForm onCreated={refreshVehicles} />
          <VehicleList
            data={vehicles}
            page={vehiclePage}
            search={vehicleSearch}
            onPageChange={setVehiclePage}
            onSearch={setVehicleSearch}
            onDelete={handleDeleteVehicle}
          />
        </>
      )}

      {tab === 'visits' && (
        <>
          <VisitForm onCreated={refreshVisits} />
          <VisitImport onImported={refreshVisits} />
          <VisitList
            data={visits}
            page={visitPage}
            search={visitSearch}
            onPageChange={setVisitPage}
            onSearch={setVisitSearch}
            onDelete={handleDeleteVisit}
          />
        </>
      )}

      {tab === 'routes' && <RouteOptimizer />}

      {tab === 'optimizations' && <OptimizationList />}
    </div>
  )
}
