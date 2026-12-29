import { describe, expect, it } from 'vitest'
import * as f from '../../src/utils/format'
import { statusLabel } from '../../src/utils/status'
import { matches } from '../../src/utils/search'

const plain = (text: string) => text.replace(/[\u00a0\u202f]/g, ' ')

describe('formats', () => {
  it('écrit une valeur absente « n. d. », jamais zéro', () => {
    for (const write of [
      f.number,
      f.signed,
      f.percent,
      f.signedPercent,
      f.points,
      f.duration,
      f.seconds,
      f.gap,
      f.ordinal,
    ])
      for (const value of [null, undefined, NaN]) expect(write(value)).toBe('n. d.')
    expect(f.finishLabel(null)).toBe('n. d.')
  })
  it('distingue zéro d’une absence', () => {
    expect(f.number(0)).toBe('0')
    expect(f.signedPercent(0)).toBe('0,00 %')
    expect(f.points(0)).toBe('0')
  })
  it('écrit les durées', () => {
    expect(f.duration(88218)).toBe('1:28,218')
    expect(f.duration(59999.9)).toBe('1:00,000')
    expect(f.duration(5_524_120)).toBe('1:32:04,120')
    expect(f.duration(81_131, 1)).toBe('1:21,1')
  })
  it('signe les écarts avec un vrai signe moins', () => {
    expect(plain(f.gap(-80))).toBe('−0,080 s')
    expect(plain(f.gap(80))).toBe('+0,080 s')
    expect(plain(f.signedPercent(-0.05))).toBe('−0,05 %')
  })
  it('écrit les places et les raisons d’un non-classement', () => {
    expect([f.ordinal(1), f.ordinal(2), f.finishLabel('3')]).toEqual(['1er', '2e', '3e'])
    expect([f.finishLabel('R'), f.finishLabel('D'), f.finishLabel('W')]).toEqual([
      'Abandon',
      'Disqualifié',
      'Non partant',
    ])
  })
  it('distingue un départ des stands d’une place inconnue', () => {
    expect([f.gridLabel(3), f.gridLabel(0), f.gridLabel(null)]).toEqual(['3e', 'Stands', 'n. d.'])
  })
  it('traduit un motif d’abandon connu et garde les autres tels quels', () => {
    expect([statusLabel('Gearbox'), statusLabel('Collision'), statusLabel('Unheard of')]).toEqual([
      'Boîte de vitesses',
      'Accrochage',
      'Unheard of',
    ])
  })
  it('raccourcit les noms de Grands Prix en français et en anglais', () => {
    expect(f.shortEvent('Grand Prix de Nerval')).toBe('Nerval')
    expect(f.shortEvent('Grand Prix d’Aldérie')).toBe('Aldérie')
    expect(f.shortEvent('British Grand Prix')).toBe('British GP')
  })
  it('garde un demi-point', () => expect(f.points(12.5)).toBe('12,5'))
})

describe('recherche', () => {
  it('ignore les accents, la casse et l’ordre des mots', () => {
    expect(matches('elise', 'Élise Marchetti')).toBe(true)
    expect(matches('MARCH éli', 'Élise Marchetti')).toBe(true)
    expect(matches('vogt', 'Élise Marchetti')).toBe(false)
    expect(matches('', 'n’importe quoi')).toBe(true)
  })
})
