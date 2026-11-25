import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1500)
await page.goto(`${BASE}/crm/compliance`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(3500)

const state = async (tag) => {
  const s = await page.evaluate(() => ({
    rows: document.querySelectorAll('tbody tr').length,
    search: [...document.querySelectorAll('input')].map((i) => ({ ph: i.placeholder, v: i.value })),
    active: [...document.querySelectorAll('button')].filter((b) => b.className.includes('bg-prime text-primeink')).map((b) => b.textContent?.trim()).slice(0, 6),
  }))
  console.log(tag, JSON.stringify(s))
}

await state('initial')
const groupBtn = page.locator('button:not([data-nav])').filter({ hasText: 'برون‌سپاری و نظارت' }).first()
console.log('groupBtn box:', await groupBtn.boundingBox())
await groupBtn.click()
await page.waitForTimeout(1500)
await state('after-group-7')

await page.locator('tbody tr').filter({ hasText: '۷-۳' }).first().locator('td').nth(1).click()
await page.waitForTimeout(1500)
await state('modal-open')
await page.keyboard.press('Escape')
await page.waitForTimeout(900)
await state('after-escape')

await browser.close()
