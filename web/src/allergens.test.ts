import { expect, test } from 'vitest'
import { describeAllergens, listAllergens } from './allergens'
import type { Allergen, ScanResult } from './api/scans'

function make(name: string, ...found_in: string[]): Allergen {
  return { name, found_in }
}

function describe(
  contains: Allergen[],
  may_contain: Allergen[],
  warnings: string[] = [],
): string {
  return describeAllergens({
    allergens: { contains, may_contain },
    warnings,
  } as ScanResult)
}

test('names what is inside, and what may be inside', () => {
  const text = describe(
    [make('gluten', 'Oats'), make('almonds')],
    [make('milk'), make('soy')],
  )

  expect(text).toBe('Contains gluten and almonds. May contain milk and soy.')
})

test('leaves out a sentence with nothing in it', () => {
  expect(describe([make('milk')], [])).toBe('Contains milk.')
  expect(describe([], [make('nuts')])).toBe('May contain nuts.')
})

test('never says that a packet is free of allergens', () => {
  expect(describe([], [])).toBe(
    "None that we know by name. That doesn't mean there are none.",
  )
  expect(describe([], [], ['Hard to read.'])).toBe(
    "We can't be sure from this photo.",
  )
})

test('says that a photo that was hard to read can hide more', () => {
  expect(describe([make('milk')], [], ['Hard to read.'])).toBe(
    'Contains milk. There can be more.',
  )
})

test('lists the words that gave them away', () => {
  const rows = listAllergens({
    contains: [
      make('gluten', 'WHEAT FLOUR', 'Oats'),
      make('sulphites', 'Improver (INS 223)'),
    ],
    may_contain: [make('other nuts')],
  })

  expect(rows).toEqual([
    { name: 'Gluten', places: 'Wheat flour and oats' },
    { name: 'Sulphites', places: 'Improver (INS\u00A0223)' },
    { name: 'Other nuts', places: "The packet's own warning" },
  ])
})

test('names only the first few of many places', () => {
  const names = ['Atta', 'Maida', 'Suji', 'Rava', 'Oats', 'Malt', 'Rye']
  const [row] = listAllergens({
    contains: [make('gluten', ...names)],
    may_contain: [],
  })

  expect(row.places).toBe('Atta, maida, suji, rava, oats and 2 more')
})
