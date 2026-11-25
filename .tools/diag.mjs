import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
const page = await ctx.newPage()
page.on('console', (m) => console.log('[console]', m.type(), m.text().slice(0, 400)))
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
page.on('response', (r) => { if (r.url().includes('/api/')) console.log('[resp]', r.status(), r.url()) })
await page.goto(`${BASE}/crm/requests`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(5000)
console.log('--- text ---')
console.log((await page.locator('body').innerText()).slice(0, 800))
console.log('rows', await page.locator('tbody tr').count())
await browser.close()
