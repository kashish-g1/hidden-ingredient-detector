import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { ScanResult } from './api/scans'
import App from './App'
import { loadRecents, saveRecent } from './recents'

const photo = new File(['a label'], 'label.jpg', { type: 'image/jpeg' })
const smallPhoto = new File(['small'], 'label.jpg', { type: 'image/jpeg' })

// The pretend browser can't resize photos. photo.test.ts tests that part.
vi.mock('./photo', () => ({
  shrinkPhoto: async (file: File) => (file === photo ? smallPhoto : file),
}))

const claim = {
  topic: 'maida',
  quote: 'No maida',
  is_left_out: true,
  verdict: 'fits',
  findings: [],
}

const result: ScanResult = {
  summary: { sugars: ['honey'], possible_sugars: [], worth_checking: [] },
  rating: { concern: 'high', share: null, is_drink: false },
  matches: [
    {
      label_text: 'Honey',
      position: 2,
      inside: null,
      method: 'exact',
      sugar: { name: 'honey', reason: 'Mostly fructose.' },
      share: null,
      concern: 'high',
    },
  ],
  ingredients: [
    { name: 'Oats', percent: null, children: [] },
    { name: 'Honey', percent: null, children: [] },
  ],
  allergens: { contains: [], may_contain: [] },
  text: 'A test list.',
  warnings: [],
}

// Stands in for the real API, so the tests never need it to be running.
const fakeFetch = vi.fn<typeof fetch>()
vi.stubGlobal('fetch', fakeFetch)

// The pretend browser can't show photos, so it gets a pretend address.
URL.createObjectURL = () => 'blob:label'
URL.revokeObjectURL = () => {}

// It can't scroll either.
window.scrollTo = () => {}

afterEach(() => {
  cleanup()
  localStorage.clear()
})

async function choosePhoto() {
  render(<App />)
  await uploadPhoto()
}

async function uploadPhoto() {
  const picker = screen.getByLabelText('Choose a photo of the label')
  await userEvent.upload(picker, photo)
}

test('offers the camera and the photo library', () => {
  render(<App />)

  const camera = screen.getByLabelText('Photograph the label')
  const library = screen.getByLabelText('Choose from my photos')
  expect(camera.getAttribute('capture')).toBe('environment')
  expect(library.hasAttribute('capture')).toBe(false)
})

test('sends the smaller photo to the API', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))

  await choosePhoto()

  const [address, options] = fakeFetch.mock.calls[0]
  const body = options?.body as FormData
  expect(address).toBe('/api/v1/scans')
  expect(options?.method).toBe('POST')
  expect(body.get('photo')).toBe(smallPhoto)
})

test('shows the answer and the photo', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))

  await choosePhoto()

  await screen.findByRole('heading', { name: 'High in sugar' })
  screen.getByAltText('The label you chose')
})

test('hides the buttons while a photo is being read', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {})) // An answer that never comes.

  await choosePhoto()

  screen.getByRole('heading', { name: 'Reading the label' })
  expect(screen.queryByLabelText('Choose a photo of the label')).toBeNull()
})

test('stops the request when someone cancels', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {}))

  await choosePhoto()
  await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

  screen.getByRole('heading', { name: 'How much sugar is in it?' })
  const options = fakeFetch.mock.lastCall?.[1]
  expect(options?.signal?.aborted).toBe(true)
})

test('reads a photo that is dropped on the page', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))
  render(<App />)

  fireEvent.drop(screen.getByRole('main'), { dataTransfer: { files: [photo] } })

  await screen.findByRole('heading', { name: 'High in sugar' })
})

test('has an example packet for people without one', async () => {
  fakeFetch
    .mockResolvedValueOnce(new Response('the back of the packet'))
    .mockResolvedValueOnce(Response.json(result))
    .mockResolvedValueOnce(new Response('the front of the packet'))
    .mockResolvedValueOnce(Response.json({ claims: [claim] }))
  render(<App />)

  await userEvent.click(screen.getByRole('button', { name: 'Example' }))
  await screen.findByRole('heading', { name: 'High in sugar' })
  await userEvent.click(screen.getByText('Use the example’s front'))
  await screen.findByRole('heading', { name: '“No maida”' })

  expect(fakeFetch.mock.calls.slice(-4).map(([address]) => address)).toEqual([
    expect.stringContaining('example-label'),
    '/api/v1/scans',
    expect.stringContaining('example-front'),
    '/api/v1/claims',
  ])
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
  expect(alert.textContent).toBe('Something went wrong on our side.')
})

test("says so when the server can't be reached", async () => {
  fakeFetch.mockRejectedValue(new TypeError('Failed to fetch'))

  await choosePhoto()

  const alert = await screen.findByRole('alert')
  expect(alert.textContent).toContain("We couldn't reach the server")
})

test('lets people try again after a problem', async () => {
  fakeFetch.mockRejectedValueOnce(new TypeError('Failed to fetch'))
  fakeFetch.mockResolvedValueOnce(Response.json(result))

  await choosePhoto()
  await screen.findByRole('heading', { name: 'Please try again' })
  await uploadPhoto()

  await screen.findByRole('heading', { name: 'High in sugar' })
})

test('goes back to the start to check another label', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))

  await choosePhoto()
  await userEvent.click(await screen.findByText('Check another label'))

  await screen.findByRole('heading', { name: 'How much sugar is in it?' })
})

test("the browser's Back button goes back to the start too", async () => {
  fakeFetch.mockResolvedValue(Response.json(result))
  await choosePhoto()
  await screen.findByRole('heading', { name: 'High in sugar' })

  history.back()

  await screen.findByRole('heading', { name: 'How much sugar is in it?' })
})

test('remembers the labels that were checked', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))
  await choosePhoto()
  await userEvent.click(await screen.findByText('Check another label'))

  await userEvent.click(await screen.findByRole('button', { name: /^Oats, Honey/ }))

  screen.getByRole('heading', { name: 'High in sugar' })
  expect(screen.queryByAltText('The label you chose')).toBeNull()
})

test('still remembers them after the page is closed', async () => {
  fakeFetch.mockResolvedValue(Response.json(result))
  await choosePhoto()
  await screen.findByRole('heading', { name: 'High in sugar' })
  cleanup()

  render(<App />)

  screen.getByRole('heading', { name: 'Recents' })
  screen.getByRole('button', { name: /^Oats, Honey.*Today$/ })
})

test('asks once more before it clears the list', async () => {
  saveRecent(result)
  render(<App />)

  await userEvent.click(screen.getByRole('button', { name: 'Clear all' }))
  screen.getByRole('button', { name: /^Oats, Honey/ })
  await userEvent.click(screen.getByRole('button', { name: 'Confirm' }))

  expect(screen.queryByRole('heading', { name: 'Recents' })).toBeNull()
  expect(loadRecents()).toEqual([])
})

test('remembers the claims of the front too', async () => {
  saveRecent(result)
  fakeFetch.mockResolvedValue(Response.json({ claims: [claim] }))
  render(<App />)

  await userEvent.click(screen.getByRole('button', { name: /^Oats, Honey/ }))
  await userEvent.upload(
    screen.getByLabelText('Choose a photo of the front'),
    photo,
  )
  await screen.findByRole('heading', { name: '“No maida”' })
  history.back()
  await userEvent.click(await screen.findByRole('button', { name: /^Oats, Honey/ }))

  screen.getByRole('heading', { name: '“No maida”' })
  expect(loadRecents()).toHaveLength(1)
})

test('adds the exact amount from a photo of the nutrition table', async () => {
  const nutrition = {
    total_sugars: 28.4,
    added_sugars: null,
    unit: 'g',
    concern: 'high',
  }
  fakeFetch.mockResolvedValueOnce(Response.json(result))
  await choosePhoto()
  await screen.findByRole('heading', { name: 'High in sugar' })

  fakeFetch.mockResolvedValueOnce(Response.json(nutrition))
  await userEvent.upload(
    screen.getByLabelText('Choose a photo of the table'),
    photo,
  )

  await screen.findByText(/^28.4 g in every 100 g/)
  expect(fakeFetch.mock.lastCall?.[0]).toBe('/api/v1/nutrition')
  expect(screen.queryByLabelText('Choose a photo of the table')).toBeNull()
  expect(loadRecents()).toHaveLength(1)
  expect(loadRecents()[0].result.nutrition).toEqual(nutrition)
})

test('hides the list while a photo is being read', async () => {
  saveRecent(result)
  fakeFetch.mockReturnValue(new Promise(() => {}))

  await choosePhoto()

  expect(screen.queryByText('Recents')).toBeNull()
})
