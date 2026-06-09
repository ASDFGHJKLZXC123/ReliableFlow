import { expect, test } from '@playwright/test'
import fs from 'node:fs'
import path from 'node:path'

import type { Page, Route } from '@playwright/test'

const SCREENSHOT_DIR = path.resolve(process.cwd(), '..', '..', 'docs', 'screenshots')
const DEAD_LETTER_JOB_ID = 'b0000000-0000-0000-0000-000000000005'
const DEAD_LETTER_WEBHOOK_ID = 'e0000000-0000-0000-0000-000000000003'

function screenshotPath(filename: string): string {
  fs.mkdirSync(SCREENSHOT_DIR, { recursive: true })
  return path.join(SCREENSHOT_DIR, filename)
}

function mockModeInitScript(): string {
  return `localStorage.removeItem("rf_admin_api_key");`
}

function apiModeInitScript(apiKey: string): string {
  return `localStorage.setItem("rf_admin_api_key", ${JSON.stringify(apiKey)});`
}

async function mockDeadLetterResponses(page: {
  route: (url: string | RegExp, handler: (route: Route) => Promise<void> | void) => Promise<void>
}) {
  const deadLetterJobsPayload = {
    items: [
      {
        id: DEAD_LETTER_JOB_ID,
        workspace_id: 'a0000000-0000-0000-0000-000000000001',
        job_type: 'http.request',
        status: 'dead_letter',
        payload: { url: 'https://api.partner.com/notify', method: 'POST' },
        idempotency_key: null,
        run_after: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ],
    total: 1,
  }

  const deadLetterWebhooksPayload = {
    items: [
      {
        id: DEAD_LETTER_WEBHOOK_ID,
        workspace_id: 'a0000000-0000-0000-0000-000000000001',
        job_id: 'd123',
        endpoint_id: 'ep001',
        event_type: 'job.failed',
        status: 'dead_letter',
        payload_json: {},
        next_attempt_at: new Date().toISOString(),
        attempt_count: 5,
        max_attempts: 5,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
    ],
    total: 1,
  }

  await page.route('**/api/v1/dead-letter/jobs', route => {
    void route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(deadLetterJobsPayload),
    })
  })

  await page.route('**/api/v1/dead-letter/webhooks', route => {
    void route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(deadLetterWebhooksPayload),
    })
  })

  return { deadLetterJobsPayload, deadLetterWebhooksPayload }
}

async function expectNoHorizontalOverflow(page: Page) {
  const widths = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }))
  expect(widths.scrollWidth).toBeLessThanOrEqual(widths.clientWidth)
}

test('queue overview renders in mock mode with mock banner', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())
  await page.goto('/')

  await expect(page.getByText('Mock mode')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Queue Overview' })).toBeVisible()

  await page.screenshot({
    path: screenshotPath('capstone-7-home-mock-mode.png'),
    fullPage: true,
  })
})

test('jobs list renders in mock mode', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())
  await page.goto('/jobs')

  await expect(page.getByRole('heading', { name: 'Jobs' })).toBeVisible()
  await expect(page.getByRole('link', { name: /webhook\.send/ }).first()).toBeVisible()

  await page.screenshot({
    path: screenshotPath('capstone-7-jobs-mock-mode.png'),
    fullPage: true,
  })
})

test('job detail renders payload and mock attempt history notice', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())
  await page.goto('/jobs/b0000000-0000-0000-0000-000000000001')

  await expect(page.getByRole('heading', { name: 'webhook.send' })).toBeVisible()
  await expect(page.locator('pre')).toContainText('"event": "order.created"')
  await expect(page.getByText('attempt history is server-side only')).toBeVisible()

  await page.screenshot({
    path: screenshotPath('capstone-7-job-detail-mock-mode.png'),
    fullPage: true,
  })
})

test('dead-letter replay uses the POST replay endpoint', async ({ page }) => {
  await page.addInitScript(apiModeInitScript('proof-work-key'))
  await mockDeadLetterResponses(page)

  const replayRequestPromise = page.waitForRequest(req =>
    /\/api\/v1\/dead-letter\/(jobs|webhooks)\/[^/]+\/replay$/.test(req.url()) &&
    req.method() === 'POST',
  )

  await page.route('**/api/v1/dead-letter/jobs/*/replay', route => {
    const requestId = route.request().url().match(
      /\/api\/v1\/dead-letter\/jobs\/([^/]+)\/replay$/,
    )?.[1]

    if (requestId === DEAD_LETTER_JOB_ID) {
      void route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: requestId,
          workspace_id: 'a0000000-0000-0000-0000-000000000001',
          job_type: 'http.request',
          status: 'pending',
          payload: { url: 'https://api.partner.com/notify', method: 'POST' },
          idempotency_key: null,
          run_after: null,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }),
      })
      return
    }

    void route.abort()
  })

  await page.route('**/api/v1/dead-letter/webhooks/*/replay', route => {
    const requestId = route.request().url().match(
      /\/api\/v1\/dead-letter\/webhooks\/([^/]+)\/replay$/,
    )?.[1]

    if (requestId === DEAD_LETTER_WEBHOOK_ID) {
      void route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          id: requestId,
          workspace_id: 'a0000000-0000-0000-0000-000000000001',
          job_id: 'd123',
          endpoint_id: 'ep001',
          event_type: 'job.failed',
          status: 'pending',
          payload_json: {},
          next_attempt_at: new Date().toISOString(),
          attempt_count: 0,
          max_attempts: 5,
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
        }),
      })
      return
    }

    void route.abort()
  })

  await page.goto('/dead-letter')
  await expect(page.getByRole('heading', { name: 'Dead Letter Queue' })).toBeVisible()

  const firstReplayButton = page.locator('button', { hasText: 'Replay' }).first()
  await expect(firstReplayButton).toBeVisible()
  await firstReplayButton.click()
  const replayRequest = await replayRequestPromise

  expect(replayRequest.url()).toMatch(/\/api\/v1\/dead-letter\/jobs\/[^/]+\/replay$/)
  expect(replayRequest.method()).toBe('POST')

  await page.screenshot({
    path: screenshotPath('capstone-7-dead-letter-replay-mock-api.png'),
    fullPage: true,
  })
})

test('optional webhook endpoints and schedules smoke checks', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())

  await page.goto('/webhook-endpoints')
  await expect(page.getByRole('heading', { name: 'Webhook Endpoints' })).toBeVisible()
  await page.screenshot({
    path: screenshotPath('capstone-7-webhook-endpoints-mock-mode.png'),
    fullPage: true,
  })

  await page.goto('/schedules')
  await expect(page.getByRole('heading', { name: 'Schedules' })).toBeVisible()
  await page.screenshot({
    path: screenshotPath('capstone-7-schedules-mock-mode.png'),
    fullPage: true,
  })
})

test('deliveries page renders in mock mode', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())
  await page.goto('/deliveries')
  await expect(page.getByRole('heading', { name: 'Deliveries' })).toBeVisible()

  await page.screenshot({
    path: screenshotPath('capstone-7-deliveries-mock-mode.png'),
    fullPage: true,
  })
})

test('job detail handles auth and not-found errors clearly', async ({ page }) => {
  await page.addInitScript(apiModeInitScript('proof-work-key'))

  await page.route('**/api/v1/jobs/*', route => {
    if (route.request().method() === 'GET') {
      void route.fulfill({
        status: 401,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Invalid API key' }),
      })
      return
    }
    void route.continue()
  })

  await page.goto('/jobs/b0000000-0000-0000-0000-000000000001')
  await expect(
    page.getByText('Authentication required: set a valid API key to load job detail from the live API.'),
  ).toBeVisible()

  await page.unroute('**/api/v1/jobs/*')
  await page.route('**/api/v1/jobs/*', route => {
    if (route.request().method() !== 'GET') {
      void route.continue()
      return
    }
    void route.fulfill({
      status: 404,
      contentType: 'application/json',
      body: JSON.stringify({ detail: 'Job not found' }),
    })
  })

  await page.goto('/jobs/00000000-0000-0000-0000-000000000999')
  await expect(page.getByText('Job not found. The job may have been deleted')).toBeVisible()
})

test('dead-letter replay shows clear message when replay target is already gone', async ({ page }) => {
  await page.addInitScript(apiModeInitScript('proof-work-key'))

  await page.route('**/api/v1/dead-letter/jobs', route =>
    void route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          {
            id: DEAD_LETTER_JOB_ID,
            workspace_id: 'a0000000-0000-0000-0000-000000000001',
            job_type: 'http.request',
            status: 'dead_letter',
            payload: { url: 'https://api.partner.com/notify', method: 'POST' },
            idempotency_key: null,
            run_after: null,
            created_at: new Date().toISOString(),
            updated_at: new Date().toISOString(),
          },
        ],
        total: 1,
      }),
    }),
  )
  await page.route('**/api/v1/dead-letter/jobs/*/replay', route => {
    const requestId = route.request().url().match(
      /\/api\/v1\/dead-letter\/jobs\/([^/]+)\/replay$/,
    )?.[1]
    if (requestId === DEAD_LETTER_JOB_ID) {
      void route.fulfill({
        status: 404,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'Job not found' }),
      })
      return
    }
    void route.continue()
  })

  await page.goto('/dead-letter')
  const replayButton = page.locator('button', { hasText: 'Replay' }).first()
  await expect(replayButton).toBeVisible()
  await replayButton.click()

  await expect(page.getByText('already replayed or removed')).toBeVisible()
})

test('dashboard pages do not overflow horizontally at 768px', async ({ page }) => {
  await page.addInitScript(mockModeInitScript())
  await page.setViewportSize({ width: 768, height: 960 })

  const routes = [
    '/',
    '/jobs',
    '/jobs/b0000000-0000-0000-0000-000000000001',
    '/webhook-endpoints',
    '/deliveries',
    '/dead-letter',
    '/schedules',
  ]

  for (const route of routes) {
    await page.goto(route)
    await expectNoHorizontalOverflow(page)
  }
})
