import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })).newPage()
page.on('pageerror', (e) => console.log('PAGEERROR', e.message))

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const inputs = page.locator('input')
  if (!(await inputs.nth(0).inputValue())) await inputs.nth(0).fill('m.jafari@finopal.ir')
  if (!(await inputs.nth(1).inputValue())) await inputs.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 20000 })
}
await page.waitForTimeout(1800)
await page.goto(`${BASE}/crm/knowledge`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2200)

const codes = async () => page.evaluate(() => [...document.querySelectorAll('span.mono')].map((s) => s.textContent).filter((t) => t?.startsWith('KB-')).slice(0, 4))
console.log('before:', await codes())

await page.getByRole('button', { name: 'مقاله جدید' }).first().click()
await page.waitForTimeout(800)
const m = page.locator('div.fixed', { hasText: 'افزودن مقاله به پایگاه دانش' }).last()
const title = 'دیباگ ' + String(Date.now()).slice(-6)
await m.locator('label', { hasText: 'عنوان' }).locator('input').fill(title)
await m.locator('label', { hasText: 'شرح مشکل' }).locator('textarea').fill('مشکل دیباگ')
await m.locator('label', { hasText: 'راهکار' }).locator('textarea').fill('راهکار دیباگ')
await m.getByRole('button', { name: 'ثبت مقاله' }).click()
await page.waitForTimeout(3000)
console.log('after :', await codes())
console.log('title first?', (await page.evaluate(() => document.querySelector('div.grid')?.innerText ?? '')).slice(0, 120).replace(/\s+/g, ' '))
console.log('scrollY', await page.evaluate(() => window.scrollY))
await browser.close()
