import { type Claim, checkClaims } from '../api/claims'
import { describeClaimShortly, quoteClaim } from '../claim'
import { loadExampleFront } from '../example'
import { usePhotoUpload } from '../usePhotoUpload'
import ClaimAnswer, { Rule } from './ClaimAnswer'
import Fold from './Fold'
import PhotoButton from './PhotoButton'
import PhotoButtons from './PhotoButtons'
import Waiting from './Waiting'

type Props = {
  ingredients: string // The list that the front is compared with.
  claims?: Claim[]
  isExample?: boolean
  onClaims: (claims: Claim[]) => void
}

/** Compares what the front of the packet promises with the ingredient list. */
export default function ClaimCheck({
  ingredients,
  claims,
  isExample = false,
  onClaims,
}: Props) {
  const { isLoading, problem, upload, cancel } = usePhotoUpload(
    (photo, signal) => checkClaims(photo, ingredients, signal),
    (newClaims) => onClaims(newClaims),
  )
  const [claim, ...others] = isLoading || problem ? [] : (claims ?? [])
  const { heading, text } = chooseWords(isLoading, problem, claims)

  return (
    <section className="bg-ink text-white">
      <div className="mx-auto max-w-[80rem] px-6 py-14 md:px-12 md:py-26">
        <div className="md:grid md:grid-cols-2 md:gap-12">
          <div aria-live="polite">
            {claim && (
              <p className="mb-3.5 text-lg text-white/75 md:mb-5 md:text-xl">
                The front says
              </p>
            )}
            <h2 className="text-[2.75rem] leading-none font-medium tracking-tight text-balance wrap-break-word md:text-[min(6vw,4.5rem)]">
              {claim ? quoteClaim(claim) : heading}
            </h2>
          </div>
          <div className="mt-6 flex flex-col gap-7 md:mt-2">
            {claim && <ClaimAnswer claim={claim} />}
            {!claim && !isLoading && (
              <>
                <p role={problem && 'alert'} className="max-w-md text-lg md:text-xl">
                  {text}
                </p>
                {isExample ? (
                  <button
                    type="button"
                    onClick={() => upload(loadExampleFront())}
                    className="min-h-14 cursor-pointer rounded-full bg-white px-8 text-lg font-medium text-ink hover:opacity-80 sm:w-fit"
                  >
                    Use the example’s front
                  </button>
                ) : (
                  <PhotoButtons subject="front" onPick={upload} isOnBlack />
                )}
              </>
            )}
            {isLoading && (
              <>
                <Waiting />
                <button
                  type="button"
                  onClick={cancel}
                  className="min-h-11 w-fit cursor-pointer text-lg font-medium hover:opacity-80"
                >
                  Cancel
                </button>
              </>
            )}
          </div>
        </div>
        {others.length > 0 && (
          <div className="mt-12 md:mt-20">
            <h3 className="mb-3.5 text-lg text-white/75 md:text-xl">
              It also says
            </h3>
            <ul className="border-b border-current/15">
              {others.map((other) => (
                <Fold
                  key={other.topic}
                  title={quoteClaim(other)}
                  answer={describeClaimShortly(other)}
                >
                  {other.rule && <Rule rule={other.rule} />}
                </Fold>
              ))}
            </ul>
          </div>
        )}
        {claim && (
          <PhotoButton
            label="Use another photo of the front"
            onPick={upload}
            className="mt-4 -mb-4 w-fit px-0! outline-white"
          />
        )}
      </div>
    </section>
  )
}

function chooseWords(isLoading: boolean, problem?: string, claims?: Claim[]) {
  if (isLoading) return { heading: 'Reading the front', text: '' }
  if (problem) return { heading: 'Please try again', text: problem }
  if (claims) {
    return {
      heading: 'No claims to check',
      text: 'We look for words like “No added sugar”, “No palm oil” or “Real honey”. If the front has them, try a closer photo.',
    }
  }
  return {
    heading: 'Is the front honest?',
    text: 'Add a photo of the front of the packet. We compare claims like “No added sugar” or “Real honey” with this list.',
  }
}
