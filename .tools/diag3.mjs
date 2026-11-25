import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  recordVideo: { dir: './rawtest', size: { width: 1440, height: 900 } },
  acceptDownloads: true,
  locale: 'fa-IR',
})
const page = await ctx.newPage()
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 400)) })
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
page.on('response', (r) => { if (r.url().includes('/api/')) console.log('[resp]', r.status(), r.url().slice(0, 110)) })

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
}
await page.waitForTimeout(2200)
console.log('dash token', await page.evaluate(() => (localStorage.getItem('fp_crm_token') || '').slice(0, 8)))

await page.goto(`${BASE}/crm/requests`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(4000)
console.log('rows after 4s', await page.locator('tbody tr').count())
console.log('api from page', await page.evaluate(async () => {
  const t = localStorage.getItem('fp_crm_token')
  const r = await fetch('/api/v1/requests?per_page=100', { headers: { Accept: 'application/json', Authorization: `Bearer ${t}` } })
  const j = await r.json()
  return { status: r.status, total: j?.data?.total, items: j?.data?.items?.length }
}))
console.log((await page.locator('body').innerText()).slice(0, 300).replace(/\n+/g, ' | '))
await ctx.close()
await browser.close()
