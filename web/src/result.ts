import type {
  Concern,
  Nutrition,
  ScanResult,
  Share,
  SugarMatch,
} from './api/scans'
import {
  capitalise,
  countOf,
  formatShare,
  joinWords,
  softenCapitals,
} from './words'

const GRAMS_PER_CUBE = 4
const MAX_CUBES = 25 // That is 100 g of sugar in every 100 g.
const SUGAR_FREE = 0.5 // India lets a packet say so up to this many grams.
const MAX_QUOTE = 40 // Longer names are several ingredients that ran together.
const MAX_TITLE = 34 // Longer titles don't fit on one line of a phone.

const HEADINGS: Record<Concern, string> = {
  high: 'High in sugar',
  medium: 'Medium in sugar',
  low: 'Low in sugar',
}
const PLACES: Record<Concern, string> = {
  high: 'near the top of the list',
  medium: 'in the first half of the list',
  low: 'near the end of the list',
}

export type Verdict = {
  tone: Concern | 'none' | 'unclear'
  heading: string
  detail: string
  cubes: number
}

/** One sugar on the label, with what we can say about it. */
export type SugarRow = {
  name: string
  amount: string
  share: Share | null
  concern: Concern | null
  text: string
}

/** Sum up a result in one heading and one sentence. */
export function describeResult(result: ScanResult): Verdict {
  const { nutrition, rating, summary, warnings, ingredients } = result
  const found = countSugars(result)
  if (nutrition) return describeNutrition(nutrition, result)

  if (warnings.length > 0) {
    const heading =
      found > 0 ? `At least ${countOf(found, 'sugar')}` : "We can't be sure"
    return { tone: 'unclear', heading, detail: warnings.join(' '), cubes: 1 }
  }

  if (rating) {
    const cubes = countCubes(rating.share)
    const place = PLACES[rating.concern]
    return {
      tone: rating.concern,
      heading: HEADINGS[rating.concern],
      detail: cubes
        ? `${cubes.text} in every 100 ${rating.is_drink ? 'ml' : 'g'}.`
        : `The packet doesn't say how much, but sugar is ${place}.`,
      cubes: cubes?.count ?? 1,
    }
  }

  if (summary.worth_checking.length > 0) {
    return {
      tone: 'unclear',
      heading: 'No sugar by name',
      detail: `Worth checking: ${joinWords(summary.worth_checking)}.`,
      cubes: 1,
    }
  }

  const count = countOf(ingredients.length, 'ingredient')
  return {
    tone: 'none',
    heading: 'No sugar found',
    detail: `We checked ${count}, and found no sugar that we know.`,
    cubes: 0,
  }
}

/** The table has the exact amount, also of sugar that the list has no name for. */
function describeNutrition(nutrition: Nutrition, result: ScanResult): Verdict {
  const { total_sugars, unit, concern } = nutrition
  const added = nutrition.added_sugars ?? 0
  const { worth_checking } = result.summary
  const isClear = result.warnings.length === 0
  const hasNoName = isClear && countSugars(result) === 0
  const amount = `${total_sugars} g in every 100 ${unit}`

  if (hasNoName && total_sugars <= SUGAR_FREE) {
    return {
      tone: 'none',
      heading: 'No sugar found',
      detail: `The nutrition table says ${amount}.`,
      cubes: 0,
    }
  }

  const cubes = countExactCubes(nutrition)
  const size = cubes && `That's ${cubes.text.toLowerCase()}.`
  const verdict = { tone: concern, cubes: cubes?.count ?? 0 }
  if (hasNoName && added <= SUGAR_FREE) {
    const source = worth_checking.length > 0 ? worth_checking : ['milk', 'fruit']
    return {
      ...verdict,
      heading: 'No added sugar',
      detail: `It still has ${total_sugars} g of sugar in every 100 ${unit}, from ingredients like ${joinWords(source)}. ${size}`,
    }
  }

  const sentences = [
    added > 0 ? `${amount}, and ${added} g of that was added.` : `${amount}.`,
    size,
    hasNoName && "We don't know which ingredient it is.",
    ...result.warnings,
  ]
  return {
    ...verdict,
    heading: HEADINGS[concern],
    detail: sentences.filter(Boolean).join(' '),
  }
}

/** Write how many grams of sugar there are in every 100, or null if we can't. */
export function formatGrams({ nutrition, rating }: ScanResult): string | null {
  if (nutrition) return `${nutrition.total_sugars} g`
  const share = rating?.share
  return share && countCubes(share)
    ? formatShare(share, 0).replace('%', ' g')
    : null
}

/** Whether the amounts are for 100 ml instead of 100 g. */
export function isDrink({ nutrition, rating }: ScanResult): boolean {
  return nutrition ? nutrition.unit === 'ml' : (rating?.is_drink ?? false)
}

function countSugars({ summary }: ScanResult): number {
  return summary.sugars.length + summary.possible_sugars.length
}

/** Turn the amount in the nutrition table into sugar cubes. */
export function countExactCubes({ total_sugars }: Nutrition) {
  if (total_sugars <= SUGAR_FREE) return null
  return countCubes({ low: total_sugars, high: total_sugars })
}

/** Turn a share into sugar cubes, or null if the range is too wide to help. */
export function countCubes(
  share: Share | null | undefined,
): { count: number; text: string; short: string } | null {
  if (!share) return null
  const least = share.low / GRAMS_PER_CUBE
  const most = share.high / GRAMS_PER_CUBE
  const isWide = most - least > 2
  if (isWide && most > 4 * least) return null

  const middle = Math.round((least + most) / 2)
  const count = Math.min(Math.max(middle, 1), MAX_CUBES)
  if (most < 1) {
    return { count, text: 'Less than one sugar cube', short: 'Under 1 cube' }
  }
  if (isWide) {
    const [low, high] = [Math.round(least), Math.round(most)]
    const text = `Between ${low} and ${high} sugar cubes`
    return { count, text, short: `${low} to ${high} cubes` }
  }
  return {
    count,
    text: `About ${countOf(count, 'sugar cube')}`,
    short: `${count} ${count === 1 ? 'cube' : 'cubes'}`,
  }
}

/** Call a product by its first ingredients, because we don't know its name. */
export function nameProduct({ ingredients }: ScanResult): string {
  const names = ingredients.slice(0, 3).map(({ name }) => name)
  while (names.length > 1 && names.join(', ').length > MAX_TITLE) names.pop()
  return softenCapitals(names.join(', '))
}

/** Sum up a result in a few words, for a list. */
export function describeShortly(result: ScanResult): {
  cubes: number
  text: string
} {
  const { nutrition, rating } = result
  const cubes = nutrition
    ? countExactCubes(nutrition)
    : countCubes(rating?.share)
  if (cubes) return { cubes: cubes.count, text: cubes.short }
  if (nutrition || !rating) {
    return { cubes: 0, text: describeResult(result).heading }
  }

  const count = countSugars(result)
  const sugars = count === 1 ? '1 sugar' : `${count} sugars`
  return { cubes: 0, text: `${sugars}, amount not printed` }
}

/** List every name for sugar on the label once, in label order. */
export function listSugars(result: ScanResult): SugarRow[] {
  const { sugars, possible_sugars } = result.summary
  const hasAmounts = countCubes(result.rating?.share) !== null
  return groupByName(result, [...sugars, ...possible_sugars]).map(
    ([name, matches]) =>
      makeRow(name, matches, result, hasAmounts ? addShares(matches) : null),
  )
}

/** List what often has sugar in it. We can't tell how much, so it's not counted. */
export function listWorthChecking(result: ScanResult): SugarRow[] {
  return groupByName(result, result.summary.worth_checking).map(
    ([name, matches]) => makeRow(name, matches, result, null),
  )
}

/** The ingredients that are a sugar, by the exact words on the label. */
export function listSugarNames(result: ScanResult): Set<string> {
  const { sugars, possible_sugars } = result.summary
  const names = [...sugars, ...possible_sugars]
  return new Set(
    result.matches
      .filter(({ sugar }) => names.includes(sugar.name))
      .map(({ label_text }) => label_text)
      .filter((name) => name.length <= MAX_QUOTE),
  )
}

function groupByName(
  result: ScanResult,
  sugars: string[],
): [string, SugarMatch[]][] {
  const groups = new Map<string, SugarMatch[]>()
  for (const match of result.matches) {
    if (!sugars.includes(match.sugar.name)) continue
    const name = chooseName(match)
    groups.set(name, [...(groups.get(name) ?? []), match])
  }
  return [...groups]
}

function makeRow(
  name: string,
  matches: SugarMatch[],
  result: ScanResult,
  share: Share | null,
): SugarRow {
  const [first] = matches
  // A photo that was hard to read can have the wrong number of ingredients.
  const isClear = result.warnings.length === 0
  const place = isClear ? `Ingredient ${first.position}` : ''
  const sentences = [
    explainName(name, first),
    first.sugar.reason,
    isClear && describePlace(matches, result.ingredients.length),
  ]
  return {
    name,
    amount: share ? formatShare(share) : place,
    share,
    concern: first.concern,
    text: sentences.filter(Boolean).join(' '),
  }
}

/** Use the label's own words, if the whole name is a sugar. */
function chooseName({ label_text, method, sugar }: SugarMatch): string {
  const words = label_text.replace(/[^\p{L}\p{N})]+$/u, '')
  if (method !== 'exact' || !words) return capitalise(sugar.name)
  return softenCapitals(words)
}

function explainName(name: string, match: SugarMatch): string {
  const { label_text, method, sugar } = match
  if (method === 'exact') {
    const isSame = name.toLowerCase() === sugar.name.toLowerCase()
    return isSame ? '' : `Another name for ${sugar.name}.`
  }
  if (label_text.length > MAX_QUOTE) return ''
  return method === 'fuzzy'
    ? `We read “${label_text}”, which is probably ${sugar.name}.`
    : `Found in “${label_text}”.`
}

function describePlace(matches: SugarMatch[], count: number): string {
  const positions = [...new Set(matches.map(({ position }) => position))]
  const noun = positions.length === 1 ? 'ingredient' : 'ingredients'
  const place = `On the label: ${noun} ${joinWords(positions.map(String))} of ${count}`
  const { inside } = matches[0]
  return positions.length === 1 && inside && inside.length <= MAX_QUOTE
    ? `${place}, inside “${inside}”.`
    : `${place}.`
}

function addShares(matches: SugarMatch[]): Share | null {
  const total = { low: 0, high: 0 }
  for (const { share } of matches) {
    if (!share) return null
    total.low += share.low
    total.high += share.high
  }
  return total
}
