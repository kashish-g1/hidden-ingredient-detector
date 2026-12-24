import { describeAllergens, listAllergens } from '../allergens'
import type { ScanResult } from '../api/scans'
import Fold from './Fold'
import SourceLink from './SourceLink'

const INDIAN_LIST =
  'https://www.fssai.gov.in/docs/food-law/regulations/Comp_Labelling_Display_Version_IX_04_12_2026.pdf'

/** The allergens on the label, and the words that gave them away. */
export default function AllergenFold({ result }: { result: ScanResult }) {
  const rows = listAllergens(result.allergens)
  const isGuessed = result.allergens.may_contain.some(
    ({ found_in }) => found_in.length > 0,
  )

  return (
    <Fold title="Allergens" answer={describeAllergens(result)}>
      <p className="font-medium">
        If you have an allergy, always read the packet itself.
      </p>
      {rows.length > 0 && (
        <dl className="flex flex-col gap-3">
          {rows.map(({ name, places }) => (
            <div key={name} className="lg:grid lg:grid-cols-[8rem_1fr] lg:gap-4">
              <dt className="font-medium">{name}</dt>
              <dd className="text-current/70">{places}</dd>
            </div>
          ))}
        </dl>
      )}
      {isGuessed && (
        <p>
          “May contain” also covers ingredients that can go either way, such as
          a refined oil, a flavour or chocolate.
        </p>
      )}
      <p>
        We look for what Indian packets must name, plus sesame and mustard. We
        only know what is in your photo, so get the line that starts with
        “Contains” in it too.
      </p>
      <SourceLink href={INDIAN_LIST}>India's rule</SourceLink>
    </Fold>
  )
}
