import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { ScanResult, SugarMatch } from '../api/scans'
import ResultScreen from './ResultScreen'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function makeMatch(
  label_text: string,
  position: number,
  changes: Partial<SugarMatch> = {},
): SugarMatch {
  return {
    label_text,
    position,
    inside: null,
    method: 'exact',
    sugar: { name: label_text.toLowerCase(), reason: 'A test reason.' },
    share: null,
    concern: 'high',
    ...changes,
  }
}

const cereal: ScanResult = {
  summary: {
    sugars: ['sugar', 'honey'],
    possible_sugars: [],
    worth_checking: ['candied fruit'],
  },
  rating: { concern: 'high', share: { low: 13, high: 20 }, is_drink: false },
  matches: [
    makeMatch('Candied Fruit', 2, { concern: null }),
    makeMatch('Sugar', 3, { share: { low: 10.7, high: 19 } }),
    makeMatch('Honey', 4, { share: { low: 0.6, high: 1.8 }, concern: 'low' }),
  ],
  ingredients: [
    { name: 'Rolled Oats', percent: 25.1, children: [] },
    {
      name: 'Candied Fruit',
      percent: 24,
      children: [{ name: 'Cranberry', percent: null, children: [] }],
    },
    { name: 'Sugar', percent: null, children: [] },
    { name: 'Honey', percent: null, children: [] },
  ],
  allergens: {
    contains: [{ name: 'gluten', found_in: ['Rolled Oats'] }],
    may_contain: [{ name: 'nuts', found_in: [] }],
  },
  text: 'A test list.',
  warnings: [],
}

function show(result: ScanResult) {
  render(
    <ResultScreen
      result={result}
      onNutrition={() => {}}
      onClaims={() => {}}
      onRestart={() => {}}
    />,
  )
}

function getRow(name: string) {
  return screen.getByText(name, { selector: 'summary *' }).closest('li')!
}

test('starts with the answer, and moves the focus to it', () => {
  show(cereal)

  const heading = screen.getByRole('heading', { name: 'High in sugar' })
  expect(document.activeElement).toBe(heading)
  screen.getByText('About four sugar cubes in every 100 g.')
})

test('lists every sugar with its amount and its own rating', () => {
  show(cereal)

  screen.getByRole('heading', { name: 'Two names for sugar' })
  expect(getRow('Sugar').textContent).toContain('10.7 to 19%High. A test reason.')
  expect(getRow('Honey').textContent).toContain('0.6 to 1.8%Low. A test reason.')
  screen.getByText('13 to 20%')
})

test('shows what is worth checking without counting it', () => {
  show(cereal)

  screen.getByRole('heading', { name: 'Also worth checking' })
  expect(getRow('Candied Fruit').textContent).toContain('Ingredient 2')
})

test('marks only the sugars in the full list', () => {
  show(cereal)

  const row = getRow('Everything in it')
  expect(row.textContent).toContain(
    'Rolled Oats 25.1%, Candied Fruit 24% (Cranberry), Sugar, Honey',
  )
  const marked = [...row.querySelectorAll('mark')].map((mark) => mark.textContent)
  expect(marked).toEqual(['Sugar', 'Honey'])
})

test('shows places instead of amounts when the packet prints none', () => {
  show({
    ...cereal,
    rating: { concern: 'high', share: null, is_drink: false },
  })

  expect(getRow('Sugar').textContent).toContain('Ingredient 3')
  expect(screen.queryByText('Together')).toBeNull()
})

test('explains the lower limits for drinks', () => {
  show({ ...cereal, rating: { ...cereal.rating!, is_drink: true } })

  within(getRow('How we rate it')).getByText(/more than 5\sg of sugar/)
})

test('uses the exact amount from the nutrition table', () => {
  const nutrition = {
    total_sugars: 11.5,
    added_sugars: 0,
    unit: 'ml',
    concern: 'high',
  } as const
  show({ ...cereal, nutrition })

  screen.getByText(/^11.5 g in every 100 ml/)
  within(getRow('Why it matters')).getByText(/has 11.5\sg of/)
  within(getRow('How we rate it')).getByText(/from the nutrition table/)
  expect(screen.queryByText('How much exactly?')).toBeNull()
  expect(screen.queryByText(/at 4\sg each/)).toBeNull()
})

test('asks for the nutrition table if it was not in the photo', () => {
  show(cereal)

  screen.getByRole('heading', { name: 'How much exactly?' })
})

test('shows no rating for a photo that was hard to read', () => {
  show({ ...cereal, rating: null, warnings: ['Some of it was hard to read.'] })

  screen.getByRole('heading', { name: 'At least two sugars' })
  screen.getByText('Some of it was hard to read.')
  expect(screen.queryByText('How we rate it')).toBeNull()
})

test('only compares the front with a list that was easy to read', () => {
  show(cereal)
  screen.getByRole('heading', { name: 'Is the front honest?' })
  cleanup()

  show({ ...cereal, rating: null, warnings: ['Some of it was hard to read.'] })
  expect(screen.queryByText('Is the front honest?')).toBeNull()
})

test('has no list of sugars when there are none', () => {
  show({
    ...cereal,
    summary: { sugars: [], possible_sugars: [], worth_checking: [] },
    rating: null,
    matches: [],
  })

  screen.getByRole('heading', { name: 'No sugar found' })
  expect(screen.queryByText('Why it matters')).toBeNull()
})

test('names the allergens and where they are', () => {
  show(cereal)

  const row = getRow('Allergens')
  expect(row.textContent).toContain('Contains gluten. May contain nuts.')
  expect(row.textContent).toContain('GlutenRolled oats')
  expect(row.textContent).toContain("NutsThe packet's own warning")
})

test('credits Open Food Facts, as its licence asks', () => {
  show(cereal)

  const links = getRow('Photos and sources').querySelectorAll('a')

  expect([...links].map((link) => link.href)).toEqual([
    'https://world.openfoodfacts.org/',
    'https://opendatacommons.org/licenses/odbl/1-0/',
  ])
})

test('copies the result where there is no share menu', async () => {
  const user = userEvent.setup() // This also gives the page a clipboard.
  show(cereal)

  await user.click(screen.getByRole('button', { name: 'Share' }))

  await screen.findByRole('button', { name: 'Copied' })
  expect(await navigator.clipboard.readText()).toContain('high in sugar')
})

test('has no Share button where a page can neither share nor copy', () => {
  vi.stubGlobal('navigator', {})
  show(cereal)

  expect(screen.queryByRole('button', { name: 'Share' })).toBeNull()
})
