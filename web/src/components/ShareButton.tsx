import { useState } from 'react'
import { canShare, share } from '../share'

/** Opens the phone's share menu. Without one, it copies the message. */
export default function ShareButton({ message }: { message: string }) {
  const [label, setLabel] = useState('Share')
  if (!canShare()) return null

  async function handleClick() {
    try {
      const outcome = await share(message)
      if (outcome === 'copied') setLabel('Copied')
    } catch {
      setLabel("Can't share")
    }
  }

  return (
    <button
      type="button"
      onClick={handleClick}
      onBlur={() => setLabel('Share')}
      className="min-h-11 cursor-pointer hover:opacity-80"
    >
      <span aria-live="polite">{label}</span>
    </button>
  )
}
