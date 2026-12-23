import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import App from './App'

const photo = new File(['a label'], 'label.jpg', { type: 'image/jpeg' })

// Stands in for the real API, so the tests never need it to be running.
const fakeFetch = vi.fn<typeof fetch>()
vi.stubGlobal('fetch', fakeFetch)

// The pretend browser can't show photos, so it gets a pretend address.
URL.createObjectURL = () => 'blob:label'
URL.revokeObjectURL = () => {}

afterEach(cleanup)

async function choosePhoto() {
  render(<App />)
  await userEvent.upload(screen.getByLabelText('Choose a photo'), photo)
}

test('sends the photo to the API', async () => {
  fakeFetch.mockResolvedValue(
    Response.json({ summary: { message: 'No sugars found.' }, warnings: [] }),
  )

  await choosePhoto()

  const [address, options] = fakeFetch.mock.calls[0]
  const body = options?.body as FormData
  expect(address).toBe('/api/v1/scans')
  expect(options?.method).toBe('POST')
  expect(body.get('photo')).toBe(photo)
})

test('shows the photo, the answer and any warnings', async () => {
  fakeFetch.mockResolvedValue(
    Response.json({
      summary: { message: '2 different sugars found.' },
      warnings: ['Some of the ingredient list was hard to read.'],
    }),
  )

  await choosePhoto()

  await screen.findByText('2 different sugars found.')
  screen.getByText('Some of the ingredient list was hard to read.')
  screen.getByAltText('The label you chose')
})

test('blocks a second photo while the first is being read', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {})) // An answer that never comes.

  await choosePhoto()

  const picker = screen.getByLabelText<HTMLInputElement>('Reading the label…')
  expect(picker.disabled).toBe(true)
})

test("shows the API's own message when it refuses a photo", async () => {
  fakeFetch.mockResolvedValue(
    Response.json({ detail: 'This photo is too small.' }, { status: 422 }),
  )

  await choosePhoto()

  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toBe('This photo is too small.')
})

test('shows a general message when the server breaks', async () => {
  fakeFetch.mockResolvedValue(new Response('Server error', { status: 500 }))

  await choosePhoto()

  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toBe('Something went wrong. Please try again.')
})

test("says so when the server can't be reached", async () => {
  fakeFetch.mockRejectedValue(new TypeError('Failed to fetch'))

  await choosePhoto()

  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toContain("We couldn't reach the server")
})