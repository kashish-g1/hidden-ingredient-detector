import type { Concern, ScanResult } from '../api/scans'
import {
  type SugarRow,
  countCubes,
  listSugars,
  listWorthChecking,
} from '../result'
import { capitalise, countOf, formatShare } from '../words'
import Plus from './Plus'

const LEVELS: Record<Concern, string> = {
  high: 'High',
  medium: 'Medium',
  low: 'Low',
}
const COLORS: Record<Concern, string> = {
  high: 'bg-high',
  medium: 'bg-medium',
  low: 'bg-low',
}

/** Every name for sugar on the label, with how much of the packet it can be. */
export default function SugarList({ result }: { result: ScanResult }) {
  const sugars = listSugars(result)
  const worthChecking = listWorthChecking(result)
  if (sugars.length + worthChecking.length === 0) return null

  const share = result.rating?.share
  const cubes = countCubes(share)
  const { nutrition, rating } = result
  const color = COLORS[nutrition?.concern ?? rating?.concern ?? 'high']
  const widest = Math.max(...sugars.map((row) => row.share?.high ?? 0))

  return (
    <section className="mx-auto flex max-w-[80rem] flex-col gap-16 px-6 py-15 md:px-12 md:py-28">
      {sugars.length > 0 && (
        <div className="md:grid md:grid-cols-2 md:gap-12">
          <div>
            <h2 className="text-[2.75rem] leading-none font-medium tracking-tight text-balance md:text-7xl">
              {capitalise(countOf(sugars.length, 'name'))} for sugar
            </h2>
            <p className="mt-3.5 text-lg text-ink/70 md:mt-5 md:text-xl">
              {cubes ? 'Share of the packet' : 'In the order of the label'}
            </p>
          </div>
          <div className="mt-1.5 md:-mt-8">
            <ul>
              {sugars.map((row) => (
                <Row key={row.name} row={row} widest={widest} color={color} />
              ))}
            </ul>
            {share && cubes && sugars.length > 1 && (
              <div className="mt-8 md:mt-11">
                <p className="flex flex-wrap justify-between gap-x-4 text-[1.375rem] font-bold tracking-tight md:text-3xl">
                  <span>Together</span>
                  <span>{formatShare(share, 0)}</span>
                </p>
                {!nutrition && (
                  <p className="mt-1 text-lg text-ink/70">
                    {cubes.text}, at 4&nbsp;g each.
                  </p>
                )}
              </div>
            )}
          </div>
        </div>
      )}
      {worthChecking.length > 0 && (
        <div className="md:grid md:grid-cols-2 md:gap-12">
          <div>
            <h2 className="text-[1.75rem] leading-tight font-medium tracking-tight md:text-4xl">
              Also worth checking
            </h2>
            <p className="mt-2 max-w-sm text-lg text-ink/70 md:text-xl">
              Often sugary, but the label doesn't say how much. We don't count
              these.
            </p>
          </div>
          <ul className="md:-mt-8">
            {worthChecking.map((row) => (
              <Row key={row.name} row={row} widest={0} color={color} />
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}

type RowProps = { row: SugarRow; widest: number; color: string }

/** The line under a name is a chart: solid is the least it can be, pale the most. */
function Row({ row, widest, color }: RowProps) {
  const { name, amount, share, concern, text } = row
  const bar = `absolute -bottom-px left-0 h-2 ${color}`

  return (
    <li>
      <details className="group">
        <summary className="block cursor-pointer list-none [&::-webkit-details-marker]:hidden">
          <span className="flex items-center gap-3.5 pt-6 pb-2.5 md:gap-7 md:pt-8 md:pb-3.5">
            <span className="min-w-0 flex-1 text-[1.375rem] leading-tight font-medium tracking-tight wrap-break-word md:text-3xl">
              {name}
            </span>
            <span className="text-lg md:text-xl">{amount}</span>
            <Plus />
          </span>
          <span
            aria-hidden="true"
            className="relative block h-2 border-b border-ink/15"
          >
            {share && (
              <>
                <span
                  className={`${bar} opacity-35`}
                  style={{ width: `${(share.high / widest) * 100}%` }}
                />
                <span
                  className={bar}
                  style={{ width: `${(share.low / widest) * 100}%` }}
                />
              </>
            )}
          </span>
        </summary>
        <p className="max-w-xl pt-3.5 pb-1 text-lg">
          {concern && <strong>{LEVELS[concern]}. </strong>}
          {text}
        </p>
      </details>
    </li>
  )
}
