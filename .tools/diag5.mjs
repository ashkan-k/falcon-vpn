import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 } })
const page = await ctx.newPage()
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(1500)
await page.goto(`${BASE}/crm/requests`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(4000)
console.log(JSON.stringify(await page.evaluate(() => ({
  rows: document.querySelectorAll('tbody tr').length,
  inputs: [...document.querySelectorAll('input')].map((i) => ({ ph: i.placeholder, v: i.value })),
  statsText: document.body.innerText.slice(0, 300),
})), null, 2))
await browser.close()
