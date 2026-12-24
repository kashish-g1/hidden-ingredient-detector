import { expect, test } from 'vitest'
import type { Claim, Finding } from './api/claims'
import { describeClaim, describeClaimShortly, quoteClaim } from './claim'

function makeFinding(name: string, changes: Partial<Finding> = {}): Finding {
  return { name, position: 3, inside: null, share: null, ...changes }
}

function makeClaim(changes: Partial<Claim>): Claim {
  return {
    topic: 'honey',
    quote: 'Made with real honey',
    is_left_out: false,
    verdict: 'fits',
    findings: [],
    doubt: null,
    share: null,
    instead: null,
    is_outweighed: false,
    rule: null,
    ...changes,
  }
}

const noAddedSugar = {
  topic: 'added sugar',
  quote: 'NO ADDED SUGAR',
  is_left_out: true,
}

test.each([
  ['NO ADDED SUGAR', '“No added sugar”'],
  ['NO MSG', '“No MSG”'],
  ['100% ATTA', '“100% atta”'],
  ['Made with Real Honey', '“Made with Real Honey”'],
  ['cranberry', '“Cranberry”'],
])('quotes %s as %s', (quote, written) => {
  expect(quoteClaim(makeClaim({ quote }))).toBe(written)
})

test('compares two amounts carefully', () => {
  const claim = makeClaim({
    findings: [makeFinding('Honey')],
    share: { low: 0.6, high: 1.8 },
    instead: makeFinding('SUGAR', { share: { low: 10.7, high: 19 } }),
    is_outweighed: true,
  })

  expect(describeClaim(claim)).toEqual({
    figures: [
      { label: 'Honey, at most', value: '1.8%' },
      { label: 'Sugar, at least', value: '10.7%', isHigh: true },
    ],
    note: null,
  })
  expect(describeClaimShortly(claim)).toBe(
    'Honey, at most 1.8%. Sugar, at least 10.7%.',
  )
})

test('compares the places when the amounts are not known', () => {
  const claim = makeClaim({
    findings: [makeFinding('Honey', { position: 3 })],
    share: { low: 0, high: 33 },
    instead: makeFinding('Sugar', { position: 2, share: { low: 0, high: 50 } }),
    is_outweighed: true,
  })

  const { figures, note } = describeClaim(claim)

  expect(figures.map(({ value }) => value)).toEqual(['3rd', '2nd'])
  expect(note).toContain('there is more sugar than honey')
})

test.each([
  ['a printed amount', { low: 72.3, high: 72.3 }, 'Atta 72.3%.'],
  ['a small range', { low: 3.4, high: 14 }, 'Atta 3.4 to 14%.'],
  ['a range from nothing', { low: 0, high: 9.2 }, 'Atta, at most 9.2%.'],
  ['a wide range', { low: 0, high: 50 }, "The label doesn't say how much."],
])('describes %s', (_, share, text) => {
  const claim = makeClaim({ findings: [makeFinding('ATTA')], share })

  expect(describeClaimShortly(claim)).toBe(text)
})

test('uses the general name when there are several kinds', () => {
  const claim = makeClaim({
    topic: 'oats',
    findings: [makeFinding('Rolled Oats'), makeFinding('Oat Flour')],
    share: { low: 35.8, high: 35.8 },
  })

  expect(describeClaimShortly(claim)).toBe('Oats 35.8%.')
})

test.each([
  ['is missing', [], "But we couldn't find honey in the list."],
  [
    'is only a flavour',
    [makeFinding('Honey Flavour')],
    'But the list only has honey flavour.',
  ],
])('says so when the food %s', (_, findings, text) => {
  const claim = makeClaim({ verdict: 'conflicts', findings })

  expect(describeClaimShortly(claim)).toBe(text)
})

test('names what a packet says it leaves out', () => {
  const names = ['Sugar', 'LIQUID GLUCOSE', 'Honey', 'sugar']
  const claim = makeClaim({
    ...noAddedSugar,
    verdict: 'conflicts',
    findings: names.map((name) => makeFinding(name)),
    share: { low: 14.8, high: 22.1 },
  })

  expect(describeClaim(claim)).toEqual({
    figures: [{ label: 'Together, at least', value: '14.8%', isHigh: true }],
    note: 'But the list has sugar, liquid glucose and honey.',
  })
})

test('shortens a long list of names', () => {
  const claim = makeClaim({
    ...noAddedSugar,
    verdict: 'conflicts',
    findings: [...'abcdefgh'].map((name) => makeFinding(name)),
  })

  expect(describeClaimShortly(claim)).toBe(
    'But the list has a, b, c, d, e and 3 more.',
  )
})

test('leaves out amounts that say nothing', () => {
  const claim = makeClaim({
    topic: 'preservatives',
    is_left_out: true,
    verdict: 'conflicts',
    findings: [makeFinding('INS 211', { inside: 'Preservative' })],
    share: { low: 0, high: 10 },
  })

  expect(describeClaim(claim)).toEqual({
    figures: [],
    note: 'But the list has preservative (INS\u00A0211).',
  })
})

test("says why it can't be sure", () => {
  const claim = makeClaim({
    topic: 'palm oil',
    is_left_out: true,
    verdict: 'unclear',
    findings: [makeFinding('Edible Vegetable Oil')],
    doubt: 'That can be palm oil, or any other.',
  })

  expect(describeClaimShortly(claim)).toBe(
    'The list has “Edible vegetable oil”. That can be palm oil, or any other.',
  )
})

test('says when a claim fits', () => {
  const noMaida = makeClaim({ topic: 'maida', is_left_out: true })
  const noRefinedSugar = makeClaim({
    topic: 'refined sugar',
    is_left_out: true,
    instead: makeFinding('Jaggery'),
  })

  expect(describeClaimShortly(noMaida)).toBe('We found no maida in the list.')
  expect(describeClaimShortly(noRefinedSugar)).toBe(
    'We found no refined sugar. But jaggery is a sugar too.',
  )
})
