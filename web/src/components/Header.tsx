import type { ReactNode } from 'react'

/** The name of the app, with the buttons of the current screen. */
export default function Header({ children }: { children: ReactNode }) {
  return (
    // The large pictures would cover the buttons without a higher z-index.
    <header className="relative z-10 flex min-h-11 items-center justify-between px-6 pt-2.5 font-medium max-[22rem]:text-sm sm:text-lg landscape:px-12 landscape:pt-[min(1.25rem,3vh)]">
      <p>Hidden Ingredient Detector</p>
      <div className="flex gap-8 *:min-h-11 *:cursor-pointer *:hover:opacity-80">
        {children}
      </div>
    </header>
  )
}
