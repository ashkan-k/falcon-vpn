import { expect, test } from '@playwright/test';
import * as path from 'path';
import { e2eLoginToken } from '../helpers/env';

const BASE = process.env.E2E_BASE_URL || 'http://127.0.0.1:8001';
const TOKEN = e2eLoginToken(path.resolve(__dirname, '../..'));
const ADMIN_ID = process.env.E2E_ADMIN_ID || '1';

test('referral sms prerequisites smoke', async ({ page }) => {
  await page.goto(
    `${BASE}/e2e/login?token=${encodeURIComponent(TOKEN)}&admin_id=${encodeURIComponent(ADMIN_ID)}`,
    { waitUntil: 'domcontentloaded' }
  );
  await page.goto(`${BASE}/admin/bcommerce/my-referral-link`, { waitUntil: 'domcontentloaded' });
  await expect(page.locator('[data-testid="referral-invite-sms-automation-warning"]')).toBeVisible();
  await expect(page.locator('[data-testid="referral-sms-prerequisites"]')).toBeVisible();
  await page.screenshot({ path: 'test-results/e2e/referral-sms-prereq-smoke.png', fullPage: true });
});
