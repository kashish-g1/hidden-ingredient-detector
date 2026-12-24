import type { Claim, Finding } from './api/claims'
import type { Share } from './api/scans'
import {
  capitalise,
  formatPercent,
  formatPlace,
  formatShare,
  joinWords,
  softenCapitals,
  toSmallLetters,
} from './words'

const MAX_NAME = 40 // Longer names are several ingredients that ran together.
const MAX_NAMES = 5
const MAX_SPREAD = 15 // A wider range, such as 0 to 40%, says very little.
const SOME = 0.5 // Below this, "at least" says very little.

/** A number to show large, with a few words above it. */
export type Figure = { label: string; value: string; isHigh?: boolean }

export type ClaimView = {
  figures: Figure[]
  note: string | null // What the figures don't say by themselves.
}

/** Write the words on the front like a normal sentence, in quotation marks. */
export function quoteClaim({ quote }: Claim): string {
  return `“${softenCapitals(quote)}”`
}

/** Say what the ingredient list tells us about a claim. */
export function describeClaim(claim: Claim): ClaimView {
  if (claim.is_left_out) return describeLeftOut(claim)
  if (claim.verdict === 'conflicts') return describeMissing(claim)
  if (claim.is_outweighed && claim.instead) {
    return describeOutweighed(claim, claim.instead)
  }
  return describeAmount(claim)
}

/** Sum up a claim in one line. */
export function describeClaimShortly(claim: Claim): string {
  const { figures, note } = describeClaim(claim)
  return note ?? figures.map(({ label, value }) => `${label} ${value}.`).join(' ')
}

/** For "No palm oil" and the like. */
function describeLeftOut(claim: Claim): ClaimView {
  const { topic, verdict, findings, doubt, share, instead } = claim
  if (verdict === 'fits') {
    const note = instead
      ? `We found no ${topic}. But ${writeInFull(instead)} is a sugar too.`
      : `We found no ${topic} in the list.`
    return { figures: [], note }
  }
  if (verdict === 'unclear') {
    const name = capitalise(writeInFull(findings[0]))
    return { figures: [], note: `The list has “${name}”. ${doubt}` }
  }

  const names = [...new Set(findings.map(writeInFull))]
  const label = names.length > 1 ? 'Together' : names[0]
  const isSurelyMuch = share !== null && share.low >= SOME
  return {
    figures: isSurelyMuch ? [{ ...showLeast(label, share), isHigh: true }] : [],
    note: `But the list has ${joinWords(shorten(names))}.`,
  }
}

/** For food that the front shows off, but that the list doesn't have. */
function describeMissing({ topic, findings }: Claim): ClaimView {
  const note =
    findings.length > 0
      ? `But the list only has ${writeInFull(findings[0])}.`
      : `But we couldn't find ${topic} in the list.`
  return { figures: [], note }
}

/** For food that the front shows off, when there is more of something else. */
function describeOutweighed(claim: Claim, instead: Finding): ClaimView {
  const { share, findings } = claim
  const name = nameFood(claim)
  const other = writeName(instead)

  if (share && instead.share && share.high <= instead.share.low) {
    const most = showMost(name, share)
    const least = showLeast(other, instead.share)
    return { figures: [most, { ...least, isHigh: true }], note: null }
  }
  return {
    figures: [
      showPlace(name, findings[0]),
      { ...showPlace(other, instead), isHigh: true },
    ],
    note: `The list goes from most to least, so there is more ${other} than ${name}.`,
  }
}

/** For food that the front shows off, when nothing outweighs it. */
function describeAmount(claim: Claim): ClaimView {
  const { share, findings } = claim
  const name = nameFood(claim)

  if (!share || share.high - share.low > MAX_SPREAD) {
    return {
      figures: [showPlace(name, findings[0])],
      note: "The label doesn't say how much.",
    }
  }
  const figure =
    share.low < SOME
      ? showMost(name, share)
      : { label: capitalise(name), value: formatShare(share) }
  return { figures: [figure], note: null }
}

function showMost(name: string, { low, high }: Share): Figure {
  const label = capitalise(low === high ? name : `${name}, at most`)
  return { label, value: formatPercent(high) }
}

function showLeast(name: string, { low, high }: Share): Figure {
  const label = capitalise(low === high ? name : `${name}, at least`)
  return { label, value: formatPercent(low) }
}

function showPlace(name: string, { position }: Finding): Figure {
  const label = capitalise(`${name}, place in the list`)
  return { label, value: formatPlace(position) }
}

/** Use the label's own words, such as "mango pulp", if there is only one. */
function nameFood({ topic, findings }: Claim): string {
  return findings.length === 1 ? writeName(findings[0]) : topic
}

function writeName({ name }: Finding): string {
  // A line should never end between INS and its number.
  const text = toSmallLetters(name).replaceAll('INS ', 'INS\u00A0')
  return text.length > MAX_NAME ? `${text.slice(0, MAX_NAME).trim()}…` : text
}

/** Say where it is too, as in "vegetable oil (palm)". */
function writeInFull({ inside, ...finding }: Finding): string {
  const name = inside ? `${inside} (${finding.name})` : finding.name
  return writeName({ ...finding, inside, name })
}

/** Name only the first few of a long list. */
function shorten(names: string[]): string[] {
  const rest = names.length - MAX_NAMES
  return rest > 1 ? [...names.slice(0, MAX_NAMES), `${rest} more`] : names
}
