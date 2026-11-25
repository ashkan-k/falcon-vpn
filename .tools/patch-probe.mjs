import fs from 'node:fs'

const f = '.tools/crud-probe.mjs'
let t = fs.readFileSync(f, 'utf8')
const o = t

/* درخواست: انتخاب مشتری — اولین select داخل مودال */
t = t.replace(
  "  await m.locator('label', { hasText: 'مشتری' }).locator('select').selectOption({ index: 1 })",
  "  await m.locator('select').first().selectOption({ index: 1 })",
)

/* تنظیمات: مقدار را تغییر بده، سپس ذخیره */
t = t.replace(
  `await step('ذخیرهٔ تنظیمات', async () => {
  await go('settings')
  await page.getByRole('button', { name: /ذخیره/ }).first().click()
  await wait(2400)
  const body = await page.locator('body').innerText()
  rec('ذخیرهٔ تنظیمات', !/خطا/.test(body.slice(0, 2500)))
  await page.screenshot({ path: path.join(QA, 'crud-settings.png') })
})`,
  `await step('ذخیرهٔ تنظیمات', async () => {
  await go('settings')
  const numInput = page.locator('input[type=number]').first()
  await numInput.fill('12')
  await wait(400)
  const btn = page.getByRole('button', { name: 'ذخیره' }).first()
  await btn.click()
  await wait(2400)
  const body = await page.locator('body').innerText()
  rec('ذخیرهٔ تنظیمات', /ذخیره شد/.test(body))
  await page.screenshot({ path: path.join(QA, 'crud-settings.png') })
})`,
)

/* تلفن گویا: ویرایش منو سپس ذخیره */
t = t.replace(
  `await step('بروزرسانی تلفن گویا', async () => {
  await go('ivr')
  const save = page.getByRole('button', { name: /ذخیره|بروزرسانی/ }).first()
  if (await save.count()) {
    await save.click()
    await wait(2400)
    rec('بروزرسانی تلفن گویا', true)
  } else {
    rec('بروزرسانی تلفن گویا', false, 'دکمه یافت نشد')
  }
  await page.screenshot({ path: path.join(QA, 'crud-ivr.png') })
})`,
  `await step('ویرایش منوی تلفن گویا', async () => {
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
})`,
)

/* کاربران: مودال درست + برچسب‌های درست */
t = t.replace(
  `  const m = page.locator('div.fixed').last()
  const email = \`qa.\${stamp}@finopal.ir\`
  await field(m, 'نام').fill(\`کاربر تست \${stamp}\`)
  await field(m, 'ایمیل').fill(email)
  const pass = m.locator('label', { hasText: 'رمز' }).locator('input').first()
  if (await pass.count()) await pass.fill('secret123')
  await m.getByRole('button', { name: /ثبت|ذخیره|افزودن/ }).last().click()`,
  `  const m = modal('ایجاد کاربر جدید')
  const email = \`qa.\${stamp}@finopal.ir\`
  await field(m, 'نام کامل').fill(\`کاربر تست \${stamp}\`)
  await field(m, 'ایمیل سازمانی').fill(email)
  await field(m, 'رمز عبور موقت').fill('secret123')
  await m.getByRole('button', { name: 'ایجاد کاربر' }).click()`,
)

/* جزئیات درخواست: صبر بیشتر + دکمهٔ دقیق */
t = t.replace(
  `  await page.locator('tbody tr').first().click()
  await wait(2400)
  await page.getByRole('button', { name: /تغییر وضعیت/ }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').last()
  await m.getByRole('button', { name: /ثبت|ذخیره|بروزرسانی/ }).last().click()`,
  `  await page.locator('tbody tr').first().click()
  await page.waitForURL(/\\/crm\\/requests\\/\\d+/, { timeout: 20000 })
  await wait(2200)
  await page.getByRole('button', { name: 'تغییر وضعیت' }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').filter({ hasText: 'ذخیره تغییرات' }).last()
  await m.getByRole('button', { name: 'ذخیره تغییرات' }).click()`,
)

/* جزئیات شکایت */
t = t.replace(
  `  await page.locator('tbody tr').first().click()
  await wait(2400)
  const btn = page.getByRole('button', { name: /ثبت پیگیری|پیگیری|تغییر وضعیت/ })
  await btn.first().click()
  await wait(900)
  const m = page.locator('div.fixed').last()
  await m.getByRole('button', { name: /ثبت|ذخیره|پیگیری/ }).last().click()`,
  `  await page.locator('tbody tr').first().click()
  await page.waitForURL(/\\/crm\\/complaints\\/\\d+/, { timeout: 20000 })
  await wait(2200)
  await page.getByRole('button', { name: 'تغییر وضعیت' }).first().click()
  await wait(900)
  const m = page.locator('div.fixed').filter({ hasText: 'تأیید و ثبت' }).last()
  await m.getByRole('button', { name: 'تأیید و ثبت' }).click()`,
)

/* مقاله: انتخاب کارت درست با عنوان */
t = t.replace(
  `await step('ویرایش مقاله', async () => {
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await wait(900)
  await page.getByRole('button', { name: 'ویرایش' }).first().click()`,
  `await step('ویرایش مقاله', async () => {
  const card = page.locator('div.group, div', { hasText: kbTitle }).last()
  await card.getByRole('button', { name: 'مشاهده راهکار' }).click()
  await wait(900)
  await page.locator('div.fixed').filter({ hasText: 'ثبت استفاده' }).last().getByRole('button', { name: 'ویرایش' }).click()`,
)

t = t.replace(
  `await step('بایگانی مقاله', async () => {
  await page.getByRole('button', { name: 'مشاهده راهکار' }).first().click()
  await wait(900)
  await page.getByRole('button', { name: 'بایگانی' }).first().click()`,
  `await step('بایگانی مقاله', async () => {
  const card = page.locator('div.group, div', { hasText: kbTitle }).last()
  await card.getByRole('button', { name: 'مشاهده راهکار' }).click()
  await wait(900)
  await page.locator('div.fixed').filter({ hasText: 'بایگانی' }).last().getByRole('button', { name: 'بایگانی' }).click()`,
)

if (t === o) throw new Error('no change')
fs.writeFileSync(f, t, 'utf8')
console.log('probe patched')
