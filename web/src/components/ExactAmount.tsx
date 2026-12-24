import { readTable } from '../api/nutrition'
import type { Nutrition } from '../api/scans'
import { usePhotoUpload } from '../usePhotoUpload'
import PhotoButtons from './PhotoButtons'
import Waiting from './Waiting'

type Props = { onNutrition: (nutrition: Nutrition) => void }

/** Asks for the nutrition table, which has the exact amount of sugar. */
export default function ExactAmount({ onNutrition }: Props) {
  const { isLoading, problem, upload, cancel } = usePhotoUpload(
    readTable,
    (nutrition: Nutrition) => onNutrition(nutrition),
  )
  const { heading, text } = chooseWords(isLoading, problem)

  return (
    <section className="mx-auto max-w-[80rem] px-6 py-14 md:grid md:grid-cols-2 md:gap-12 md:px-12 md:py-26">
      <h2
        aria-live="polite"
        className="text-[2.75rem] leading-none font-medium tracking-tight text-balance md:text-7xl"
      >
        {heading}
      </h2>
      <div className="mt-6 flex flex-col gap-7 md:mt-2">
        {isLoading ? (
          <Waiting onCancel={cancel} />
        ) : (
          <>
            <p role={problem && 'alert'} className="max-w-md text-lg md:text-xl">
              {text}
            </p>
            <PhotoButtons subject="table" onPick={upload} />
          </>
        )}
      </div>
    </section>
  )
}

function chooseWords(isLoading: boolean, problem?: string) {
  if (isLoading) return { heading: 'Reading the table', text: '' }
  if (problem) return { heading: 'Please try again', text: problem }
  return {
    heading: 'How much exactly?',
    text: "Add a photo of the nutrition table. It's often next to the list, or on the side of the packet.",
  }
}
