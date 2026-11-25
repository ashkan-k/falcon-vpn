import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  recordVideo: { dir: './rawtest2', size: { width: 1440, height: 900 } },
  acceptDownloads: true,
  locale: 'fa-IR',
})
const page = await ctx.newPage()
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 300)) })
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 300)))
page.on('response', async (r) => {
  if (r.url().includes('/api/v1/compliance') || r.url().includes('/api/v1/auth')) {
    let body = ''
    try { body = (await r.text()).slice(0, 160) } catch { body = '<no body>' }
    console.log('[resp]', r.status(), r.url().replace(BASE, ''), body.replace(/\s+/g, ' '))
  }
})
page.on('requestfailed', (r) => console.log('[failed]', r.url().replace(BASE, ''), r.failure()?.errorText))

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
}
await page.waitForTimeout(2200)

const t0 = Date.now()
await page.goto(`${BASE}/crm/compliance`, { waitUntil: 'domcontentloaded' })
for (let i = 0; i < 20; i++) {
  const n = await page.locator('tbody tr').count()
  const stat = await page.locator('body').innerText()
  console.log(`t=${((Date.now() - t0) / 1000).toFixed(1)}s rows=${n} hasItemsText=${/۳۰ بند/.test(stat)}`)
  if (n >= 5) break
  await page.waitForTimeout(1500)
}
await ctx.close()
await browser.close()
