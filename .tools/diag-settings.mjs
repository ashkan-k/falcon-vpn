import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await (await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })).newPage()
page.on('response', async (r) => {
  if (r.url().includes('/api/v1/settings')) console.log('API', r.request().method(), r.status(), (await r.text().catch(() => '')).slice(0, 160))
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const i = page.locator('input')
  if (!(await i.nth(0).inputValue())) await i.nth(0).fill('m.jafari@finopal.ir')
  if (!(await i.nth(1).inputValue())) await i.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await page.waitForTimeout(1600)
await page.goto(`${BASE}/crm/settings`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2000)

const row = page.locator('div.border.border-line.rounded-xl', { hasText: 'sla_first_response' }).first()
const lab = row.locator('input').first()
console.log('value before:', await lab.inputValue())
await lab.click()
await page.keyboard.press('Control+A')
await page.keyboard.type('18')
await page.waitForTimeout(600)
console.log('value after type:', await lab.inputValue())
const btns = page.getByRole('button', { name: 'ذخیره' })
console.log('save buttons:', await btns.count())
for (let k = 0; k < Math.min(3, await btns.count()); k++) console.log(' btn', k, 'disabled=', await btns.nth(k).isDisabled())
await btns.first().click({ timeout: 5000 }).catch((e) => console.log('click err', e.message.split('\n')[0]))
await page.waitForTimeout(2500)
console.log('body has ذخیره شد:', (await page.locator('body').innerText()).includes('ذخیره شد'))
await browser.close()
