import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VisitImport from './VisitImport'
import { importVisits } from '../api'
import type { ImportResult } from '../types'

vi.mock('../api', () => ({
  importVisits: vi.fn(),
}))

afterEach(() => {
  vi.clearAllMocks()
})

describe('VisitImport', () => {
  it('deshabilita el botón hasta que se selecciona un archivo', () => {
    render(<VisitImport onImported={vi.fn()} />)
    expect(screen.getByRole('button', { name: 'Importar' })).toBeDisabled()
  })

  it('importa el archivo y muestra el resumen con errores', async () => {
    const user = userEvent.setup()
    const onImported = vi.fn()
    const file = new File(['data'], 'visitas.xlsx', { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const result: ImportResult = {
      created: 3,
      errors: [{ name: 'fila 4', errors: { latitude: ['Valor inválido'] } }],
    }
    vi.mocked(importVisits).mockResolvedValue(result)

    const { container } = render(<VisitImport onImported={onImported} />)
    const input = container.querySelector('input[type="file"]') as HTMLInputElement

    await user.upload(input, file)
    await user.click(screen.getByRole('button', { name: 'Importar' }))

    expect(importVisits).toHaveBeenCalledWith(file)
    expect(screen.getByText('Importadas 3 visitas. 1 filas con errores.')).toBeInTheDocument()
    expect(onImported).toHaveBeenCalled()
  })

  it('muestra el error de la API si la importación falla', async () => {
    const user = userEvent.setup()
    const file = new File(['data'], 'visitas.xlsx', { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    vi.mocked(importVisits).mockRejectedValue(new Error('Archivo corrupto.'))

    const { container } = render(<VisitImport onImported={vi.fn()} />)
    const input = container.querySelector('input[type="file"]') as HTMLInputElement

    await user.upload(input, file)
    await user.click(screen.getByRole('button', { name: 'Importar' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Archivo corrupto.')
  })
})
