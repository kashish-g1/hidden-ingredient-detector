import type { Ingredient, ScanResult } from '../api/scans'
import { listSugarNames } from '../result'

/** The whole ingredient list as running text, with the sugars marked. */
export default function IngredientText({ result }: { result: ScanResult }) {
  return (
    <p className="wrap-break-word">
      <Names
        ingredients={result.ingredients}
        sugarNames={listSugarNames(result)}
      />
    </p>
  )
}

type NamesProps = { ingredients: Ingredient[]; sugarNames: Set<string> }

function Names({ ingredients, sugarNames }: NamesProps) {
  return ingredients.map(({ name, percent, children }, index) => (
    <span key={index}>
      {index > 0 && ', '}
      {sugarNames.has(name) ? (
        <mark className="bg-high/35 px-0.5 font-semibold text-ink">{name}</mark>
      ) : (
        name
      )}
      {percent !== null && ` ${percent}%`}
      {children.length > 0 && (
        <>
          {' ('}
          <Names ingredients={children} sugarNames={sugarNames} />
          {')'}
        </>
      )}
    </span>
  ))
}
