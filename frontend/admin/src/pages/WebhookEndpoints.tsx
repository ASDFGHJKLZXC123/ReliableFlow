import { CheckCircle, XCircle } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useWebhookEndpoints } from '../api/queries.ts'

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' })
}

export default function WebhookEndpoints() {
  const { apiKey } = useApiKey()
  const { data, isLoading, error } = useWebhookEndpoints(apiKey)

  return (
    <div className="p-6 max-w-5xl w-full overflow-x-hidden min-w-0">
      <h1 className="text-base font-semibold text-gray-900 mb-5">Webhook Endpoints</h1>

      {isLoading && <div className="text-sm text-gray-500">Loading…</div>}

      {error && (
        <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
          {error.message}
        </div>
      )}

      {data && (
        <>
          <p className="text-xs text-gray-400 mb-3">{data.length} endpoint{data.length !== 1 ? 's' : ''}</p>

          {data.length === 0 ? (
            <div className="py-10 text-center text-sm text-gray-400">No endpoints registered.</div>
          ) : (
            <div className="space-y-2">
              {data.map(ep => (
                <div
                  key={ep.id}
                  className="bg-white border border-gray-200 rounded px-4 py-4"
                >
                  <div className="flex flex-wrap items-start gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        {ep.is_active ? (
                          <CheckCircle size={14} className="text-emerald-500 shrink-0" />
                        ) : (
                          <XCircle size={14} className="text-gray-400 shrink-0" />
                        )}
                        <span className="text-sm font-medium text-gray-900">{ep.name}</span>
                        {!ep.is_active && (
                          <span className="text-xs text-gray-400">(inactive)</span>
                        )}
                      </div>
                      <p className="text-xs font-mono text-gray-500 truncate">{ep.url}</p>
                    </div>
                    <div className="text-xs text-gray-400 shrink-0">{fmtDate(ep.created_at)}</div>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-4 text-xs text-gray-500">
                    <span>
                      <strong className="text-gray-700">Events:</strong>{' '}
                      {ep.event_types.join(', ')}
                    </span>
                    <span>
                      <strong className="text-gray-700">Max attempts:</strong> {ep.max_attempts}
                    </span>
                    <span>
                      <strong className="text-gray-700">Timeout:</strong> {ep.timeout_seconds}s
                    </span>
                  </div>

                  <div className="mt-2 text-xs text-gray-400 font-mono">
                    Secret: {ep.secret}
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
