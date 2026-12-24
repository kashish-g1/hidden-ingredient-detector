import { postForm } from './request'
import type { Nutrition } from './scans'

/** Read the exact amount of sugar in a photo of the nutrition table. */
export function readTable(
  photo: File,
  signal: AbortSignal,
): Promise<Nutrition> {
  return postForm('/api/v1/nutrition', { photo }, signal)
}
