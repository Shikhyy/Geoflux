export function BrandMark({ size = 32 }: { size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 40 40" fill="none" aria-hidden="true">
    <path d="M33 9H17L5 21l5 5L21 15h12V9Z" fill="currentColor" />
    <path d="M35 18H23L12 29l5 5 9-10h9v-6Z" fill="currentColor" />
    <path d="M29 27h6v7H22l7-7Z" fill="currentColor" />
  </svg>;
}
