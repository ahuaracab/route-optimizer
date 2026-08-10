import { useState } from 'react'
import { createVisit } from '../api'

interface Props {
  onCreated: () => void
}

export default function VisitForm({ onCreated }: Props) {
  const [name, setName] = useState('')
  const [address, setAddress] = useState('')
  const [latitude, setLatitude] = useState('')
  const [longitude, setLongitude] = useState('')
  const [serviceTime, setServiceTime] = useState(5)
  const [priority, setPriority] = useState(1)
  const [weightKg, setWeightKg] = useState(0)
  const [volumeL, setVolumeL] = useState(0)
  const [windowStart, setWindowStart] = useState('')
  const [windowEnd, setWindowEnd] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await createVisit({
        name,
        address,
        latitude: Number(latitude),
        longitude: Number(longitude),
        service_time_minutes: serviceTime,
        priority,
        weight_kg: weightKg,
        volume_l: volumeL,
        time_window_start: windowStart || null,
        time_window_end: windowEnd || null,
      })
      setName('')
      setAddress('')
      onCreated()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo crear la visita.')
    }
  }

  return (
    <form onSubmit={handleSubmit} className="panel">
      <h2>Nueva visita</h2>
      <label>
        Nombre
        <input value={name} onChange={(e) => setName(e.target.value)} required />
      </label>
      <label>
        Dirección
        <input value={address} onChange={(e) => setAddress(e.target.value)} />
      </label>
      <label>
        Latitud
        <input type="number" step="any" value={latitude} onChange={(e) => setLatitude(e.target.value)} required />
      </label>
      <label>
        Longitud
        <input type="number" step="any" value={longitude} onChange={(e) => setLongitude(e.target.value)} required />
      </label>
      <label>
        Tiempo de servicio (min)
        <input type="number" min={1} value={serviceTime} onChange={(e) => setServiceTime(Number(e.target.value))} required />
      </label>
      <label>
        Prioridad (mayor = más importante)
        <input type="number" min={1} value={priority} onChange={(e) => setPriority(Number(e.target.value))} required />
      </label>
      <label>
        Peso (kg)
        <input type="number" min={0} step={0.1} value={weightKg} onChange={(e) => setWeightKg(Number(e.target.value))} required />
      </label>
      <label>
        Volumen (litros)
        <input type="number" min={0} step={0.1} value={volumeL} onChange={(e) => setVolumeL(Number(e.target.value))} required />
      </label>
      <label>
        Ventana inicio (opcional)
        <input type="time" value={windowStart} onChange={(e) => setWindowStart(e.target.value)} />
      </label>
      <label>
        Ventana fin (opcional)
        <input type="time" value={windowEnd} onChange={(e) => setWindowEnd(e.target.value)} />
      </label>
      {error && <p role="alert" className="error">{error}</p>}
      <button type="submit">Guardar visita</button>
    </form>
  )
}
