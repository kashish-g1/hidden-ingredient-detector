import { useState } from 'react'

// Vite gives us the address of every picture. The browser loads only the one we show.
const PICTURES = import.meta.glob<string>('../assets/cubes/*.webp', {
  eager: true,
  import: 'default',
})

/** A picture of sugar cubes, one for every 4 g of sugar in 100 g. */
export default function CubePicture({ count }: { count: number }) {
  // The answer is there before its picture, so the picture fades in.
  const [isLoaded, setIsLoaded] = useState(false)
  // One cube fills the screen. A stack has to fit, however many cubes it has.
  const fit = count === 1 ? 'object-cover object-left' : 'object-contain object-right'

  return (
    <img
      src={PICTURES[`../assets/cubes/${count}.webp`]}
      alt=""
      onLoad={() => setIsLoaded(true)}
      className={`my-auto h-0 max-h-[118vw] min-h-44 w-full grow landscape:absolute landscape:inset-y-0 landscape:right-0 landscape:h-full landscape:max-h-none landscape:w-[52%] landscape:pt-[max(9vh,4rem)] landscape:pb-[4vh] motion-safe:transition-opacity motion-safe:duration-300 ${fit} ${isLoaded ? '' : 'opacity-0'}`}
    />
  )
}
