import { FlaskConical } from 'lucide-react'

interface MockBannerProps {
  onConfigureClick: () => void
}

export default function MockBanner({ onConfigureClick }: MockBannerProps) {
  return (
    <div className="flex items-center gap-3 px-4 py-2 bg-amber-50 border-b border-amber-200 text-amber-800 text-sm shrink-0">
      <FlaskConical size={15} className="shrink-0 text-amber-500" />
      <span>
        <strong>Mock mode</strong> — this dashboard is showing local demo data.
        No backend requests are being sent.
      </span>
      <button
        onClick={onConfigureClick}
        className="ml-auto shrink-0 text-xs underline hover:no-underline"
      >
        Set API key
      </button>
    </div>
  )
}
