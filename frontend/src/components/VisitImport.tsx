import { useRef, useState } from 'react'
import { importVisits } from '../api'

interface Props {
  onImported: () => void
}

export default function VisitImport({ onImported }: Props) {
  const [file, setFile] = useState<File | null>(null)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  async function handleImport() {
    if (!file) return
    setError(null)
    setMessage(null)
    try {
      const result = await importVisits(file)
      const parts = [`Importadas ${result.created} visitas.`]
      if (result.errors.length > 0) {
        parts.push(`${result.errors.length} filas con errores.`)
      }
      setMessage(parts.join(' '))
      if (inputRef.current) inputRef.current.value = ''
      setFile(null)
      onImported()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'No se pudo importar el archivo.')
    }
  }

  return (
    <div className="panel">
      <h2>Importar visitas desde Excel</h2>
      <p className="hint">
        Columnas: name, address, latitude, longitude, service_time_minutes, priority (primera fila = encabezados).
      </p>
      <input
        ref={inputRef}
        type="file"
        accept=".xlsx,.xlsm"
        onChange={(e) => setFile(e.target.files?.[0] ?? null)}
      />
      <button type="button" onClick={handleImport} disabled={!file}>
        Importar
      </button>
      {message && <p className="success">{message}</p>}
      {error && <p role="alert" className="error">{error}</p>}
    </div>
  )
}
