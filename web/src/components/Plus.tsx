/** A plus sign that turns into a cross while its row is open. */
export default function Plus() {
  return (
    <span
      aria-hidden="true"
      className="relative block size-4 shrink-0 transition-transform group-open:rotate-45 motion-reduce:transition-none"
    >
      <span className="absolute inset-x-0 top-[7px] h-0.5 bg-current" />
      <span className="absolute inset-y-0 left-[7px] w-0.5 bg-current" />
    </span>
  )
}
