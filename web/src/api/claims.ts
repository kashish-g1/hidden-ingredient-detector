import { postForm } from './request'
import type { Share } from './scans'

const MAX_TEXT = 5000 // The API refuses longer lists.

/** Something in the ingredient list that a claim is about. */
export type Finding = {
  name: string
  position: number
  inside: string | null
  share: Share | null
}

export type Claim = {
  topic: string // Such as "honey" or "palm oil".
  quote: string // The words on the front.
  is_left_out: boolean // "No palm oil" instead of "Real honey".
  verdict: 'conflicts' | 'unclear' | 'fits'
  findings: Finding[]
  doubt: string | null
  share: Share | null // Of all the findings together.
  instead: Finding | null // What is often used in its place.
  is_outweighed: boolean // Whether there is more of that instead.
  rule: { text: string; source: string } | null
}

/** Compare a photo of the front with an ingredient list we read before. */
export async function checkClaims(
  photo: File,
  ingredients: string,
  signal: AbortSignal,
): Promise<Claim[]> {
  const fields = { photo, ingredients: ingredients.slice(0, MAX_TEXT) }
  const { claims } = await postForm<{ claims: Claim[] }>(
    '/api/v1/claims',
    fields,
    signal,
  )
  return claims
}
