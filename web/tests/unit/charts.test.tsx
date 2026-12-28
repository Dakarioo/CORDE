import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, it } from 'vitest'
import { Bars } from '../../src/charts/Bars'
import { compound, compoundLegend, sequence } from '../../src/charts/compounds'
import { DeltaBars } from '../../src/charts/DeltaBars'
import { Intervals } from '../../src/charts/Intervals'
import { LineChart } from '../../src/charts/LineChart'

const axis = { x: { label: 'Tour', format: (x: number) => `Tour ${x}` }, y: { format: (y: number) => `${y} s` } }
const line = (values: (number | null)[], role: 'a' | 'b' = 'a') => ({
  id: role,
  label: role.toUpperCase(),
  role,
  points: values.map((y, x) => ({ x, y })),
})

it('coupe la courbe sur une valeur absente au lieu de la relier', () => {
  const { container } = render(<LineChart label="essai" lines={[line([1, 2, null, 3, 4])]} {...axis} />)
  const path = container.querySelector('.series.a path')!.getAttribute('d')!
  expect(path.match(/M/g)).toHaveLength(2)
})
it('lit « n. d. » au curseur quand la valeur manque', () => {
  render(<LineChart label="essai" lines={[line([1, null, 3]), line([2, 5, 6], 'b')]} {...axis} />)
  const slider = screen.getByRole('slider')
  fireEvent.change(slider, { target: { value: '1' } })
  expect(slider.getAttribute('aria-valuetext')).toBe('Tour 1 : A n. d., B 5 s')
})
it('n’affiche aucune barre pour une valeur absente', () => {
  const bars = [{ id: '1', label: 'Un', value: 0, text: '0' }, { id: '2', label: 'Deux', value: null, text: '' }] // prettier-ignore
  const { container } = render(<Bars label="essai" bars={bars} />, { wrapper: MemoryRouter })
  expect(container.querySelectorAll('.bars-track i')).toHaveLength(1)
  expect(screen.getAllByRole('listitem')[1].textContent).toContain('n. d.')
})
it('marque une comparaison impossible d’une croix, pas d’un zéro', () => {
  const { container } = render(
    <DeltaBars
      label="essai"
      format={String}
      sides={['A', 'B']}
      deltas={[
        { id: '1', label: '1', title: 'Un', value: null },
        { id: '2', label: '2', title: 'Deux', value: -3 },
      ]}
    />,
  )
  expect(container.querySelectorAll('.delta')).toHaveLength(1)
  expect(container.querySelector('.delta')!.getAttribute('class')).toBe('delta b')
  expect(container.querySelector('.absent')!.textContent).toBe('×')
  expect(container.textContent).toContain('Un : n. d.')
})
it('réserve le point plein aux intervalles qui excluent zéro', () => {
  const row = (id: string, low: number | null, high: number | null) => ({ id, label: id, estimate: 0.2, low, high })
  const { container } = render(
    <Intervals
      label="essai"
      format={String}
      sides={['A', 'B']}
      rows={[row('net', 0.1, 0.3), row('flou', -0.1, 0.3), row('court', null, null)]}
    />,
    { wrapper: MemoryRouter },
  )
  expect([...container.querySelectorAll('.estimate')].map((mark) => mark.classList.contains('open'))).toEqual([
    false,
    true,
    true,
  ])
  expect(container.querySelectorAll('.whisker')).toHaveLength(2)
  expect(container.textContent).toContain('sans intervalle')
})
it('nomme les gommes par une lettre, dans l’ordre de dureté, inconnues comprises', () => {
  expect(compoundLegend(['HARD', 'SOFT', 'MEDIUM', 'HARD']).map((item) => item.swatch)).toEqual([
    'soft',
    'medium',
    'hard',
  ])
  expect(compound('UNKNOWN').letter).toBe('?')
  expect(compound(null).name).toBe('Gomme inconnue')
  expect(sequence('MEDIUM-HARD')).toBe('Medium, Dur')
})
