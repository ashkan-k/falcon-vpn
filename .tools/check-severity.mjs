import { chromium } from 'playwright'

const BASE = 'http://127.0.0.1:5174'
const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const page = await browser.newPage({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const ins = page.locator('input')
  if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
  if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await page.waitForTimeout(1200)
await page.goto(`${BASE}/crm/complaints`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2200)

const headers = await page.locator('thead th').allInnerTexts()
console.log('headers:', headers.map((h) => h.replace(/\s+/g, ' ').trim()).join(' | '))

for (let p = 0; p < 4; p++) {
  const rows = await page.locator('tbody tr').all()
  for (const r of rows) {
    const cells = await r.locator('td').allInnerTexts()
    const sev = cells[headers.findIndex((h) => h.includes('شدت'))]
    const dashCells = cells.map((c, i) => (c.trim() === '—' ? headers[i] : null)).filter(Boolean)
    console.log('row', cells[0]?.trim(), '| severity =', JSON.stringify((sev ?? '').trim()), '| dashes in:', dashCells.join(','))
  }
  const next = page.getByRole('button', { name: 'صفحهٔ بعد' }).first()
  if (await next.isDisabled().catch(() => true)) break
  await next.click()
  await page.waitForTimeout(1200)
}
await browser.close()
