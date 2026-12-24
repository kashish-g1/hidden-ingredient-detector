/** Where the API is. Empty if it has the same address as this page. */
export const API_URL: string = import.meta.env.VITE_API_URL ?? ''

const NO_CONNECTION =
  "We couldn't reach the server. Are you connected to the internet?"
const UNKNOWN_PROBLEM = 'Something went wrong on our side.'

/** Ask the server for something. Problems are explained in plain words. */
export async function request(
  address: string,
  options?: RequestInit,
): Promise<Response> {
  const response = await fetch(address, options).catch(() => {
    throw new Error(NO_CONNECTION)
  })
  if (!response.ok) throw new Error(await readErrorMessage(response))
  return response
}

/** Send a form to the API. Aborting the signal cancels the request. */
export async function postForm<Answer>(
  address: string,
  fields: Record<string, string | File>,
  signal: AbortSignal,
): Promise<Answer> {
  const body = new FormData()
  for (const [name, value] of Object.entries(fields)) body.append(name, value)

  const response = await request(API_URL + address, {
    method: 'POST',
    body,
    signal,
  })
  return response.json()
}

async function readErrorMessage(response: Response): Promise<string> {
  const body = await response.json().catch(() => null)
  return typeof body?.detail === 'string' ? body.detail : UNKNOWN_PROBLEM
}
