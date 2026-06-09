import { Link } from 'react-router-dom'
import { Archive } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useMetricsSummary } from '../api/queries.ts'
import { statusValueColor } from '../components/StatusBadge.tsx'

const JOB_STATUSES = ['pending', 'running', 'succeeded', 'failed', 'dead_letter'] as const
const DELIVERY_STATUSES = ['pending', 'succeeded', 'failed', 'dead_letter'] as const

interface StatCardProps {
  count: number
  label: string
  linkTo: string
}

function StatCard({ count, label, linkTo }: StatCardProps) {
  return (
    <Link
      to={linkTo}
      className="flex flex-col gap-1 px-4 py-4 bg-white rounded border border-gray-200 hover:border-gray-300 transition-colors"
    >
      <span className={`text-2xl font-bold tabular-nums ${statusValueColor(label)}`}>
        {count.toLocaleString()}
      </span>
      <span className="text-xs text-gray-500 capitalize">{label.replace('_', ' ')}</span>
    </Link>
  )
}

export default function QueueOverview() {
  const { apiKey } = useApiKey()
  const { data, isLoading, error } = useMetricsSummary(apiKey)

  if (isLoading) {
    return <div className="p-6 text-sm text-gray-500">Loading metrics…</div>
  }

  if (error) {
    return (
      <div className="m-6 p-4 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
        Failed to load metrics: {error.message}
      </div>
    )
  }

  if (!data) return null

  const hasDL = data.dead_letter_jobs > 0 || data.dead_letter_webhooks > 0

  return (
    <div className="p-6 max-w-4xl w-full overflow-x-hidden min-w-0 space-y-8">
      <h1 className="text-base font-semibold text-gray-900">Queue Overview</h1>

      <section>
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Jobs — {data.totals.jobs.toLocaleString()} total
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {JOB_STATUSES.map(s => (
            <StatCard
              key={s}
              count={data.jobs_by_status[s] ?? 0}
              label={s}
              linkTo={`/jobs?status=${s}`}
            />
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Webhook Deliveries — {data.totals.webhook_deliveries.toLocaleString()} total
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {DELIVERY_STATUSES.map(s => (
            <StatCard
              key={s}
              count={data.webhook_deliveries_by_status[s] ?? 0}
              label={s}
              linkTo={`/deliveries?status=${s}`}
            />
          ))}
        </div>
      </section>

      <section>
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Schedules — {data.totals.schedules} total
        </h2>
        <div className="grid grid-cols-2 gap-3 max-w-xs">
          <StatCard count={data.schedules_by_status.active} label="active" linkTo="/schedules" />
          <StatCard
            count={data.schedules_by_status.inactive}
            label="inactive"
            linkTo="/schedules"
          />
        </div>
      </section>

      {hasDL && (
        <section>
          <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
            Dead Letter
          </h2>
          <Link
            to="/dead-letter"
            className="inline-flex items-center gap-3 px-4 py-3 bg-orange-50 border border-orange-200 rounded text-sm text-orange-800 hover:bg-orange-100 transition-colors"
          >
            <Archive size={15} className="text-orange-500 shrink-0" />
            <span>
              {data.dead_letter_jobs} dead-letter job{data.dead_letter_jobs !== 1 ? 's' : ''},{' '}
              {data.dead_letter_webhooks} dead-letter webhook
              {data.dead_letter_webhooks !== 1 ? 's' : ''} — review &amp; replay
            </span>
          </Link>
        </section>
      )}
    </div>
  )
}
