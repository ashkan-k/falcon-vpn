import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })).newPage()
page.on('console', (m) => console.log('CONSOLE', m.type(), m.text().slice(0, 200)))

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const inputs = page.locator('input')
  console.log('login inputs:', await inputs.count())
  if (!(await inputs.nth(0).inputValue())) await inputs.nth(0).fill('m.jafari@finopal.ir')
  if (!(await inputs.nth(1).inputValue())) await inputs.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 20000 })
}
await page.waitForTimeout(1800)
await page.goto(`${BASE}/crm/calls`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2000)

await page.getByRole('button', { name: 'ثبت تماس' }).first().click()
await page.waitForTimeout(600)
const m = page.locator('div.fixed', { hasText: 'ثبت تماس جدید' }).last()
const phone = '0913' + String(Date.now()).slice(-7)
console.log('filling', phone)
const ins = m.locator('input')
console.log('inputs in modal:', await ins.count())
for (let i = 0; i < (await ins.count()); i++) {
  const ph = await ins.nth(i).getAttribute('placeholder')
  console.log('  input', i, 'placeholder=', ph)
}
await ins.nth(0).fill(phone)
await ins.nth(2).fill('120')
await m.getByRole('button', { name: 'ثبت تماس' }).click()
await page.waitForTimeout(3000)

const info = await page.evaluate(() => {
  const trs = [...document.querySelectorAll('tbody tr')]
  return trs.slice(0, 6).map((tr) => ({ cls: tr.className, text: tr.innerText.replace(/\s+/g, ' ').slice(0, 90) }))
})
console.log(JSON.stringify(info, null, 1))
console.log('page html has phone?', (await page.locator('body').innerText()).includes(phone))
await browser.close()
