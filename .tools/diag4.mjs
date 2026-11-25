import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'fa-IR' })
const page = await ctx.newPage()
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 500)) })

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(800)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1500)

await page.goto(`${BASE}/crm/requests`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2500)

console.log(await page.evaluate(async () => {
  const api = await import('/src/lib/api.ts')
  const mock = await import('/src/lib/mock.ts')
  const out = {}
  try {
    const d = await api.apiGet('/requests', { q: '', status: '', type: '', sla_state: '', per_page: 100 })
    out.apiGet = { items: d?.items?.length, total: d?.total }
  } catch (e) { out.apiGet = 'ERR ' + e.message }
  try {
    const m = mock.mockGet('/requests', { per_page: '100' })
    out.mockGet = m === null ? null : { items: m?.items?.length, total: m?.total }
  } catch (e) { out.mockGet = 'ERR ' + e.message }
  return out
}))
await browser.close()
