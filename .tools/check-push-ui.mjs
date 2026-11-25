import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await browser.newPage({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })
page.on('pageerror', (e) => console.log('PAGEERROR', e.message))
page.on('response', async (r) => {
  if (r.url().includes('/integrations/novatel/customers/')) console.log('NET', r.status(), r.url().replace(BASE, ''))
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const ins = page.locator('input')
  if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
  if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await page.waitForTimeout(1200)
await page.goto(`${BASE}/crm/customers`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2000)
await page.locator('tbody tr').first().click()
await page.waitForTimeout(2400)
const btn = page.getByRole('button', { name: 'ارسال به CRM نواتل' })
console.log('button count:', await btn.count())
await btn.first().click()
await page.waitForTimeout(3000)
const body = await page.locator('body').innerText()
console.log('toast:', body.split('\n').filter((l) => l.includes('نواتل')).slice(0, 3).join(' | '))
await browser.close()
