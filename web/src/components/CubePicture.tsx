// Vite gives us the address of every picture. The browser loads only the one we show.
const PICTURES = import.meta.glob<string>('../assets/cubes/*.webp', {
  eager: true,
  import: 'default',
})

/** A picture of sugar cubes, one for every 4 g of sugar in 100 g. */
export default function CubePicture({ count }: { count: number }) {
  // One cube fills the screen. A stack has to fit, however many cubes it has.
  const fit = count === 1 ? 'object-cover object-left' : 'object-contain object-right'

  return (
    <img
      src={PICTURES[`../assets/cubes/${count}.webp`]}
      alt=""
      className={`my-auto h-0 max-h-[118vw] min-h-44 w-full grow landscape:absolute landscape:inset-y-0 landscape:right-0 landscape:h-full landscape:max-h-none landscape:w-[52%] landscape:pt-[max(9vh,4rem)] landscape:pb-[4vh] ${fit}`}
    />
  )
}
