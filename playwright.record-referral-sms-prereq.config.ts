import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './delivery',
  testMatch: /task-referral-sms-prereq-smoke\.spec\.ts/,
  outputDir: '../test-results/referral-sms-prereq',
  fullyParallel: false,
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 20_000 },
  retries: 0,
  reporter: [['list']],
  use: {
    baseURL: process.env.E2E_BASE_URL ?? 'http://127.0.0.1:8001',
    locale: 'fa-IR',
    viewport: { width: 1440, height: 900 },
    screenshot: 'only-on-failure',
    actionTimeout: 20_000,
    navigationTimeout: 60_000,
  },
  projects: [{ name: 'chromium', use: { channel: 'chrome' } }],
});
