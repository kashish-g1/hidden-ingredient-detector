import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import { wakeServer } from './health'

const fetchMock = vi.fn<typeof fetch>()

beforeEach(() => {
  vi.stubGlobal('fetch', fetchMock)
  fetchMock.mockReset().mockResolvedValue(Response.json({ status: 'ok' }))
})

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

test('calls the server, so that it is awake when a photo comes', () => {
  wakeServer()

  expect(fetchMock).toHaveBeenCalledExactlyOnceWith('/api/v1/health')
})

test('lets the server sleep while nobody looks at the page', () => {
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)

  wakeServer()

  expect(fetchMock).not.toHaveBeenCalled()
})

test('stays quiet without a connection', async () => {
  fetchMock.mockRejectedValue(new TypeError('Failed to fetch'))

  expect(wakeServer).not.toThrow()
  await Promise.resolve() // Vitest reports an error that nobody caught.
})
