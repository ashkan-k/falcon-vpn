import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const QA = path.resolve('..', 'docs', 'qa')
fs.mkdirSync(QA, { recursive: true })

const results = []
function rec(name, ok, detail = '') {
  results.push({ name, ok, detail })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${name}${detail ? ' — ' + detail : ''}`)
}

const NAV = [
  'dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'knowledge',
  'workforce', 'outsourcing', 'ivr', 'reports', 'compliance', 'audit', 'users', 'integrations', 'settings',
]

/** واژه‌های لاتینی مجاز */
const ALLOW = new Set([
  'SLA', 'IVR', 'CRM', 'CSV', 'XLSX', 'PDF', 'KB', 'REQ', 'CMP', 'CALL', 'API', 'SMS', 'KYC', 'AML',
  'NPS', 'CSAT', 'FCR', 'AHT', 'PBX', 'ID', 'OK', 'TTS', 'URL', 'IP', 'CTI', 'SR', 'QA', 'VAS',
  'Excel', 'JSON', 'HTTP', 'HTTPS', 'PNG', 'JPG', 'WAV', 'MP3', 'UUID', 'RTL', 'LTR', 'NDA',
  'CCaaS', 'Tenant', 'ApiKey', 'Authorization', 'POST', 'GET', 'PUT', 'Ctrl', 'Excel', 'xlsx',
])
function latinWords(text) {
  const raw = text
    .replace(/\S+@\S+\.\S+/g, ' ')
    .replace(/[\u0600-\u06FF]/g, ' ')
  const words = raw.match(/[A-Za-z][A-Za-z_]{2,}/g) ?? []
  return [...new Set(words)].filter((w) => {
    const clean = w.replace(/[_.]+$/, '')
    if (ALLOW.has(clean) || ALLOW.has(clean.toUpperCase())) return false
    if (/^(CALL|REQ|CMP|KB|OS|C|USR|IVR)-[0-9A-Z-]+$/i.test(clean)) return false
    if (/^(sbx|nava|fino)[-.][0-9A-Za-z-]+$/.test(clean)) return false
    if (/^[A-Z]{2,6}$/.test(clean)) return false
    return true
  })
}

/** تاریخ میلادی در متن */
function gregorianHits(text) {
  const pats = [
    /\b(19|20)\d{2}[-/](0?[1-9]|1[0-2])[-/](0?[1-9]|[12]\d|3[01])\b/g,
    /\b(0?[1-9]|[12]\d|3[01])[-/](0?[1-9]|1[0-2])[-/](19|20)\d{2}\b/g,
    /\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+(19|20)\d{2}/gi,
  ]
  const hits = []
  for (const p of pats) {
    const m = text.match(p)
    if (m) hits.push(...m)
  }
  return [...new Set(hits)].slice(0, 4)
}

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR', acceptDownloads: true })
const page = await context.newPage()
let errs = []
page.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message))
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
page.on('response', (r) => {
  const u = r.url()
  if (u.includes('/api/v1/') && r.status() >= 400) errs.push(`HTTP ${r.status()} ${r.request().method()} ${u.replace(BASE, '')}`)
})

const wait = (ms) => page.waitForTimeout(ms)
async function go(key) {
  await page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await wait(1700)
}
const bodyText = () => page.locator('body').innerText()

/* ---------- ورود ---------- */
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await wait(900)
if (await page.locator('input[type=password]').count()) {
  const ins = page.locator('input')
  if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
  if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await wait(1600)
rec('ورود به سامانه', /\/crm/.test(page.url()))

/* ---------- ۱) پیمایش همهٔ صفحات ---------- */
for (const key of NAV) {
  errs = []
  await go(key)
  const txt = await bodyText()
  const words = key === 'integrations' ? [] : latinWords(txt)
  const greg = gregorianHits(txt)
  const okLen = txt.length > 260
  const noErr = errs.length === 0
  rec(`صفحهٔ ${key}: بارگذاری`, okLen && noErr, `${txt.length} کاراکتر${errs.length ? ' | ' + errs.slice(0, 2).join(' | ') : ''}`)
  if (words.length) rec(`صفحهٔ ${key}: واژهٔ لاتین`, false, words.slice(0, 5).join(', '))
  if (greg.length) rec(`صفحهٔ ${key}: تاریخ میلادی`, false, greg.join(', '))
  await page.screenshot({ path: path.join(QA, `sweep-${key}.png`) })
}

/* ---------- ۲) مدال در پایین صفحه ---------- */
await go('ivr')
await page.mouse.wheel(0, 4000)
await wait(700)
const editBtns = page.getByRole('button', { name: 'ویرایش' })
await editBtns.last().click()
await wait(900)
const modalBox = await page.locator('[role=dialog] h3').last().boundingBox().catch(() => null)
const inView = modalBox && modalBox.y >= 0 && modalBox.y + modalBox.height <= 950
rec('مدال ویرایش پس از اسکرول پایین صفحه دیده می‌شود', !!inView, modalBox ? `y=${Math.round(modalBox.y)} h=${Math.round(modalBox.height)}` : 'no box')
await page.screenshot({ path: path.join(QA, 'modal-visible.png') })
await page.keyboard.press('Escape')
await wait(400)

/* ---------- ۳) کاربران: منوی عملیات، ویرایش، ماتریس ---------- */
async function openUserMenu(name) {
  await go('users')
  const row = page.locator('tbody tr').filter({ hasText: name }).first()
  await row.getByRole('button', { name: 'عملیات کاربر' }).click()
  await wait(700)
  return page.locator('[role=menu]')
}

try {
  const menu = await openUserMenu('s.mohammadi')
  await menu.getByRole('menuitem', { name: 'ویرایش کاربر' }).click()
  await wait(1000)
  const dlg = page.locator('[role=dialog]').first()
  const shown = (await dlg.count()) > 0
  const mobile = dlg.locator('input').nth(1)
  await mobile.fill('09120000001')
  const [putRes] = await Promise.all([
    page.waitForResponse((r) => /\/api\/v1\/users\/\d+$/.test(r.url()) && r.request().method() === 'PUT', { timeout: 20000 }).catch(() => null),
    dlg.getByRole('button', { name: 'ذخیره تغییرات' }).click(),
  ])
  await wait(2500)
  const t = await bodyText()
  const toastOk = t.split('\n').some((l) => l.includes('به') && l.includes('روز شد'))
  rec('کاربران: ویرایش کاربر از منوی عملیات', shown && !!putRes && putRes.status() === 200 && toastOk, putRes ? 'HTTP ' + putRes.status() : 'بدون پاسخ')
} catch (e) {
  rec('کاربران: ویرایش کاربر از منوی عملیات', false, e.message.split('\n')[0])
}

try {
  const menu = await openUserMenu('s.mohammadi')
  await menu.getByRole('menuitem', { name: 'ماتریس دسترسی' }).click()
  await wait(1100)
  const drawer = page.locator('[role=dialog]', { hasText: 'ماتریس دسترسی کاربر' }).first()
  const visible = (await drawer.count()) > 0
  const countBefore = (await drawer.innerText()).split('\n').find((l) => /از [۰-۹\d]+/.test(l)) ?? '—'
  const firstModule = drawer.locator('div.grid button').first()
  const label = (await firstModule.innerText().catch(() => '')).trim()
  await firstModule.click()
  await wait(400)
  const countAfter = (await drawer.innerText()).split('\n').find((l) => /از [۰-۹\d]+/.test(l)) ?? '—'
  await drawer.getByRole('button', { name: 'ذخیره دسترسی‌ها' }).click()
  await wait(3200)
  const t = await bodyText()
  rec('کاربران: ماتریس دسترسی ذخیره می‌شود', visible && countBefore !== countAfter && /ذخیره شد/.test(t), `${label}: ${countBefore} → ${countAfter}`)

  // ماندگاری
  const menu2 = await openUserMenu('s.mohammadi')
  await menu2.getByRole('menuitem', { name: 'ماتریس دسترسی' }).click()
  await wait(1100)
  const d2 = page.locator('[role=dialog]', { hasText: 'ماتریس دسترسی کاربر' }).first()
  const persisted = (await d2.innerText()).includes('دسترسی اختصاصی')
  rec('کاربران: ماندگاری دسترسی اختصاصی', persisted)
  await d2.getByRole('button', { name: 'بازگردانی به نقش' }).click()
  await wait(2800)
  const t3 = await bodyText()
  rec('کاربران: بازگردانی به پیش‌فرض نقش', /بازگردان|پیش‌فرض/.test(t3))
  await page.keyboard.press('Escape')
  await wait(400)
} catch (e) {
  rec('کاربران: ماتریس دسترسی', false, e.message.split('\n')[0])
}

/* ---------- ۴) خروجی اکسل/PDF ---------- */
for (const [dataset, key] of [['requests', 'requests'], ['complaints', 'complaints']]) {
  try {
    await go(key)
    const btn = page.getByRole('button', { name: /خروجی/ }).first()
    await btn.click()
    await wait(500)
    const [dl] = await Promise.all([
      page.waitForEvent('download', { timeout: 20000 }),
      page.getByRole('menuitem', { name: /اکسل/ }).first().click(),
    ])
    const name = dl.suggestedFilename()
    rec(`خروجی اکسل ${dataset}`, /\.xlsx$/.test(name), name)
    await btn.click()
    await wait(400)
    const [dl2] = await Promise.all([
      page.waitForEvent('download', { timeout: 40000 }),
      page.getByRole('menuitem', { name: /PDF/ }).first().click(),
    ])
    rec(`خروجی PDF ${dataset}`, /\.pdf$/.test(dl2.suggestedFilename()), dl2.suggestedFilename())
  } catch (e) {
    rec(`خروجی ${dataset}`, false, e.message.split('\n')[0])
  }
}

/* ---------- ۵) تب‌های گزارش/انطباق ---------- */
try {
  await go('reports')
  await page.getByRole('button', { name: 'شاخص‌های عملیاتی' }).first().click()
  await wait(2200)
  const t = await bodyText()
  rec('گزارش‌ها: تب شاخص‌های عملیاتی', /شاخص|AHT|FCR/.test(t) && !t.includes('صفحه یافت نشد'))
  await page.screenshot({ path: path.join(QA, 'tab-kpi.png') })
} catch (e) {
  rec('گزارش‌ها: تب شاخص‌های عملیاتی', false, e.message.split('\n')[0])
}
try {
  await go('compliance')
  await page.getByRole('button', { name: 'نگهداری سوابق' }).first().click()
  await wait(2000)
  const t = await bodyText()
  rec('انطباق: تب نگهداری سوابق', t.includes('نگهداری') && t.includes('سیاست'))
} catch (e) {
  rec('انطباق: تب نگهداری سوابق', false, e.message.split('\n')[0])
}

/* ---------- ۶) تماس: کلیک‌تو‌دایال و ضبط ---------- */
try {
  await go('calls')
  const row = page.locator('tbody tr').filter({ hasText: 'ذخیره‌شده' }).first()
  const hasRec = (await row.count()) > 0
  if (hasRec) {
    await row.locator('button[title="دانلود فایل ضبط"]').click()
    const [dl] = await Promise.all([
      page.waitForEvent('download', { timeout: 25000 }).catch(() => null),
    ])
    rec('تماس: دانلود فایل ضبط مکالمه', !!dl, dl ? dl.suggestedFilename() : 'no download')
  } else {
    rec('تماس: دانلود فایل ضبط مکالمه', false, 'ردیف دارای ضبط یافت نشد')
  }
  const first = page.locator('tbody tr').first()
  const [dialRes] = await Promise.all([
    page.waitForResponse((r) => r.url().includes('/integrations/novatel/dial') && r.request().method() === 'POST', { timeout: 20000 }).catch(() => null),
    first.locator('button[aria-label="تماس کلیکی"]').click(),
  ])
  await wait(1200)
  rec('تماس: تماس کلیکی', !!dialRes && dialRes.status() === 200, dialRes ? 'HTTP ' + dialRes.status() : 'بدون پاسخ')
  await page.screenshot({ path: path.join(QA, 'calls-dial.png') })
} catch (e) {
  rec('تماس: کلیک‌تو‌دایال/ضبط', false, e.message.split('\n')[0])
}

/* ---------- ۷) صفحهٔ نواتل ---------- */
try {
  await go('integrations')
  const t1 = await bodyText()
  const loaded = t1.includes('نواتل') && /وضعیت اتصال/.test(t1)
  rec('نواتل: بارگذاری صفحهٔ اتصال', loaded, loaded ? '' : t1.slice(0, 120))
  await page.getByRole('button', { name: 'آزمون اتصال' }).click()
  await wait(3500)
  const t2 = await bodyText()
  rec('نواتل: آزمون اتصال', /اتصال برقرار|اپراتور/.test(t2), t2.match(/اتصال برقرار[^\n]*/)?.[0] ?? '')
  const [syncRes] = await Promise.all([
    page.waitForResponse((r) => r.url().includes('/integrations/novatel/sync') && r.request().method() === 'POST', { timeout: 25000 }).catch(() => null),
    page.getByRole('button', { name: /همگام‌سازی تماس/ }).click(),
  ])
  await wait(1500)
  let syncBody = {}
  try { syncBody = (await syncRes.json()).data ?? {} } catch { syncBody = {} }
  rec('نواتل: همگام‌سازی تماس‌ها', !!syncRes && syncRes.status() === 200, `ایجاد ${syncBody.created ?? '?'} / بروزرسانی ${syncBody.updated ?? '?'}`)
  await page.screenshot({ path: path.join(QA, 'novatel-page.png') })
} catch (e) {
  rec('نواتل: صفحه/آزمون/همگام‌سازی', false, e.message.split('\n')[0])
}

/* ---------- جمع‌بندی ---------- */
const failed = results.filter((r) => !r.ok)
console.log(`\n${results.length - failed.length}/${results.length} passed`)
if (failed.length) {
  console.log('failed:')
  failed.forEach((f) => console.log(` - ${f.name} ${f.detail}`))
}
fs.writeFileSync(path.join(QA, 'ui-sweep.json'), JSON.stringify(results, null, 2))
await browser.close()
process.exit(failed.length ? 1 : 0)
