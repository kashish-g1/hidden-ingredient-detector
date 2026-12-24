type Props = { href: string; children: string }

/** A link to where a fact comes from, in a new tab. */
export default function SourceLink({ href, children }: Props) {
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
