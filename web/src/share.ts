import type { Claim } from './api/claims'
import type { ScanResult } from './api/scans'
import { describeClaimShortly, quoteClaim } from './claim'
import { describeResult, listSugars, nameProduct } from './result'
import { capitalise, countOf, joinWords } from './words'

export type Shared = 'sent' | 'copied' | 'cancelled'

/** Write a result as a message that makes sense without the app. */
export function writeMessage(result: ScanResult, claims: Claim[] = []): string {
  const { tone, heading, detail } = describeResult(result)
  const names = listSugars(result).map(({ name }) => name)
  const conflicts = claims.filter(({ verdict }) => verdict === 'conflicts')

  return [
    `${nameProduct(result)}: ${heading.toLowerCase()}.`,
    tone !== 'unclear' && detail,
    names.length > 0 &&
      `${capitalise(countOf(names.length, 'name'))} for sugar: ${joinWords(names)}.`,
    ...conflicts.map(
      (claim) => `The front says ${quoteClaim(claim)}. ${describeClaimShortly(claim)}`,
    ),
  ]
    .filter(Boolean)
    .join('\n')
}

/** Browsers only share or copy on a page with a secure (https) address. */
export function canShare(): boolean {
  return 'share' in navigator || 'clipboard' in navigator
}

/** Open the phone's own share menu, or copy the message without one. */
export async function share(text: string): Promise<Shared> {
  const url = new URL('.', location.href).href
  if ('share' in navigator) {
    try {
      await navigator.share({ text, url })
      return 'sent'
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        return 'cancelled'
      }
    }
  }
  await navigator.clipboard.writeText(`${text}\n${url}`)
  return 'copied'
}
