import { useEffect, useRef, useState } from 'react'
import { shrinkPhoto } from './photo'

/** Send one photo at a time to the API, and keep track of how it goes. */
export function usePhotoUpload<Answer>(
  send: (photo: File, signal: AbortSignal) => Promise<Answer>,
  onAnswer: (answer: Answer, photo: File) => void,
) {
  const [isLoading, setIsLoading] = useState(false)
  const [problem, setProblem] = useState<string>()
  const controllerRef = useRef<AbortController>(null)

  // Nobody waits for the answer once this part of the page is gone.
  useEffect(() => () => controllerRef.current?.abort(), [])

  function cancel() {
    controllerRef.current?.abort()
    setIsLoading(false)
    setProblem(undefined)
  }

  /** The photo can still be loading, as our example packet does. */
  async function upload(photo: File | Promise<File>) {
    cancel()
    setIsLoading(true)
    const controller = new AbortController()
    controllerRef.current = controller
    try {
      const smallPhoto = await shrinkPhoto(await photo)
      const answer = await send(smallPhoto, controller.signal)
      setIsLoading(false)
      onAnswer(answer, smallPhoto)
    } catch (error) {
      if (controller.signal.aborted) return // Cancelled, so nothing went wrong.
      setIsLoading(false)
      setProblem((error as Error).message)
    }
  }

  return { isLoading, problem, upload, cancel }
}
