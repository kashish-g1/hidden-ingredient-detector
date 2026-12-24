import { type DragEvent, type ReactNode, useRef } from 'react'
import cube from '../assets/sugar-cube.webp'
import PhotoButtons from './PhotoButtons'
import Waiting from './Waiting'

type Props = {
  isReading: boolean
  problem?: string
  recents?: ReactNode
  onPick: (photo: File) => void
  onCancel: () => void
}

/** The blue screen: choose a photo, wait for the answer, or try again. */
export default function StartScreen({
  isReading,
  problem,
  recents,
  onPick,
  onCancel,
}: Props) {
  const recentsRef = useRef<HTMLDivElement>(null)

  function handleDrop(event: DragEvent) {
    event.preventDefault() // Otherwise the browser opens the photo by itself.
    const photo = event.dataTransfer.files[0]
    if (photo && !isReading) onPick(photo)
  }

  return (
    <main
      onDragOver={(event) => event.preventDefault()}
      onDrop={handleDrop}
      className="bg-home text-ink"
    >
      <div className="relative flex min-h-dvh flex-col">
        <header className="relative flex min-h-11 items-center justify-between px-6 pt-2.5 font-medium sm:text-lg landscape:px-12 landscape:pt-5">
          <p>Hidden Ingredient Detector</p>
          {isReading && (
            <button
              type="button"
              onClick={onCancel}
              className="min-h-11 cursor-pointer hover:opacity-80"
            >
              Cancel
            </button>
          )}
          {!isReading && recents && (
            <button
              type="button"
              onClick={() => recentsRef.current?.scrollIntoView()}
              className="min-h-11 cursor-pointer hover:opacity-80"
            >
              Recents
            </button>
          )}
        </header>
        <img
          src={cube}
          alt=""
          className="my-auto h-0 max-h-[103vw] min-h-44 w-full grow object-cover object-left landscape:absolute landscape:inset-y-0 landscape:right-0 landscape:h-[41vw] landscape:max-h-full landscape:w-[52%]"
        />
        <div className="relative mt-auto flex flex-col gap-7 px-6 pb-6 landscape:w-1/2 landscape:px-12 landscape:pb-[6vh]">
          <h1
            aria-live="polite"
            className="text-[14.5vw] leading-none font-medium tracking-tight text-balance landscape:max-w-[5em] landscape:text-[min(8.6vw,14vh,8rem)]"
          >
            {chooseHeading(isReading, problem)}
          </h1>
          {problem && (
            <p role="alert" className="max-w-md text-lg">
              {problem}
            </p>
          )}
          <div className="min-h-14 pointer-coarse:min-h-28">
            {isReading ? (
              <Waiting />
            ) : (
              <PhotoButtons
                subject="label"
                onPick={onPick}
                hint="or drop one anywhere"
              />
            )}
          </div>
        </div>
      </div>
      <div ref={recentsRef}>{!isReading && recents}</div>
    </main>
  )
}

function chooseHeading(isReading: boolean, problem?: string): string {
  if (isReading) return 'Reading the label'
  if (problem) return 'Please try again'
  return 'How much sugar is in it?'
}
