import { describe, expect, test } from 'vitest'
import type {
  Ingredient,
  Nutrition,
  Rating,
  ScanResult,
  Share,
  SugarMatch,
} from './api/scans'
import {
  countCubes,
  describeResult,
  describeShortly,
  listSugars,
  listWorthChecking,
  nameProduct,
} from './result'

function makeMatch(changes: Partial<SugarMatch> = {}): SugarMatch {
  return {
    label_text: 'Sugar',
    position: 3,
    inside: null,
    method: 'exact',
    sugar: { name: 'sugar', reason: 'Ordinary table sugar.' },
    share: null,
    concern: 'high',
    ...changes,
  }
}

function makeIngredients(...names: string[]): Ingredient[] {
  return names.map((name) => ({ name, percent: null, children: [] }))
}

function makeResult(changes: Partial<ScanResult> = {}): ScanResult {
  return {
    summary: { sugars: ['sugar'], possible_sugars: [], worth_checking: [] },
    rating: { concern: 'high', share: null, is_drink: false },
    matches: [makeMatch()],
    ingredients: makeIngredients('Oats', 'Nuts', 'Sugar'),
    allergens: { contains: [], may_contain: [] },
    text: 'A test list.',
    warnings: [],
    ...changes,
  }
}

function rate(share: Share): Rating {
  return { concern: 'high', share, is_drink: false }
}

describe('countCubes', () => {
  test.each<[string, Share, string]>([
    ['a small amount', { low: 1, high: 2 }, 'Less than one sugar cube'],
    ['one cube', { low: 3, high: 6 }, 'About one sugar cube'],
    ['a real label', { low: 14.8, high: 22.1 }, 'About five sugar cubes'],
    ['a wide range', { low: 20, high: 40 }, 'Between 5 and 10 sugar cubes'],
    ['pure sugar', { low: 100, high: 100 }, 'About 25 sugar cubes'],
  ])('%s', (_, share, text) => {
    expect(countCubes(share)?.text).toBe(text)
  })

  test('gives no number when the range says nothing', () => {
    expect(countCubes({ low: 0.8, high: 74.3 })).toBeNull()
    expect(countCubes(null)).toBeNull()
  })
})

describe('describeResult', () => {
  test('says how much sugar there is', () => {
    const share = { low: 14.8, high: 22.1 }
    const result = makeResult({
      rating: { concern: 'high', share, is_drink: false },
    })

    expect(describeResult(result)).toEqual({
      tone: 'high',
      heading: 'High in sugar',
      detail: 'About five sugar cubes in every 100 g.',
      cubes: 5,
    })
  })

  test('counts drinks in ml', () => {
    const share = { low: 8, high: 12 }
    const result = makeResult({
      rating: { concern: 'high', share, is_drink: true },
    })

    expect(describeResult(result).detail).toContain('in every 100 ml')
  })

  test("says so when the packet doesn't print amounts", () => {
    const { detail, cubes } = describeResult(makeResult())

    expect(detail).toContain("doesn't say how much")
    expect(detail).toContain('near the top of the list')
    expect(cubes).toBe(1)
  })

  test('never rates a photo that was hard to read', () => {
    const result = makeResult({ rating: null, warnings: ['Hard to read.'] })

    expect(describeResult(result)).toMatchObject({
      tone: 'unclear',
      heading: 'At least one sugar',
      detail: 'Hard to read.',
    })
  })

  test('is only green when nothing at all was found', () => {
    const summary = { sugars: [], possible_sugars: [], worth_checking: [] }
    const nothing = makeResult({ summary, rating: null, matches: [] })
    const dates = { ...summary, worth_checking: ['dates'] }
    const something = makeResult({ summary: dates, rating: null, matches: [] })

    expect(describeResult(nothing).tone).toBe('none')
    expect(describeResult(something)).toMatchObject({
      tone: 'unclear',
      detail: 'Worth checking: dates.',
    })
  })
})

describe('describeResult with a nutrition table', () => {
  const noSugars = { sugars: [], possible_sugars: [], worth_checking: [] }

  function makeNutrition(changes: Partial<Nutrition> = {}): Nutrition {
    return {
      total_sugars: 28.4,
      added_sugars: 27.6,
      unit: 'g',
      concern: 'high',
      ...changes,
    }
  }

  test('says exactly how much sugar there is', () => {
    const result = makeResult({ nutrition: makeNutrition() })

    expect(describeResult(result)).toEqual({
      tone: 'high',
      heading: 'High in sugar',
      detail:
        "28.4 g in every 100 g, and 27.6 g of that was added. That's about seven sugar cubes.",
      cubes: 7,
    })
  })

  test('tells natural sugar from added sugar', () => {
    const juice = makeNutrition({ total_sugars: 11.5, added_sugars: 0, unit: 'ml' })
    const result = makeResult({ summary: noSugars, nutrition: juice, matches: [] })

    expect(describeResult(result)).toEqual({
      tone: 'high',
      heading: 'No added sugar',
      detail:
        "It still has 11.5 g of sugar in every 100 ml, from ingredients like milk and fruit. That's about three sugar cubes.",
      cubes: 3,
    })
  })

  test('names the ingredients that can bring sugar along', () => {
    const summary = { ...noSugars, worth_checking: ['dates'] }
    const nutrition = makeNutrition({ added_sugars: null })
    const result = makeResult({ summary, nutrition, matches: [] })

    expect(describeResult(result).detail).toContain('from ingredients like dates.')
  })

  test('says so if the list has no name for the added sugar', () => {
    const result = makeResult({
      summary: noSugars,
      nutrition: makeNutrition(),
      matches: [],
    })

    const { heading, detail } = describeResult(result)
    expect(heading).toBe('High in sugar')
    expect(detail).toContain("We don't know which ingredient it is.")
  })

  test('is green when the table has no sugar either', () => {
    const nutrition = makeNutrition({ total_sugars: 0.3, concern: 'low' })
    const result = makeResult({ summary: noSugars, nutrition, matches: [] })

    expect(describeResult(result)).toEqual({
      tone: 'none',
      heading: 'No sugar found',
      detail: 'The nutrition table says 0.3 g in every 100 g.',
      cubes: 0,
    })
  })

  test('still knows the amount if the list was hard to read', () => {
    const nutrition = makeNutrition({ total_sugars: 2, concern: 'low' })
    const warnings = ['Hard to read.']
    const result = makeResult({
      summary: noSugars,
      rating: null,
      nutrition: { ...nutrition, added_sugars: null },
      warnings,
    })

    expect(describeResult(result)).toEqual({
      tone: 'low',
      heading: 'Low in sugar',
      detail: "2 g in every 100 g. That's less than one sugar cube. Hard to read.",
      cubes: 1,
    })
  })

  test('is short in the list of recents', () => {
    const some = makeResult({ nutrition: makeNutrition() })
    const none = makeResult({
      summary: noSugars,
      nutrition: makeNutrition({ total_sugars: 0 }),
    })

    expect(describeShortly(some)).toEqual({ cubes: 7, text: '7 cubes' })
    expect(describeShortly(none)).toEqual({ cubes: 0, text: 'No sugar found' })
  })
})

describe('describeShortly', () => {
  test.each<[string, Partial<ScanResult>, string, number]>([
    ['one cube', { rating: rate({ low: 3, high: 6 }) }, '1 cube', 1],
    ['a range', { rating: rate({ low: 20, high: 40 }) }, '5 to 10 cubes', 8],
    ['no amounts', {}, '1 sugar, amount not printed', 0],
    ['no rating', { rating: null, warnings: ['Blurry'] }, 'At least one sugar', 0],
  ])('%s', (_, changes, text, cubes) => {
    expect(describeShortly(makeResult(changes))).toEqual({ text, cubes })
  })
})

describe('nameProduct', () => {
  test.each([
    ['the first three', ['Oats', 'Nuts', 'Honey', 'Salt'], 'Oats, Nuts, Honey'],
    ['fewer if they are long', ['Refined Wheat Flour', 'Sugar', 'Palm Oil'], 'Refined Wheat Flour, Sugar'],
    ['always one', ['Partially Hydrogenated Vegetable Oils'], 'Partially Hydrogenated Vegetable Oils'],
    ['no capitals', ['SUGAR', 'COCOA BUTTER'], 'Sugar, cocoa butter'],
    ['abbreviations', ['HFCS'], 'HFCS'],
  ])('%s', (_, names, title) => {
    const result = makeResult({ ingredients: makeIngredients(...names) })

    expect(nameProduct(result)).toBe(title)
  })
})

describe('listSugars', () => {
  test("uses the label's own name and explains it", () => {
    const glucose = makeMatch({
      label_text: 'LIQUID GLUCOSE*',
      sugar: { name: 'glucose syrup', reason: 'A sweet syrup.' },
    })
    const summary = {
      sugars: ['glucose syrup'],
      possible_sugars: [],
      worth_checking: [],
    }

    const [row] = listSugars(makeResult({ summary, matches: [glucose] }))

    expect(row.name).toBe('Liquid glucose')
    expect(row.amount).toBe('Ingredient 3')
    expect(row.text).toBe(
      'Another name for glucose syrup. A sweet syrup. On the label: ingredient 3 of 3.',
    )
  })

  test('says when it is only probably a sugar', () => {
    const typo = makeMatch({ label_text: 'Sugsr', method: 'fuzzy' })
    const summary = {
      sugars: [],
      possible_sugars: ['sugar'],
      worth_checking: [],
    }

    const [row] = listSugars(makeResult({ summary, matches: [typo] }))

    expect(row.name).toBe('Sugar')
    expect(row.text).toContain('We read “Sugsr”, which is probably sugar.')
  })

  test('adds up a sugar that is on the label twice', () => {
    const result = makeResult({
      rating: {
        concern: 'high',
        share: { low: 12, high: 18 },
        is_drink: false,
      },
      matches: [
        makeMatch({ position: 2, share: { low: 10, high: 14 } }),
        makeMatch({
          position: 3,
          inside: 'Chocolate',
          share: { low: 2, high: 4 },
        }),
      ],
    })

    const rows = listSugars(result)

    expect(rows).toHaveLength(1)
    expect(rows[0].amount).toBe('12 to 18%')
    expect(rows[0].text).toContain('ingredients 2 and 3 of 3')
  })

  test('says which brackets a sugar is hidden in', () => {
    const [row] = listSugars(
      makeResult({ matches: [makeMatch({ inside: 'Chocolate' })] }),
    )

    expect(row.text).toContain('ingredient 3 of 3, inside “Chocolate”.')
  })

  test('gives no place when the photo was hard to read', () => {
    const [row] = listSugars(makeResult({ rating: null, warnings: ['Blurry'] }))

    expect(row.amount).toBe('')
    expect(row.text).toBe('Ordinary table sugar.')
  })
})

test('lists what is worth checking without an amount', () => {
  const candied = makeMatch({
    label_text: 'Candied Fruit and Nut',
    method: 'phrase',
    sugar: { name: 'candied fruit', reason: 'Fruit kept in sugar.' },
    share: { low: 0, high: 24 },
    concern: null,
  })
  const summary = {
    sugars: [],
    possible_sugars: [],
    worth_checking: ['candied fruit'],
  }

  const [row] = listWorthChecking(makeResult({ summary, matches: [candied] }))

  expect(row.name).toBe('Candied fruit')
  expect(row.amount).toBe('Ingredient 3')
  expect(row.text).toContain('Found in “Candied Fruit and Nut”.')
})
