import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test } from 'vitest'
import type { ScanResult } from '../api/scans'
import IngredientList from './IngredientList'

const result: ScanResult = {
  summary: {
    message: '1 sugar found, plus 1 possible.',
    sugars: ['glucose syrup'],
    possible_sugars: ['dextrose'],
  },
  matches: [
    { position: 2, sugar: { name: 'candied fruit', reason: 'Kept in sugar.' } },
    { position: 2, sugar: { name: 'candied fruit', reason: 'Kept in sugar.' } },
    { position: 3, sugar: { name: 'glucose syrup', reason: 'A sweet syrup.' } },
    { position: 4, sugar: { name: 'dextrose', reason: 'Same as glucose.' } },
  ],
  ingredients: [
    { position: 1, raw: 'Rolled Oats (25%)' },
    { position: 2, raw: 'Candied Fruit (Candied Cranberry)' },
    { position: 3, raw: 'Liquid Glucose' },
    { position: 4, raw: 'Dextrqse' },
  ],
  warnings: [],
}

beforeEach(() => {
  render(<IngredientList result={result} />)
})
afterEach(cleanup)

function getRows() {
  return screen.getAllByRole('listitem').map((row) => row.textContent)
}

test('lists every ingredient in label order', () => {
  expect(getRows()).toHaveLength(4)
  expect(getRows()[0]).toBe('1Rolled Oats (25%)')
})

test('says which sugar was found and why', () => {
  expect(getRows()[2]).toContain('Sugar found: glucose syrup. A sweet syrup.')
})

test('marks an unsure match as possible', () => {
  expect(getRows()[3]).toContain('Possible sugar: dextrose.')
})

test('explains a sugar once, even if it was found twice', () => {
  expect(getRows()[1]?.split('Worth checking: candied fruit.')).toHaveLength(2)
})
