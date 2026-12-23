import { type ChangeEvent, useState } from 'react'
import { type ScanResult, scanPhoto } from './api/scans'
import IngredientList from './components/IngredientList'
import { shrinkPhoto } from './photo'

type Scan =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'failed'; message: string }
  | { status: 'done'; result: ScanResult }

export default function App() {
  const [scan, setScan] = useState<Scan>({ status: 'idle' })
  const [preview, setPreview] = useState<string>()
  const isLoading = scan.status === 'loading'

  async function handlePhoto(event: ChangeEvent<HTMLInputElement>) {
    const photo = event.target.files?.[0]
    event.target.value = '' // Lets people choose the same photo again.
    if (!photo) return

    if (preview) URL.revokeObjectURL(preview)
    setPreview(URL.createObjectURL(photo))
    setScan({ status: 'loading' })
    try {
      const result = await scanPhoto(await shrinkPhoto(photo))
      setScan({ status: 'done', result })
    } catch (error) {
      setScan({ status: 'failed', message: (error as Error).message })
    }
  }

  return (
    <main className="mx-auto max-w-xl px-4 py-12">
      <h1 className="text-3xl font-bold">Hidden Ingredient Detector</h1>
      <p className="mt-3 text-lg text-gray-600">
        Take a photo of a food label and find the sugars hiding under other
        names.
      </p>

      <label className="mt-6 inline-block cursor-pointer rounded-lg bg-emerald-700 px-5 py-3 font-medium text-white focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-emerald-700 hover:bg-emerald-800 has-disabled:cursor-wait has-disabled:opacity-60">
        {isLoading ? 'Reading the label…' : 'Choose a photo'}
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          className="sr-only"
          disabled={isLoading}
          onChange={handlePhoto}
        />
      </label>

      {preview && (
        <img
          src={preview}
          alt="The label you chose"
          className="mt-6 max-h-80 rounded-lg border border-gray-200"
        />
      )}

      {scan.status === 'failed' && (
        <p role="alert" className="mt-6 rounded-lg bg-red-50 p-4 text-red-800">
          {scan.message}
        </p>
      )}

      {scan.status === 'done' && (
        <>
          <div role="status" className="mt-6">
            <p className="text-xl font-semibold">
              {scan.result.summary.message}
            </p>
            {scan.result.warnings.map((warning) => (
              <p
                key={warning}
                className="mt-3 rounded-lg bg-amber-50 p-4 text-amber-900"
              >
                {warning}
              </p>
            ))}
          </div>
          <h2 className="mt-8 text-lg font-semibold">What we read</h2>
          <IngredientList result={scan.result} />
        </>
      )}
    </main>
  )
}
