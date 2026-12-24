import PhotoButton from './PhotoButton'

type Props = {
  subject: string // What to photograph, such as "label".
  onPick: (photo: File) => void
  isOnBlack?: boolean
  hint?: string
}

/** Phones can open the camera. Computers can only choose a photo. */
export default function PhotoButtons({
  subject,
  onPick,
  isOnBlack = false,
  hint,
}: Props) {
  const main = isOnBlack
    ? 'bg-white text-ink outline-white'
    : 'bg-ink text-white outline-ink'
  const plain = isOnBlack ? 'outline-white' : 'outline-ink'

  return (
    <>
      <div className="hidden flex-col sm:w-fit pointer-coarse:flex">
        <PhotoButton
          label={`Photograph the ${subject}`}
          onPick={onPick}
          useCamera
          className={main}
        />
        <PhotoButton
          label="Choose from my photos"
          onPick={onPick}
          className={plain}
        />
      </div>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-3 pointer-coarse:hidden">
        <PhotoButton
          label={`Choose a photo of the ${subject}`}
          onPick={onPick}
          className={main}
        />
        {hint && <p className="text-lg">{hint}</p>}
      </div>
    </>
  )
}
