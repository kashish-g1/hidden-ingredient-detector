import { useEffect, useState } from 'react'
import { type ScanResult, scanPhoto } from './api/scans'
import ResultScreen from './components/ResultScreen'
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

  // The browser's Back button leaves the answer, not the whole app.
  useEffect(() => {
    const goToStart = () => setScan({ status: 'idle' })
    window.addEventListener('popstate', goToStart)
    return () => window.removeEventListener('popstate', goToStart)
  }, [])

  useEffect(() => {
    window.scrollTo(0, 0)
  }, [scan.status])

  async function handlePhoto(photo: File) {
    const controller = new AbortController()
    if (preview) URL.revokeObjectURL(preview)
    setPreview(URL.createObjectURL(photo))
    setScan({ status: 'loading', controller })
    try {
      const smallPhoto = await shrinkPhoto(photo)
      const result = await scanPhoto(smallPhoto, controller.signal)
      history.pushState(null, '')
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
    <ResultScreen
      result={scan.result}
      photo={preview}
      onRestart={() => history.back()}
    />
  )
}
