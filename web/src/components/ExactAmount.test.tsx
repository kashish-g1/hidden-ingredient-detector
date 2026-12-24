import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import ExactAmount from './ExactAmount'

const photo = new File(['a table'], 'table.jpg', { type: 'image/jpeg' })

vi.mock('../photo', () => ({ shrinkPhoto: async (file: File) => file }))

const fakeFetch = vi.fn<typeof fetch>()
vi.stubGlobal('fetch', fakeFetch)

afterEach(cleanup)

async function chooseTable() {
  const picker = screen.getByLabelText('Choose a photo of the table')
  await userEvent.upload(picker, photo)
}

test("shows the API's message, and lets people try again", async () => {
  const detail = "We couldn't find a column for 100 g or 100 ml."
  fakeFetch.mockResolvedValue(Response.json({ detail }, { status: 422 }))
  render(<ExactAmount onNutrition={() => {}} />)

  await chooseTable()

  expect((await screen.findByRole('alert')).textContent).toBe(detail)
  screen.getByRole('heading', { name: 'Please try again' })
  screen.getByLabelText('Choose a photo of the table')
})

test('goes back to the question when a photo is cancelled', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {})) // Never answers.
  render(<ExactAmount onNutrition={() => {}} />)

  await chooseTable()
  screen.getByRole('heading', { name: 'Reading the table' })
  await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

  screen.getByRole('heading', { name: 'How much exactly?' })
})
