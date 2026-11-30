export default function Logo({ size = 'md' }: { size?: 'md' | 'lg' }) {
  const box = size === 'lg' ? 'w-9 h-9' : 'w-7 h-7'
  const text = size === 'lg' ? 'text-xl' : 'text-base'
  return (
    <span className="inline-flex items-center gap-2">
      <span className={`${box} rounded-lg bg-blue-600 grid place-items-center shadow-[0_0_0_1px_rgba(255,255,255,0.08)_inset]`}>
        <svg viewBox="0 0 24 24" className="w-[60%] h-[60%]" fill="none" stroke="white" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
          <path d="M3 17l6-6 4 4 8-8" />
          <path d="M15 7h6v6" />
        </svg>
      </span>
      <span className={`${text} font-bold tracking-tight text-white`}>
        Alpha<span className="text-blue-400">Test</span>
      </span>
    </span>
  )
}
