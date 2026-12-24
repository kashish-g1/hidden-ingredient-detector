import type { Allergen, Allergens, ScanResult } from './api/scans'
import { capitalise, cutShort, joinNames, joinWords, quoteName } from './words'

const MAX_PLACE = 90 // Longer names are several ingredients that ran together.

/** One allergen, with the ingredients that we saw it in. */
export type AllergenRow = { name: string; places: string }

/** Write "Contains gluten and almonds. May contain soy." */
export function describeAllergens({ allergens, warnings }: ScanResult): string {
  const isClear = warnings.length === 0
  const sentences = [
    writeSentence('Contains', allergens.contains),
    writeSentence('May contain', allergens.may_contain),
  ].filter(Boolean)

  if (sentences.length === 0) {
    return isClear
      ? "None that we know by name. That doesn't mean there are none."
      : "We can't be sure from this photo."
  }
  return [...sentences, !isClear && 'There can be more.']
    .filter(Boolean)
    .join(' ')
}

function writeSentence(start: string, allergens: Allergen[]): string {
  const names = joinWords(allergens.map(({ name }) => name))
  return names && `${start} ${names}.`
}

/** List every allergen, with the ones we are sure about first. */
export function listAllergens(allergens: Allergens): AllergenRow[] {
  return [...allergens.contains, ...allergens.may_contain].map(
    ({ name, found_in }) => ({
      name: capitalise(name),
      places:
        found_in.length > 0
          ? capitalise(joinNames(found_in.map(writePlace)))
          : "The packet's own warning",
    }),
  )
}

function writePlace(name: string): string {
  return cutShort(quoteName(name), MAX_PLACE)
}
