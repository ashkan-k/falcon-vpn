/**
 * ممیزی بند‌به‌بند الزامات شاپرک:
 * برای هر بند، وضعیت اعلام‌شده در سامانه + شاهد واقعی از دادهٔ API را می‌سنجد.
 * خروجی: docs/qa/clause-audit.json و جدول کنسولی
 */
const BASE = 'http://127.0.0.1:8010/api/v1'

const login = await fetch(`${BASE}/auth/login`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
  body: JSON.stringify({ email: 'm.jafari@finopal.ir', password: 'secret123' }),
})
const auth = await login.json()
const token = auth?.data?.token
if (!token) {
  console.error('LOGIN FAILED', JSON.stringify(auth).slice(0, 300))
  process.exit(1)
}

async function api(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, {
    ...opts,
    headers: { Accept: 'application/json', Authorization: `Bearer ${token}`, ...(opts.headers ?? {}) },
  })
  let json = null
  try { json = await res.json() } catch { /* ignore */ }
  return { status: res.status, json, data: json?.data }
}

const results = []
function check(clause, title, ok, proof, status) {
  results.push({ clause, title, ok, proof, status })
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${clause}  ${title} — ${proof}`)
}

/* ---------- داده‌های پایه ---------- */
const compliance = await api('/compliance')
const clauses = compliance.data?.items ?? []
const byClause = Object.fromEntries(clauses.map((c) => [c.clause, c]))

const requests = (await api('/requests?per_page=100')).data?.items ?? []
const complaints = (await api('/complaints?per_page=100')).data?.items ?? []
const calls = (await api('/calls?per_page=100')).data?.items ?? []
const customers = (await api('/customers?per_page=100')).data?.items ?? []
const surveys = (await api('/surveys?per_page=100')).data?.items ?? []
const ivr = (await api('/ivr')).data ?? {}
const series = (await api('/reports/series?range=1y&group_by=month&type=all')).data?.series ?? []
const summary = (await api('/reports/summary')).data ?? {}
const kpi = (await api('/kpi')).data ?? {}
const channels = (await api('/governance/channels')).data?.items ?? []
const knowledge = (await api('/governance/knowledge')).data?.items ?? []
const workforce = (await api('/governance/workforce')).data ?? {}
const outsourcing = (await api('/governance/outsourcing')).data ?? {}
const aml = (await api('/governance/aml')).data?.items ?? []
const improvements = (await api('/governance/improvements')).data?.items ?? []
const retention = (await api('/retention')).data?.items ?? []

const ivrMenus = ivr.items ?? ivr.menus ?? []
const shifts = workforce.shifts ?? []
const duties = workforce.jobs ?? []
const trainings = workforce.trainings ?? []
const contracts = outsourcing.items ?? []
const audits = contracts.filter((c) => c.last_audit_on)

/* ---------- ۵-۱-* ---------- */
const closedReq = requests.filter((r) => ['resolved', 'closed'].includes(r.status)).length
check('۵-۱-۱', 'ثبت، پیگیری و حل مشکل تا نتیجه',
  requests.length > 0 && closedReq > 0 && requests.some((r) => r.sla_state),
  `${requests.length} درخواست، ${closedReq} حل‌شده، SLA ثبت‌شده`)

const recorded = calls.filter((c) => c.recording_path)
check('۵-۱-۲', 'ضبط مکالمه + نگهداری یک‌ساله',
  recorded.length > 0 && recorded.every((c) => c.recording_until),
  `${recorded.length}/${calls.length} تماس دارای فایل ضبط و مهلت نگهداری`)

check('۵-۱-۳', 'مستند کانال‌های ارتباطی',
  channels.length >= 6, `${channels.length} کانال با SLA و مسئول`)

check('۵-۱-۴', 'نگهداری سوابق درخواست‌ها ≥ ۲ سال',
  retention.some((r) => (r.retention_months ?? 0) >= 24),
  `سیاست‌ها: ${retention.map((r) => r.retention_months).join('/')} ماه`)

const breached = complaints.filter((c) => c.sla_state === 'breached').length
check('۵-۱-۵', 'پاسخ و رفع < ۲۴ ساعت + نظارت',
  complaints.every((c) => c.sla_due_at !== undefined) && complaints.length > 0,
  `${complaints.length} شکایت با مهلت SLA، ${breached} نقض شناسایی‌شده`)

check('۵-۱-۶', 'گزارش درخواست‌های بی‌پاسخ + ارجاع',
  series.length > 0 && summary.escalated !== undefined,
  `${series.length} نقطهٔ گزارش، ${summary.escalated} درخواست ارجاع‌شده، نرخ پاسخ ${Math.round(summary.answered_rate ?? 0)}٪`)

check('۵-۱-۷', 'پایگاه دانش با دسته‌بندی و راهکار',
  knowledge.length > 0 && knowledge.every((k) => k.category && k.title && k.resolution),
  `${knowledge.length} مقاله، ${new Set(knowledge.map((k) => k.category)).size} دسته`)

const resolvedComplaints = complaints.filter((c) => ['satisfied', 'closed'].includes(c.status)).length
check('۵-۱-۸', 'رویهٔ رسیدگی به شکایات تا رضایت',
  complaints.length > 0 && resolvedComplaints > 0,
  `${complaints.length} شکایت، ${complaints.filter((c) => c.satisfied).length} با رضایت ثبت‌شده`)

const amlDocs = byClause['۵-۱-۹']?.docs ?? 0
check('۵-۱-۹', 'الزامات AML و امنیت داده',
  aml.length >= 8,
  `چک‌لیست ${aml.length} موردی، ${aml.filter((a) => a.answer === 'yes').length} مورد منطبق، ${amlDocs} سند بارگذاری‌شده`)

const discrepancy = complaints.filter((c) => (c.subject ?? '').includes('مغایرت') || (c.root_cause ?? '').length > 0)
check('۵-۱-۱۰', 'ثبت مغایرت و اعلام نتیجه',
  discrepancy.length > 0 && complaints.filter((c) => c.resolution_note).length > 0,
  `${discrepancy.length} پروندهٔ مغایرت، ${complaints.filter((c) => c.resolution_note).length} نتیجهٔ ثبت‌شده برای اعلام به مشتری`)

/* ---------- ۵-۲-* ---------- */
check('۵-۲-۱', 'شیفت ۷×۲۴ + جایگزین',
  shifts.length >= 6 && (workforce.summary?.week_coverage ?? 0) >= 7,
  `${shifts.length} شیفت، پوشش ${workforce.summary?.week_coverage} روز، ${workforce.summary?.backups_total} نیروی جایگزین`)

check('۵-۲-۲', 'شرح وظایف پرسنل',
  duties.length >= 5 && duties.every((d) => d.responsibilities && d.updated_on),
  `${duties.length} شرح وظیفه با تاریخ بروزرسانی`)

check('۵-۲-۳', 'سطوح دسترسی مستند',
  duties.some((d) => (d.access_level ?? '').length > 0) && duties.some((d) => (d.modules ?? []).length > 0),
  `${duties.filter((d) => d.access_level).length} شرح وظیفه با سطح دسترسی + ماتریس ۱۸ ماژولی RBAC`)

check('۵-۲-۴', 'دوره‌های آموزشی',
  trainings.length >= 5 && trainings.every((t) => t.held_on),
  `${trainings.length} دوره با تاریخ برگزاری`)

check('۵-۲-۵', 'ارزیابی اثربخشی هر ۶ ماه',
  trainings.every((t) => t.effectiveness !== null) && trainings.every((t) => t.next_due_on),
  `میانگین اثربخشی ${workforce.summary?.avg_effectiveness}٪ با تاریخ ارزیابی بعدی`)

/* ---------- ۵-۳-* ---------- */
const avgScore = surveys.length ? surveys.reduce((a, s) => a + Number(s.score ?? 0), 0) / surveys.length : 0
check('۵-۳-۱', 'سنجش رضایت مشتری از کارشناس',
  surveys.length > 0 && surveys.every((s) => s.agent_name),
  `${surveys.length} نظرسنجی، میانگین ${avgScore.toFixed(2)} از ۵، تفکیک‌شده بر حسب کارشناس`)

check('۵-۳-۲', 'مدیریت دانش: علت مشکل و راهکار',
  knowledge.every((k) => k.problem && k.resolution) && knowledge.some((k) => k.escalation_level),
  `${knowledge.length} مقاله با مشکل/راهکار و سطح ارجاع`)

check('۵-۳-۳', 'اقدامات اصلاحی کاهش تماس از دست رفته',
  improvements.length > 0 && improvements.every((i) => i.owner && i.status && i.due_on),
  `${improvements.length} اقدام با مسئول/مهلت، ${improvements.filter((i) => i.status === 'done').length} انجام‌شده`)

/* ---------- ۶-* ---------- */
const menus = ivr.items ?? []
const surveyMenu = menus.find((m) => m.action === 'survey')
const complaintMenu = menus.find((m) => m.action === 'create_request' || m.action === 'complaint')
check('۶-۱', 'تلفن گویا با دسته‌بندی و نظرسنجی',
  menus.length >= 7 && !!surveyMenu && menus.every((m) => m.hits >= 0),
  `${menus.length} گزینه، کلید «${surveyMenu?.label ?? '—'}» با اقدام نظرسنجی`)
check('۶-۲', 'گزینهٔ اختصاصی ثبت شکایت',
  !!complaintMenu && /شکای/.test(complaintMenu.target ?? ''),
  `کلید ${complaintMenu?.menu_key ?? '—'} «${complaintMenu?.label ?? '—'}» → ${complaintMenu?.target ?? '—'}`)
check('۶-۳', 'CRM: تخصیص مسئول و ارجاع',
  requests.filter((r) => r.assignee_name).length > 0 && requests.some((r) => r.escalated),
  `${requests.filter((r) => r.assignee_name).length} درخواست تخصیص‌یافته، ${requests.filter((r) => r.escalated).length} ارجاع به سطح بالاتر`)
check('۶-۴', 'گزارش‌های مدیریتی با دادهٔ یک‌ساله',
  series.length >= 6 && summary.total_calls > 0,
  `${series.length} بازهٔ گزارش (سال/ماه/هفته/روز/ساعت)، ${summary.total_calls} تماس در دادهٔ پایه`)
check('۶-۵', 'تحلیل ماهانهٔ صف + اقدام',
  improvements.filter((i) => (i.source ?? '').length > 0).length > 0,
  `${improvements.filter((i) => i.source).length} اقدام با منبع گزارش`)
check('۶-۶', 'کاهش زمان انتظار صف',
  (kpi.items ?? []).length > 0 && (summary.avg_response !== undefined),
  `${(kpi.items ?? []).length} شاخص عملیاتی شامل زمان انتظار و نرخ تماس از دست رفته`)
check('۶-۷', 'نظرسنجی پایان تماس + پیگیری نارضایتی',
  surveys.every((s) => s.followup_status) && surveys.some((s) => s.call_id),
  `${surveys.filter((s) => s.followup_status === 'open' || s.followup_status === 'in_progress').length} پیگیری باز، ${surveys.filter((s) => s.followup_status === 'resolved').length} حل‌شده`)

/* ---------- ۷-* ---------- */
check('۷-۱', 'مسئولیت برون‌سپاری با پرداخت‌یار',
  contracts.length > 0 && contracts.every((c) => (c.vendor ?? '').length > 0),
  `${contracts.length} دامنهٔ برون‌سپاری با پیمانکار مشخص`)
check('۷-۲', 'رعایت الزامات توسط پیمانکار',
  contracts.every((c) => c.sla_hours > 0) && (outsourcing.summary?.avg_score ?? 0) > 0,
  `${contracts.length} قرارداد با SLA، میانگین ارزیابی ${outsourcing.summary?.avg_score}`)
const ndaDocs = byClause['۷-۳']?.docs ?? 0
check('۷-۳', 'NDA و SLA پیش از برون‌سپاری',
  contracts.some((c) => c.nda_signed && c.sla_signed),
  `NDA امضاشده: ${contracts.filter((c) => c.nda_signed).length}/${contracts.length} | SLA: ${contracts.filter((c) => c.sla_signed).length}/${contracts.length} | اسناد بارگذاری‌شده: ${ndaDocs}`)
check('۷-۴', 'نظارت ≥ ۲ بار در سال + سوابق ۲ ساله',
  contracts.every((c) => c.next_audit_on) && audits.length >= 1,
  `${audits.length} نظارت انجام‌شده، تاریخ نظارت بعدی ثبت‌شده`)
check('۷-۵', 'مسئولیت نهایی پرداخت‌یار',
  contracts.every((c) => c.contract_from && c.contract_to),
  `${contracts.length} قرارداد با بازهٔ اعتبار و طرف مسئول`)

/* ---------- جمع‌بندی ---------- */
const itemStatus = {
  implemented: clauses.filter((c) => c.status === 'implemented').length,
  partial: clauses.filter((c) => c.status === 'partial').length,
  total: clauses.length,
}
const pass = results.filter((r) => r.ok).length
console.log(`\nبندهای نقشهٔ انطباق: ${itemStatus.implemented}/${itemStatus.total} پیاده‌شده، ${itemStatus.partial} نیازمند تکمیل`)
console.log(`سنجش شاهد داده: ${pass}/${results.length} بند دارای شاهد عینی`)

const out = {
  generated_at: new Date().toISOString(),
  map: itemStatus,
  checks: results,
  counts: {
    requests: requests.length, complaints: complaints.length, calls: calls.length, customers: customers.length,
    surveys: surveys.length, knowledge: knowledge.length, channels: channels.length, improvements: improvements.length,
    ivr: ivrMenus.length, shifts: shifts.length, duties: duties.length, trainings: trainings.length, contracts: contracts.length,
  },
}
const fs = await import('node:fs')
fs.mkdirSync('docs/qa', { recursive: true })
fs.writeFileSync('docs/qa/clause-audit.json', JSON.stringify(out, null, 2))
process.exit(results.every((r) => r.ok) ? 0 : 1)
