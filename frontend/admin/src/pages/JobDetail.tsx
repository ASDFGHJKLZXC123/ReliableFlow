import { useParams, Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { useApiKey } from '../contexts/ApiKeyContext.tsx'
import { useJob } from '../api/queries.ts'
import { ApiError } from '../api/client.ts'
import StatusBadge from '../components/StatusBadge.tsx'

function Field({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="grid grid-cols-3 gap-2 py-2.5 border-b border-gray-100 last:border-0">
      <dt className="text-xs font-medium text-gray-500 pt-0.5">{label}</dt>
      <dd className="col-span-2 text-sm text-gray-800 break-all">{value}</dd>
    </div>
  )
}

function fmtDate(iso: string): string {
  return new Date(iso).toLocaleString(undefined, {
    dateStyle: 'medium',
    timeStyle: 'medium',
  })
}

function jobDetailErrorMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return error instanceof Error ? error.message : 'Unable to load job detail. Please try again.'
  }
  if (error.status === 401) {
    return 'Authentication required: set a valid API key to load job detail from the live API.'
  }
  if (error.status === 404) {
    return 'Job not found. The job may have been deleted or may belong to a different workspace.'
  }
  return error.message
}

export default function JobDetail() {
  const { id = '' } = useParams()
  const { apiKey } = useApiKey()
  const { data: job, isLoading, error } = useJob(apiKey, id)

  return (
    <div className="p-6 max-w-3xl w-full overflow-x-hidden min-w-0">
      <Link
        to="/jobs"
        className="inline-flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 mb-5"
      >
        <ArrowLeft size={14} />
        Jobs
      </Link>

      {isLoading && <div className="text-sm text-gray-500">Loading…</div>}

      {error && (
        <div className="p-3 text-sm text-red-700 bg-red-50 border border-red-200 rounded">
          {jobDetailErrorMessage(error)}
        </div>
      )}

      {job && (
        <div className="space-y-6">
          <div className="flex items-center gap-3">
            <StatusBadge status={job.status} />
            <h1 className="text-base font-mono font-semibold text-gray-900">{job.job_type}</h1>
          </div>

          <section className="bg-white border border-gray-200 rounded px-4">
            <dl>
              <Field label="Job ID" value={<span className="font-mono text-xs">{job.id}</span>} />
              <Field label="Status" value={<StatusBadge status={job.status} />} />
              <Field label="Job type" value={<span className="font-mono">{job.job_type}</span>} />
              <Field
                label="Idempotency key"
                value={
                  job.idempotency_key ? (
                    <span className="font-mono text-xs">{job.idempotency_key}</span>
                  ) : (
                    <span className="text-gray-400">—</span>
                  )
                }
              />
              <Field
                label="Run after"
                value={
                  job.run_after ? fmtDate(job.run_after) : <span className="text-gray-400">—</span>
                }
              />
              <Field label="Created" value={fmtDate(job.created_at)} />
              <Field label="Updated" value={fmtDate(job.updated_at)} />
              <Field
                label="Workspace"
                value={<span className="font-mono text-xs">{job.workspace_id}</span>}
              />
            </dl>
          </section>

          <section>
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
              Payload
            </h2>
            <pre className="bg-gray-900 text-gray-100 rounded p-4 text-xs overflow-auto font-mono leading-relaxed max-h-72">
              {JSON.stringify(job.payload, null, 2)}
            </pre>
          </section>

          <section>
            <h2 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">
              Attempt history
            </h2>
            <p className="text-sm text-gray-500 bg-gray-50 border border-gray-200 rounded px-4 py-3">
              {apiKey
                ? 'Job attempt records are written by the worker. A read endpoint is not implemented in this release.'
                : 'In mock mode — attempt history is server-side only.'}
            </p>
          </section>
        </div>
      )}
    </div>
  )
}
