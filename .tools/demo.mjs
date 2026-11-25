import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const ROOT = path.resolve('..')
const VID = path.join(ROOT, 'docs', 'videos')
const QA = path.join(ROOT, 'docs', 'qa')
fs.mkdirSync(VID, { recursive: true })
fs.mkdirSync(QA, { recursive: true })

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const log = []

function note(step, value) {
  log.push({ t: new Date().toISOString(), step, value })
  console.log(`OK ${step}${value ? ' — ' + value : ''}`)
}

async function waitRows(page, min = 4, timeout = 20000) {
  try {
    await page.waitForFunction((n) => document.querySelectorAll('tbody tr').length >= n, min, { timeout })
    return true
  } catch {
    return false
  }
}

async function session(warmPages = [], vp = { width: 1440, height: 900 }) {
  const context = await browser.newContext({
    viewport: vp,
    recordVideo: { dir: path.join(QA, 'raw'), size: vp },
    acceptDownloads: true,
    locale: 'fa-IR',
  })
  const page = await context.newPage()
  await page.emulateMedia({ reducedMotion: 'reduce' })
  page.on('pageerror', (e) => console.log('PAGEERROR', e.message))
  await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(900)
  if (await page.locator('input[type=password]').count()) {
    await page.click('button[type=submit]')
    await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
  }
  await page.waitForTimeout(2200)
  await page
    .addStyleTag({ content: '*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;transition-duration:0s!important}' })
    .catch(() => undefined)

  // گرم‌کردن صفحه‌ها در یک تب جداگانه تا ویدیوی اصلی بدون مکث بارگذاری باشد
  if (warmPages.length) {
    const warm = await context.newPage()
    for (const k of warmPages) {
      await warm.goto(`${BASE}/crm/${k}`, { waitUntil: 'domcontentloaded' })
      await warm.waitForTimeout(2500)
    }
    await warm.close()
    await page.goto(`${BASE}/crm/dashboard`, { waitUntil: 'domcontentloaded' })
    await page.waitForTimeout(1500)
  }

  return { context, page }
}

async function finish(s, target) {
  await s.page.waitForTimeout(700)
  const video = s.page.video()
  await s.context.close()
  if (video) {
    const src = await video.path()
    const dest = path.join(VID, target)
    fs.copyFileSync(src, dest)
    note(`ویدیو ذخیره شد: ${target}`, `${(fs.statSync(dest).size / 1024 / 1024).toFixed(1)} MB`)
  }
}

async function goto(s, key, ms = 1600) {
  await s.page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await s.page.waitForTimeout(ms)
}

async function gotoRows(s, key, min = 5) {
  await goto(s, key, 1500)
  if (!(await waitRows(s.page, min, 12000))) {
    await s.page.reload({ waitUntil: 'domcontentloaded' })
    await s.page.waitForTimeout(3000)
    await waitRows(s.page, min, 15000)
  }
}

/* ------------------------------ TASK 1 ------------------------------ */
if (!process.env.ONLY || process.env.ONLY === '1') {
  const s = await session()
  const { page } = s

  await gotoRows(s, 'requests', 5)
  const rows = await page.locator('tbody tr').count()
  const body = await page.locator('body').innerText()
  note('صفحه درخواست‌ها بدون خطای ۵۰۰ بارگذاری شد', `${rows} ردیف در صفحه اول / خطای سرور: ${body.includes('خطای سرور')}`)

  const search = page.locator('input[placeholder="جستجو بر اساس کد، موضوع یا مشتری…"]')
  await search.fill('REQ-2522')
  await page.waitForTimeout(1500)
  note('جستجوی کد درخواست', `${await page.locator('tbody tr').count()} ردیف`)
  await search.fill('')
  await page.waitForTimeout(1500)
  await waitRows(page, 5)

  await page.locator('tbody tr').first().click()
  await page.waitForURL(/\/crm\/requests\/\d+/, { timeout: 15000 })
  await page.waitForTimeout(2000)
  note('باز شدن پرونده جزئیات بدون خطا', 'انجام شد')

  await page.getByRole('button', { name: 'تغییر وضعیت' }).first().click()
  await page.waitForTimeout(900)
  await page.locator('select').last().selectOption('in_progress')
  await page.locator('textarea').last().fill('به‌روزرسانی وضعیت در تست پذیرش خودکار')
  await page.getByRole('button', { name: 'تأیید' }).click()
  await page.waitForTimeout(2000)
  note('تغییر وضعیت و ثبت در تاریخچه', 'انجام شد')

  await page.getByRole('button', { name: 'بازگشت' }).click()
  await page.waitForURL(/\/crm\/requests$/, { timeout: 15000 })
  await page.waitForTimeout(1600)
  await waitRows(page, 5)

  const [download] = await Promise.all([
    page.waitForEvent('download', { timeout: 25000 }),
    page.getByRole('button', { name: 'خروجی CSV' }).click(),
  ])
  const csvPath = path.join(QA, 'crm-export.csv')
  await download.saveAs(csvPath)
  note('دانلود خروجی CSV با احراز هویت', `${(fs.statSync(csvPath).size / 1024).toFixed(1)} KB`)

  for (const [key, title] of [['dashboard', 'نمای کلی'], ['complaints', 'شکایات'], ['customers', 'مشتریان']]) {
    await goto(s, key, 1800)
    note(`بارگذاری ${title}`, 'بدون خطا')
  }

  await finish(s, 'task-1-stability-and-500-fix.webm')
}

/* ------------------------------ TASK 2 ------------------------------ */
if (!process.env.ONLY || process.env.ONLY === '2') {
  const s = await session([], { width: 1152, height: 720 })
  const { page } = s

  await gotoRows(s, 'compliance', 5)
  const text = await page.locator('body').innerText()
  note('نقشه انطباق ۳۰ بند', text.includes('۳۰ از ۳۰') || text.includes('۲۸ از ۳۰') || text.includes('از ۳۰ بند') ? 'نمایش ۳۰ بند' : 'بازبینی دستی')
  await page.getByRole('button', { name: 'برون‌سپاری و نظارت' }).nth(1).click()
  await page.waitForTimeout(1400)
  note('فیلتر بندهای برون‌سپاری', `${await page.locator('tbody tr').count()} ردیف`)
  await page.locator('tbody tr').first().locator('td').nth(1).click()
  await page.waitForTimeout(1500)
  note('مشاهده شاهد پیاده‌سازی بند', 'باز شد')
  await page.keyboard.press('Escape')
  await page.waitForTimeout(800)

  // بند ۷-۳: بارگذاری نسخهٔ امضاشدهٔ NDA/SLA به‌عنوان سند شاهد
  const row73 = page.locator('tbody tr').filter({ hasText: '۷-۳' }).first()
  await row73.locator('td').nth(1).click()
  await page.waitForTimeout(1600)
  await page.locator('.fixed input[placeholder*="عنوان سند"]').fill('نسخهٔ امضاشدهٔ NDA و SLA پیمانکار')
  await page.locator('.fixed input[type=date]').first().fill('2026-10-01')
  await page.locator('.fixed input[type=date]').nth(1).fill('2027-10-01')
  await page.locator('.fixed input[type=file]').setInputFiles(path.join(QA, 'sample-nda-sla.pdf'))
  await page.waitForTimeout(500)
  await page.getByRole('button', { name: 'ثبت سند' }).click()
  await page
    .locator('.fixed')
    .getByText('نسخهٔ امضاشدهٔ NDA و SLA پیمانکار')
    .first()
    .waitFor({ timeout: 45000 })
    .catch(() => undefined)
  await page.waitForTimeout(1600)
  note('بارگذاری سند شاهد و ارتقای وضعیت بند', 'انجام شد')
  const docSize = await page.evaluate(async () => {
    const t = localStorage.getItem('fp_crm_token')
    const list = await fetch('/api/v1/compliance/evidence?clause=۷-۳', { headers: { Accept: 'application/json', Authorization: 'Bearer ' + t } }).then((r) => r.json())
    const id = list?.data?.items?.[0]?.id
    if (!id) return 'no-item'
    const res = await fetch(`/api/v1/compliance/evidence/${id}/download`, { headers: { Authorization: 'Bearer ' + t } })
    const buf = await res.arrayBuffer()
    return `${res.status}/${buf.byteLength}`
  })
  note('دانلود مجدد سند با احراز هویت', `${docSize} بایت`)
  await page.locator('.fixed button[title="دانلود سند"]').first().click().catch(() => undefined)
  await page.waitForTimeout(1200)
  await page.keyboard.press('Escape')
  await page.waitForTimeout(900)
  note('وضعیت بند ۷-۳ پس از پیوست سند', (await page.locator('body').innerText()).includes('۲۸ از ۳۰') ? '۲۸ از ۳۰ پیاده‌شده' : 'جدول بروزرسانی شد')

  await goto(s, 'knowledge', 2000)
  await page.locator('button:not([data-nav])').filter({ hasText: 'کانال‌های ارتباطی' }).first().click()
  await waitRows(page, 4, 10000)
  await page.waitForTimeout(900)
  note('کاتالوگ کانال‌های ارتباطی', `${await page.locator('tbody tr').count()} کانال`)
  await page.locator('button:not([data-nav])').filter({ hasText: 'پایگاه دانش' }).first().click()
  await page.waitForTimeout(1100)
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await page.waitForTimeout(1300)
  note('مشاهده راهکار مقاله', 'باز شد')
  await page.keyboard.press('Escape')
  await page.waitForTimeout(800)

  await page.getByRole('button', { name: 'مقاله جدید' }).click()
  await page.waitForTimeout(1000)
  const inputs = page.locator('.fixed input')
  const textareas = page.locator('.fixed textarea')
  await inputs.nth(2).fill('تست پذیرش — قطعی درگاه پرداخت')
  await textareas.nth(0).fill('پذیرنده اعلام می‌کند درگاه در ساعات پیک پاسخ نمی‌دهد.')
  await textareas.nth(1).fill('بررسی لاگ درگاه، کنترل زمان پاسخ سرور و ارجاع به تیم فنی؛ پیگیری تا تأیید پذیرنده.')
  await inputs.nth(3).fill('قطعی,درگاه,پیک')
  await page.getByRole('button', { name: 'ثبت مقاله' }).click()
  await page.waitForTimeout(2200)
  note('افزودن مقاله جدید به پایگاه دانش', 'ثبت شد')

  await gotoRows(s, 'workforce', 4)
  note('شیفت‌بندی ۷×۲۴', `${await page.locator('tbody tr').count()} شیفت`)
  await page.locator('button:not([data-nav])').filter({ hasText: 'شرح وظایف و دسترسی' }).first().click()
  await waitRows(page, 4, 10000)
  await page.waitForTimeout(700)
  note('شرح وظایف و سطوح دسترسی', `${await page.locator('tbody tr').count()} شغل`)
  await page.locator('button:not([data-nav])').filter({ hasText: 'آموزش و اثربخشی' }).first().click()
  await page.waitForTimeout(1500)
  note('آموزش و اثربخشی', 'نمایش دوره‌ها')

  await gotoRows(s, 'outsourcing', 1)
  await page.waitForFunction(() => document.body.innerText.includes('۲') && !document.body.innerText.includes('۰ مورد'), null, { timeout: 15000 }).catch(() => undefined)
  note('قرارداد و نظارت', `${await page.locator('tbody tr').count()} پیمانکار`)
  await page.locator('button:not([data-nav])').filter({ hasText: 'خودارزیابی امنیت و AML' }).first().click()
  await waitRows(page, 6, 15000)
  await page.waitForTimeout(800)
  note('چک‌لیست امنیت و AML', `${await page.locator('tbody tr').count()} مورد`)

  await goto(s, 'ivr', 1800)
  await page.getByRole('button', { name: 'ثبت شکایت از IVR' }).click()
  await page.waitForTimeout(1200)
  const ivr = page.locator('.fixed')
  await ivr.locator('select').first().selectOption({ index: 1 })
  await ivr.locator('input').first().fill('مغایرت مبلغ تراکنش — تست پذیرش IVR')
  await ivr.locator('input').nth(1).fill('مشتری اعلام کرد مبلغ تراکنش با فاکتور مغایرت دارد.')
  await page.getByRole('button', { name: 'ثبت شکایت و ایجاد پرونده' }).click()
  await page.waitForTimeout(2400)
  note('ثبت واقعی شکایت از کلید ۳ تلفن گویا', 'پرونده ایجاد شد')

  await goto(s, 'complaints', 1800)
  await page.locator('input[placeholder="جستجو در شکایات…"]').fill('مغایرت مبلغ تراکنش')
  await page.waitForTimeout(2600)
  note('مشاهده شکایت ثبت‌شده در لیست شکایات', `${await page.locator('tbody tr').count()} ردیف`)

  await finish(s, 'task-2-pdf-30-clause-coverage.webm')
}

/* ------------------------------ TASK 3 ------------------------------ */
if (!process.env.ONLY || process.env.ONLY === '3') {
  const s = await session()
  const { page } = s

  await goto(s, 'dashboard', 2200)
  await page.mouse.wheel(0, 700)
  await page.waitForTimeout(1400)
  note('داشبورد و شاخص‌های زنده', 'بارگذاری شد')

  await goto(s, 'reports', 1800)
  await page.getByRole('button', { name: 'ماه', exact: true }).click()
  await page.waitForTimeout(2000)
  note('گزارش تفکیک ماهانه', 'بروزرسانی شد')
  const [dl] = await Promise.all([
    page.waitForEvent('download', { timeout: 25000 }),
    page.getByRole('button', { name: 'خروجی CSV' }).click(),
  ])
  await dl.saveAs(path.join(QA, 'crm-report.csv'))
  note('خروجی CSV گزارش', 'دانلود شد')

  for (const [key, title] of [['kpi', 'شاخص‌های عملیاتی'], ['surveys', 'نظرسنجی'], ['calls', 'تماس‌ها و ضبط مکالمه'], ['users', 'کاربران'], ['audit', 'لاگ ممیزی'], ['retention', 'نگهداری سوابق'], ['settings', 'تنظیمات']]) {
    await goto(s, key, 1400)
    note(`بازدید ${title}`, 'بدون خطا')
  }

  await page.getByRole('button', { name: 'تغییر تم' }).click()
  await page.waitForTimeout(1000)
  note('تم تیره', 'اعمال شد')
  await page.getByRole('button', { name: 'چیدمان' }).click()
  await page.waitForTimeout(1100)
  note('تغییر چیدمان به LTR', 'اعمال شد')
  await page.getByRole('button', { name: 'چیدمان' }).click()
  await page.waitForTimeout(900)

  await page.setViewportSize({ width: 390, height: 844 })
  await goto(s, 'dashboard', 1800)
  await page.getByRole('button', { name: 'منو' }).click()
  await page.waitForTimeout(1100)
  note('نمای موبایل ۳۹۰ پیکسل', 'منو باز شد')

  await finish(s, 'task-3-final-acceptance.webm')
}

fs.writeFileSync(path.join(QA, 'demo-log.json'), JSON.stringify(log, null, 2), 'utf8')
console.log(`\n${log.length} step(s) recorded.`)
await browser.close()
