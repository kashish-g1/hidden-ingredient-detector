import cube from '../assets/sugar-cube.webp'
import PhotoButton from './PhotoButton'

type Props = {
  isReading: boolean
  problem?: string
  onPick: (photo: File) => void
}

/** The blue screen: choose a photo, wait for the answer, or try again. */
export default function StartScreen({ isReading, problem, onPick }: Props) {
  return (
    <main className="relative flex min-h-dvh flex-col bg-home text-ink">
      <p className="px-6 pt-5 text-lg font-medium landscape:px-12">
        Hidden Ingredient Detector
      </p>
      <img
        src={cube}
        alt=""
        className="my-auto h-0 max-h-[103vw] min-h-44 w-full grow object-cover object-left landscape:absolute landscape:inset-y-0 landscape:right-0 landscape:h-[41vw] landscape:max-h-full landscape:w-[52%]"
      />
      <div className="relative mt-auto flex flex-col gap-7 px-6 pb-6 landscape:px-12 landscape:pb-[6vh]">
        <h1
          aria-live="polite"
          className="text-[14.5vw] leading-none font-medium tracking-tight text-balance landscape:max-w-[5em] landscape:text-[min(8.6vw,14vh,8rem)]"
        >
          {chooseHeading(isReading, problem)}
        </h1>
        {problem && (
          <p role="alert" className="max-w-md text-lg landscape:w-[42vw]">
            {problem}
          </p>
        )}
        <div className="min-h-14 pointer-coarse:min-h-28">
          {isReading ? (
            <p className="text-lg">A few seconds.</p>
          ) : (
            <PhotoButtons onPick={onPick} />
          )}
        </div>
      </div>
    </main>
  )
}

/** Phones can open the camera. Computers only choose a saved photo. */
function PhotoButtons({ onPick }: { onPick: (photo: File) => void }) {
  return (
    <>
      <div className="hidden flex-col sm:w-fit pointer-coarse:flex">
        <PhotoButton
          label="Photograph the label"
          onPick={onPick}
          useCamera
          className="bg-ink text-white"
        />
        <PhotoButton label="Choose from my photos" onPick={onPick} />
      </div>
      <div className="flex pointer-coarse:hidden">
        <PhotoButton
          label="Choose a photo of the label"
          onPick={onPick}
          className="bg-ink text-white"
        />
      </div>
    </>
  )
}

function chooseHeading(isReading: boolean, problem?: string): string {
  if (isReading) return 'Reading the label'
  if (problem) return 'Please try again'
  return 'How much sugar is in it?'
}
