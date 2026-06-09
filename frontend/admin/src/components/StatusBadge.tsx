const BADGE_CLASSES: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-800 border border-yellow-200',
  running: 'bg-blue-100 text-blue-800 border border-blue-200',
  sending: 'bg-violet-100 text-violet-800 border border-violet-200',
  succeeded: 'bg-emerald-100 text-emerald-800 border border-emerald-200',
  failed: 'bg-red-100 text-red-800 border border-red-200',
  dead_letter: 'bg-orange-100 text-orange-800 border border-orange-200',
  canceled: 'bg-gray-100 text-gray-500 border border-gray-200',
}

export default function StatusBadge({ status }: { status: string }) {
  const cls = BADGE_CLASSES[status] ?? 'bg-gray-100 text-gray-500 border border-gray-200'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${cls}`}>
      {status.replace('_', ' ')}
    </span>
  )
}

export function statusValueColor(status: string): string {
  const map: Record<string, string> = {
    pending: 'text-yellow-600',
    running: 'text-blue-600',
    sending: 'text-violet-600',
    succeeded: 'text-emerald-600',
    failed: 'text-red-600',
    dead_letter: 'text-orange-600',
    canceled: 'text-gray-400',
    active: 'text-emerald-600',
    inactive: 'text-gray-400',
  }
  return map[status] ?? 'text-gray-700'
}
