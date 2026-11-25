import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
page.on('console', (m) => { if (m.type() === 'error') console.log('[console]', m.text().slice(0, 300)) })
page.on('pageerror', (e) => console.log('[pageerror]', e.message.slice(0, 300)))
page.on('response', async (r) => {
  if (r.url().includes('/api/v1/calls')) {
    let b = ''
    try { b = (await r.text()).slice(0, 120) } catch {}
    console.log('[resp]', r.status(), r.request().method(), r.url().replace(BASE, ''), b.replace(/\s+/g, ' '))
  }
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1500)
await page.goto(`${BASE}/crm/calls`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(4000)
console.log('rows before', await page.locator('tbody tr').count())

await page.getByRole('button', { name: 'ثبت تماس' }).first().click()
await page.waitForTimeout(800)
const modal = page.locator('.fixed').last()
await modal.locator('input').first().fill('09998887766')
await modal.locator('input').nth(2).fill('77')
await page.getByRole('button', { name: 'ثبت تماس' }).last().click()
await page.waitForTimeout(3000)
console.log('toast:', await page.locator('.fixed').first().innerText().catch(() => 'n/a'))
console.log('rows after', await page.locator('tbody tr').count())
const txt = await page.locator('body').innerText()
console.log('has 09998887766:', txt.includes('09998887766'))
console.log('first rows:', await page.locator('tbody tr').evaluateAll((els) => els.slice(0, 3).map((e) => e.innerText.replace(/\s+/g, ' ').slice(0, 90))))
await browser.close()
