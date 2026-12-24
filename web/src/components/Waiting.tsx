import { useEffect, useState } from 'react'

const SLOW_AFTER_MS = 8000

/** A moving line, so people can see that we're still working. */
export default function Waiting({ onCancel }: { onCancel?: () => void }) {
  const [isSlow, setIsSlow] = useState(false)

  useEffect(() => {
    const timer = setTimeout(() => setIsSlow(true), SLOW_AFTER_MS)
    return () => clearTimeout(timer)
  }, [])

  return (
    <>
      <div role="status" className="flex flex-col gap-6 text-lg">
        <div className="h-0.5 overflow-hidden bg-current/20">
          <div className="h-full w-1/3 animate-sweep bg-current motion-reduce:animate-none" />
        </div>
        <p className="text-balance">
          {isSlow
            ? 'Still working. Our server may need half a minute to wake up.'
            : 'A few seconds.'}
        </p>
      </div>
      {onCancel && (
        <button
          type="button"
          onClick={onCancel}
          className="min-h-11 w-fit cursor-pointer text-lg font-medium hover:opacity-80"
        >
          Cancel
        </button>
      )}
    </>
  )
}
