import type { ChangeEvent } from 'react'

type Props = {
  label: string
  onPick: (photo: File) => void
  useCamera?: boolean
  className?: string
}

/** A button that asks for a photo, from the camera or from saved photos. */
export default function PhotoButton({
  label,
  onPick,
  useCamera = false,
  className = '',
}: Props) {
  function handleChange(event: ChangeEvent<HTMLInputElement>) {
    const photo = event.target.files?.[0]
    if (photo) onPick(photo)
    event.target.value = '' // Otherwise the same photo can't be chosen again.
  }

  return (
    <label
      className={`flex min-h-14 cursor-pointer items-center justify-center rounded-full px-8 text-lg font-medium focus-within:outline-2 focus-within:outline-offset-4 hover:opacity-80 ${className}`}
    >
      {label}
      <input
        type="file"
        accept="image/jpeg,image/png,image/webp"
        capture={useCamera ? 'environment' : undefined}
        className="sr-only"
        onChange={handleChange}
      />
    </label>
  )
}
