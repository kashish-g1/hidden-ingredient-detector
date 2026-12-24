const MAX_SIDE = 2000 // The API reads photos at this size, so more is wasted.

/** Make a large photo smaller, so it uploads quickly and fits the size limit. */
export async function shrinkPhoto(photo: File): Promise<File> {
  try {
    const image = await createImageBitmap(photo)
    const [width, height] = fitSize(image.width, image.height)
    if (width === image.width) return photo

    const canvas = new OffscreenCanvas(width, height)
    const context = canvas.getContext('2d')!
    context.imageSmoothingQuality = 'high'
    context.drawImage(image, 0, 0, width, height)
    image.close() // A large photo uses a lot of a phone's memory.
    const blob = await canvas.convertToBlob({ type: 'image/jpeg', quality: 0.95 })
    return new File([blob], photo.name, { type: 'image/jpeg' })
  } catch {
    return photo // If we can't open it, the API explains what's wrong.
  }
}

/** Scale a width and height down until the longest side fits. */
export function fitSize(width: number, height: number): [number, number] {
  const scale = Math.min(1, MAX_SIDE / Math.max(width, height))
  return [Math.round(width * scale), Math.round(height * scale)]
}
