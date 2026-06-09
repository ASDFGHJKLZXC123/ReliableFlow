import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ChevronDown, ChevronRight } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useDeliveries, useDeliveryAttempts } from '../api/queries.ts'
import StatusBadge from '../components/StatusBadge.tsx'
import type { WebhookDelivery } from '../api/types.ts'

const STATUS_OPTIONS = [
  { value: '', label: 'All statuses' },
  { value: 'pending', label: 'Pending' },
  { value: 'sending', label: 'Sending' },
  { value: 'succeeded', label: 'Succeeded' },
  { value: 'failed', label: 'Failed' },
  { value: 'dead_letter', label: 'Dead letter' },
]

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' })
}

function DeliveryRow({
  delivery,
  apiKey,
}: {
  delivery: WebhookDelivery
  apiKey: string | null
}) {
  const [expanded, setExpanded] = useState(false)
  const { data: attempts, isLoading: loadingAttempts } = useDeliveryAttempts(
    expanded ? apiKey : null,
    expanded ? delivery.id : '',
  )

  return (
    <>
      <div className="bg-white border border-gray-200 rounded px-4 py-3">
        <button
          className="flex items-center gap-3 w-full text-left"
          onClick={() => setExpanded(e => !e)}
        >
          <StatusBadge status={delivery.status} />
          <span className="text-xs font-mono text-gray-600 flex-1 truncate min-w-0">
            {delivery.event_type}
          </span>
          <span className="text-xs text-gray-400 shrink-0 hidden sm:block">
            {delivery.attempt_count}/{delivery.max_attempts} attempts
          </span>
          <span className="text-xs text-gray-400 shrink-0 hidden md:block">
            {fmtDate(delivery.created_at)}
          </span>
          {expanded ? (
            <ChevronDown size={14} className="text-gray-400 shrink-0" />
          ) : (
            <ChevronRight size={14} className="text-gray-400 shrink-0" />
          )}
        </button>

        {expanded && (
          <div className="mt-3 pt-3 border-t border-gray-100">
            <div className="text-xs text-gray-500 space-y-1 mb-3">
              <div>
                <span className="font-medium text-gray-700">Delivery ID:</span>{' '}
                <span className="font-mono">{delivery.id}</span>
              </div>
              <div>
                <span className="font-medium text-gray-700">Job ID:</span>{' '}
                <span className="font-mono">{delivery.job_id}</span>
              </div>
            </div>

            <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
              Attempt history
            </h3>

            {loadingAttempts && (
              <div className="text-xs text-gray-400">Loading attempts…</div>
            )}

            {attempts && attempts.length === 0 && (
              <div className="text-xs text-gray-400">No attempt records.</div>
            )}

            {attempts && attempts.length > 0 && (
              <div className="space-y-2">
                {attempts.map(a => (
                  <div
                    key={a.id}
                    className="bg-gray-50 rounded px-3 py-2 text-xs space-y-1"
                  >
                    <div className="flex gap-4 flex-wrap">
                      <span className="font-medium">#{a.attempt_number}</span>
                      {a.response_status_code != null && (
                        <span
                          className={
                            a.response_status_code < 300
                              ? 'text-emerald-700'
                              : 'text-red-600'
                          }
                        >
                          HTTP {a.response_status_code}
                        </span>
                      )}
                      {a.latency_ms != null && (
                        <span className="text-gray-500">{a.latency_ms}ms</span>
                      )}
                      <span className="text-gray-400">{fmtDate(a.created_at)}</span>
                    </div>
                    {a.error_message && (
                      <div className="text-red-600 font-mono">{a.error_message}</div>
                    )}
                    {a.response_body_preview && (
                      <div className="text-gray-500 font-mono truncate">
                        {a.response_body_preview}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </>
  )
}

export default function Deliveries() {
  const { apiKey } = useApiKey()
  const [searchParams, setSearchParams] = useSearchParams()
  const statusFilter = searchParams.get('status') ?? undefined

  const { data, isLoading, error } = useDeliveries(apiKey, statusFilter)

  return (
    <div className="p-6 max-w-5xl w-full overflow-x-hidden min-w-0">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
        <h1 className="text-base font-semibold text-gray-900">Deliveries</h1>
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

      {isLoading && <div className="text-sm text-gray-500">Loading…</div>}

      {error && (
        <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
          {error.message}
        </div>
      )}

      {data && (
        <>
          <p className="text-xs text-gray-400 mb-3">{data.total.toLocaleString()} total</p>
          {data.items.length === 0 ? (
            <div className="py-10 text-center text-sm text-gray-400">No deliveries found.</div>
          ) : (
            <div className="space-y-1.5">
              {data.items.map(d => (
                <DeliveryRow key={d.id} delivery={d} apiKey={apiKey} />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
