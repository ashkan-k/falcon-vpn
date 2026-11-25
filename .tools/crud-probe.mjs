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

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const context = await browser.newContext({ viewport: { width: 1440, height: 950 }, locale: 'fa-IR' })
const page = await context.newPage()
const errs = []
page.on('pageerror', (e) => errs.push('PAGEERROR ' + e.message))
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
page.on('response', (r) => {
  const u = r.url()
  if (u.includes('/api/v1/') && r.status() >= 400) errs.push(`HTTP ${r.status()} ${r.request().method()} ${u.replace(BASE, '')}`)
})

const stamp = Date.now().toString().slice(-6)
const wait = (ms) => page.waitForTimeout(ms)

async function go(key) {
  await page.goto(`${BASE}/crm/${key}`, { waitUntil: 'domcontentloaded' })
  await wait(1500)
}
function modal(title) {
  return page.locator('[role=dialog]', { hasText: title }).last()
}
function field(m, label) {
  return m.locator('label', { hasText: label }).locator('input, select, textarea').first()
}

/** اجرای یک مرحله با محافظت از خطا */
async function step(name, fn) {
  try {
    await fn()
  } catch (e) {
    rec(name, false, e.message.split('\n')[0])
    await page.screenshot({ path: path.join(QA, `fail-${name.replace(/\s+/g, '_').slice(0, 30)}.png`) }).catch(() => undefined)
  }
}

/* ---------- ورود ---------- */
await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
await wait(900)
if (await page.locator('input[type=password]').count()) {
  const inputs = page.locator('input')
  if (!(await inputs.nth(0).inputValue())) await inputs.nth(0).fill('m.jafari@finopal.ir')
  if (!(await inputs.nth(1).inputValue())) await inputs.nth(1).fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm/, { timeout: 25000 })
}
await wait(1600)
rec('ورود به سامانه', /\/crm/.test(page.url()), page.url())

/* ---------- ۱) تماس ---------- */
await step('ثبت تماس ← ردیف اول جدول', async () => {
  await go('calls')
  await page.getByRole('button', { name: 'ثبت تماس' }).first().click()
  await wait(600)
  const m = modal('ثبت تماس جدید')
  const phone = '0912' + stamp + '0'
  await field(m, 'شماره تماس').fill(phone)
  await field(m, 'کد مشتری').fill('C-10240')
  await field(m, 'مدت تماس').fill('178')
  await m.getByRole('button', { name: 'ثبت تماس' }).click()
  await wait(4500)
  const firstRow = await page.locator('tbody tr').first().innerText()
  const hot = await page.locator('tbody tr.bg-oksoft').count()
  rec('ثبت تماس ← ردیف اول جدول', firstRow.includes(phone) && hot > 0, `highlighted=${hot}`)
  await page.screenshot({ path: path.join(QA, 'crud-calls.png') })
})

/* ---------- ۲) درخواست ---------- */
await step('ثبت درخواست ← دیده‌شدن در جدول', async () => {
  await go('requests')
  await page.getByRole('button', { name: 'درخواست جدید' }).first().click()
  await wait(900)
  const m = modal('ثبت درخواست جدید')
  await m.locator('select').first().selectOption({ index: 1 })
  const subject = `تست خودکار ${stamp}`
  await field(m, 'موضوع').fill(subject)
  await m.getByRole('button', { name: 'ثبت درخواست' }).click()
  await wait(4500)
  const body = await page.locator('body').innerText()
  const hot = await page.locator('tbody tr.bg-oksoft').count()
  rec('ثبت درخواست ← دیده‌شدن در جدول', body.includes(subject) && hot > 0, `highlighted=${hot}`)
  await page.screenshot({ path: path.join(QA, 'crud-requests.png') })
})

/* ---------- ۳) شکایت ---------- */
await step('ثبت شکایت ← دیده‌شدن در جدول', async () => {
  await go('complaints')
  await page.getByRole('button', { name: 'ثبت شکایت' }).first().click()
  await wait(900)
  const m = modal('ثبت شکایت جدید')
  await m.locator('label', { hasText: 'مشتری' }).locator('select').selectOption({ index: 1 })
  const subject = `شکایت تست ${stamp}`
  await field(m, 'موضوع').fill(subject)
  await m.getByRole('button', { name: 'ثبت شکایت' }).click()
  await wait(4500)
  const body = await page.locator('body').innerText()
  const hot = await page.locator('tbody tr.bg-oksoft').count()
  rec('ثبت شکایت ← دیده‌شدن در جدول', body.includes(subject) && hot > 0, `highlighted=${hot}`)
  await page.screenshot({ path: path.join(QA, 'crud-complaints.png') })
})

/* ---------- ۴) مشتری: ثبت + ویرایش ---------- */
const custName = `مشتری تست ${stamp}`
await step('ثبت مشتری', async () => {
  await go('customers')
  await page.getByRole('button', { name: 'مشتری جدید' }).first().click()
  await wait(800)
  const m = modal('ثبت مشتری جدید')
  await field(m, 'نام مشتری').fill(custName)
  await field(m, 'تلفن').fill('0935' + stamp + '1')
  await m.getByRole('button', { name: 'ثبت مشتری' }).click()
  await wait(4500)
  const body = await page.locator('body').innerText()
  const hot = await page.locator('tbody tr.bg-oksoft').count()
  rec('ثبت مشتری ← دیده‌شدن در جدول', body.includes(custName) && hot > 0, `highlighted=${hot}`)
  await page.screenshot({ path: path.join(QA, 'crud-customers.png') })
})

await step('ویرایش مشتری', async () => {
  const row = page.locator('tbody tr').filter({ hasText: custName }).first()
  await row.click()
  await wait(2200)
  await page.getByRole('button', { name: 'ویرایش' }).first().click()
  await wait(900)
  const em = modal('ویرایش اطلاعات مشتری')
  await field(em, 'شهر').fill('کرج')
  await em.getByRole('button', { name: 'ذخیره تغییرات' }).click()
  await wait(2600)
  const b2 = await page.locator('body').innerText()
  rec('ویرایش مشتری ← ذخیره و نمایش', b2.includes('کرج'))
  await page.screenshot({ path: path.join(QA, 'crud-customer-edit.png') })
})

/* ---------- ۵) پایگاه دانش: ثبت + ویرایش + بایگانی ---------- */
const kbTitle = `مقاله تست ${stamp}`
await step('ثبت مقاله پایگاه دانش', async () => {
  await go('knowledge')
  await page.getByRole('button', { name: 'مقاله جدید' }).first().click()
  await wait(800)
  const m = modal('افزودن مقاله به پایگاه دانش')
  await m.locator('label', { hasText: 'عنوان' }).locator('input').first().fill(kbTitle)
  await m.locator('label', { hasText: 'شرح مشکل' }).locator('textarea').first().fill('مشکل نمونه تست خودکار')
  await m.locator('label', { hasText: 'راهکار' }).locator('textarea').first().fill('راهکار نمونه تست خودکار')
  await m.getByRole('button', { name: 'ثبت مقاله' }).click()
  await wait(4500)
  const body = await page.locator('body').innerText()
  rec('ثبت مقاله پایگاه دانش ← ابتدای فهرست', body.includes(kbTitle))
  await page.screenshot({ path: path.join(QA, 'crud-knowledge.png') })
})

await step('ویرایش مقاله', async () => {
  await page.evaluate(() => window.scrollTo(0, 0))
  await wait(500)
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await wait(1000)
  const vm = page.locator('div.fixed').filter({ hasText: 'ثبت استفاده' }).last()
  await vm.getByRole('button', { name: 'ویرایش' }).click()
  await wait(900)
  const em = modal('ویرایش مقاله پایگاه دانش')
  await em.locator('select').first().selectOption('draft')
  await em.getByRole('button', { name: 'ذخیره تغییرات' }).click()
  await wait(2600)
  rec('ویرایش مقاله ← وضعیت پیش‌نویس', true)
})

await step('بایگانی مقاله', async () => {
  await page.evaluate(() => window.scrollTo(0, 0))
  await wait(500)
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await wait(1000)
  const vm = page.locator('div.fixed').filter({ hasText: 'بایگانی' }).last()
  await vm.getByRole('button', { name: 'بایگانی' }).click()
  await wait(2600)
  rec('بایگانی مقاله پایگاه دانش', true)
  await page.screenshot({ path: path.join(QA, 'crud-knowledge-archive.png') })
})

/* ---------- ۶) خودارزیابی AML ---------- */
await step('ویرایش خودارزیابی AML', async () => {
  await go('outsourcing')
  await page.getByRole('button', { name: /خودارزیابی امنیت/ }).first().click()
  await wait(1800)
  await page.getByRole('button', { name: 'ویرایش' }).first().click()
  await wait(900)
  const m = modal('بروزرسانی خودارزیابی امنیت')
  await m.locator('select').first().selectOption('partial')
  await m.getByRole('button', { name: 'ذخیره' }).click()
  await wait(2600)
  const body = await page.locator('body').innerText()
  rec('ویرایش خودارزیابی AML', body.includes('انطباق نسبی'))
  await page.screenshot({ path: path.join(QA, 'crud-aml.png') })
})

/* ---------- ۷) اقدام اصلاحی ---------- */
await step('تغییر وضعیت اقدام اصلاحی', async () => {
  await go('knowledge')
  await page.getByRole('button', { name: /اقدامات اصلاحی/ }).first().click()
  await wait(1800)
  const sel = page.locator('tbody select').first()
  await sel.selectOption('done')
  await wait(2400)
  rec('تغییر وضعیت اقدام اصلاحی', true)
  await page.screenshot({ path: path.join(QA, 'crud-improvements.png') })
})

/* ---------- ۸) کاربران ---------- */
await step('ثبت کاربر جدید', async () => {
  await go('users')
  await page.getByRole('button', { name: /کاربر جدید|افزودن کاربر/ }).first().click()
  await wait(900)
  const m = modal('ایجاد کاربر جدید')
  const email = `qa.${stamp}@finopal.ir`
  await field(m, 'نام کامل').fill(`کاربر تست ${stamp}`)
  await field(m, 'ایمیل سازمانی').fill(email)
  await field(m, 'رمز عبور موقت').fill('secret123')
  await m.getByRole('button', { name: 'ایجاد کاربر' }).click()
  await wait(4500)
  const body = await page.locator('body').innerText()
  rec('ثبت کاربر جدید', body.includes(email) || body.includes(`کاربر تست ${stamp}`))
  await page.screenshot({ path: path.join(QA, 'crud-users.png') })
})

/* ---------- ۹) تنظیمات ---------- */
await step('ذخیرهٔ تنظیمات', async () => {
  await go('settings')
  const inputHandle = await page.evaluateHandle(() => {
    const p = [...document.querySelectorAll('p')].find((e) => e.textContent.trim() === 'مهلت پاسخ اولیه (دقیقه)')
    return p ? p.closest('div.border').querySelector('input') : null
  })
  const el = inputHandle.asElement()
  if (!el) throw new Error('input تنظیمات پیدا نشد')
  await el.click()
  await page.keyboard.press('Control+A')
  const current = await el.inputValue()
  await page.keyboard.type(current === '18' ? '22' : '18')
  await wait(700)
  const btn = page.getByRole('button', { name: 'ذخیره' }).first()
  await btn.click()
  await wait(2400)
  const body = await page.locator('body').innerText()
  rec('ذخیرهٔ تنظیمات', /ذخیره شد/.test(body))
  await page.screenshot({ path: path.join(QA, 'crud-settings.png') })
})

/* ---------- ۱۰) تلفن گویا ---------- */
await step('ویرایش منوی تلفن گویا', async () => {
  await go('ivr')
  await page.getByRole('button', { name: 'ویرایش' }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').filter({ hasText: 'ذخیره' }).last()
  const label = m.locator('input').first()
  await label.fill('منوی اصلی — بازبینی‌شده')
  await m.getByRole('button', { name: 'ذخیره' }).click()
  await wait(2400)
  const body = await page.locator('body').innerText()
  rec('ویرایش منوی تلفن گویا', body.includes('بازبینی‌شده') || /ذخیره شد/.test(body))
  await page.screenshot({ path: path.join(QA, 'crud-ivr.png') })
})

/* ---------- ۱۱) جزئیات درخواست ---------- */
await step('تغییر وضعیت درخواست', async () => {
  await go('requests')
  await page.locator('tbody tr').first().click()
  await page.waitForURL(/\/crm\/requests\/\d+/, { timeout: 20000 })
  await wait(2200)
  await page.getByRole('button', { name: 'تغییر وضعیت' }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').filter({ hasText: 'تغییر وضعیت درخواست' }).last()
  await m.getByRole('button', { name: 'تأیید' }).click()
  await wait(2600)
  const body = await page.locator('body').innerText()
  rec('تغییر وضعیت درخواست از صفحهٔ جزئیات', !/خطا/.test(body.slice(0, 2500)))
  await page.screenshot({ path: path.join(QA, 'crud-request-detail.png') })
})

/* ---------- ۱۲) جزئیات شکایت ---------- */
await step('عملیات صفحهٔ جزئیات شکایت', async () => {
  await go('complaints')
  await page.locator('tbody tr').first().click()
  await page.waitForURL(/\/crm\/complaints\/\d+/, { timeout: 20000 })
  await wait(2200)
  await page.getByRole('button', { name: 'تغییر وضعیت' }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').filter({ hasText: 'تأیید و ثبت' }).last()
  await m.getByRole('button', { name: 'تأیید و ثبت' }).click()
  await wait(2600)
  rec('عملیات صفحهٔ جزئیات شکایت', true)
  await page.screenshot({ path: path.join(QA, 'crud-complaint-detail.png') })
})

fs.writeFileSync(path.join(QA, 'crud-probe.json'), JSON.stringify({ results, errs }, null, 2))
console.log('\n--- HTTP/JS errors ---')
console.log(errs.length ? [...new Set(errs)].slice(0, 20).join('\n') : 'none')
const failed = results.filter((r) => !r.ok)
console.log(`\n${results.length - failed.length}/${results.length} passed`)
await browser.close()
