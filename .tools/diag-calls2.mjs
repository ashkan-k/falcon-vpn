import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1200)
await page.goto(`${BASE}/crm/calls`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(3500)

const btns = await page.locator('button').evaluateAll((els) => els.map((e) => (e.innerText || '').trim()).filter(Boolean).slice(0, 12))
console.log('buttons:', JSON.stringify(btns))
await page.locator('button').filter({ hasText: 'ثبت تماس' }).first().click()
await page.waitForTimeout(1200)
console.log('fixed count:', await page.locator('.fixed').count())
console.log('modal title:', await page.locator('.fixed h3').first().innerText().catch(() => 'none'))
console.log('inputs in modal:', await page.locator('.fixed input').count())
await browser.close()
