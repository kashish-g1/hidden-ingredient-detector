import type { ScanResult } from '../api/scans'
import { formatGrams, isDrink, listSugars } from '../result'
import { bindUnits, capitalise, countOf } from '../words'
import AllergenFold from './AllergenFold'
import Fold from './Fold'
import IngredientText from './IngredientText'
import Photo from './Photo'
import SourceLink from './SourceLink'

const WHO_GUIDELINE = 'https://www.who.int/publications/i/item/9789241549028'
const INDIAN_RULE =
  'https://mail.fssai.gov.in/upload/uploadfiles/files/Compendium_Advertising_Claims_Regulations_14_12_2022.pdf'
const CHILEAN_RULE =
  'https://www.carey.cl/en/entry-into-force-of-the-last-stage-of-law-no-20606'

type Props = { result: ScanResult; photo?: File }

/** The background to the answer, folded away until someone wants it. */
export default function Details({ result, photo }: Props) {
  const count = countOf(result.ingredients.length, 'ingredient')
  const hasSugar = listSugars(result).length > 0

  return (
    <section className="mx-auto max-w-[80rem] px-6 py-9 pb-14 md:px-12 md:py-18">
      <ul className="border-b border-ink/15">
        <AllergenFold result={result} />
        {hasSugar && <WhyItMatters result={result} />}
        <Fold
          title="Everything in it"
          answer={`${capitalise(count)}${hasSugar ? ', with the sugars marked.' : '.'}`}
        >
          <IngredientText result={result} />
          {photo && <Photo file={photo} />}
        </Fold>
        {(result.nutrition || result.rating) && <HowWeRate result={result} />}
        <PhotosAndSources />
      </ul>
    </section>
  )
}

function WhyItMatters({ result }: { result: ScanResult }) {
  const grams = formatGrams(result)
  const unit = isDrink(result) ? 'ml' : 'g'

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
      {grams && (
        <p>
          {bindUnits(`Every 100 ${unit} of this has ${grams} of sugar.`)}
        </p>
      )}
      <SourceLink href={WHO_GUIDELINE}>Read the WHO guideline</SourceLink>
    </Fold>
  )
}

/** The same limits as in api/app/pipeline/rate.py. */
function HowWeRate({ result }: { result: ScanResult }) {
  const [low, medium, per] = isDrink(result)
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
      {result.nutrition ? (
        <p>
          The amount is from the nutrition table. We only trust a table if its
          numbers fit together, because the energy comes from the protein, the
          carbohydrate and the fat.
        </p>
      ) : (
        <p>
          Many packets don't print enough to work that out. Then we go by the
          order of the list, which runs from most to least. High means that all
          the sugars together would be among the first three ingredients.
        </p>
      )}
      <p>We read your photo, so always check it against the packet.</p>
      <p className="flex flex-wrap gap-x-6">
        <SourceLink href={INDIAN_RULE}>India's rule</SourceLink>
        <SourceLink href={CHILEAN_RULE}>Chile's rule</SourceLink>
      </p>
    </Fold>
  )
}

/** The licence of Open Food Facts asks us to name it, with both links. */
function PhotosAndSources() {
  return (
    <Fold title="Photos and sources" answer="We don't keep your photo.">
      <p>
        Our server reads it and forgets it. Only the result is saved, in this
        browser. You can clear it under Recents.
      </p>
      <p>
        Many of the names we look for come from Open Food Facts, a database made
        by volunteers. It is available under the Open Database License.
      </p>
      <p className="flex flex-wrap gap-x-6">
        <SourceLink href="https://world.openfoodfacts.org">
          Open Food Facts
        </SourceLink>
        <SourceLink href="https://opendatacommons.org/licenses/odbl/1-0/">
          Its licence
        </SourceLink>
      </p>
    </Fold>
  )
}
