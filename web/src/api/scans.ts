import { postForm } from './request'

export type Concern = 'low' | 'medium' | 'high'

/** The least and the most there can be of something, in percent. */
export type Share = { low: number; high: number }

export type Ingredient = {
  name: string
  percent: number | null
  children: Ingredient[]
}

export type SugarMatch = {
  label_text: string // The words on the label.
  position: number
  inside: string | null
  method: 'exact' | 'phrase' | 'fuzzy' | 'ending'
  sugar: { name: string; reason: string }
  share: Share | null
  concern: Concern | null
}

export type Summary = {
  sugars: string[]
  possible_sugars: string[]
  worth_checking: string[]
}

export type Rating = {
  concern: Concern
  share: Share | null
  is_drink: boolean
}

/** What the nutrition table says about sugar, in grams. */
export type Nutrition = {
  total_sugars: number
  added_sugars: number | null
  unit: 'g' | 'ml' // The numbers are for 100 of these.
  concern: Concern
}

export type Allergen = {
  name: string
  found_in: string[] // Ingredients. Empty if only the packet's warning names it.
}

export type Allergens = { contains: Allergen[]; may_contain: Allergen[] }

export type ScanResult = {
  summary: Summary
  rating: Rating | null
  matches: SugarMatch[]
  ingredients: Ingredient[]
  nutrition?: Nutrition | null // Results from before we read tables have none.
  allergens: Allergens
  text: string // The ingredient list as we read it.
  warnings: string[]
}

/** Find the sugars in a photo of the ingredient list. */
export function scanPhoto(
  photo: File,
  signal: AbortSignal,
): Promise<ScanResult> {
  return postForm('/api/v1/scans', { photo }, signal)
}
