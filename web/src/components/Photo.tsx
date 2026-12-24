import { useEffect, useRef } from 'react'

/** Show a photo from this device. It never has to come back from the server. */
export default function Photo({ file }: { file: File }) {
  const imageRef = useRef<HTMLImageElement>(null)

  useEffect(() => {
    const address = URL.createObjectURL(file)
    imageRef.current!.src = address
    return () => URL.revokeObjectURL(address) // This frees the memory.
  }, [file])

  return (
    <img
      ref={imageRef}
      alt="The label you chose"
      className="max-h-120 w-fit max-w-full"
    />
  )
}
