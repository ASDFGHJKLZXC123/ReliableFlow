import { RotateCcw } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { ApiError } from '../api/client.ts'
import {
  useDeadLetterJobs,
  useDeadLetterWebhooks,
  useReplayJob,
  useReplayWebhook,
} from '../api/queries.ts'
import StatusBadge from '../components/StatusBadge.tsx'

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' })
}

function deadLetterFetchMessage(error: unknown, resourceName: string): string {
  if (!(error instanceof ApiError)) {
    return error instanceof Error ? error.message : `Could not load ${resourceName}.`
  }
  if (error.status === 401) {
    return `Authentication required to load ${resourceName}. Set a valid API key in the top bar.`
  }
  if (error.status === 404) {
    return `${resourceName} are currently unavailable (resource not found).`
  }
  return error.message
}

function replayErrorMessage(error: unknown, typeLabel: string): string {
  if (!(error instanceof ApiError)) {
    return error instanceof Error ? error.message : `Failed to replay ${typeLabel}.`
  }
  if (error.status === 401) {
    return `Authentication required to replay ${typeLabel}. Set a valid API key in Settings.`
  }
  if (error.status === 404) {
    return `This ${typeLabel} cannot be replayed because it was not found (already replayed or removed).`
  }
  return error.message
}

export default function DeadLetter() {
  const { apiKey } = useApiKey()

  const { data: jobsData, isLoading: jobsLoading, error: jobsError } = useDeadLetterJobs(apiKey)
  const { data: whData, isLoading: whLoading, error: whError } = useDeadLetterWebhooks(apiKey)

  const replayJob = useReplayJob(apiKey)
  const replayWebhook = useReplayWebhook(apiKey)

  return (
    <div className="p-6 max-w-5xl w-full overflow-x-hidden min-w-0 space-y-10">
      <h1 className="text-base font-semibold text-gray-900">Dead Letter Queue</h1>

      {/* Dead-letter jobs */}
      <section>
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Dead-Letter Jobs
        </h2>

        {jobsLoading && <div className="text-sm text-gray-500">Loading…</div>}

        {jobsError && (
          <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
            {deadLetterFetchMessage(jobsError, 'dead-letter jobs')}
          </div>
        )}

        {jobsData && (
          <>
            {jobsData.items.length === 0 ? (
              <div className="py-6 text-center text-sm text-gray-400 bg-gray-50 border border-gray-200 rounded">
                No dead-letter jobs.
              </div>
            ) : (
              <div className="space-y-2">
                {jobsData.items.map(job => {
                  const isPending = replayJob.isPending && replayJob.variables === job.id
                  return (
                    <div
                      key={job.id}
                      className="flex flex-wrap items-center gap-3 px-4 py-3 bg-white border border-gray-200 rounded"
                    >
                      <StatusBadge status={job.status} />
                      <span className="text-sm font-mono text-gray-700 flex-1 truncate min-w-0">
                        {job.job_type}
                      </span>
                      <span className="text-xs text-gray-400 shrink-0 hidden sm:block">
                        {fmtDate(job.created_at)}
                      </span>
                      <button
                        onClick={() => replayJob.mutate(job.id)}
                        disabled={isPending}
                        className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-orange-50 border border-orange-200 text-orange-700 rounded hover:bg-orange-100 transition-colors disabled:opacity-50"
                      >
                        <RotateCcw size={12} className={isPending ? 'animate-spin' : ''} />
                        {isPending ? 'Replaying…' : 'Replay'}
                      </button>

                      {replayJob.isError && replayJob.variables === job.id && (
                        <p className="w-full text-xs text-red-600 mt-1">
                          {replayErrorMessage(replayJob.error, 'job')}
                        </p>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </>
        )}
      </section>

      {/* Dead-letter webhooks */}
      <section>
        <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">
          Dead-Letter Webhook Deliveries
        </h2>

        {whLoading && <div className="text-sm text-gray-500">Loading…</div>}

        {whError && (
          <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
            {deadLetterFetchMessage(whError, 'dead-letter webhooks')}
          </div>
        )}

        {whData && (
          <>
            {whData.items.length === 0 ? (
              <div className="py-6 text-center text-sm text-gray-400 bg-gray-50 border border-gray-200 rounded">
                No dead-letter webhook deliveries.
              </div>
            ) : (
              <div className="space-y-2">
                {whData.items.map(d => {
                  const isPending = replayWebhook.isPending && replayWebhook.variables === d.id
                  return (
                    <div
                      key={d.id}
                      className="flex flex-wrap items-center gap-3 px-4 py-3 bg-white border border-gray-200 rounded"
                    >
                      <StatusBadge status={d.status} />
                      <span className="text-xs font-mono text-gray-600 flex-1 truncate min-w-0">
                        {d.event_type}
                      </span>
                      <span className="text-xs text-gray-400 shrink-0 hidden sm:block">
                        {d.attempt_count}/{d.max_attempts} attempts · {fmtDate(d.created_at)}
                      </span>
                      <button
                        onClick={() => replayWebhook.mutate(d.id)}
                        disabled={isPending}
                        className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-orange-50 border border-orange-200 text-orange-700 rounded hover:bg-orange-100 transition-colors disabled:opacity-50"
                      >
                        <RotateCcw size={12} className={isPending ? 'animate-spin' : ''} />
                        {isPending ? 'Replaying…' : 'Replay'}
                      </button>

                      {replayWebhook.isError && replayWebhook.variables === d.id && (
                        <p className="w-full text-xs text-red-600 mt-1">
                          {replayErrorMessage(replayWebhook.error, 'webhook delivery')}
                        </p>
                      )}
                    </div>
                  )
                })}
              </div>
            )}
          </>
        )}
      </section>
    </div>
  )
}
