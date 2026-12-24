import { afterEach, describe, expect, test, vi } from 'vitest'
import type { Claim } from './api/claims'
import type { ScanResult } from './api/scans'
import { canShare, share, writeMessage } from './share'

afterEach(() => vi.unstubAllGlobals())

const result: ScanResult = {
  summary: { sugars: ['sugar', 'honey'], possible_sugars: [], worth_checking: [] },
  rating: { concern: 'high', share: { low: 18, high: 22 }, is_drink: false },
  matches: ['Sugar', 'Honey'].map((label_text, index) => ({
    label_text,
    position: index + 2,
    inside: null,
    method: 'exact',
    sugar: { name: label_text.toLowerCase(), reason: 'A test reason.' },
    share: null,
    concern: 'high',
  })),
  ingredients: ['Rolled Oats', 'Sugar', 'Honey'].map((name) => ({
    name,
    percent: null,
    children: [],
  })),
  allergens: { contains: [], may_contain: [] },
  text: 'A test list.',
  warnings: [],
}

function makeClaim(changes: Partial<Claim>): Claim {
  return {
    quote: 'NO MAIDA',
    topic: 'maida',
    is_left_out: true,
    verdict: 'conflicts',
    findings: [
      { name: 'Refined Wheat Flour', position: 1, inside: null, share: null },
    ],
    doubt: null,
    share: null,
    instead: null,
    is_outweighed: false,
    rule: null,
    ...changes,
  }
}

describe('writeMessage', () => {
  test('makes sense without the app', () => {
    expect(writeMessage(result)).toBe(
      'Rolled Oats, Sugar, Honey: high in sugar.\n' +
        'About five sugar cubes in every 100 g.\n' +
        'Two names for sugar: Sugar and Honey.',
    )
  })

  test('adds only the claims that the list goes against', () => {
    const claims = [
      makeClaim({}),
      makeClaim({ quote: 'Palm oil free', topic: 'palm oil', verdict: 'fits' }),
    ]

    const lines = writeMessage(result, claims).split('\n')

    expect(lines.slice(3)).toEqual([
      'The front says “No maida”. But the list has refined wheat flour.',
    ])
  })

  test('leaves out advice about taking a better photo', () => {
    const blurry = { ...result, rating: null, warnings: ['Try a closer photo.'] }

    expect(writeMessage(blurry)).toBe(
      'Rolled Oats, Sugar, Honey: at least two sugars.\n' +
        'Two names for sugar: Sugar and Honey.',
    )
  })
})

describe('share', () => {
  const openMenu = vi.fn<(data: ShareData) => Promise<void>>()
  const writeText = vi.fn(async () => {})

  afterEach(() => {
    openMenu.mockReset()
    writeText.mockClear()
  })

  test("opens the phone's own menu", async () => {
    vi.stubGlobal('navigator', { share: openMenu, clipboard: { writeText } })

    expect(await share('Hello')).toBe('sent')
    expect(openMenu).toHaveBeenCalledWith({
      text: 'Hello',
      url: `${location.origin}/`,
    })
    expect(writeText).not.toHaveBeenCalled()
  })

  test('sends the address of the app, also when it is in a folder', async () => {
    history.replaceState(null, '', '/detector/?from=mail#top')
    vi.stubGlobal('navigator', { clipboard: { writeText } })

    await share('Hello')

    expect(writeText).toHaveBeenCalledWith(`Hello\n${location.origin}/detector/`)
    history.replaceState(null, '', '/')
  })

  test('does nothing when the menu is closed again', async () => {
    openMenu.mockRejectedValue(new DOMException('Closed', 'AbortError'))
    vi.stubGlobal('navigator', { share: openMenu, clipboard: { writeText } })

    expect(await share('Hello')).toBe('cancelled')
    expect(writeText).not.toHaveBeenCalled()
  })

  test('copies the message when there is no menu, or it fails', async () => {
    vi.stubGlobal('navigator', { clipboard: { writeText } })
    expect(await share('Hello')).toBe('copied')

    openMenu.mockRejectedValue(new DOMException('No', 'NotAllowedError'))
    vi.stubGlobal('navigator', { share: openMenu, clipboard: { writeText } })
    expect(await share('Hello')).toBe('copied')

    expect(writeText).toHaveBeenCalledTimes(2)
    expect(writeText).toHaveBeenCalledWith(`Hello\n${location.origin}/`)
  })

  test('is not possible on a page without a secure address', () => {
    vi.stubGlobal('navigator', {})

    expect(canShare()).toBe(false)
  })
})
