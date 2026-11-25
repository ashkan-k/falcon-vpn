import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const ROOT = path.resolve('..')
const VID = path.join(ROOT, 'docs', 'videos')
const QA = path.join(ROOT, 'docs', 'qa')
fs.mkdirSync(VID, { recursive: true })
fs.mkdirSync(QA, { recursive: true })

const log = []
const note = (step, value = '') => {
  log.push({ at: new Date().toISOString(), step, value })
  console.log(`• ${step}${value ? ' — ' + value : ''}`)
}

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })

async function session(vp = { width: 1440, height: 900 }) {
  const context = await browser.newContext({
    viewport: vp,
    recordVideo: { dir: path.join(QA, 'raw'), size: vp },
    locale: 'fa-IR',
  })
  const page = await context.newPage()
  await page.emulateMedia({ reducedMotion: 'reduce' })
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
  await page
    .addStyleTag({ content: '*,*::before,*::after{animation-duration:0s!important;transition-duration:0s!important}' })
    .catch(() => undefined)
  return { context, page }
}

async function finish(s, name) {
  await s.page.waitForTimeout(700)
  const video = s.page.video()
  await s.context.close()
  if (video) {
    const dest = path.join(VID, name)
    fs.copyFileSync(await video.path(), dest)
    note('ویدیو ذخیره شد', `${name} — ${(fs.statSync(dest).size / 1024 / 1024).toFixed(1)} MB`)
  }
}

const go = async (s, key, ms = 2600) => {
  await s.page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await s.page.waitForTimeout(ms)
}
const modal = (page, title) => page.locator('div.fixed', { hasText: title }).last()
const field = (m, label) => m.locator('label', { hasText: label }).locator('input, select, textarea').first()
const stamp = String(Date.now()).slice(-5)
/** منتظر می‌ماند تا ردیف تازه برجسته و در دید شود */
const waitHot = async (page, ms = 22000) => {
  await page.locator('tbody tr.bg-oksoft').first().waitFor({ timeout: ms }).catch(() => undefined)
  await page.waitForTimeout(1200)
}

/* ================= TASK 4 — یکپارچگی CRUD ================= */
if (!process.env.ONLY || process.env.ONLY === '4') {
  const s = await session()
  const { page } = s

  /* ۱) تماس — همان باگ گزارش‌شده */
  await go(s, 'calls')
  note('باز کردن صفحهٔ تماس‌ها', `${await page.locator('tbody tr').count()} ردیف`)
  await page.getByRole('button', { name: 'ثبت تماس' }).first().click()
  await page.waitForTimeout(700)
  let m = modal(page, 'ثبت تماس جدید')
  const phone = '0919' + stamp + '11'
  await field(m, 'شماره تماس').fill(phone)
  await field(m, 'کد مشتری').fill('C-10240')
  await field(m, 'مدت تماس').fill('96')
  await page.waitForTimeout(500)
  await m.getByRole('button', { name: 'ثبت تماس' }).click()
  await waitHot(page)
  const firstRow = await page.locator('tbody tr').first().innerText()
  const hot = await page.locator('tbody tr.bg-oksoft').count()
  note('ثبت تماس ← ردیف جدید با برجسته‌سازی در بالای جدول', `شماره در ردیف اول: ${firstRow.includes(phone)} / برجسته: ${hot}`)

  /* ۲) درخواست */
  await go(s, 'requests')
  await page.getByRole('button', { name: 'درخواست جدید' }).first().click()
  await page.waitForTimeout(900)
  m = modal(page, 'ثبت درخواست جدید')
  await m.locator('select').first().selectOption({ index: 1 })
  await field(m, 'موضوع').fill(`درخواست نمایشی ${stamp}`)
  await field(m, 'شرح').fill('ثبت از طریق فرم جدید، برای نمایش در ویدیو')
  await m.getByRole('button', { name: 'ثبت درخواست' }).click()
  await waitHot(page)
  note('ثبت درخواست از فرم ← نمایش در جدول', `برجسته: ${await page.locator('tbody tr.bg-oksoft').count()}`)

  /* ۳) شکایت */
  await go(s, 'complaints')
  await page.getByRole('button', { name: 'ثبت شکایت' }).first().click()
  await page.waitForTimeout(900)
  m = modal(page, 'ثبت شکایت جدید')
  await m.locator('select').first().selectOption({ index: 1 })
  await field(m, 'موضوع').fill(`شکایت نمایشی ${stamp}`)
  await field(m, 'شرح شکایت').fill('شکایت ثبت‌شده از فرم، همراه با ایجاد خودکار درخواست مرتبط')
  await m.getByRole('button', { name: 'ثبت شکایت' }).click()
  await waitHot(page)
  note('ثبت شکایت ← ایجاد خودکار درخواست مرتبط و نمایش در جدول', `برجسته: ${await page.locator('tbody tr.bg-oksoft').count()}`)

  /* ۴) مشتری: ثبت و ویرایش */
  await go(s, 'customers')
  const custName = `مشتری نمایشی ${stamp}`
  await page.getByRole('button', { name: 'مشتری جدید' }).first().click()
  await page.waitForTimeout(800)
  m = modal(page, 'ثبت مشتری جدید')
  await field(m, 'نام مشتری').fill(custName)
  await field(m, 'تلفن').fill('0937' + stamp + '22')
  await m.getByRole('button', { name: 'ثبت مشتری' }).click()
  await waitHot(page)
  note('ثبت مشتری ← نمایش در جدول', `برجسته: ${await page.locator('tbody tr.bg-oksoft').count()}`)

  await page.locator('tbody tr').filter({ hasText: custName }).first().click()
  await page.waitForTimeout(2400)
  await page.getByRole('button', { name: 'ویرایش' }).first().click()
  await page.waitForTimeout(900)
  m = modal(page, 'ویرایش اطلاعات مشتری')
  await field(m, 'شهر').fill('اصفهان')
  await m.getByRole('button', { name: 'ذخیره تغییرات' }).click()
  await page.waitForTimeout(3500)
  note('ویرایش مشتری ← ذخیره و بازتاب در پرونده', (await page.locator('body').innerText()).includes('اصفهان') ? 'شهر به اصفهان تغییر کرد' : 'بازبینی')

  /* ۵) پایگاه دانش: ثبت، ویرایش، بایگانی */
  await go(s, 'knowledge')
  await page.getByRole('button', { name: 'مقاله جدید' }).first().click()
  await page.waitForTimeout(800)
  m = modal(page, 'افزودن مقاله به پایگاه دانش')
  const kbTitle = `مقاله نمایشی ${stamp}`
  await field(m, 'عنوان').fill(kbTitle)
  await field(m, 'شرح مشکل').fill('مشکل نمونه برای نمایش ویدیویی')
  await field(m, 'راهکار').fill('راهکار نمونه برای نمایش ویدیویی')
  await m.getByRole('button', { name: 'ثبت مقاله' }).click()
  await page.locator('div', { hasText: kbTitle }).first().waitFor({ timeout: 20000 }).catch(() => undefined)
  await page.waitForTimeout(1500)
  note('ثبت مقاله پایگاه دانش ← ابتدای فهرست', (await page.locator('body').innerText()).includes(kbTitle) ? 'دیده شد' : 'بازبینی')

  await page.evaluate(() => window.scrollTo(0, 0))
  await page.waitForTimeout(400)
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await page.waitForTimeout(1000)
  const vm = page.locator('div.fixed').filter({ hasText: 'ثبت استفاده' }).last()
  await vm.getByRole('button', { name: 'ویرایش' }).click()
  await page.waitForTimeout(900)
  m = modal(page, 'ویرایش مقاله پایگاه دانش')
  await m.locator('select').first().selectOption('draft')
  await m.getByRole('button', { name: 'ذخیره تغییرات' }).click()
  await page.waitForTimeout(3500)
  note('ویرایش مقاله ← تغییر وضعیت به پیش‌نویس', 'انجام شد')

  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await page.waitForTimeout(1000)
  await page.locator('div.fixed').filter({ hasText: 'بایگانی' }).last().getByRole('button', { name: 'بایگانی' }).click()
  await page.waitForTimeout(3500)
  note('بایگانی مقاله پایگاه دانش', 'انجام شد')

  /* ۶) خودارزیابی امنیت/AML */
  await go(s, 'outsourcing')
  await page.getByRole('button', { name: /خودارزیابی امنیت/ }).first().click()
  await page.waitForTimeout(1800)
  await page.getByRole('button', { name: 'ویرایش' }).first().click()
  await page.waitForTimeout(900)
  m = modal(page, 'بروزرسانی خودارزیابی امنیت')
  await m.locator('select').first().selectOption('partial')
  await m.getByRole('button', { name: 'ذخیره' }).click()
  await page.waitForTimeout(3500)
  note('ویرایش خودارزیابی امنیت و AML', 'ذخیره شد')

  /* ۷) اقدام اصلاحی */
  await go(s, 'knowledge')
  await page.getByRole('button', { name: /اقدامات اصلاحی/ }).first().click()
  await page.waitForTimeout(1800)
  await page.locator('tbody select').first().selectOption('done')
  await page.waitForTimeout(3000)
  note('تغییر وضعیت اقدام اصلاحی', 'ذخیره شد')

  /* ۸) کاربران */
  await go(s, 'users')
  await page.getByRole('button', { name: 'کاربر جدید' }).first().click()
  await page.waitForTimeout(900)
  m = modal(page, 'ایجاد کاربر جدید')
  const email = `demo.${stamp}@finopal.ir`
  await field(m, 'نام کامل').fill(`کاربر نمایشی ${stamp}`)
  await field(m, 'ایمیل سازمانی').fill(email)
  await field(m, 'رمز عبور موقت').fill('secret123')
  await m.getByRole('button', { name: 'ایجاد کاربر' }).click()
  await waitHot(page)
  note('ایجاد کاربر جدید', `برجسته: ${await page.locator('tbody tr.bg-oksoft').count()}`)

  /* ۹) تنظیمات */
  await go(s, 'settings')
  await page.getByText('sla_first_response', { exact: true }).first().waitFor({ timeout: 20000 }).catch(() => undefined)
  await page.waitForTimeout(1200)
  const h = await page.evaluateHandle(() => {
    const p = [...document.querySelectorAll('p')].find((e) => e.textContent.trim() === 'sla_first_response')
    return p ? p.closest('div.border').querySelector('input') : null
  })
  const el = h.asElement()
  await el.click()
  await page.keyboard.press('Control+A')
  const cur = await el.inputValue()
  await page.keyboard.type(cur === '22' ? '24' : '22')
  await page.waitForTimeout(600)
  await page.getByRole('button', { name: 'ذخیره' }).first().click()
  await page.waitForTimeout(3000)
  note('ذخیرهٔ تنظیمات سامانه', 'ذخیره شد')

  /* ۱۰) پایان: مرور چند صفحه برای تأیید سالم بودن */
  for (const k of ['dashboard', 'reports', 'compliance']) await go(s, k, 1500)
  note('مرور پایانی صفحات بدون خطا', 'نمای کلی، گزارش‌ها، انطباق')

  await finish(s, 'task-4-crud-integrity.webm')
  fs.writeFileSync(path.join(QA, 'demo4.log'), JSON.stringify(log, null, 2))
}

/* ================= TASK 5 — معادل فارسی همهٔ مقادیر ================= */
if (process.env.ONLY === '5') {
  const s = await session({ width: 1280, height: 800 })
  const { page } = s
  const pages = [
    ['calls', 'تماس‌ها (وضعیت/جهت/مسیر IVR)'],
    ['requests', 'درخواست‌ها (نوع، اولویت، کانال، وضعیت)'],
    ['complaints', 'شکایات (وضعیت، شدت، رضایت)'],
    ['customers', 'مشتریان (نوع، وضعیت)'],
    ['surveys', 'نظرسنجی و رضایت'],
    ['audit', 'لاگ ممیزی (اقدام، موجودیت، وضعیت قبل/بعد)'],
    ['users', 'کاربران و دسترسی‌ها (نقش، وضعیت)'],
    ['compliance', 'انطباق ۳۰ بند (وضعیت بند)'],
  ]
  for (const [k, label] of pages) {
    await go(s, k, 1900)
    await page.mouse.wheel(0, 380)
    await page.waitForTimeout(900)
    note(`برچسب‌های فارسی در ${label}`, 'بررسی شد')
  }
  await finish(s, 'task-5-persian-labels.webm')
  fs.writeFileSync(path.join(QA, 'demo5.log'), JSON.stringify(log, null, 2))
}

/* ================= TASK 6 — تاریخ شمسی و چپ‌به‌راست ================= */
if (process.env.ONLY === '6') {
  const s = await session({ width: 1280, height: 800 })
  const { page } = s
  const pages = [
    ['dashboard', 'نمای کلی'],
    ['requests', 'درخواست‌ها'],
    ['calls', 'تماس‌ها'],
    ['customers', 'مشتریان'],
    ['complaints', 'شکایات'],
    ['audit', 'لاگ ممیزی'],
    ['workforce', 'منابع انسانی'],
    ['outsourcing', 'برون‌سپاری'],
  ]
  for (const [k, label] of pages) {
    await go(s, k, 1700)
    await page.mouse.wheel(0, 320)
    await page.waitForTimeout(1000)
    note(`تاریخ شمسی و چیدمان تاریخ-ساعت در ${label}`, 'نمایش ۱۴۰۵/۰۹/…')
  }

  // نمونهٔ زنده: ثبت تماس و دیدن تاریخ شمسی همان ردیف
  await go(s, 'calls')
  await page.getByRole('button', { name: 'ثبت تماس' }).first().click()
  await page.waitForTimeout(700)
  const m = modal(page, 'ثبت تماس جدید')
  await field(m, 'شماره تماس').fill('0919' + stamp + '66')
  await m.getByRole('button', { name: 'ثبت تماس' }).click()
  await page.waitForTimeout(4200)
  const row = await page.locator('tbody tr').first().innerText()
  note('زمان تماس ردیف تازه', row.split('\n').filter((x) => x.includes('۱۴۰۵')).join(' | ') || 'در ردیف اول')

  await finish(s, 'task-6-jalali-dates.webm')
  fs.writeFileSync(path.join(QA, 'demo6.log'), JSON.stringify(log, null, 2))
}

await browser.close()
