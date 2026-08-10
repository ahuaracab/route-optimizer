import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import VehicleForm from './VehicleForm'
import { createVehicle } from '../api'

vi.mock('../api', () => ({
  createVehicle: vi.fn(),
}))

afterEach(() => {
  vi.clearAllMocks()
})

describe('VehicleForm', () => {
  it('crea un vehículo con capacidad dual y jornada y notifica', async () => {
    const user = userEvent.setup()
    const onCreated = vi.fn()
    vi.mocked(createVehicle).mockResolvedValue({} as never)

    render(<VehicleForm onCreated={onCreated} />)

    await user.clear(screen.getByLabelText('Nombre'))
    await user.type(screen.getByLabelText('Nombre'), 'Furgón 1')
    await user.clear(screen.getByLabelText('Capacidad (kg)'))
    await user.type(screen.getByLabelText('Capacidad (kg)'), '1200')
    await user.clear(screen.getByLabelText('Capacidad (litros)'))
    await user.type(screen.getByLabelText('Capacidad (litros)'), '900')
    await user.clear(screen.getByLabelText('Velocidad media (km/h)'))
    await user.type(screen.getByLabelText('Velocidad media (km/h)'), '45')
    await user.clear(screen.getByLabelText('Latitud (depósito)'))
    await user.type(screen.getByLabelText('Latitud (depósito)'), '-0.2')
    await user.clear(screen.getByLabelText('Longitud (depósito)'))
    await user.type(screen.getByLabelText('Longitud (depósito)'), '-78.4')

    await user.click(screen.getByRole('button', { name: 'Guardar vehículo' }))

    expect(createVehicle).toHaveBeenCalledWith({
      name: 'Furgón 1',
      capacity_kg: 1200,
      capacity_l: 900,
      average_speed_kmh: 45,
      latitude: -0.2,
      longitude: -78.4,
      work_start: '08:00',
      work_end: '18:00',
      lunch_start: '13:00',
      lunch_end: '14:00',
    })
    expect(onCreated).toHaveBeenCalled()
    expect(screen.getByLabelText('Nombre')).toHaveValue('')
  })

  it('envía los horarios editados', async () => {
    const user = userEvent.setup()
    vi.mocked(createVehicle).mockResolvedValue({} as never)

    render(<VehicleForm onCreated={vi.fn()} />)

    await user.type(screen.getByLabelText('Nombre'), 'Furgón 1')
    await user.clear(screen.getByLabelText('Inicio jornada'))
    await user.type(screen.getByLabelText('Inicio jornada'), '07:00')
    await user.clear(screen.getByLabelText('Fin jornada'))
    await user.type(screen.getByLabelText('Fin jornada'), '19:00')
    await user.clear(screen.getByLabelText('Inicio almuerzo'))
    await user.type(screen.getByLabelText('Inicio almuerzo'), '12:00')
    await user.clear(screen.getByLabelText('Fin almuerzo'))
    await user.type(screen.getByLabelText('Fin almuerzo'), '13:00')

    await user.click(screen.getByRole('button', { name: 'Guardar vehículo' }))

    expect(createVehicle).toHaveBeenCalledWith(
      expect.objectContaining({
        work_start: '07:00',
        work_end: '19:00',
        lunch_start: '12:00',
        lunch_end: '13:00',
      }),
    )
  })

  it('muestra el error de la API si la creación falla', async () => {
    const user = userEvent.setup()
    vi.mocked(createVehicle).mockRejectedValue(new Error('La capacidad debe ser mayor a 0.'))

    render(<VehicleForm onCreated={vi.fn()} />)

    await user.type(screen.getByLabelText('Nombre'), 'Furgón 1')
    await user.click(screen.getByRole('button', { name: 'Guardar vehículo' }))

    expect(screen.getByRole('alert')).toHaveTextContent('La capacidad debe ser mayor a 0.')
  })
})
