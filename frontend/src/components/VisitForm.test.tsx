import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VisitForm from './VisitForm'
import { createVisit } from '../api'

vi.mock('../api', () => ({
  createVisit: vi.fn(),
}))

afterEach(() => {
  vi.clearAllMocks()
})

describe('VisitForm', () => {
  it('crea una visita con carga y ventana horaria y notifica', async () => {
    const user = userEvent.setup()
    const onCreated = vi.fn()
    vi.mocked(createVisit).mockResolvedValue({} as never)

    render(<VisitForm onCreated={onCreated} />)

    await user.type(screen.getByLabelText('Nombre'), 'Bodega Norte')
    await user.type(screen.getByLabelText('Dirección'), 'Av. Amazonas')
    await user.type(screen.getByLabelText('Latitud'), '-0.18')
    await user.type(screen.getByLabelText('Longitud'), '-78.46')
    await user.clear(screen.getByLabelText('Tiempo de servicio (min)'))
    await user.type(screen.getByLabelText('Tiempo de servicio (min)'), '10')
    await user.clear(screen.getByLabelText('Prioridad (mayor = más importante)'))
    await user.type(screen.getByLabelText('Prioridad (mayor = más importante)'), '2')
    await user.clear(screen.getByLabelText('Peso (kg)'))
    await user.type(screen.getByLabelText('Peso (kg)'), '12.5')
    await user.clear(screen.getByLabelText('Volumen (litros)'))
    await user.type(screen.getByLabelText('Volumen (litros)'), '20')
    await user.type(screen.getByLabelText('Ventana inicio (opcional)'), '09:00')
    await user.type(screen.getByLabelText('Ventana fin (opcional)'), '12:00')

    await user.click(screen.getByRole('button', { name: 'Guardar visita' }))

    expect(createVisit).toHaveBeenCalledWith({
      name: 'Bodega Norte',
      address: 'Av. Amazonas',
      latitude: -0.18,
      longitude: -78.46,
      service_time_minutes: 10,
      priority: 2,
      weight_kg: 12.5,
      volume_l: 20,
      time_window_start: '09:00',
      time_window_end: '12:00',
    })
    expect(onCreated).toHaveBeenCalled()
  })

  it('envía ventanas vacías como null', async () => {
    const user = userEvent.setup()
    vi.mocked(createVisit).mockResolvedValue({} as never)

    render(<VisitForm onCreated={vi.fn()} />)

    await user.type(screen.getByLabelText('Nombre'), 'Bodega Norte')
    await user.type(screen.getByLabelText('Latitud'), '-0.18')
    await user.type(screen.getByLabelText('Longitud'), '-78.46')
    await user.click(screen.getByRole('button', { name: 'Guardar visita' }))

    expect(createVisit).toHaveBeenCalledWith(
      expect.objectContaining({
        time_window_start: null,
        time_window_end: null,
      }),
    )
  })

  it('muestra el error de la API si la creación falla', async () => {
    const user = userEvent.setup()
    vi.mocked(createVisit).mockRejectedValue(new Error('Las coordenadas son inválidas.'))

    render(<VisitForm onCreated={vi.fn()} />)

    await user.type(screen.getByLabelText('Nombre'), 'Bodega Norte')
    await user.type(screen.getByLabelText('Latitud'), '-0.18')
    await user.type(screen.getByLabelText('Longitud'), '-78.46')
    await user.click(screen.getByRole('button', { name: 'Guardar visita' }))

    expect(screen.getByRole('alert')).toHaveTextContent('Las coordenadas son inválidas.')
  })
})
