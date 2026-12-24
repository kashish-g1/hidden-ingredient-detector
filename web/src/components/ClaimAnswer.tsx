import type { Claim } from '../api/claims'
import { type Figure, describeClaim } from '../claim'
import Plus from './Plus'
import SourceLink from './SourceLink'

/** What the ingredient list says about one claim, with the numbers first. */
export default function ClaimAnswer({ claim }: { claim: Claim }) {
  const { figures, note } = describeClaim(claim)

  return (
    <div>
      {figures.length > 0 && (
        <dl className="mb-7 flex gap-5 md:gap-10">
          {figures.map((figure) => (
            <LargeFigure key={figure.label} figure={figure} />
          ))}
        </dl>
      )}
      {note && (
        <p
          className={`mb-7 max-w-md ${figures.length > 0 ? 'text-lg text-white/75' : 'text-2xl leading-snug md:text-3xl'}`}
        >
          {note}
        </p>
      )}
      {claim.rule && (
        <details className="group border-t border-current/25">
          <summary className="flex min-h-14 cursor-pointer list-none items-center justify-between gap-4 text-lg [&::-webkit-details-marker]:hidden">
            What Indian rules ask for
            <Plus />
          </summary>
          <div className="pr-7 pb-3 text-lg">
            <Rule rule={claim.rule} />
          </div>
        </details>
      )}
    </div>
  )
}

function LargeFigure({ figure }: { figure: Figure }) {
  const { label, value, isHigh } = figure

  return (
    <div
      className={`flex min-w-0 flex-1 flex-col justify-between gap-1.5 border-t-2 pt-3 ${isHigh ? 'border-high' : 'border-white'}`}
    >
      <dt className="text-lg leading-snug text-white/75">{label}</dt>
      <dd
        className={`text-[2.75rem] leading-none font-medium tracking-tight md:text-[min(6vw,4.5rem)] ${isHigh ? 'text-high' : ''}`}
      >
        {value}
      </dd>
    </div>
  )
}

export function Rule({ rule }: { rule: NonNullable<Claim['rule']> }) {
  return (
    <>
      <p>{rule.text}</p>
      <SourceLink href={rule.source}>Read the rule</SourceLink>
    </>
  )
}
