import { useState } from 'react'
import { type ScanResult, scanPhoto } from './api/scans'
import IngredientList from './components/IngredientList'
import StartScreen from './components/StartScreen'
import { shrinkPhoto } from './photo'

type Scan =
  | { status: 'idle' }
  | { status: 'loading'; controller: AbortController }
  | { status: 'failed'; message: string }
  | { status: 'done'; result: ScanResult }

export default function App() {
  const [scan, setScan] = useState<Scan>({ status: 'idle' })
  const [preview, setPreview] = useState<string>()

  async function handlePhoto(photo: File) {
    const controller = new AbortController()
    if (preview) URL.revokeObjectURL(preview)
    setPreview(URL.createObjectURL(photo))
    setScan({ status: 'loading', controller })
    try {
      const smallPhoto = await shrinkPhoto(photo)
      const result = await scanPhoto(smallPhoto, controller.signal)
      setScan({ status: 'done', result })
    } catch (error) {
      if (controller.signal.aborted) return // Cancelled, so nothing went wrong.
      setScan({ status: 'failed', message: (error as Error).message })
    }
  }

  function handleCancel() {
    if (scan.status === 'loading') scan.controller.abort()
    setScan({ status: 'idle' })
  }

  if (scan.status !== 'done') {
    return (
      <StartScreen
        isReading={scan.status === 'loading'}
        problem={scan.status === 'failed' ? scan.message : undefined}
        onPick={handlePhoto}
        onCancel={handleCancel}
      />
    )
  }

  return (
    <main className="mx-auto max-w-xl px-6 py-5 text-ink">
      <h1 className="text-lg font-medium">Hidden Ingredient Detector</h1>
      <img
        src={preview}
        alt="The label you chose"
        className="mt-6 max-h-80 rounded-lg border border-gray-200"
      />
      <div role="status" className="mt-6">
        <p className="text-xl font-semibold">{scan.result.summary.message}</p>
        {scan.result.warnings.map((warning) => (
          <p
            key={warning}
            className="mt-3 rounded-lg bg-amber-50 p-4 text-amber-900"
          >
            {warning}
          </p>
        ))}
      </div>
      <button
        type="button"
        onClick={() => setScan({ status: 'idle' })}
        className="mt-3 min-h-11 cursor-pointer font-medium underline underline-offset-4"
      >
        Check another label
      </button>

      <h2 className="mt-8 text-lg font-semibold">What we read</h2>
      <IngredientList result={scan.result} />
    </main>
  )
}
