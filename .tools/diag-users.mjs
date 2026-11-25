import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })).newPage()
page.on('pageerror', (e) => console.log('PAGEERROR', e.message))
page.on('response', async (r) => {
  if (r.url().includes('/api/v1/users')) console.log('API', r.request().method(), r.status(), (await r.text().catch(() => '')).slice(0, 200))
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const inputs = page.locator('input')
  if (!(await inputs.nth(0).inputValue())) await inputs.nth(0).fill('m.jafari@finopal.ir')
  if (!(await inputs.nth(1).inputValue())) await inputs.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 20000 })
}
await page.waitForTimeout(1800)
await page.goto(`${BASE}/crm/users`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2000)

await page.getByRole('button', { name: 'کاربر جدید' }).first().click()
await page.waitForTimeout(900)
const m = page.locator('div.fixed', { hasText: 'ایجاد کاربر جدید' }).last()
console.log('modal count', await m.count(), 'inputs', await m.locator('input').count())

const stamp = String(Date.now()).slice(-6)
const email = `qa.${stamp}@finopal.ir`
await m.locator('label', { hasText: 'نام کامل' }).locator('input').fill(`کاربر تست ${stamp}`)
await m.locator('label', { hasText: 'ایمیل سازمانی' }).locator('input').fill(email)
await m.locator('label', { hasText: 'رمز عبور موقت' }).locator('input').fill('secret123')
await page.waitForTimeout(300)
console.log('values:', await m.locator('input').evaluateAll((els) => els.map((e) => e.value)))
await m.getByRole('button', { name: 'ایجاد کاربر' }).click()
await page.waitForTimeout(3000)
console.log('modal still open?', await m.isVisible().catch(() => false))
console.log('body has email?', (await page.locator('body').innerText()).includes(email))
console.log('toast:', await page.locator('div').filter({ hasText: /خطا|شد/ }).last().innerText().catch(() => 'n/a'))
await page.screenshot({ path: '..\\docs\\qa\\diag-users.png' })
await browser.close()
