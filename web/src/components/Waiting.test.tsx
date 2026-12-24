import { act, cleanup, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import Waiting from './Waiting'

beforeEach(() => {
  vi.useFakeTimers()
})

afterEach(() => {
  vi.useRealTimers()
  cleanup()
})

test('explains why the first photo of the day can take longer', () => {
  render(<Waiting />)
  expect(screen.getByRole('status').textContent).toBe('A few seconds.')

  act(() => vi.advanceTimersByTime(8000))

  expect(screen.getByRole('status').textContent).toContain('wake up')
})
