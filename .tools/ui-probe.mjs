import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const QA = path.resolve('..', 'docs', 'qa')
fs.mkdirSync(QA, { recursive: true })

const PAGES = [
  'dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys',
  'knowledge', 'workforce', 'outsourcing', 'ivr', 'reports', 'kpi',
  'audit', 'users', 'settings', 'retention', 'compliance',
]

/* واژه‌هایی که اگر به‌صورت متن دیده شوند یعنی enum خام لو رفته است */
const BAD = [
  'answered', 'abandoned', 'missed', 'busy', 'voicemail',
  'inbound', 'outbound',
  'in_progress', 'pending_customer', 'action_taken', 'awaiting_customer',
  'registered', 'investigating', 'unsatisfied',
  'resolved', 'reopened', 'cancelled',
  'published', 'archived', 'draft',
  'merchant', 'active', 'inactive', 'blocked',
  'urgent', 'normal', 'critical',
  'partial',
  'open',
  'yes',
  'done',
]

const results = []

function scanText(text, url) {
  const hits = []
  const words = text.split(/[\s،,()«»:؛·|/\\[\]{}"'<>]+/u).filter(Boolean)
  for (const w of words) {
    const clean = w.replace(/[.…]+$/, '')
    if (BAD.includes(clean)) hits.push(clean)
  }
  return [...new Set(hits)]
}

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'fa-IR' })
const page = await context.newPage()
const consoleErrors = []
page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()) })
page.on('pageerror', (e) => consoleErrors.push('PAGEERROR ' + e.message))

await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(800)
if (await page.locator('input[type=password]').count()) {
  const inputs = page.locator('input')
  const n = await inputs.count()
  if (n >= 2) {
    const v0 = await inputs.nth(0).inputValue()
    if (!v0) await inputs.nth(0).fill('m.jafari@finopal.ir')
    const v1 = await inputs.nth(1).inputValue()
    if (!v1) await inputs.nth(1).fill('secret123')
  }
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm\/(dashboard)?/, { timeout: 25000 })
}
await page.waitForTimeout(1500)

for (const key of PAGES) {
  const url = `${BASE}/crm/${key}`
  const rec = { key, url, ok: false, latin: [], error: null, rows: 0 }
  try {
    await page.goto(url, { waitUntil: 'domcontentloaded' })
    await page.waitForTimeout(2200)
    const body = await page.locator('body').innerText()
    rec.rows = await page.locator('tbody tr').count()
    rec.latin = scanText(body, url)
    rec.ok = rec.latin.length === 0 && !/خطا|مشکل در|پاسخ نامعتبر/.test(body.slice(0, 3000))
    rec.snippet = body.slice(0, 200).replace(/\s+/g, ' ')
    await page.screenshot({ path: path.join(QA, `ui-${key}.png`), fullPage: false })
  } catch (e) {
    rec.error = e.message
  }
  results.push(rec)
  console.log(`${rec.ok ? 'OK  ' : 'FAIL'} ${key.padEnd(12)} rows=${String(rec.rows).padEnd(3)} latin=[${rec.latin.join(',')}] ${rec.error ?? ''}`)
}

fs.writeFileSync(path.join(QA, 'ui-probe.json'), JSON.stringify({ results, consoleErrors }, null, 2))
console.log('\nconsole errors:', consoleErrors.length)
consoleErrors.slice(0, 10).forEach((e) => console.log('  ' + e.slice(0, 140)))
await browser.close()
