import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { type ScanResult, scanPhoto } from './api/scans'
import Recents from './components/Recents'
import ResultScreen from './components/ResultScreen'
import StartScreen from './components/StartScreen'
import { clearRecents, loadRecents, saveRecent } from './recents'
import { usePhotoUpload } from './usePhotoUpload'

type Opened = { result: ScanResult; photo?: File }

export default function App() {
  const [opened, setOpened] = useState<Opened | null>(null)
  const [recents, setRecents] = useState(loadRecents)
  const { isLoading, problem, upload, cancel } = usePhotoUpload(
    scanPhoto,
    handleResult,
  )
  const startPosition = useRef(0) // How far the start screen was scrolled down.
  const isOpen = opened !== null

  // The browser's Back button leaves the answer, not the whole app.
  // This runs after every render, so it always knows the latest scan.
  useEffect(() => {
    window.addEventListener('popstate', goToStart)
    return () => window.removeEventListener('popstate', goToStart)
  })

  // Going back returns to the same place. Every answer starts at its top.
  useLayoutEffect(() => {
    const top = isOpen ? 0 : startPosition.current
    window.scrollTo({ top, behavior: 'instant' })
  }, [isOpen, isLoading])

  function goToStart() {
    cancel()
    setOpened(null)
  }

  function open(result: ScanResult, photo?: File) {
    history.pushState(null, '')
    setOpened({ result, photo })
  }

  function handlePhoto(photo: File) {
    startPosition.current = 0
    upload(photo)
  }

  function handleResult(result: ScanResult, photo: File) {
    setRecents(saveRecent(result))
    open(result, photo)
  }

  function handleOpenRecent(result: ScanResult) {
    startPosition.current = window.scrollY
    open(result)
  }

  function handleRestart() {
    startPosition.current = 0 // The camera button is at the top.
    history.back()
  }

  if (opened) {
    return (
      <ResultScreen
        result={opened.result}
        photo={opened.photo}
        onRestart={handleRestart}
      />
    )
  }

  return (
    <StartScreen
      isReading={isLoading}
      problem={problem}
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
      onCancel={cancel}
    />
  )
}
