import type { Rating, ScanResult } from '../api/scans'
import {
  capitalise,
  countCubes,
  countOf,
  formatShare,
  listSugars,
} from '../result'
import Fold from './Fold'
import IngredientText from './IngredientText'

const WHO_GUIDELINE = 'https://www.who.int/publications/i/item/9789241549028'
const INDIAN_RULE =
  'https://mail.fssai.gov.in/upload/uploadfiles/files/Compendium_Advertising_Claims_Regulations_14_12_2022.pdf'
const CHILEAN_RULE =
  'https://www.carey.cl/en/entry-into-force-of-the-last-stage-of-law-no-20606'

type Props = { result: ScanResult; photo?: string }

/** The background to the answer, folded away until someone wants it. */
export default function Details({ result, photo }: Props) {
  const count = countOf(result.ingredients.length, 'ingredient')
  const hasSugar = listSugars(result).length > 0

  return (
    <section className="mx-auto max-w-[80rem] px-6 py-9 pb-14 md:px-12 md:py-18">
      <ul className="border-b border-ink/15">
        {hasSugar && <WhyItMatters rating={result.rating} />}
        <Fold
          title="Everything in it"
          answer={`${capitalise(count)}${hasSugar ? ', with the sugars marked.' : '.'}`}
        >
          <IngredientText result={result} />
          {photo && (
            <img
              src={photo}
              alt="The label you chose"
              className="max-h-120 w-fit max-w-full"
            />
          )}
        </Fold>
        {result.rating && <HowWeRate isDrink={result.rating.is_drink} />}
      </ul>
    </section>
  )
}

function WhyItMatters({ rating }: { rating: Rating | null }) {
  const share = rating?.share
  const unit = rating?.is_drink ? 'ml' : 'g'

  return (
    <Fold
      title="Why it matters"
      answer="World Health Organization: under about 50 g a day."
    >
      <p>
        That counts free sugars: the ones added to food, plus honey, syrups and
        fruit juice. Under 25&nbsp;g is better still. Eating more is linked to
        weight gain and tooth decay.
      </p>
      {share && countCubes(share) && (
        <p>
          Every 100&nbsp;{unit} of this has{' '}
          {formatShare(share, 0).replace('%', '\u00A0g')} of sugar.
        </p>
      )}
      <SourceLink href={WHO_GUIDELINE}>Read the WHO guideline</SourceLink>
    </Fold>
  )
}

/** The same limits as in api/app/pipeline/rate.py. */
function HowWeRate({ isDrink }: { isDrink: boolean }) {
  const [low, medium, per] = isDrink
    ? ['2.5', '5', '100 ml']
    : ['5', '10', '100 g']

  return (
    <Fold
      title="How we rate it"
      answer="Our own rule of thumb, not a medical score."
    >
      <p>
        High is more than {medium}&nbsp;g of sugar in every {per}. That is where
        Chile puts a warning on the packet. Low is up to {low}&nbsp;g, which
        India allows to be called “low sugar”. Medium is in between.
      </p>
      <p>
        Many packets don't print enough to work that out. Then we go by the
        order of the list, which runs from most to least. High means that all
        the sugars together would be among the first three ingredients.
      </p>
      <p>We read your photo, so always check it against the packet.</p>
      <p className="flex flex-wrap gap-x-6">
        <SourceLink href={INDIAN_RULE}>India's rule</SourceLink>
        <SourceLink href={CHILEAN_RULE}>Chile's rule</SourceLink>
      </p>
    </Fold>
  )
}

function SourceLink({ href, children }: { href: string; children: string }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noreferrer"
      className="flex min-h-11 w-fit items-center font-medium underline underline-offset-4"
    >
      {children}
    </a>
  )
}
