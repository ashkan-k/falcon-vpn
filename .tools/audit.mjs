import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const OUT = path.resolve('..', 'docs', 'qa')
fs.mkdirSync(OUT, { recursive: true })

const PAGES = [
  ['dashboard', 'Ù†Ù…Ø§ÛŒ Ú©Ù„ÛŒ'],
  ['requests', 'Ø¯Ø±Ø®ÙˆØ§Ø³Øªâ€ŒÙ‡Ø§'],
  ['complaints', 'Ø´Ú©Ø§ÛŒØ§Øª'],
  ['customers', 'Ù…Ø´ØªØ±ÛŒØ§Ù†'],
  ['calls', 'ØªÙ…Ø§Ø³â€ŒÙ‡Ø§'],
  ['ivr', 'ØªÙ„ÙÙ† Ú¯ÙˆÛŒØ§'],
  ['surveys', 'Ù†Ø¸Ø±Ø³Ù†Ø¬ÛŒ'],
  ['reports', 'Ú¯Ø²Ø§Ø±Ø´â€ŒÙ‡Ø§'],
  ['kpi', 'Ø´Ø§Ø®Øµ'],
  ['users', 'Ú©Ø§Ø±Ø¨Ø±Ø§Ù†'],
  ['audit', 'Ù„Ø§Ú¯'],
  ['retention', 'Ù†Ú¯Ù‡Ø¯Ø§Ø±ÛŒ'],
  ['settings', 'ØªÙ†Ø¸ÛŒÙ…Ø§Øª'],
  ['compliance', 'Ù†Ù‚Ø´Ù‡ Ø§Ù†Ø·Ø¨Ø§Ù‚'],
  ['knowledge', 'Ù¾Ø§ÛŒÚ¯Ø§Ù‡ Ø¯Ø§Ù†Ø´'],
  ['workforce', 'Ù…Ù†Ø§Ø¨Ø¹ Ø§Ù†Ø³Ø§Ù†ÛŒ'],
  ['outsourcing', 'Ø¨Ø±ÙˆÙ†â€ŒØ³Ù¾Ø§Ø±ÛŒ'],
]

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1440, height: 900 }, locale: 'fa-IR' })
const page = await context.newPage()

const consoleErrors = []
const failed = []
page.on('console', (m) => {
  if (m.type() === 'error') consoleErrors.push({ url: page.url(), text: m.text().slice(0, 300) })
})
page.on('pageerror', (e) => consoleErrors.push({ url: page.url(), text: `PAGEERROR: ${e.message}`.slice(0, 300) }))
page.on('response', (r) => {
  if (r.status() >= 400) failed.push({ url: r.url(), status: r.status() })
})

await page.goto(`${BASE}/crm/login`, { waitUntil: 'networkidle' })
if (await page.locator('input[type=password]').count()) {
  await page.fill('input[type=password]', 'secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
}
await page.waitForTimeout(1200)

const token = await page.evaluate(() => localStorage.getItem('fp_crm_token'))
const api = async (p) => {
  const r = await fetch(`http://127.0.0.1:8010/api/v1${p}`, { headers: { Accept: 'application/json', Authorization: `Bearer ${token}` } })
  return r.json()
}

const reqList = await api('/requests?per_page=3')
const cmpList = await api('/complaints?per_page=3')
const cusList = await api('/customers?per_page=3')
const ids = {
  request: reqList.data?.items?.[0]?.id,
  complaint: cmpList.data?.items?.[0]?.id,
  customer: cusList.data?.items?.[0]?.id,
}

const results = []
for (const [key, label] of PAGES) {
  const before = { err: consoleErrors.length, fail: failed.length }
  await page.goto(`${BASE}/crm/${key}`, { waitUntil: 'networkidle' })
  await page.waitForTimeout(1400)
  const body = await page.locator('body').innerText()
  const rows = await page.locator('tbody tr').count()
  const serverError = body.includes('Ø®Ø·Ø§ÛŒ Ø³Ø±ÙˆØ±') || body.includes('Internal Server Error')
  await page.screenshot({ path: path.join(OUT, `page-${key}.png`), fullPage: false })
  results.push({
    page: key, label, rows, serverError,
    consoleErrors: consoleErrors.slice(before.err),
    httpErrors: failed.slice(before.fail),
    textLen: body.length,
  })
}

// detail pages
for (const [kind, id] of Object.entries(ids)) {
  if (!id) continue
  const before = { err: consoleErrors.length, fail: failed.length }
  await page.goto(`${BASE}/crm/${kind === 'request' ? 'requests' : kind === 'complaint' ? 'complaints' : 'customers'}/${id}`, { waitUntil: 'networkidle' })
  await page.waitForTimeout(1200)
  const body = await page.locator('body').innerText()
  results.push({
    page: `detail-${kind}`, label: `Ø¬Ø²Ø¦ÛŒØ§Øª ${kind} #${id}`, rows: 0,
    serverError: body.includes('Ø®Ø·Ø§ÛŒ Ø³Ø±ÙˆØ±'),
    consoleErrors: consoleErrors.slice(before.err), httpErrors: failed.slice(before.fail),
    textLen: body.length, hasContent: body.length > 600,
  })
}

const out = { generatedAt: new Date().toISOString(), ids, results, consoleErrors, failed }
fs.writeFileSync(path.join(OUT, 'audit.json'), JSON.stringify(out, null, 2), 'utf8')

console.log(JSON.stringify({
  ids,
  summary: results.map((r) => ({ page: r.page, rows: r.rows, serverError: r.serverError, errs: r.consoleErrors.length, http: r.httpErrors.length })),
  consoleErrorCount: consoleErrors.length,
  failedCount: failed.length,
}, null, 2))

await browser.close()

