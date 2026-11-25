import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const VID = 'docs/videos'
const QA = 'docs/qa'
fs.mkdirSync(VID, { recursive: true })
fs.mkdirSync(path.join(QA, 'raw'), { recursive: true })

const notes = []
const note = (s, v = '') => { notes.push({ s, v }); console.log(`• ${s}${v ? ' — ' + v : ''}`) }

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })

async function session(vp = { width: 1440, height: 900 }) {
  const context = await browser.newContext({ viewport: vp, recordVideo: { dir: path.join(QA, 'raw'), size: vp }, locale: 'fa-IR', acceptDownloads: true })
  const page = await context.newPage()
  page.on('pageerror', (e) => console.log('PAGEERROR', e.message))
  await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(900)
  if (await page.locator('input[type=password]').count()) {
    const ins = page.locator('input')
    if (!(await ins.nth(0).inputValue())) await ins.nth(0).fill('m.jafari@finopal.ir')
    if (!(await ins.nth(1).inputValue())) await ins.nth(1).fill('secret123')
    await page.click('button[type=submit]')
    await page.waitForURL(/\/crm/, { timeout: 25000 })
  }
  await page.waitForTimeout(1800)
  return { context, page }
}

async function finish(s, name) {
  await s.page.waitForTimeout(900)
  const video = s.page.video()
  await s.context.close()
  if (video) {
    const dest = path.join(VID, name)
    fs.copyFileSync(await video.path(), dest)
    note('ویدیو', `${name} (${(fs.statSync(dest).size / 1024 / 1024).toFixed(1)}MB)`)
  }
}

const go = async (s, key, ms = 2200) => {
  await s.page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await s.page.waitForTimeout(ms)
}
const shot = (s, name) => s.page.screenshot({ path: path.join(QA, name) }).catch(() => undefined)
const dialog = (page) => page.locator('[role=dialog]').last()

/* ================= TASK 7 — باگ مدال، منوی عملیات، خروجی‌ها ================= */
if (!process.env.ONLY || process.env.ONLY === '7') {
  const s = await session()
  const { page } = s

  /* ۱) باگ مدال: اسکرول تا پایین صفحه، سپس ویرایش */
  await go(s, 'ivr')
  await page.mouse.wheel(0, 5000)
  await page.waitForTimeout(1200)
  note('صفحهٔ تلفن گویا تا انتها اسکرول شد')
  await page.getByRole('button', { name: 'ویرایش' }).last().click()
  await page.waitForTimeout(1200)
  const box = await page.locator('[role=dialog] h3').last().boundingBox().catch(() => null)
  note('مدال ویرایش پس از اسکرول — در کادر دید', box ? `y=${Math.round(box.y)} ارتفاع=${Math.round(box.height)}` : 'نامشخص')
  await shot(s, 't7-modal-centered.png')
  await page.keyboard.press('Escape')
  await page.waitForTimeout(700)

  /* ۲) منوی عملیات کاربران → ویرایش کاربر */
  await go(s, 'users')
  const row = page.locator('tbody tr').filter({ hasText: 's.mohammadi' }).first()
  await row.getByRole('button', { name: 'عملیات کاربر' }).click()
  await page.waitForTimeout(800)
  note('منوی عملیات ردیف باز شد', `${await page.locator('[role=menu] [role=menuitem]').count()} گزینه`)
  await page.locator('[role=menu]').getByRole('menuitem', { name: 'ویرایش کاربر' }).click()
  await page.waitForTimeout(1200)
  note('مدال ویرایش کاربر باز شد', (await dialog(page).getAttribute('aria-label')) ?? '')
  await dialog(page).locator('input').nth(1).fill('09120000001')
  await dialog(page).getByRole('button', { name: 'ذخیره تغییرات' }).click()
  await page.waitForTimeout(2600)
  note('ذخیرهٔ ویرایش کاربر انجام شد')
  await shot(s, 't7-user-edit.png')

  /* ۳) خروجی اکسل و PDF */
  await go(s, 'requests')
  await page.getByRole('button', { name: /خروجی/ }).first().click()
  await page.waitForTimeout(700)
  const [xlsx] = await Promise.all([
    page.waitForEvent('download', { timeout: 40000 }),
    page.getByRole('menuitem', { name: /اکسل/ }).first().click(),
  ])
  note('خروجی اکسل درخواست‌ها', xlsx.suggestedFilename())
  await page.waitForTimeout(900)
  await page.getByRole('button', { name: /خروجی/ }).first().click()
  await page.waitForTimeout(600)
  const [pdf] = await Promise.all([
    page.waitForEvent('download', { timeout: 60000 }),
    page.getByRole('menuitem', { name: /PDF/ }).first().click(),
  ])
  note('خروجی PDF درخواست‌ها', pdf.suggestedFilename())

  /* ۴) شدت شکایت — بدون خط تیره */
  await go(s, 'complaints')
  let seen = []
  for (let i = 0; i < 5; i++) {
    const body = await page.locator('body').innerText()
    seen = ['کم', 'متوسط', 'بالا', 'بحرانی'].filter((x) => body.includes(x))
    if (body.includes('بحرانی')) break
    const next = page.getByRole('button', { name: /بعدی|صفحهٔ بعد/ }).first()
    if (!(await next.count())) break
    await next.click()
    await page.waitForTimeout(1100)
  }
  const dashCount = ((await page.locator('body').innerText()).match(/—/g) ?? []).length
  note('ستون شدت در فهرست شکایت‌ها', `شدت‌های فارسی: ${seen.join('، ')} | خط تیره در صفحه: ${dashCount}`)
  await page.mouse.wheel(0, 300)
  await page.waitForTimeout(900)
  await shot(s, 't7-complaints-severity.png')

  /* ۵) تاریخ شمسی در برون‌سپاری */
  await go(s, 'outsourcing')
  const os = await page.locator('body').innerText()
  const greg = os.match(/\b(19|20)\d{2}[-/]\d{2}[-/]\d{2}\b/g) ?? []
  note('صفحهٔ برون‌سپاری — تاریخ‌ها', greg.length ? `میلادی یافت شد: ${greg.slice(0, 3).join(', ')}` : 'همه شمسی (۱۴۰۵/…)')
  await shot(s, 't7-outsourcing-jalali.png')

  await finish(s, 'task-7-ui-fixes.webm')
}

/* ================= TASK 8 — ماتریس دسترسی ================= */
if (!process.env.ONLY || process.env.ONLY === '8') {
  const s = await session()
  const { page } = s
  await go(s, 'users')
  const row = page.locator('tbody tr').filter({ hasText: 's.mohammadi' }).first()
  await row.getByRole('button', { name: 'عملیات کاربر' }).click()
  await page.waitForTimeout(700)
  await page.locator('[role=menu]').getByRole('menuitem', { name: 'ماتریس دسترسی' }).click()
  await page.waitForTimeout(1200)
  const d = dialog(page)
  const before = (await d.innerText()).split('\n').find((l) => /از [۰-۹]+/.test(l)) ?? '—'
  note('کشوی ماتریس دسترسی باز شد', before)
  await shot(s, 't8-matrix-open.png')

  /* سه ماژول را تغییر بده */
  for (const name of ['گزارش‌ها', 'اتصال به نواتل', 'نگهداری سوابق']) {
    const b = d.getByRole('button', { name: new RegExp(name) }).first()
    if (await b.count()) { await b.click(); await page.waitForTimeout(400) }
  }
  const after = (await d.innerText()).split('\n').find((l) => /از [۰-۹]+/.test(l)) ?? '—'
  note('تغییر دسترسی سه ماژول', `${before} → ${after}`)
  await shot(s, 't8-matrix-toggled.png')
  await d.getByRole('button', { name: 'ذخیره دسترسی‌ها' }).click()
  await page.waitForTimeout(2600)
  note('ذخیرهٔ ماتریس دسترسی انجام شد')
  await shot(s, 't8-matrix-saved.png')

  /* ماندگاری */
  await go(s, 'users')
  await page.locator('tbody tr').filter({ hasText: 's.mohammadi' }).first().getByRole('button', { name: 'عملیات کاربر' }).click()
  await page.waitForTimeout(700)
  await page.locator('[role=menu]').getByRole('menuitem', { name: 'ماتریس دسترسی' }).click()
  await page.waitForTimeout(1200)
  const d2 = dialog(page)
  const persisted = (await d2.innerText()).includes('دسترسی اختصاصی')
  note('بازگشایی مجدد — ماندگاری', persisted ? 'برچسب «دسترسی اختصاصی» نمایش داده شد' : 'ماندگار نشد')
  await shot(s, 't8-matrix-persisted.png')

  /* بازگردانی به نقش */
  await d2.getByRole('button', { name: 'بازگردانی به نقش' }).click()
  await page.waitForTimeout(2600)
  note('بازگردانی به پیش‌فرض نقش انجام شد')
  await shot(s, 't8-matrix-reset.png')
  await page.keyboard.press('Escape')
  await page.waitForTimeout(600)

  await finish(s, 'task-8-access-matrix.webm')
}

/* ================= TASK 9 — اتصال نواتل ================= */
if (!process.env.ONLY || process.env.ONLY === '9') {
  const s = await session()
  const { page } = s
  await go(s, 'integrations', 2800)
  note('صفحهٔ اتصال به نواتل باز شد')
  await page.mouse.wheel(0, 420)
  await page.waitForTimeout(900)
  await shot(s, 't9-novatel-settings.png')

  /* ذخیرهٔ تنظیمات */
  await page.locator('label', { hasText: 'نام مستأجر' }).locator('input').first().fill('fino.sandbox')
  await page.locator('label', { hasText: 'شمارهٔ ادمین' }).locator('input').first().fill('982191234567')
  await page.getByRole('button', { name: 'ذخیره تنظیمات' }).first().click()
  await page.waitForTimeout(2400)
  note('تنظیمات اتصال ذخیره شد (حالت آزمایشی)')

  /* آزمون اتصال */
  await page.getByRole('button', { name: 'آزمون اتصال' }).click()
  await page.waitForTimeout(2600)
  note('آزمون اتصال', (await page.locator('body').innerText()).split('\n').find((l) => l.includes('اتصال برقرار')) ?? '—')
  await shot(s, 't9-novatel-test.png')

  /* همگام‌سازی */
  await page.getByRole('button', { name: /همگام‌سازی تماس/ }).click()
  await page.waitForTimeout(4000)
  note('همگام‌سازی گزارش تماس‌ها انجام شد')
  await page.mouse.wheel(0, 600)
  await page.waitForTimeout(900)
  await shot(s, 't9-novatel-sync.png')

  /* آدرس وب‌هوک */
  const hook = (await page.locator('code').first().innerText().catch(() => '—')).trim()
  note('آدرس وب‌هوک آماده برای پنل نواتل', hook)

  /* تماس کلیکی + ضبط */
  await go(s, 'calls', 2400)
  await page.locator('tbody tr').first().locator('button[aria-label="تماس کلیکی"]').click()
  await page.waitForTimeout(2600)
  note('تماس کلیکی از فهرست تماس‌ها', (await page.locator('body').innerText()).split('\n').find((l) => l.includes('تماس با')) ?? '—')
  const recRow = page.locator('tbody tr').filter({ hasText: 'ذخیره‌شده' }).first()
  if (await recRow.count()) {
    const [rec] = await Promise.all([
      page.waitForEvent('download', { timeout: 30000 }).catch(() => null),
      recRow.locator('button[title="دانلود فایل ضبط"]').click(),
    ])
    note('دانلود فایل ضبط مکالمه', rec ? rec.suggestedFilename() : 'دانلود نشد')
  }
  await shot(s, 't9-calls-dial.png')
  await finish(s, 'task-9-novatel.webm')
}

/* ================= TASK 10 — ممیزی بندبه‌بند شاپرک ================= */
if (!process.env.ONLY || process.env.ONLY === '10') {
  const s = await session()
  const { page } = s
  await go(s, 'compliance', 2800)
  const body = await page.locator('body').innerText()
  note('نقشهٔ انطباق', (body.split('\n').find((l) => /از ۳۰/.test(l)) ?? '—').trim())
  await shot(s, 't10-compliance-top.png')
  await page.mouse.wheel(0, 900)
  await page.waitForTimeout(1400)
  note('جدول ۳۰ بند و شاهدان')
  await shot(s, 't10-compliance-table.png')
  await page.mouse.wheel(0, 1400)
  await page.waitForTimeout(1200)
  await shot(s, 't10-compliance-bottom.png')

  /* تب نگهداری سوابق (ادغام‌شده) */
  await page.getByRole('button', { name: 'نگهداری سوابق' }).first().click()
  await page.waitForTimeout(2200)
  note('تب نگهداری سوابق (پیش‌تر صفحهٔ جدا بود)')
  await shot(s, 't10-retention-tab.png')

  /* گزارش‌ها → شاخص‌های عملیاتی */
  await go(s, 'reports', 2400)
  await page.getByRole('button', { name: 'شاخص‌های عملیاتی' }).first().click()
  await page.waitForTimeout(2400)
  note('تب شاخص‌های عملیاتی در گزارش‌ها')
  await shot(s, 't10-kpi-tab.png')

  /* منوی کنار: بخش‌های ادغام‌شده حذف شده‌اند */
  const nav = await page.locator('aside').first().innerText().catch(() => '')
  note('منوی اصلی', nav.split('\n').filter(Boolean).slice(0, 20).join(' | '))

  /* خروجی PDF نقشهٔ انطباق */
  await go(s, 'compliance', 2400)
  await page.getByRole('button', { name: /گزارش انطباق|خروجی/ }).first().click()
  await page.waitForTimeout(700)
  const [f] = await Promise.all([
    page.waitForEvent('download', { timeout: 60000 }).catch(() => null),
    page.getByRole('menuitem', { name: /PDF/ }).first().click(),
  ])
  note('خروجی PDF نقشهٔ انطباق', f ? f.suggestedFilename() : '—')
  await finish(s, 'task-10-shaparak-audit.webm')
}

fs.writeFileSync(path.join(QA, 'demo5-notes.json'), JSON.stringify(notes, null, 2))
await browser.close()
console.log('\nDONE')
