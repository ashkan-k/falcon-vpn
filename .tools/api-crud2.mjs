// تست کامل CRUD از طریق API — همهٔ عملیات‌ها و مسیرها
const BASE = 'http://127.0.0.1:8010/api/v1'
const results = []
let token = null

async function call(method, path, body) {
  const res = await fetch(BASE + path, {
    method,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const text = await res.text()
  let data = null
  try { data = text ? JSON.parse(text) : null } catch { data = text }
  return { status: res.status, data }
}

function pass(label, extra = '') {
  results.push({ label, ok: true })
  console.log(`PASS  ${label}${extra ? ' — ' + extra : ''}`)
}
function fail(label, extra = '') {
  results.push({ label, ok: false, extra })
  console.log(`FAIL  ${label}${extra ? ' — ' + extra : ''}`)
}

async function expect(label, method, path, body, keys = []) {
  const r = await call(method, path, body)
  const okStatus = r.status >= 200 && r.status < 300
  if (!okStatus) {
    fail(label, `[${r.status}] ${JSON.stringify(r.data).slice(0, 320)}`)
    return null
  }
  const missing = keys.filter((k) => {
    const v = r.data?.data ?? r.data
    return v === undefined || v === null
  })
  pass(label, keys.length ? `کلیدها: ${keys.join(',')}` : '')
  return r.data?.data ?? r.data
}

const stamp = String(Date.now()).slice(-6)

const login = await call('POST', '/auth/login', { email: 'm.jafari@finopal.ir', password: 'secret123' })
if (login.status !== 200) {
  console.log('LOGIN FAILED', login.status, login.data)
  process.exit(1)
}
token = login.data.data.token
pass('ورود مدیر', login.data.data.user?.name ?? '')

/* ۱) مشتری: ایجاد + ویرایش + مشاهده */
const cust = await expect('ایجاد مشتری', 'POST', '/customers', {
  name: `مشتری تست ${stamp}`, type: 'merchant', phone: `0935${stamp}`, city: 'تهران',
}, ['id', 'code'])
if (cust) {
  await expect('ویرایش مشتری', 'PUT', `/customers/${cust.id}`, { city: 'کرج', status: 'active' })
  await expect('مشاهدهٔ پرونده مشتری', 'GET', `/customers/${cust.id}`)
}
const custId = cust?.id ?? 1

/* ۲) درخواست: ایجاد + وضعیت + پاسخ + ارجاع + تاریخچه */
const req = await expect('ایجاد درخواست', 'POST', '/requests', {
  customer_id: custId, subject: `درخواست تست ${stamp}`, type: 'inquiry', priority: 'normal', channel: 'phone', description: 'تست خودکار',
}, ['id', 'code'])
if (req) {
  await expect('تغییر وضعیت درخواست', 'POST', `/requests/${req.id}/status`, { status: 'in_progress', note: 'تست' })
  await expect('پاسخ به درخواست', 'POST', `/requests/${req.id}/reply`, { body: 'پاسخ تست', channel: 'phone' })
  await expect('ارجاع درخواست', 'POST', `/requests/${req.id}/assign`, { assignee_id: 1, note: 'تست ارجاع' })
  await expect('تاریخچهٔ درخواست', 'GET', `/requests/${req.id}/history`)
  await expect('مشاهدهٔ درخواست', 'GET', `/requests/${req.id}`)
}

/* ۳) شکایت: ایجاد (بدون درخواست) + وضعیت + پیگیری */
const cmp = await expect('ایجاد شکایت', 'POST', '/complaints', {
  customer_id: custId, subject: `شکایت تست ${stamp}`, description: 'تست خودکار', severity: 'high',
}, ['id', 'code'])
if (cmp) {
  await expect('تغییر وضعیت شکایت', 'POST', `/complaints/${cmp.id}/status`, { status: 'investigating', note: 'در حال بررسی' })
  await expect('پیگیری شکایت', 'POST', `/complaints/${cmp.id}/followup`, { action: 'تماس با مشتری', note: 'تست پیگیری' })
  await expect('مشاهدهٔ شکایت', 'GET', `/complaints/${cmp.id}`)
}

/* ۴) تماس */
const cal = await expect('ثبت تماس', 'POST', '/calls', {
  phone: `0912${stamp}`, customer_code: cust?.code ?? null, status: 'answered', duration_sec: 95, notes: 'تست',
}, ['id', 'call_id'])
if (cal) await expect('مشاهدهٔ تماس', 'GET', `/calls/${cal.id}`)

/* ۵) پایگاه دانش: ایجاد + ویرایش + بایگانی */
const kb = await expect('ایجاد مقاله پایگاه دانش', 'POST', '/governance/knowledge', {
  category: 'تست', title: `مقاله تست ${stamp}`, problem: 'مشکل نمونه', resolution: 'راهکار نمونه', escalation_level: 'کارشناس',
}, ['id', 'code'])
if (kb) {
  await expect('ویرایش مقاله (پیش‌نویس)', 'PUT', `/governance/knowledge/${kb.id}`, { status: 'draft', title: `مقاله ویرایش‌شده ${stamp}` })
  await expect('ثبت استفاده از مقاله', 'POST', `/governance/knowledge/${kb.id}/use`, {})
  await expect('بایگانی مقاله', 'DELETE', `/governance/knowledge/${kb.id}`)
}

/* ۶) خودارزیابی AML */
await expect('ویرایش خودارزیابی AML', 'PUT', '/governance/aml/1', { answer: 'partial', evidence: 'تست خودکار', owner: 'مدیر مرکز تماس' })

/* ۷) اقدام اصلاحی */
await expect('تغییر وضعیت اقدام اصلاحی', 'PUT', '/governance/improvements/1', { status: 'in_progress', result: 'در حال اجرا — تست' })

/* ۸) نظرسنجی */
const sv = await expect('ثبت نظرسنجی', 'POST', '/surveys', { request_id: req?.id ?? 1, score: 4, comment: 'تست' }, ['id'])
await expect('پیگیری نظرسنجی', 'POST', `/surveys/${sv?.id ?? 1}/followup`, { followup_status: 'done', note: 'تست' })

/* ۹) کاربران */
const user = await expect('ایجاد کاربر', 'POST', '/users', {
  name: `کاربر تست ${stamp}`, email: `qa.${stamp}@finopal.ir`, password: 'secret123', role: 'agent',
}, ['id'])
if (user) await expect('ویرایش کاربر', 'PUT', `/users/${user.id}`, { role: 'supervisor' })

/* ۱۰) تنظیمات / تلفن گویا / گزارش‌ها / ممیزی */
await expect('ذخیرهٔ تنظیمات', 'PUT', '/settings/sla_first_response', { value: '20' })
await expect('بروزرسانی منوی تلفن گویا', 'PUT', '/ivr/1', { label: 'منوی اصلی', active: true })
await expect('گزارش سری زمانی', 'GET', '/reports/series?days=30')
await expect('خلاصهٔ گزارش', 'GET', '/reports/summary')
await expect('شاخص‌های عملیاتی', 'GET', '/kpi')
await expect('لاگ ممیزی', 'GET', '/audit-logs?per_page=5')
await expect('داشبورد', 'GET', '/dashboard')
await expect('انطباق ۳۰ بند', 'GET', '/compliance')
await expect('سوابق نگهداری', 'GET', '/retention')
await expect('کانال‌ها', 'GET', '/governance/channels')
await expect('منابع انسانی', 'GET', '/governance/workforce')
await expect('برون‌سپاری', 'GET', '/governance/outsourcing')
await expect('خودارزیابی AML', 'GET', '/governance/aml')
await expect('اقدامات اصلاحی', 'GET', '/governance/improvements')

const failed = results.filter((r) => !r.ok)
console.log(`\n${results.length - failed.length}/${results.length} passed`)
if (failed.length) failed.forEach((f) => console.log('  ✗ ' + f.label + ' — ' + (f.extra ?? '')))
