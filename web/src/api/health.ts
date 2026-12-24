import { API_URL } from './request'

/**
 * Our server sleeps while nobody uses the app, and may need half a minute to
 * wake up. We call it while people are still choosing a photo.
 */
export function wakeServer(): void {
  if (document.hidden) return
  fetch(`${API_URL}/api/v1/health`).catch(() => {}) // A scan reports problems.
}
