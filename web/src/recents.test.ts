import { afterEach, expect, test, vi } from 'vitest'
import type { ScanResult } from './api/scans'
import { clearRecents, describeDay, loadRecents, saveRecent } from './recents'

afterEach(() => {
  localStorage.clear()
  vi.restoreAllMocks()
})

function makeResult(name: string): ScanResult {
  return {
    summary: { sugars: [], possible_sugars: [], worth_checking: [] },
    rating: null,
    matches: [],
    ingredients: [{ name, percent: null, children: [] }],
    allergens: { contains: [], may_contain: [] },
    text: 'A test list.',
    warnings: [],
  }
}

function listNames(): string[] {
  return loadRecents().map(({ result }) => result.ingredients[0].name)
}

test('starts with nothing', () => {
  expect(loadRecents()).toEqual([])
})

test('keeps the newest result at the top', () => {
  saveRecent(makeResult('Oats'))
  saveRecent(makeResult('Milk'))

  expect(listNames()).toEqual(['Milk', 'Oats'])
})

test('moves a label to the top when it is checked again', () => {
  saveRecent(makeResult('Oats'))
  saveRecent(makeResult('Milk'))
  saveRecent(makeResult('Oats'))

  expect(listNames()).toEqual(['Oats', 'Milk'])
})

test('keeps the claims with their label', () => {
  saveRecent(makeResult('Oats'), [])
  saveRecent(makeResult('Milk'))

  expect(loadRecents().map(({ claims }) => claims)).toEqual([undefined, []])
})

test('forgets the oldest results after 20', () => {
  for (let number = 1; number <= 25; number++) {
    saveRecent(makeResult(`Label ${number}`))
  }

  expect(listNames()).toHaveLength(20)
  expect(listNames().at(-1)).toBe('Label 6')
})

test('forgets everything when asked', () => {
  saveRecent(makeResult('Oats'))

  expect(clearRecents()).toEqual([])
  expect(loadRecents()).toEqual([])
})

test('still gives back the list when the browser blocks saving', () => {
  vi.spyOn(Storage.prototype, 'setItem').mockImplementation(() => {
    throw new DOMException('Blocked', 'QuotaExceededError')
  })

  expect(saveRecent(makeResult('Oats'))).toHaveLength(1)
})

test.each(['not JSON', 'null', '{}'])('ignores broken saved data: %s', (text) => {
  vi.spyOn(Storage.prototype, 'getItem').mockReturnValue(text)

  expect(loadRecents()).toEqual([])
})

test.each([
  ['2026-12-24T09:00', 'Today'],
  ['2026-12-23T23:59', 'Yesterday'],
  ['2026-12-21T12:00', '21 December'],
  ['2025-12-24T09:00', '24 Dec 2025'],
])('describes %s as %s', (date, day) => {
  const today = new Date('2026-12-24T18:00')

  expect(describeDay(new Date(date), today)).toBe(day)
})
