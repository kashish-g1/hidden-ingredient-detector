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

  async function upload(photo: File) {
    cancel()
    setIsLoading(true)
    const controller = new AbortController()
    controllerRef.current = controller
    try {
      const smallPhoto = await shrinkPhoto(photo)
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
