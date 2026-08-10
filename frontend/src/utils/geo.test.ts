import { describe, expect, it } from 'vitest'
import { computeBounds, formatDistance, formatDuration, haversineKm } from './geo'

describe('haversineKm', () => {
  it('devuelve 0 para el mismo punto', () => {
    expect(haversineKm(-0.180653, -78.467838, -0.180653, -78.467838)).toBeCloseTo(0, 5)
  })

  it('calcula la distancia Quito-Cuenca (~308 km)', () => {
    const km = haversineKm(-0.180653, -78.467838, -2.900128, -79.004791)
    expect(km).toBeGreaterThan(290)
    expect(km).toBeLessThan(340)
  })

  it('es simétrico', () => {
    const a = haversineKm(-0.18, -78.46, -0.22, -78.51)
    const b = haversineKm(-0.22, -78.51, -0.18, -78.46)
    expect(a).toBeCloseTo(b, 5)
  })
})

describe('formatDistance', () => {
  it('formatea kilómetros con un decimal', () => {
    expect(formatDistance(12.345)).toBe('12.3 km')
  })

  it('muestra metros para distancias cortas', () => {
    expect(formatDistance(0.4)).toBe('400 m')
  })
})

describe('formatDuration', () => {
  it('formatea minutos solos', () => {
    expect(formatDuration(45)).toBe('45 min')
  })

  it('formata horas y minutos', () => {
    expect(formatDuration(80)).toBe('1h 20m')
  })

  it('formatea horas exactas', () => {
    expect(formatDuration(120)).toBe('2h 0m')
  })

  it('devuelve 0 min para cero', () => {
    expect(formatDuration(0)).toBe('0 min')
  })
})

describe('computeBounds', () => {
  it('calcula el bounding box con padding', () => {
    const bounds = computeBounds([
      [-0.18, -78.46],
      [-0.22, -78.51],
    ])

    expect(bounds?.[0][0]).toBeCloseTo(-0.24, 5)
    expect(bounds?.[0][1]).toBeCloseTo(-78.53, 5)
    expect(bounds?.[1][0]).toBeCloseTo(-0.16, 5)
    expect(bounds?.[1][1]).toBeCloseTo(-78.44, 5)
  })

  it('maneja un solo punto', () => {
    const bounds = computeBounds([[-0.180653, -78.467838]])

    expect(bounds?.[0][0]).toBeCloseTo(-0.200653, 5)
    expect(bounds?.[1][0]).toBeCloseTo(-0.160653, 5)
  })

  it('devuelve null sin puntos', () => {
    expect(computeBounds([])).toBeNull()
  })
})
