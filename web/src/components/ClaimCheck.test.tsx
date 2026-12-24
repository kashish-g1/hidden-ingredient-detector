import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import type { Claim } from '../api/claims'
import ClaimCheck from './ClaimCheck'

const photo = new File(['a front'], 'front.jpg', { type: 'image/jpeg' })

vi.mock('../photo', () => ({ shrinkPhoto: async (file: File) => file }))

const fakeFetch = vi.fn<typeof fetch>()
vi.stubGlobal('fetch', fakeFetch)

afterEach(cleanup)

const honey: Claim = {
  topic: 'honey',
  quote: 'MADE WITH REAL HONEY',
  is_left_out: false,
  verdict: 'fits',
  findings: [{ name: 'Honey', position: 4, inside: null, share: null }],
  doubt: null,
  share: { low: 0.6, high: 1.8 },
  instead: {
    name: 'Sugar',
    position: 3,
    inside: null,
    share: { low: 10.7, high: 19 },
  },
  is_outweighed: true,
  rule: { text: 'Print how much is inside.', source: 'https://example.com/rule' },
}

const maida: Claim = {
  ...honey,
  topic: 'maida',
  quote: 'No maida',
  is_left_out: true,
  findings: [],
  share: null,
  instead: null,
  is_outweighed: false,
  rule: null,
}

function show(claims?: Claim[]) {
  const onClaims = vi.fn<(claims: Claim[]) => void>()
  render(
    <ClaimCheck ingredients="Oats, honey" claims={claims} onClaims={onClaims} />,
  )
  return onClaims
}

async function chooseFront(label = 'Choose a photo of the front') {
  await userEvent.upload(screen.getByLabelText(label), photo)
}

test('sends the photo with the ingredient list', async () => {
  fakeFetch.mockResolvedValue(Response.json({ claims: [honey] }))
  const onClaims = show()

  await chooseFront()

  await vi.waitFor(() => expect(onClaims).toHaveBeenCalledWith([honey]))
  const [address, options] = fakeFetch.mock.lastCall!
  const body = options?.body as FormData
  expect(address).toBe('/api/v1/claims')
  expect(body.get('photo')).toBe(photo)
  expect(body.get('ingredients')).toBe('Oats, honey')
})

test('shows the first claim large, and the others in a list', () => {
  show([honey, maida])

  screen.getByRole('heading', { name: '“Made with real honey”' })
  screen.getByText('Honey, at most')
  screen.getByText('1.8%')
  screen.getByText('10.7%')
  screen.getByText('“No maida”')
  screen.getByText('We found no maida in the list.')
})

test('links to the rule, if there is one', () => {
  show([honey, maida])

  const links = screen.getAllByText('Read the rule')
  expect(links).toHaveLength(1)
  expect(links[0].getAttribute('href')).toBe('https://example.com/rule')
})

test('says so when there are no claims, and lets people try again', () => {
  show([])

  screen.getByRole('heading', { name: 'No claims to check' })
  screen.getByLabelText('Choose a photo of the front')
})

test("shows the API's message, and lets people try again", async () => {
  const detail = 'Please photograph the front.'
  fakeFetch.mockResolvedValue(Response.json({ detail }, { status: 422 }))
  show()

  await chooseFront()

  expect((await screen.findByRole('alert')).textContent).toBe(detail)
  screen.getByLabelText('Choose a photo of the front')
})

test('goes back to the old answer when a new photo is cancelled', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {})) // An answer that never comes.
  show([honey])

  await chooseFront('Use another photo of the front')
  screen.getByRole('heading', { name: 'Reading the front' })
  await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))

  screen.getByRole('heading', { name: '“Made with real honey”' })
  expect(fakeFetch.mock.lastCall?.[1]?.signal?.aborted).toBe(true)
})

test('stops the request when the page closes', async () => {
  fakeFetch.mockReturnValue(new Promise(() => {}))
  show()
  await chooseFront()

  cleanup()

  expect(fakeFetch.mock.lastCall?.[1]?.signal?.aborted).toBe(true)
})
