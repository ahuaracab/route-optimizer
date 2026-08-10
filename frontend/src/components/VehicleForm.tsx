import { useState } from 'react'
import { createVehicle } from '../api'

interface Props {
  onCreated: () => void
}

export default function VehicleForm({ onCreated }: Props) {
  const [name, setName] = useState('')
  const [capacityKg, setCapacityKg] = useState(1000)
  const [capacityL, setCapacityL] = useState(1000)
  const [speed, setSpeed] = useState(40)
  const [latitude, setLatitude] = useState('-0.180653')
  const [longitude, setLongitude] = useState('-78.467838')
  const [workStart, setWorkStart] = useState('08:00')
  const [workEnd, setWorkEnd] = useState('18:00')
  const [lunchStart, setLunchStart] = useState('13:00')
  const [lunchEnd, setLunchEnd] = useState('14:00')
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await createVehicle({
        name,
        capacity_kg: capacityKg,
        capacity_l: capacityL,
        average_speed_kmh: speed,
        latitude: Number(latitude),
        longitude: Number(longitude),
        work_start: workStart,
        work_end: workEnd,
        lunch_start: lunchStart,
        lunch_end: lunchEnd,
      })
      setName('')
      onCreated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear el vehículo.')
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel">
      <h2>Nuevo vehículo</h2>
      <label>
        Nombre
        <input value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      <label>
        Capacidad (kg)
        <input type="number" min={0} value={capacityKg} onChange={(e) => setCapacityKg(Number(e.target.value))} required />
      </label>
      <label>
        Capacidad (litros)
        <input type="number" min={0} value={capacityL} onChange={(e) => setCapacityL(Number(e.target.value))} required />
      </label>
      <label>
        Velocidad media (km/h)
        <input type="number" min={0.1} step={0.1} value={speed} onChange={(e) => setSpeed(Number(e.target.value))} required />
      </label>
      <label>
        Latitud (depósito)
        <input type="number" step="any" value={latitude} onChange={(e) => setLatitude(e.target.value)} required />
      </label>
      <label>
        Longitud (depósito)
        <input type="number" step="any" value={longitude} onChange={(e) => setLongitude(e.target.value)} required />
      </label>
      <label>
        Inicio jornada
        <input type="time" value={workStart} onChange={(e) => setWorkStart(e.target.value)} required />
      </label>
      <label>
        Fin jornada
        <input type="time" value={workEnd} onChange={(e) => setWorkEnd(e.target.value)} required />
      </label>
      <label>
        Inicio almuerzo
        <input type="time" value={lunchStart} onChange={(e) => setLunchStart(e.target.value)} required />
      </label>
      <label>
        Fin almuerzo
        <input type="time" value={lunchEnd} onChange={(e) => setLunchEnd(e.target.value)} required />
      </label>
      {error && <p role="alert" className="error">{error}</p>}
      <button type="submit">Guardar vehículo</button>
    </form>
  )
}
