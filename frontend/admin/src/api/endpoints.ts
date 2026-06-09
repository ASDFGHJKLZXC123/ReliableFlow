export const API_PATHS = {
  metricsSummary: '/api/v1/metrics/summary',
  jobs: '/api/v1/jobs',
  job: '/api/v1/jobs/{id}',
  webhookEndpoints: '/api/v1/webhook-endpoints',
  webhookDeliveries: '/api/v1/webhook-deliveries',
  webhookDeliveryAttempts: '/api/v1/webhook-deliveries/{id}/attempts',
  deadLetterJobs: '/api/v1/dead-letter/jobs',
  deadLetterJobReplay: '/api/v1/dead-letter/jobs/{id}/replay',
  deadLetterWebhooks: '/api/v1/dead-letter/webhooks',
  deadLetterWebhookReplay: '/api/v1/dead-letter/webhooks/{id}/replay',
  schedules: '/api/v1/schedules',
  schedule: '/api/v1/schedules/{id}',
} as const

export function apiPath(path: string, id: string): string {
  return path.replace('{id}', encodeURIComponent(id))
}
