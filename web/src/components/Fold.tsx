import type { ReactNode } from 'react'
import Plus from './Plus'

type Props = {
  title: string
  answer: string
  children: ReactNode
}

/** A row that gives the short answer, and the details when it is opened. */
export default function Fold({ title, answer, children }: Props) {
  return (
    <li className="border-t border-ink/15">
      <details className="group">
        <summary className="flex min-h-23 cursor-pointer list-none items-center gap-3.5 py-3.5 md:min-h-26 md:gap-7 [&::-webkit-details-marker]:hidden">
          <span className="min-w-0 grow md:grid md:grid-cols-2 md:items-center md:gap-12">
            <span className="block text-[1.375rem] leading-tight font-medium tracking-tight md:text-3xl">
              {title}
            </span>
            <span className="mt-1 block text-lg leading-snug text-ink/70 md:mt-0">
              {answer}
            </span>
          </span>
          <Plus />
        </summary>
        <div className="flex max-w-2xl flex-col gap-4 pr-7 pb-7 text-lg md:ml-[calc(50%-0.25rem)] md:pr-11 md:pb-9">
          {children}
        </div>
      </details>
    </li>
  )
}
