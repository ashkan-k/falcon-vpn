import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, locale: 'fa-IR' })
const page = await context.newPage()
page.on('pageerror', (e) => console.log('PAGEERROR', e.message))
page.on('response', async (r) => {
  const u = r.url()
  if (u.includes('/api/v1/') && (r.status() >= 400 || u.includes('/calls'))) {
    console.log('API', r.request().method(), r.status(), u.replace(BASE, ''))
  }
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
console.log('password inputs:', await page.locator('input[type=password]').count())
if (await page.locator('input[type=password]').count()) {
  const ins = page.locator('input')
  console.log('inputs:', await ins.count())
  if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
  if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await page.waitForTimeout(1800)
console.log('after login url:', page.url())

await page.goto(`${BASE}/crm/calls`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2500)
console.log('rows:', await page.locator('tbody tr').count())
console.log('url now:', page.url())
await page.screenshot({ path: '..\\docs\\qa\\diag-demo.png' })
await browser.close()
