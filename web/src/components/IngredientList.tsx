import type { ScanResult, SugarMatch, Summary } from '../api/scans'

type Label = 'Sugar found' | 'Possible sugar' | 'Worth checking'

export default function IngredientList({ result }: { result: ScanResult }) {
  return (
    <ol className="mt-3 divide-y divide-gray-200 overflow-hidden rounded-lg border border-gray-200">
      {result.ingredients.map(({ position, raw }) => {
        const sugars = findSugars(result.matches, position)
        const labels = sugars.map(({ name }) => chooseLabel(name, result.summary))

        return (
          <li key={position} className={`flex gap-3 p-3 ${rowColor(labels)}`}>
            <span className="w-6 shrink-0 text-right text-gray-500">
              {position}
            </span>
            <div className="min-w-0 wrap-break-word">
              <p className={sugars.length > 0 ? 'font-semibold' : ''}>{raw}</p>
              {sugars.map(({ name, reason }, index) => (
                <p key={name} className="mt-1 text-sm text-gray-700">
                  <strong>
                    {labels[index]}: {name}.
                  </strong>{' '}
                  {reason}
                </p>
              ))}
            </div>
          </li>
        )
      })}
    </ol>
  )
}

/** Return each sugar in one ingredient once, even if it was found twice. */
function findSugars(matches: SugarMatch[], position: number) {
  const sugars = matches
    .filter((match) => match.position === position)
    .map((match) => match.sugar)
  return [...new Map(sugars.map((sugar) => [sugar.name, sugar])).values()]
}

function chooseLabel(name: string, summary: Summary): Label {
  if (summary.sugars.includes(name)) return 'Sugar found'
  if (summary.possible_sugars.includes(name)) return 'Possible sugar'
  return 'Worth checking'
}

function rowColor(labels: Label[]): string {
  if (labels.includes('Sugar found')) return 'bg-rose-100'
  return labels.length > 0 ? 'bg-amber-50' : ''
}
