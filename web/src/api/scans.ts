export type Ingredient = {
  position: number
  raw: string // The words exactly as we read them on the label.
}

export type SugarMatch = {
  position: number
  sugar: { name: string; reason: string }
}

export type Summary = {
  message: string
  sugars: string[]
  possible_sugars: string[]
}

export type ScanResult = {
  summary: Summary
  matches: SugarMatch[]
  ingredients: Ingredient[]
  warnings: string[]
}

const NO_CONNECTION =
  "We couldn't reach the server. Check your connection and try again."
const UNKNOWN_PROBLEM = 'Something went wrong. Please try again.'

export async function scanPhoto(photo: File): Promise<ScanResult> {
  const body = new FormData()
  body.append('photo', photo)

  const response = await fetch('/api/v1/scans', { method: 'POST', body }).catch(
    () => {
      throw new Error(NO_CONNECTION)
    },
  )
  if (!response.ok) {
    throw new Error(await readErrorMessage(response))
  }
  return response.json()
}

async function readErrorMessage(response: Response): Promise<string> {
  const body = await response.json().catch(() => null)
  return typeof body?.detail === 'string' ? body.detail : UNKNOWN_PROBLEM
}