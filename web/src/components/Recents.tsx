import { useState } from 'react'
import type { ScanResult } from '../api/scans'
import cube from '../assets/cube-icon.webp'
import { type RecentScan, describeDay } from '../recents'
import { describeShortly, nameProduct } from '../result'

type Props = {
  recents: RecentScan[]
  onOpen: (scan: RecentScan) => void
  onClear: () => void
}

/** The labels that were checked before in this browser. */
export default function Recents({ recents, onOpen, onClear }: Props) {
  return (
    <section className="px-6 pt-11 pb-8 md:pt-18 md:pb-18 landscape:px-12">
      <div className="flex items-end justify-between gap-6 pb-7 md:pb-10">
        <h2 className="text-[min(15vw,3.75rem)] leading-none font-medium tracking-tight md:text-7xl">
          Recents
        </h2>
        <ClearButton onClear={onClear} />
      </div>
      <ul className="border-b border-ink/20">
        {recents.map((scan) => (
          <li key={scan.date} className="border-t border-ink/20">
            <button
              type="button"
              onClick={() => onOpen(scan)}
              className="grid w-full cursor-pointer grid-cols-[minmax(0,1fr)_auto] items-center gap-x-4 gap-y-2 py-4.5 text-left hover:opacity-80 md:min-h-23 md:grid-cols-[minmax(0,1fr)_minmax(0,1fr)_7rem] lg:grid-cols-[3fr_2fr_7rem] md:gap-x-8 md:text-lg"
            >
              <span className="col-span-2 line-clamp-2 text-[1.375rem] leading-tight font-medium tracking-tight wrap-break-word md:col-span-1 md:text-3xl">
                {nameProduct(scan.result)}
              </span>
              <Amount result={scan.result} />
              <span className="text-right text-ink/70">
                {describeDay(new Date(scan.date))}
              </span>
            </button>
          </li>
        ))}
      </ul>
      <p className="mt-6 text-ink/70">
        Saved only on this device. One cube is 4&nbsp;g of sugar in every
        100&nbsp;g.
      </p>
    </section>
  )
}

/** Up to five cubes stand side by side. More of them share the same space. */
function Amount({ result }: { result: ScanResult }) {
  const { cubes, text } = describeShortly(result)

  return (
    <span className="flex min-h-8.5 min-w-0 items-center gap-2.5 whitespace-nowrap text-ink/70">
      {cubes > 0 && (
        <span className="flex max-w-45 min-w-0">
          {Array.from({ length: cubes }, (_, index) => (
            <span key={index} className="flex w-9 min-w-0 last:shrink-0">
              <img src={cube} alt="" className="h-8.5 w-auto max-w-none" />
            </span>
          ))}
        </span>
      )}
      {text}
    </span>
  )
}

/** Clearing can't be undone, so it takes two taps. */
function ClearButton({ onClear }: { onClear: () => void }) {
  const [isSure, setIsSure] = useState(false)

  return (
    <button
      type="button"
      onClick={() => (isSure ? onClear() : setIsSure(true))}
      onBlur={() => setIsSure(false)}
      className="min-h-11 cursor-pointer font-medium hover:opacity-80 sm:text-lg"
    >
      {isSure ? 'Confirm' : 'Clear all'}
    </button>
  )
}
