import { useEffect, useLayoutEffect, useRef, useState } from 'react'
import type { Claim } from './api/claims'
import { type Nutrition, type ScanResult, scanPhoto } from './api/scans'
import Recents from './components/Recents'
import ResultScreen from './components/ResultScreen'
import StartScreen from './components/StartScreen'
import { loadExampleLabel } from './example'
import {
  type RecentScan,
  clearRecents,
  loadRecents,
  saveRecent,
} from './recents'
import { usePhotoUpload } from './usePhotoUpload'

type Opened = { scan: RecentScan; photo?: File }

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

  function open(scan: RecentScan, photo?: File) {
    history.pushState(null, '')
    setOpened({ scan, photo })
  }

  function handlePhoto(photo: File | Promise<File>) {
    startPosition.current = 0
    upload(photo)
  }

  function handleResult(result: ScanResult, photo: File) {
    const newRecents = saveRecent(result)
    setRecents(newRecents)
    open(newRecents[0], photo)
  }

  /** Save what another photo of the same packet has told us. */
  function update({ photo }: Opened, result: ScanResult, claims?: Claim[]) {
    const newRecents = saveRecent(result, claims)
    setRecents(newRecents)
    setOpened({ scan: newRecents[0], photo })
  }

  function handleNutrition(current: Opened, nutrition: Nutrition) {
    const { result, claims } = current.scan
    update(current, { ...result, nutrition }, claims)
    window.scrollTo({ top: 0 }) // The new answer is at the top.
  }

  function handleOpenRecent(scan: RecentScan) {
    startPosition.current = window.scrollY
    open(scan)
  }

  function handleRestart() {
    startPosition.current = 0 // The camera button is at the top.
    history.back()
  }

  if (opened) {
    return (
      <ResultScreen
        result={opened.scan.result}
        claims={opened.scan.claims}
        photo={opened.photo}
        onNutrition={(nutrition) => handleNutrition(opened, nutrition)}
        onClaims={(claims) => update(opened, opened.scan.result, claims)}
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
      onTryExample={() => handlePhoto(loadExampleLabel())}
      onCancel={cancel}
    />
  )
}
