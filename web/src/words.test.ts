import { expect, test } from 'vitest'
import {
  bindUnits,
  countOf,
  formatPlace,
  formatShare,
  joinWords,
  softenCapitals,
} from './words'

test('counts in words up to ten', () => {
  expect(countOf(1, 'sugar')).toBe('one sugar')
  expect(countOf(10, 'sugar')).toBe('ten sugars')
  expect(countOf(11, 'sugar')).toBe('11 sugars')
})

test('formats a share', () => {
  expect(formatShare({ low: 10.7, high: 19 })).toBe('10.7 to 19%')
  expect(formatShare({ low: 25, high: 25 })).toBe('25%')
  expect(formatShare({ low: 14.8, high: 22.1 }, 0)).toBe('15 to 22%')
})

test('formats places', () => {
  const places = [1, 2, 3, 4, 11, 21].map(formatPlace)

  expect(places).toEqual(['1st', '2nd', '3rd', '4th', '11th', '21st'])
})

test('joins words', () => {
  expect(joinWords([])).toBe('')
  expect(joinWords(['sugar'])).toBe('sugar')
  expect(joinWords(['sugar', 'honey', 'jaggery'])).toBe('sugar, honey and jaggery')
})

test.each([
  ['CANE SUGAR', 'Cane sugar'],
  ['LIQUID GLUCOSE (HFCS)', 'Liquid glucose (HFCS)'],
  ['PRESERVATIVE (INS 211)', 'Preservative (INS 211)'],
  ['Brown Sugar', 'Brown Sugar'],
  ['honey', 'Honey'],
])('writes %s as %s', (text, softer) => {
  expect(softenCapitals(text)).toBe(softer)
})

test('keeps a number and its unit on one line', () => {
  expect(bindUnits('28.4 g in every 100 ml, about 7 grams')).toBe(
    '28.4\u00A0g in every 100\u00A0ml, about 7 grams',
  )
})
