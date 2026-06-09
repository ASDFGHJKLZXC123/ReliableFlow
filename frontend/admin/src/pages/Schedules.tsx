import { CheckCircle, XCircle } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useSchedules } from '../api/queries.ts'

function fmtDate(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' })
}

export default function Schedules() {
  const { apiKey } = useApiKey()
  const { data, isLoading, error } = useSchedules(apiKey)

  return (
    <div className="p-6 max-w-5xl w-full overflow-x-hidden min-w-0">
      <h1 className="text-base font-semibold text-gray-900 mb-5">Schedules</h1>

      {isLoading && <div className="text-sm text-gray-500">Loading…</div>}

      {error && (
        <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
          {error.message}
        </div>
      )}

      {data && (
        <>
          <p className="text-xs text-gray-400 mb-3">
            {data.total} schedule{data.total !== 1 ? 's' : ''}
          </p>

          {data.items.length === 0 ? (
            <div className="py-10 text-center text-sm text-gray-400">No schedules configured.</div>
          ) : (
            <div className="space-y-2">
              {data.items.map(s => (
                <div
                  key={s.id}
                  className="bg-white border border-gray-200 rounded px-4 py-4"
                >
                  <div className="flex flex-wrap items-start gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        {s.is_active ? (
                          <CheckCircle size={14} className="text-emerald-500 shrink-0" />
                        ) : (
                          <XCircle size={14} className="text-gray-400 shrink-0" />
                        )}
                        <span className="text-sm font-medium text-gray-900">{s.name}</span>
                        {!s.is_active && (
                          <span className="text-xs text-gray-400">(inactive)</span>
                        )}
                      </div>
                      <p className="text-xs font-mono text-gray-500">{s.job_type}</p>
                    </div>
                    <code className="text-xs font-mono bg-gray-100 text-gray-700 px-2 py-1 rounded shrink-0">
                      {s.cron_expression}
                    </code>
                  </div>

                  <div className="mt-3 grid grid-cols-2 sm:grid-cols-3 gap-x-6 gap-y-1 text-xs text-gray-500">
                    <div>
                      <span className="font-medium text-gray-700">Last run:</span>{' '}
                      {fmtDate(s.last_run_at)}
                    </div>
                    <div>
                      <span className="font-medium text-gray-700">Next run:</span>{' '}
                      {fmtDate(s.next_run_at)}
                    </div>
                    <div className="col-span-2 sm:col-span-1">
                      <span className="font-medium text-gray-700">Created:</span>{' '}
                      {fmtDate(s.created_at)}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
