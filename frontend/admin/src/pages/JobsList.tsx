import { Link, useSearchParams } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useJobs } from '../api/queries.ts'
import StatusBadge from '../components/StatusBadge.tsx'
import type { JobStatus } from '../api/types.ts'

const STATUS_OPTIONS: Array<{ value: JobStatus | ''; label: string }> = [
  { value: '', label: 'All statuses' },
  { value: 'pending', label: 'Pending' },
  { value: 'running', label: 'Running' },
  { value: 'succeeded', label: 'Succeeded' },
  { value: 'failed', label: 'Failed' },
  { value: 'dead_letter', label: 'Dead letter' },
  { value: 'canceled', label: 'Canceled' },
]

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export default function JobsList() {
  const { apiKey } = useApiKey()
  const [searchParams, setSearchParams] = useSearchParams()
  const statusFilter = searchParams.get('status') as JobStatus | null

  const { data, isLoading, error } = useJobs(apiKey, statusFilter ?? undefined)

  return (
    <div className="p-6 max-w-5xl w-full overflow-x-hidden min-w-0">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <h1 className="text-base font-semibold text-gray-900">Jobs</h1>
        <select
          value={statusFilter ?? ''}
          onChange={e => {
            const v = e.target.value
            if (v) setSearchParams({ status: v })
            else setSearchParams({})
          }}
          className="text-sm border border-gray-300 rounded px-2 py-1.5 bg-white focus:outline-none focus:ring-2 focus:ring-emerald-500"
        >
          {STATUS_OPTIONS.map(o => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
      </div>

      {isLoading && <div className="text-sm text-gray-500">Loading jobs…</div>}

      {error && (
        <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
          {error.message}
        </div>
      )}

      {data && (
        <>
          <p className="text-xs text-gray-400 mb-3">{data.total.toLocaleString()} total</p>

          {data.items.length === 0 ? (
            <div className="py-10 text-center text-sm text-gray-400">No jobs found.</div>
          ) : (
            <div className="space-y-1.5">
              {data.items.map(job => (
                <Link
                  key={job.id}
                  to={`/jobs/${job.id}`}
                  className="flex items-center gap-3 px-4 py-3 bg-white border border-gray-200 rounded hover:border-gray-300 transition-colors group"
                >
                  <StatusBadge status={job.status} />
                  <span className="text-sm font-mono text-gray-700 flex-1 truncate min-w-0">
                    {job.job_type}
                  </span>
                  <span className="text-xs text-gray-400 shrink-0 hidden sm:block">
                    {fmtDate(job.created_at)}
                  </span>
                  {job.idempotency_key && (
                    <span className="text-xs text-gray-300 font-mono hidden md:block truncate max-w-48">
                      {job.idempotency_key}
                    </span>
                  )}
                  <ChevronRight
                    size={14}
                    className="text-gray-300 group-hover:text-gray-400 shrink-0"
                  />
                </Link>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
