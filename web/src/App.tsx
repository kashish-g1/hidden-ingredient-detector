import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { type ScanResult, scanPhoto } from './api/scans'
import Recents from './components/Recents'
import ResultScreen from './components/ResultScreen'
import StartScreen from './components/StartScreen'
import { shrinkPhoto } from './photo'
import { clearRecents, loadRecents, saveRecent } from './recents'

type Scan =
  | { status: 'idle' }
  | { status: 'loading'; controller: AbortController }
  | { status: 'failed'; message: string }
  | { status: 'done'; result: ScanResult; photo?: File }

export default function App() {
  const [scan, setScan] = useState<Scan>({ status: 'idle' })
  const [recents, setRecents] = useState(loadRecents)
  const startPosition = useRef(0) // How far the start screen was scrolled down.

  // The browser's Back button leaves the answer, not the whole app.
  // This runs after every render, so it always knows the latest scan.
  useEffect(() => {
    window.addEventListener('popstate', goToStart)
    return () => window.removeEventListener('popstate', goToStart)
  })

  // Going back returns to the same place. Every other screen starts at its top.
  useLayoutEffect(() => {
    const top = scan.status === 'idle' ? startPosition.current : 0
    window.scrollTo({ top, behavior: 'instant' })
  }, [scan.status])

  function goToStart() {
    if (scan.status === 'loading') scan.controller.abort()
    setScan({ status: 'idle' })
  }

  function openResult(result: ScanResult, photo?: File) {
    history.pushState(null, '')
    setScan({ status: 'done', result, photo })
  }

  async function handlePhoto(photo: File) {
    const controller = new AbortController()
    startPosition.current = 0
    setScan({ status: 'loading', controller })
    try {
      const smallPhoto = await shrinkPhoto(photo)
      const result = await scanPhoto(smallPhoto, controller.signal)
      setRecents(saveRecent(result))
      openResult(result, smallPhoto)
    } catch (error) {
      if (controller.signal.aborted) return // Cancelled, so nothing went wrong.
      setScan({ status: 'failed', message: (error as Error).message })
    }
  }

  function handleOpenRecent(result: ScanResult) {
    startPosition.current = window.scrollY
    openResult(result)
  }

  function handleRestart() {
    startPosition.current = 0 // The camera button is at the top.
    history.back()
  }

  if (scan.status === 'done') {
    return (
      <ResultScreen
        result={scan.result}
        photo={scan.photo}
        onRestart={handleRestart}
      />
    )
  }

  return (
    <StartScreen
      isReading={scan.status === 'loading'}
      problem={scan.status === 'failed' ? scan.message : undefined}
      recents={
        recents.length > 0 && (
          <Recents
            recents={recents}
            onOpen={handleOpenRecent}
            onClear={() => setRecents(clearRecents())}
          />
        )
      }
      onPick={handlePhoto}
      onCancel={goToStart}
    />
  )
}
