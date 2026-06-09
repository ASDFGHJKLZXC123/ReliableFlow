export type JobStatus =
  | 'pending'
  | 'running'
  | 'succeeded'
  | 'failed'
  | 'dead_letter'
  | 'canceled'

export interface Job {
  id: string
  workspace_id: string
  job_type: string
  status: JobStatus
  payload: Record<string, unknown> | null
  idempotency_key: string | null
  run_after: string | null
  created_at: string
  updated_at: string
}

export interface JobListRead {
  items: Job[]
  total: number
}

export interface Schedule {
  id: string
  workspace_id: string
  name: string
  job_type: string
  cron_expression: string
  payload_template_json: Record<string, unknown>
  is_active: boolean
  last_run_at: string | null
  next_run_at: string
  created_at: string
  updated_at: string
}

export interface ScheduleListRead {
  items: Schedule[]
  total: number
}

export interface WebhookEndpoint {
  id: string
  workspace_id: string
  name: string
  url: string
  secret: string
  event_types: string[]
  is_active: boolean
  max_attempts: number
  timeout_seconds: number
  created_at: string
  updated_at: string
}

export interface WebhookDelivery {
  id: string
  workspace_id: string
  job_id: string
  endpoint_id: string
  event_type: string
  status: string
  payload_json: Record<string, unknown>
  next_attempt_at: string
  attempt_count: number
  max_attempts: number
  created_at: string
  updated_at: string
}

export interface WebhookDeliveryListRead {
  items: WebhookDelivery[]
  total: number
}

export interface WebhookDeliveryAttempt {
  id: string
  delivery_id: string
  attempt_number: number
  request_url: string
  request_headers_json: Record<string, unknown>
  request_body_hash: string
  response_status_code: number | null
  response_body_preview: string | null
  error_message: string | null
  latency_ms: number | null
  created_at: string
}

export interface MetricsSummary {
  workspace_id: string
  jobs_by_status: Record<string, number>
  webhook_deliveries_by_status: Record<string, number>
  schedules_by_status: { active: number; inactive: number }
  dead_letter_jobs: number
  dead_letter_webhooks: number
  totals: {
    jobs: number
    webhook_deliveries: number
    schedules: number
  }
}
