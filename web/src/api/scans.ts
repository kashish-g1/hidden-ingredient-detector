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

export type ScanResult = {
  summary: Summary
  rating: Rating | null
  matches: SugarMatch[]
  ingredients: Ingredient[]
  warnings: string[]
}

const NO_CONNECTION =
  "We couldn't reach the server. Are you connected to the internet?"
const UNKNOWN_PROBLEM = 'Something went wrong on our side.'

/** Send a photo to the API. Aborting the signal cancels the request. */
export async function scanPhoto(
  photo: File,
  signal: AbortSignal,
): Promise<ScanResult> {
  const body = new FormData()
  body.append('photo', photo)

  const response = await fetch('/api/v1/scans', {
    method: 'POST',
    body,
    signal,
  }).catch(() => {
    throw new Error(NO_CONNECTION)
  })
  if (!response.ok) {
    throw new Error(await readErrorMessage(response))
  }
  return response.json()
}

async function readErrorMessage(response: Response): Promise<string> {
  const body = await response.json().catch(() => null)
  return typeof body?.detail === 'string' ? body.detail : UNKNOWN_PROBLEM
}
