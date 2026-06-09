import type {
  Job,
  JobListRead,
  MetricsSummary,
  Schedule,
  ScheduleListRead,
  WebhookDelivery,
  WebhookDeliveryAttempt,
  WebhookDeliveryListRead,
  WebhookEndpoint,
} from './types.ts'

const WS = 'a0000000-0000-0000-0000-000000000001'

export const mockMetricsSummary: MetricsSummary = {
  workspace_id: WS,
  jobs_by_status: { pending: 12, running: 2, succeeded: 847, failed: 5, dead_letter: 3, canceled: 1 },
  webhook_deliveries_by_status: { pending: 4, sending: 1, succeeded: 712, failed: 8, dead_letter: 2 },
  schedules_by_status: { active: 4, inactive: 1 },
  dead_letter_jobs: 3,
  dead_letter_webhooks: 2,
  totals: { jobs: 870, webhook_deliveries: 727, schedules: 5 },
}

const T = {
  now: new Date().toISOString(),
  m1h: new Date(Date.now() - 3_600_000).toISOString(),
  m2h: new Date(Date.now() - 7_200_000).toISOString(),
  m6h: new Date(Date.now() - 21_600_000).toISOString(),
  m1d: new Date(Date.now() - 86_400_000).toISOString(),
  p1d: new Date(Date.now() + 86_400_000).toISOString(),
}

export const mockJobs: Job[] = [
  {
    id: 'b0000000-0000-0000-0000-000000000001',
    workspace_id: WS,
    job_type: 'webhook.send',
    status: 'pending',
    payload: { event: 'order.created', order_id: 'ord_101' },
    idempotency_key: 'ord_101_created',
    run_after: null,
    created_at: T.m1h,
    updated_at: T.m1h,
  },
  {
    id: 'b0000000-0000-0000-0000-000000000002',
    workspace_id: WS,
    job_type: 'report.generate',
    status: 'running',
    payload: { report_type: 'weekly_summary', send_to: 'ops@example.com' },
    idempotency_key: null,
    run_after: null,
    created_at: T.m2h,
    updated_at: T.m1h,
  },
  {
    id: 'b0000000-0000-0000-0000-000000000003',
    workspace_id: WS,
    job_type: 'email.mock_send',
    status: 'succeeded',
    payload: { to: 'user@example.com', subject: 'Your report is ready' },
    idempotency_key: null,
    run_after: null,
    created_at: T.m6h,
    updated_at: T.m6h,
  },
  {
    id: 'b0000000-0000-0000-0000-000000000004',
    workspace_id: WS,
    job_type: 'webhook.send',
    status: 'failed',
    payload: { event: 'payment.failed', payment_id: 'pay_555' },
    idempotency_key: null,
    run_after: null,
    created_at: T.m1d,
    updated_at: T.m6h,
  },
  {
    id: 'b0000000-0000-0000-0000-000000000005',
    workspace_id: WS,
    job_type: 'csv.import_mock',
    status: 'dead_letter',
    payload: { file_key: 's3://bucket/imports/2026-06-01.csv' },
    idempotency_key: null,
    run_after: null,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
  {
    id: 'b0000000-0000-0000-0000-000000000006',
    workspace_id: WS,
    job_type: 'http.request',
    status: 'dead_letter',
    payload: { url: 'https://api.partner.com/notify', method: 'POST' },
    idempotency_key: null,
    run_after: null,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
]

export const mockJobsListRead: JobListRead = { items: mockJobs, total: mockJobs.length }

export const mockDeadLetterJobs: JobListRead = {
  items: mockJobs.filter(j => j.status === 'dead_letter'),
  total: mockJobs.filter(j => j.status === 'dead_letter').length,
}

const EP1 = 'd0000000-0000-0000-0000-000000000001'

export const mockEndpoints: WebhookEndpoint[] = [
  {
    id: EP1,
    workspace_id: WS,
    name: 'Fulfillment System',
    url: 'https://fulfillment.example.com/webhooks/reliableflow',
    secret: 'rf_whsec_***',
    event_types: ['job.succeeded', 'job.failed'],
    is_active: true,
    max_attempts: 5,
    timeout_seconds: 10,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
  {
    id: 'd0000000-0000-0000-0000-000000000002',
    workspace_id: WS,
    name: 'CRM Sync',
    url: 'https://crm.example.com/events',
    secret: 'rf_whsec_***',
    event_types: ['job.succeeded'],
    is_active: true,
    max_attempts: 3,
    timeout_seconds: 5,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
  {
    id: 'd0000000-0000-0000-0000-000000000003',
    workspace_id: WS,
    name: 'Legacy ERP (inactive)',
    url: 'https://erp.internal.example.com/hooks',
    secret: 'rf_whsec_***',
    event_types: ['job.succeeded', 'job.failed'],
    is_active: false,
    max_attempts: 5,
    timeout_seconds: 30,
    created_at: T.m1d,
    updated_at: T.m6h,
  },
]

const DL_ID = 'e0000000-0000-0000-0000-000000000003'

export const mockDeliveries: WebhookDelivery[] = [
  {
    id: 'e0000000-0000-0000-0000-000000000001',
    workspace_id: WS,
    job_id: 'b0000000-0000-0000-0000-000000000003',
    endpoint_id: EP1,
    event_type: 'job.succeeded',
    status: 'succeeded',
    payload_json: { event: 'job.succeeded', job_id: 'b0000000-0000-0000-0000-000000000003' },
    next_attempt_at: T.m6h,
    attempt_count: 1,
    max_attempts: 5,
    created_at: T.m6h,
    updated_at: T.m6h,
  },
  {
    id: 'e0000000-0000-0000-0000-000000000002',
    workspace_id: WS,
    job_id: 'b0000000-0000-0000-0000-000000000004',
    endpoint_id: EP1,
    event_type: 'job.failed',
    status: 'failed',
    payload_json: { event: 'job.failed', job_id: 'b0000000-0000-0000-0000-000000000004' },
    next_attempt_at: T.m1h,
    attempt_count: 3,
    max_attempts: 5,
    created_at: T.m1d,
    updated_at: T.m1h,
  },
  {
    id: DL_ID,
    workspace_id: WS,
    job_id: 'b0000000-0000-0000-0000-000000000005',
    endpoint_id: EP1,
    event_type: 'job.failed',
    status: 'dead_letter',
    payload_json: { event: 'job.failed', job_id: 'b0000000-0000-0000-0000-000000000005' },
    next_attempt_at: T.m1d,
    attempt_count: 5,
    max_attempts: 5,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
  {
    id: 'e0000000-0000-0000-0000-000000000004',
    workspace_id: WS,
    job_id: 'b0000000-0000-0000-0000-000000000006',
    endpoint_id: 'd0000000-0000-0000-0000-000000000002',
    event_type: 'job.failed',
    status: 'dead_letter',
    payload_json: { event: 'job.failed', job_id: 'b0000000-0000-0000-0000-000000000006' },
    next_attempt_at: T.m1d,
    attempt_count: 5,
    max_attempts: 5,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
]

export const mockDeliveriesListRead: WebhookDeliveryListRead = {
  items: mockDeliveries,
  total: mockDeliveries.length,
}

export const mockDeadLetterWebhooks: WebhookDeliveryListRead = {
  items: mockDeliveries.filter(d => d.status === 'dead_letter'),
  total: mockDeliveries.filter(d => d.status === 'dead_letter').length,
}

export const mockDeliveryAttempts: WebhookDeliveryAttempt[] = [
  {
    id: 'f0000000-0000-0000-0000-000000000001',
    delivery_id: DL_ID,
    attempt_number: 1,
    request_url: 'https://fulfillment.example.com/webhooks/reliableflow',
    request_headers_json: {
      'Content-Type': 'application/json',
      'X-ReliableFlow-Event': 'job.failed',
      'X-ReliableFlow-Signature': 'sha256=abc123',
    },
    request_body_hash: 'sha256:abc123def456',
    response_status_code: 500,
    response_body_preview: 'Internal Server Error',
    error_message: null,
    latency_ms: 312,
    created_at: T.m1d,
  },
  {
    id: 'f0000000-0000-0000-0000-000000000002',
    delivery_id: DL_ID,
    attempt_number: 2,
    request_url: 'https://fulfillment.example.com/webhooks/reliableflow',
    request_headers_json: {
      'Content-Type': 'application/json',
      'X-ReliableFlow-Event': 'job.failed',
      'X-ReliableFlow-Signature': 'sha256=def456',
    },
    request_body_hash: 'sha256:abc123def456',
    response_status_code: null,
    response_body_preview: null,
    error_message: 'Connection timeout after 10s',
    latency_ms: 10_001,
    created_at: T.m6h,
  },
]

export const mockSchedules: Schedule[] = [
  {
    id: 'c0000000-0000-0000-0000-000000000001',
    workspace_id: WS,
    name: 'Daily failed webhook summary',
    job_type: 'report.generate',
    cron_expression: '0 9 * * *',
    payload_template_json: { report_type: 'failed_webhooks', send_to: 'ops@example.com' },
    is_active: true,
    last_run_at: T.m1d,
    next_run_at: T.p1d,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
  {
    id: 'c0000000-0000-0000-0000-000000000002',
    workspace_id: WS,
    name: 'Hourly retry report',
    job_type: 'report.generate',
    cron_expression: '0 * * * *',
    payload_template_json: { report_type: 'retry_summary' },
    is_active: true,
    last_run_at: T.m1h,
    next_run_at: T.now,
    created_at: T.m1d,
    updated_at: T.m1h,
  },
  {
    id: 'c0000000-0000-0000-0000-000000000003',
    workspace_id: WS,
    name: 'Nightly cleanup',
    job_type: 'csv.import_mock',
    cron_expression: '0 2 * * *',
    payload_template_json: { cleanup_type: 'expired_sessions' },
    is_active: false,
    last_run_at: T.m1d,
    next_run_at: T.p1d,
    created_at: T.m1d,
    updated_at: T.m1d,
  },
]

export const mockScheduleListRead: ScheduleListRead = {
  items: mockSchedules,
  total: mockSchedules.length,
}
