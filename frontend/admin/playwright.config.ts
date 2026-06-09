import { defineConfig, devices } from '@playwright/test'

const PORT = 4173
const BASE_URL = `http://127.0.0.1:${PORT}`
const SHOULD_START_WEBSERVER = process.env.PW_NO_WEBSERVER !== '1'
const CHROMIUM_LAUNCH_ARGS = [
  '--no-sandbox',
  '--disable-setuid-sandbox',
  '--disable-dev-shm-usage',
  '--disable-gpu',
]

export default defineConfig({
  testDir: './tests',
  timeout: 30_000,
  use: {
    baseURL: BASE_URL,
    headless: true,
    viewport: { width: 1440, height: 960 },
    launchOptions: {
      args: CHROMIUM_LAUNCH_ARGS,
    },
  },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        browserName: 'chromium',
      },
    },
  ],
  ...(SHOULD_START_WEBSERVER
    ? {
        webServer: {
          command: `npm run dev -- --port ${PORT}`,
          url: BASE_URL,
          reuseExistingServer: true,
          timeout: 120_000,
        },
      }
    : {}),
})
