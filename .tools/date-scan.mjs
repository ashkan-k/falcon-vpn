import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const QA = path.resolve('..', 'docs', 'qa')
const PAGES = ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'knowledge', 'workforce', 'outsourcing', 'ivr', 'reports', 'kpi', 'audit', 'users', 'settings', 'retention', 'compliance']

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })
const page = await context.newPage()
const out = []

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(900)
if (await page.locator('input[type=password]').count()) {
  const ins = page.locator('input')
  if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
  if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await page.waitForTimeout(1500)

for (const key of PAGES) {
  await page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(1800)
  const text = await page.locator('body').innerText()
  // تاریخ میلادی ISO یا ۲۰۲۶/۱۱/...
  const gregorian = text.match(/\b(19|20)\d{2}[-/.]\d{1,2}[-/.]\d{1,2}\b/g) ?? []
  const gregLatin = text.match(/\b(19|20)\d{2}\b/g) ?? []
  // تاریخ شمسی که برعکس/بدون ltr رندر شده باشد سخت است؛ فقط گزارش می‌کنیم
  out.push({ key, gregorian: [...new Set(gregorian)], years: [...new Set(gregLatin)] })
  const bad = [...new Set([...gregorian, ...gregLatin])]
  console.log(`${bad.length ? 'GREG ' : 'OK   '} ${key.padEnd(12)} ${bad.join(', ')}`)
}

fs.writeFileSync(path.join(QA, 'date-scan.json'), JSON.stringify(out, null, 2))
await browser.close()
