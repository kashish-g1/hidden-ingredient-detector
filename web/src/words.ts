import type { Share } from './api/scans'

const MAX_NAMES = 5
const NUMBERS = 'no one two three four five six seven eight nine ten'.split(' ')

const ordinals = new Intl.PluralRules('en', { type: 'ordinal' })
const SUFFIXES: Record<string, string> = { one: 'st', two: 'nd', few: 'rd' }

/** Write "one sugar", "five sugars" or "12 sugars". */
export function countOf(count: number, noun: string): string {
  return `${NUMBERS[count] ?? count} ${noun}${count === 1 ? '' : 's'}`
}

/** Write "1st", "2nd", "3rd" or "11th". */
export function formatPlace(position: number): string {
  return `${position}${SUFFIXES[ordinals.select(position)] ?? 'th'}`
}

export function formatPercent(value: number, decimals = 1): string {
  return `${Number(value.toFixed(decimals))}%`
}

export function formatShare({ low, high }: Share, decimals = 1): string {
  const [least, most] = [low, high].map((value) => formatPercent(value, decimals))
  return least === most ? least : `${least.slice(0, -1)} to ${most}`
}

export function joinWords(words: string[]): string {
  if (words.length < 2) return words.join('')
  return `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`
}

export function capitalise(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Turn "CANE SUGAR" into "Cane sugar", and leave other text as it is. */
export function softenCapitals(text: string): string {
  const capitals = text.match(/\p{Lu}/gu)?.length ?? 0
  const smallLetters = text.match(/\p{Ll}/gu)?.length ?? 0
  return capitalise(capitals > smallLetters ? toSmallLetters(text) : text)
}

/** Turn "Cane Sugar" into "cane sugar", but keep short forms such as HFCS. */
export function toSmallLetters(text: string): string {
  return text.replace(/\p{L}+/gu, (word) => {
    const isShortForm = word === 'INS' || !/[aeiouy]/i.test(word)
    return isShortForm ? word : word.toLowerCase()
  })
}

/** Write an ingredient as it goes in the middle of a sentence. */
export function quoteName(name: string): string {
  // A line should never end between INS and its number.
  return toSmallLetters(name).replaceAll('INS ', 'INS\u00A0')
}

/** A line should never end between a number and its unit. */
export function bindUnits(text: string): string {
  return text.replace(/(\d) (g|ml)\b/g, '$1\u00A0$2')
}

export function cutShort(text: string, maxLength: number): string {
  return text.length > maxLength ? `${text.slice(0, maxLength).trim()}…` : text
}

/** Name only the first few of a long list, as in "salt, sugar and 4 more". */
export function joinNames(names: string[]): string {
  const rest = names.length - MAX_NAMES
  return joinWords(
    rest > 1 ? [...names.slice(0, MAX_NAMES), `${rest} more`] : names,
  )
}
