import { request } from './api/request'
import front from './assets/example-front.webp'
import label from './assets/example-label.webp'

const LABEL_NAME = 'example-label.webp'

/** Get the back of our made-up packet, for people who have none nearby. */
export function loadExampleLabel(): Promise<File> {
  return loadPhoto(label, LABEL_NAME)
}

export function loadExampleFront(): Promise<File> {
  return loadPhoto(front, 'example-front.webp')
}

export function isExampleLabel(photo?: File): boolean {
  return photo?.name === LABEL_NAME
}

async function loadPhoto(address: string, name: string): Promise<File> {
  const response = await request(address)
  return new File([await response.blob()], name, { type: 'image/webp' })
}
