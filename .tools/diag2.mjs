import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
const page = await ctx.newPage()
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 500)) })
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
page.on('response', (r) => { if (r.url().includes('/api/')) console.log('[resp]', r.status(), r.url().slice(0, 120)) })

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(800)
await page.click('button[type=submit]')
await page.waitForTimeout(4000)
console.log('after login url', page.url())
console.log('token', await page.evaluate(() => (localStorage.getItem('fp_crm_token') || '').slice(0, 8)))

await page.goto(`${BASE}/crm/requests`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(5000)
const txt = await page.locator('body').innerText()
console.log('rows', await page.locator('tbody tr').count())
console.log(txt.slice(0, 700))
await browser.close()
