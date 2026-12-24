import { useEffect, useRef } from 'react'
import type { Claim } from '../api/claims'
import type { ScanResult } from '../api/scans'
import cube from '../assets/sugar-cube.webp'
import { type Verdict, describeResult } from '../result'
import { writeMessage } from '../share'
import ClaimCheck from './ClaimCheck'
import CubePicture from './CubePicture'
import Details from './Details'
import ShareButton from './ShareButton'
import SugarList from './SugarList'

const COLORS: Record<Verdict['tone'], string> = {
  high: 'bg-high',
  medium: 'bg-medium',
  low: 'bg-low',
  none: 'bg-low',
  unclear: 'bg-home',
}

type Props = {
  result: ScanResult
  claims?: Claim[]
  photo?: File
  onClaims: (claims: Claim[]) => void
  onRestart: () => void
}

/** The answer first, then the sugars one by one, then the background. */
export default function ResultScreen({
  result,
  claims,
  photo,
  onClaims,
  onRestart,
}: Props) {
  const { tone, heading, detail, cubes } = describeResult(result)
  const headingRef = useRef<HTMLHeadingElement>(null)

  // The whole page has changed, so screen readers should start at the answer.
  useEffect(() => {
    headingRef.current?.focus({ preventScroll: true })
  }, [])

  return (
    <main className="text-ink">
      <div
        className={`relative flex min-h-[92dvh] flex-col overflow-hidden landscape:min-h-[min(88dvh,60rem)] ${COLORS[tone]}`}
      >
        <header className="relative z-10 flex min-h-11 items-center justify-between px-6 pt-2.5 font-medium sm:text-lg landscape:px-12 landscape:pt-5">
          <p>Hidden Ingredient Detector</p>
          <div className="flex gap-8">
            <ShareButton message={writeMessage(result, claims)} />
            <button
              type="button"
              onClick={onRestart}
              className="hidden min-h-11 cursor-pointer hover:opacity-80 landscape:block"
            >
              New label
            </button>
          </div>
        </header>
        {cubes > 0 && <CubePicture count={cubes} />}
        <div className="relative mt-auto px-6 pb-7 landscape:w-[58%] landscape:pr-0 landscape:pb-[7vh] landscape:pl-12">
          <h1
            ref={headingRef}
            tabIndex={-1}
            className="text-[17vw] leading-none font-medium tracking-tight text-balance outline-none landscape:max-w-[5.5em] landscape:text-[min(9.4vw,16vh,10rem)]"
          >
            {heading}
          </h1>
          <p className="mt-4 max-w-md text-[1.1875rem] leading-snug text-balance landscape:max-w-[min(28rem,42vw)] landscape:text-xl">
            {detail}
          </p>
        </div>
      </div>

      <SugarList result={result} />
      {result.warnings.length === 0 && (
        <ClaimCheck
          ingredients={result.text}
          claims={claims}
          onClaims={onClaims}
        />
      )}
      <Details result={result} photo={photo} />

      <div className="relative flex h-98 items-end overflow-hidden bg-home px-6 pb-7 landscape:px-12 landscape:pb-14">
        <img
          src={cube}
          alt=""
          className="absolute -top-14 -left-[5%] w-[145%] max-w-none landscape:top-auto landscape:right-0 landscape:bottom-0 landscape:left-auto landscape:h-full landscape:w-1/2 landscape:object-cover landscape:object-left"
        />
        <button
          type="button"
          onClick={onRestart}
          className="relative flex min-h-14 w-full cursor-pointer items-center justify-center rounded-full bg-ink px-8 text-lg font-medium text-white hover:opacity-80 landscape:w-fit"
        >
          Check another label
        </button>
      </div>
    </main>
  )
}
