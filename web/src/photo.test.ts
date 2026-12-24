import { expect, test, vi } from 'vitest'
import { fitSize, shrinkPhoto } from './photo'

const photo = new File(['a label'], 'label.png', { type: 'image/png' })

// The pretend browser can't draw, so this stands in for the real canvas.
const canvas = vi.fn(
  class {
    getContext = () => ({ drawImage: () => {} })
    convertToBlob = async () => new Blob(['small'])
  },
)
vi.stubGlobal('OffscreenCanvas', canvas)

function openPhotoAs(width: number, height: number) {
  const image = { width, height, close: () => {} }
  vi.stubGlobal('createImageBitmap', async () => image)
}

test.each([
  { name: 'wide', size: [4000, 3000], expected: [2000, 1500] },
  { name: 'tall', size: [3000, 4000], expected: [1500, 2000] },
  { name: 'small', size: [569, 351], expected: [569, 351] },
])('fits a $name photo inside the limit', ({ size, expected }) => {
  expect(fitSize(size[0], size[1])).toEqual(expected)
})

test('turns a large photo into a smaller JPEG', async () => {
  openPhotoAs(4000, 3000)

  const small = await shrinkPhoto(photo)

  expect(canvas).toHaveBeenCalledWith(2000, 1500)
  expect(await small.text()).toBe('small')
  expect(small.type).toBe('image/jpeg')
})

test('leaves a small photo untouched', async () => {
  openPhotoAs(569, 351)

  expect(await shrinkPhoto(photo)).toBe(photo)
  expect(canvas).not.toHaveBeenCalled()
})

test("passes on a file it can't open, so the API can explain", async () => {
  vi.stubGlobal('createImageBitmap', async () => {
    throw new Error('Not a photo')
  })

  expect(await shrinkPhoto(photo)).toBe(photo)
})
