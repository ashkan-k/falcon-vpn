import fs from 'node:fs'

const f = '.tools/demo4.mjs'
let t = fs.readFileSync(f, 'utf8')

/* کمکی: انتظار برای برجسته‌شدن ردیف تازه */
t = t.replace(
  "const stamp = String(Date.now()).slice(-5)",
  `const stamp = String(Date.now()).slice(-5)
/** منتظر می‌ماند تا ردیف تازه برجسته و در دید شود */
const waitHot = async (page, ms = 22000) => {
  await page.locator('tbody tr.bg-oksoft').first().waitFor({ timeout: ms }).catch(() => undefined)
  await page.waitForTimeout(1200)
}`,
)

/* تماس */
t = t.replace(
  `  await m.getByRole('button', { name: 'ثبت تماس' }).click()
  await page.waitForTimeout(4500)
  const firstRow = await page.locator('tbody tr').first().innerText()`,
  `  await m.getByRole('button', { name: 'ثبت تماس' }).click()
  await waitHot(page)
  const firstRow = await page.locator('tbody tr').first().innerText()`,
)

/* درخواست */
t = t.replace(
  `  await m.getByRole('button', { name: 'ثبت درخواست' }).click()
  await page.waitForTimeout(4500)`,
  `  await m.getByRole('button', { name: 'ثبت درخواست' }).click()
  await waitHot(page)`,
)

/* شکایت */
t = t.replace(
  `  await m.getByRole('button', { name: 'ثبت شکایت' }).click()
  await page.waitForTimeout(4500)`,
  `  await m.getByRole('button', { name: 'ثبت شکایت' }).click()
  await waitHot(page)`,
)

/* مشتری */
t = t.replace(
  `  await m.getByRole('button', { name: 'ثبت مشتری' }).click()
  await page.waitForTimeout(4000)`,
  `  await m.getByRole('button', { name: 'ثبت مشتری' }).click()
  await waitHot(page)`,
)

/* مقالات */
t = t.replace(
  `  await m.getByRole('button', { name: 'ثبت مقاله' }).click()
  await page.waitForTimeout(4000)`,
  `  await m.getByRole('button', { name: 'ثبت مقاله' }).click()
  await page.locator('div', { hasText: kbTitle }).first().waitFor({ timeout: 20000 }).catch(() => undefined)
  await page.waitForTimeout(1500)`,
)

/* کاربران */
t = t.replace(
  `  await m.getByRole('button', { name: 'ایجاد کاربر' }).click()
  await page.waitForTimeout(4000)`,
  `  await m.getByRole('button', { name: 'ایجاد کاربر' }).click()
  await waitHot(page)`,
)

/* تنظیمات: انتظار برای بارگذاری ردیف‌ها */
t = t.replace(
  `  const h = await page.evaluateHandle(() => {`,
  `  await page.getByText('sla_first_response', { exact: true }).first().waitFor({ timeout: 20000 }).catch(() => undefined)
  await page.waitForTimeout(1200)
  const h = await page.evaluateHandle(() => {`,
)

/* کلیک‌های صفحه‌ها کندتر */
t = t.replace("const go = async (s, key, ms = 1700) => {", "const go = async (s, key, ms = 2600) => {")

fs.writeFileSync(f, t, 'utf8')
console.log('demo4 patched')
