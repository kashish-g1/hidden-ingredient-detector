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

test('changes its message when a label takes longer than usual', () => {
  render(<Waiting />)
  expect(screen.getByRole('status').textContent).toBe('A few seconds.')

  act(() => vi.advanceTimersByTime(8000))

  expect(screen.getByRole('status').textContent).toContain('Still reading')
})
