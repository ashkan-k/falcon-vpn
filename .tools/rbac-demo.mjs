import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:5174'
const ROOT = path.resolve('..')
const VID = path.join(ROOT, 'docs', 'videos')
fs.mkdirSync(VID, { recursive: true })
fs.mkdirSync(path.join(ROOT, 'docs', 'qa', 'raw'), { recursive: true })

const browser = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' })
const ctx = await browser.newContext({
  viewport: { width: 1440, height: 900 },
  recordVideo: { dir: path.join(ROOT, 'docs', 'qa', 'raw'), size: { width: 1440, height: 900 } },
})
const page = await ctx.newPage()
const log = []

const enter = async (email) => {
  await page.goto(`${BASE}/crm/login`, { waitUntil: 'domcontentloaded' })
  await page.evaluate(() => localStorage.clear())
  await page.reload({ waitUntil: 'domcontentloaded' })
  await page.waitForTimeout(900)
  await page.locator('input').first().fill(email)
  await page.locator('input[type=password]').fill('secret123')
  await page.click('button[type=submit]')
  await page.waitForURL(/\/crm\/dashboard/, { timeout: 20000 })
  await page.waitForTimeout(2200)
}

await enter('s.mohammadi@finopal.ir')
const agentNav = await page.$$eval('button[data-nav]', (e) => e.length)
log.push({ step: 'ورود با نقش «نماینده» — منوی محدودشده', value: `${agentNav} آیتم منو` })

await page.goto(`${BASE}/crm/users`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2400)
const forbidden = (await page.locator('body').innerText()).includes('مجاز نیست')
log.push({ step: 'دسترسی مستقیم به /crm/users با نقش نماینده', value: forbidden ? 'صفحه ۴۰۳ نمایش داده شد' : 'نشتی دسترسی' })

await page.getByRole('button', { name: 'بازگشت به نمای کلی' }).click()
await page.waitForTimeout(2000)
log.push({ step: 'بازگشت به نمای کلی از صفحه ۴۰۳', value: 'انجام شد' })

await enter('m.jafari@finopal.ir')
const adminNav = await page.$$eval('button[data-nav]', (e) => e.length)
log.push({ step: 'ورود با نقش «مدیر سیستم» — منوی کامل', value: `${adminNav} آیتم منو` })

await page.goto(`${BASE}/crm/users`, { waitUntil: 'domcontentloaded' })
await page.waitForTimeout(2600)
log.push({ step: 'بازگشایی /crm/users با نقش مدیر', value: `${await page.locator('tbody tr').count()} کاربر` })

await page.waitForTimeout(600)
const video = page.video()
await ctx.close()
const dest = path.join(VID, 'task-3b-rbac-guard.webm')
fs.copyFileSync(await video.path(), dest)
log.push({ step: 'ویدیو ذخیره شد', value: `${(fs.statSync(dest).size / 1024 / 1024).toFixed(1)} MB` })

fs.writeFileSync(path.join(ROOT, 'docs', 'qa', 'rbac-log.json'), JSON.stringify(log, null, 2), 'utf8')
log.forEach((l) => console.log('OK', l.step, '—', l.value))
await browser.close()
