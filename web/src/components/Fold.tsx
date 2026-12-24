import type { ReactNode } from 'react'
import Plus from './Plus'

// On a computer the plus sits on top of the second column, so that every
// second column on the page starts at the same place.
const ROW =
  'relative flex min-h-23 flex-col justify-center gap-1 py-3.5 pr-8 md:grid md:min-h-26 md:grid-cols-2 md:items-center md:gap-12 md:pr-0'

type Props = {
  title: string
  answer: string
  children?: ReactNode
}

/** A row that gives the short answer, and the details when it is opened. */
export default function Fold({ title, answer, children }: Props) {
  const words = (
    <>
      <span className="text-[1.375rem] leading-tight font-medium tracking-tight wrap-break-word md:text-3xl">
        {title}
      </span>
      <span className="text-lg leading-snug text-current/70 md:pr-11">
        {answer}
      </span>
    </>
  )

  return (
    <li className="border-t border-current/15">
      {children ? (
        <details className="group">
          <summary
            className={`${ROW} cursor-pointer list-none [&::-webkit-details-marker]:hidden`}
          >
            {words}
            <span className="absolute inset-y-0 right-0 flex items-center">
              <Plus />
            </span>
          </summary>
          <div className="flex max-w-2xl flex-col gap-4 pr-7 pb-7 text-lg md:ml-[calc(50%+1.5rem)] md:pr-11 md:pb-9">
            {children}
          </div>
        </details>
      ) : (
        <div className={ROW}>{words}</div>
      )}
    </li>
  )
}
