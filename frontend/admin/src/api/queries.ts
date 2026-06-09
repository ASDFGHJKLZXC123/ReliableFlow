import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { apiFetch } from './client.ts'
import { API_PATHS, apiPath } from './endpoints.ts'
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
import {
  mockDeadLetterJobs,
  mockDeadLetterWebhooks,
  mockDeliveriesListRead,
  mockDeliveryAttempts,
  mockEndpoints,
  mockJobsListRead,
  mockMetricsSummary,
  mockScheduleListRead,
} from './mockData.ts'

export function useMetricsSummary(apiKey: string | null) {
  return useQuery<MetricsSummary>({
    queryKey: ['metrics', 'summary', !!apiKey],
    queryFn: () =>
      apiKey
        ? apiFetch<MetricsSummary>(API_PATHS.metricsSummary)
        : Promise.resolve(mockMetricsSummary),
    refetchInterval: apiKey ? 30_000 : false,
  })
}

export function useJobs(apiKey: string | null, statusFilter?: string) {
  return useQuery<JobListRead>({
    queryKey: ['jobs', !!apiKey, statusFilter ?? null],
    queryFn: () => {
      if (!apiKey) {
        if (statusFilter) {
          const filtered = mockJobsListRead.items.filter(j => j.status === statusFilter)
          return Promise.resolve({ items: filtered, total: filtered.length })
        }
        return Promise.resolve(mockJobsListRead)
      }
      const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ''
      return apiFetch<JobListRead>(`${API_PATHS.jobs}${qs}`)
    },
  })
}

export function useJob(apiKey: string | null, jobId: string) {
  return useQuery<Job>({
    queryKey: ['job', jobId, !!apiKey],
    queryFn: () => {
      if (!apiKey) {
        const job = mockJobsListRead.items.find(j => j.id === jobId)
        if (!job) return Promise.reject(new Error('Job not found in mock data'))
        return Promise.resolve(job)
      }
      return apiFetch<Job>(apiPath(API_PATHS.job, jobId))
    },
    enabled: !!jobId,
  })
}

export function useWebhookEndpoints(apiKey: string | null) {
  return useQuery<WebhookEndpoint[]>({
    queryKey: ['webhook-endpoints', !!apiKey],
    queryFn: () =>
      apiKey
        ? apiFetch<WebhookEndpoint[]>(API_PATHS.webhookEndpoints)
        : Promise.resolve(mockEndpoints),
  })
}

export function useDeliveries(apiKey: string | null, statusFilter?: string) {
  return useQuery<WebhookDeliveryListRead>({
    queryKey: ['deliveries', !!apiKey, statusFilter ?? null],
    queryFn: () => {
      if (!apiKey) {
        if (statusFilter) {
          const filtered = mockDeliveriesListRead.items.filter(d => d.status === statusFilter)
          return Promise.resolve({ items: filtered, total: filtered.length })
        }
        return Promise.resolve(mockDeliveriesListRead)
      }
      const qs = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : ''
      return apiFetch<WebhookDeliveryListRead>(`${API_PATHS.webhookDeliveries}${qs}`)
    },
  })
}

export function useDeliveryAttempts(apiKey: string | null, deliveryId: string) {
  return useQuery<WebhookDeliveryAttempt[]>({
    queryKey: ['delivery-attempts', deliveryId, !!apiKey],
    queryFn: () => {
      if (!apiKey) {
        return Promise.resolve(
          mockDeliveryAttempts.filter(a => a.delivery_id === deliveryId),
        )
      }
      return apiFetch<WebhookDeliveryAttempt[]>(
        apiPath(API_PATHS.webhookDeliveryAttempts, deliveryId),
      )
    },
    enabled: !!deliveryId,
  })
}

export function useDeadLetterJobs(apiKey: string | null) {
  return useQuery<JobListRead>({
    queryKey: ['dead-letter', 'jobs', !!apiKey],
    queryFn: () =>
      apiKey
        ? apiFetch<JobListRead>(API_PATHS.deadLetterJobs)
        : Promise.resolve(mockDeadLetterJobs),
  })
}

export function useDeadLetterWebhooks(apiKey: string | null) {
  return useQuery<WebhookDeliveryListRead>({
    queryKey: ['dead-letter', 'webhooks', !!apiKey],
    queryFn: () =>
      apiKey
        ? apiFetch<WebhookDeliveryListRead>(API_PATHS.deadLetterWebhooks)
        : Promise.resolve(mockDeadLetterWebhooks),
  })
}

export function useSchedules(apiKey: string | null) {
  return useQuery<ScheduleListRead>({
    queryKey: ['schedules', !!apiKey],
    queryFn: () =>
      apiKey
        ? apiFetch<ScheduleListRead>(API_PATHS.schedules)
        : Promise.resolve(mockScheduleListRead),
  })
}

export function useReplayJob(apiKey: string | null) {
  const qc = useQueryClient()
  return useMutation<Job, Error, string>({
    mutationFn: (jobId: string) => {
      if (!apiKey) {
        const job = mockDeadLetterJobs.items.find(j => j.id === jobId)
        if (!job) return Promise.reject(new Error('Job not found'))
        return Promise.resolve({ ...job, status: 'pending' as const })
      }
      return apiFetch<Job>(apiPath(API_PATHS.deadLetterJobReplay, jobId), { method: 'POST' })
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['dead-letter', 'jobs'] })
      void qc.invalidateQueries({ queryKey: ['jobs'] })
      void qc.invalidateQueries({ queryKey: ['metrics'] })
    },
  })
}

export function useReplayWebhook(apiKey: string | null) {
  const qc = useQueryClient()
  return useMutation<WebhookDelivery, Error, string>({
    mutationFn: (deliveryId: string) => {
      if (!apiKey) {
        const d = mockDeadLetterWebhooks.items.find(x => x.id === deliveryId)
        if (!d) return Promise.reject(new Error('Delivery not found'))
        return Promise.resolve({ ...d, status: 'pending', attempt_count: 0 })
      }
      return apiFetch<WebhookDelivery>(apiPath(API_PATHS.deadLetterWebhookReplay, deliveryId), {
        method: 'POST',
      })
    },
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['dead-letter', 'webhooks'] })
      void qc.invalidateQueries({ queryKey: ['deliveries'] })
      void qc.invalidateQueries({ queryKey: ['metrics'] })
    },
  })
}

export function useSchedule(apiKey: string | null, scheduleId: string) {
  return useQuery<Schedule>({
    queryKey: ['schedule', scheduleId, !!apiKey],
    queryFn: () => {
      if (!apiKey) {
        const s = mockScheduleListRead.items.find(x => x.id === scheduleId)
        if (!s) return Promise.reject(new Error('Schedule not found'))
        return Promise.resolve(s)
      }
      return apiFetch<Schedule>(apiPath(API_PATHS.schedule, scheduleId))
    },
    enabled: !!scheduleId,
  })
}
