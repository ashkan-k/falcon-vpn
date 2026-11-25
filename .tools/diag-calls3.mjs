import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 200)))
page.on('response', async (r) => {
  if (r.url().includes('/api/v1/calls')) console.log('[resp]', r.status(), r.request().method(), r.url().replace(BASE, ''))
})
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1200)
await page.goto(`${BASE}/crm/calls`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(3500)
console.log('rows before:', await page.locator('tbody tr').count())

await page.locator('button').filter({ hasText: 'ثبت تماس' }).first().click()
await page.waitForTimeout(1000)
const modal = page.locator('.fixed').filter({ hasText: 'ثبت تماس جدید' }).first()
await modal.locator('input').first().fill('09998887766')
await modal.locator('input').nth(1).fill('')
await modal.locator('input').nth(2).fill('95')
await page.locator('.fixed').filter({ hasText: 'ثبت تماس جدید' }).last().locator('button').filter({ hasText: 'ثبت تماس' }).click()
await page.waitForTimeout(3500)

console.log('rows after:', await page.locator('tbody tr').count())
const body = await page.locator('body').innerText()
console.log('visible 09998887766:', body.includes('09998887766'))
console.log('toast text:', await page.locator('text=تماس جدید ثبت شد').count())
console.log('first 3 rows:', JSON.stringify(await page.locator('tbody tr').evaluateAll((els) => els.slice(0, 3).map((e) => e.innerText.replace(/\s+/g, ' ').slice(0, 80))), null, 1))
console.log('pagination:', await page.locator('body').innerText().then((t) => (t.match(/صفحه[^\n]*/g) || []).slice(0, 3)))
await browser.close()
