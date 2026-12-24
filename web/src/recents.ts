import type { Claim } from './api/claims'
import type { ScanResult } from './api/scans'

// Add one when RecentScan changes. Results in the old form are then left out.
const KEY = 'recents-2'
const MAX_RECENTS = 20

export type RecentScan = {
  date: string
  result: ScanResult
  claims?: Claim[] // Only if the front of the packet was checked too.
}

/** Read the saved results from this browser, newest first. */
export function loadRecents(): RecentScan[] {
  try {
    const recents = JSON.parse(localStorage.getItem(KEY) ?? '[]')
    return Array.isArray(recents) ? recents : []
  } catch {
    return [] // Some browsers block saved data, and people can edit it.
  }
}

/** Put a result at the top of the list, and give back the new list. */
export function saveRecent(result: ScanResult, claims?: Claim[]): RecentScan[] {
  const label = JSON.stringify(result.ingredients)
  const others = loadRecents().filter(
    (recent) => JSON.stringify(recent.result.ingredients) !== label,
  )
  const newest = { date: new Date().toISOString(), result, claims }
  const recents = [newest, ...others].slice(0, MAX_RECENTS)
  save(recents)
  return recents
}

export function clearRecents(): RecentScan[] {
  save([])
  return []
}

function save(recents: RecentScan[]) {
  try {
    localStorage.setItem(KEY, JSON.stringify(recents))
  } catch {
    // Saving is blocked or full. The list still works until the page is closed.
  }
}

/** Write "Today", "Yesterday", "21 December" or "19 Nov 2025". */
export function describeDay(date: Date, today = new Date()): string {
  const yesterday = new Date(today)
  yesterday.setDate(today.getDate() - 1)
  if (date.toDateString() === today.toDateString()) return 'Today'
  if (date.toDateString() === yesterday.toDateString()) return 'Yesterday'

  const isThisYear = date.getFullYear() === today.getFullYear()
  return date.toLocaleDateString(
    'en-GB',
    isThisYear
      ? { day: 'numeric', month: 'long' }
      : { day: 'numeric', month: 'short', year: 'numeric' },
  )
}
