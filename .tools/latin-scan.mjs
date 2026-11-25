import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const QA = path.resolve('..', 'docs', 'qa')
fs.mkdirSync(QA, { recursive: true })

/** واژه‌های لاتینی که دیده‌شدنشان در متن صفحه مجاز است */
const ALLOW = new Set([
  'SLA', 'IVR', 'CRM', 'CSV', 'PDF', 'KB', 'REQ', 'CMP', 'CALL', 'API', 'SMS', 'KYC', 'AML',
  'NPS', 'CSAT', 'FCR', 'AHT', 'PBX', 'ID', 'OK', 'TTS', 'URL', 'IP', 'CTI', 'SR', 'A', 'B',
  'Excel', 'Word', 'JSON', 'HTTP', 'HTTPS', 'JPG', 'PNG', 'SSO', 'QA', 'VAS', 'UPI', 'POS', 'ATM',
  'Ctrl', 'XLSX', 'WAV', 'MP3', 'UUID', 'RTL', 'LTR', 'NDA', 'CCaaS',
])

const PAGES = [
  'dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys',
  'knowledge', 'workforce', 'outsourcing', 'ivr', 'reports',
  'compliance', 'audit', 'users', 'integrations', 'settings',
]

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

function latinWords(text) {
  const raw = text
    .replace(/\S+@\S+\.\S+/g, ' ')
    .replace(/[\u0600-\u06FF]/g, ' ')
  const words = raw.match(/[A-Za-z][A-Za-z_]{2,}/g) ?? []
  return [...new Set(words)].filter((w) => {
    const clean = w.replace(/_+$/, '')
    if (ALLOW.has(clean) || ALLOW.has(clean.toUpperCase())) return false
    if (/^(CALL|REQ|CMP|KB|C)-\d+$/.test(clean)) return false
    if (/^[A-Z]{2,6}$/.test(clean) && clean.length <= 6) return false // سرواژه‌های کوتاه
    return true
  })
}

for (const key of PAGES) {
  await page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(1800)

  // همهٔ تب‌های صفحه را بگرد
  const tabCount = await page.locator('button').count()
  const seenText = []
  const tabs = []
  for (let i = 0; i < Math.min(tabCount, 40); i++) {
    const b = page.locator('button').nth(i)
    const t = (await b.innerText().catch(() => ''))?.trim()
    if (t && /^(پایگاه دانش|کانال‌های ارتباطی|اقدامات اصلاحی|قرارداد و نظارت|خودارزیابی امنیت و AML|تایم لاین تعاملات|درخواست‌ها|تماس‌ها|نظرسنجی‌ها)$/.test(t)) tabs.push(t)
  }
  const views = [null, ...new Set(tabs)]
  for (const tabName of views) {
    if (tabName) {
      await page.getByRole('button', { name: tabName, exact: true }).first().click().catch(() => undefined)
      await page.waitForTimeout(1400)
    }
    const text = await page.locator('main, body').first().innerText()
    seenText.push({ tab: tabName ?? '—', latin: latinWords(text) })
  }

  const merged = key === 'integrations' ? [] : [...new Set(seenText.flatMap((s) => s.latin))]
  out.push({ key, views: seenText.map((s) => s.tab), latin: merged })
  console.log(`${merged.length ? 'LATIN' : 'OK   '} ${key.padEnd(12)} ${merged.join(', ')}`)
}

fs.writeFileSync(path.join(QA, 'latin-scan.json'), JSON.stringify(out, null, 2))
await browser.close()
