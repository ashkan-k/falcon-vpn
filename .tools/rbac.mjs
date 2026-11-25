import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage()
const errs = []
page.on('pageerror', (e) => errs.push(e.message))

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(800)

// ورود با نقش نماینده
const emailSel = page.locator('input').first()
await emailSel.fill('s.mohammadi@finopal.ir')
await page.locator('input[type=password]').fill('secret123')
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(2000)

const navs = await page.$$eval('button[data-nav]', (els) => els.map((e) => e.getAttribute('data-nav')))
console.log('AGENT nav:', navs.join(','))

await page.goto(`${BASE}/crm/users`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2000)
const t = await page.locator('body').innerText()
console.log('AGENT /crm/users =>', t.includes('مجاز نیست') ? '403 page' : 'LEAK: ' + t.slice(0, 120))

await page.goto(`${BASE}/crm/compliance`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2200)
console.log('AGENT /crm/compliance =>', (await page.locator('table').count()) > 0 ? 'table rendered' : 'NO TABLE')

// ورود مدیر
await page.evaluate(() => localStorage.clear())
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(700)
await page.locator('input').first().fill('m.jafari@finopal.ir')
await page.locator('input[type=password]').fill('secret123')
await page.click('button[type=submit]')
await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
await page.waitForTimeout(2200)
const adm = await page.$$eval('button[data-nav]', (els) => els.map((e) => e.getAttribute('data-nav')))
console.log('ADMIN nav count:', adm.length, '|', adm.join(','))
console.log('pageerrors:', errs.length)
await browser.close()
