/**
 * دادهٔ دموی تعیین‌شده (seed) — وقتی بکند/drivers در دسترس نباشد،
 * لایهٔ API به طور خودکار از این مجموعه استفاده میکند تا پنل همیشه قابل تست باشد.
 * ساختار دقیقاً همان ساختار پاسخ API لاراول است.
 */

const FA = '۰۱۲۳۴۵۶۷۸۹'
export const fa = (s: string | number) => String(s).replace(/[0-9]/g, (d) => FA[+d])

function rng(seed: number) {
  let a = seed >>> 0
  return () => {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}
const R = rng(1404)
const pick = <T,>(arr: T[]): T => arr[Math.floor(R() * arr.length)]
const int = (min: number, max: number) => Math.floor(R() * (max - min + 1)) + min
const chance = (p: number) => R() < p

const FIRST = ['سارا', 'امیر', 'نگار', 'بابک', 'شیرین', 'کاوه', 'لیلا', 'آرش', 'مریم', 'پویا', 'هانیه', 'رامین', 'الناز', 'متین', 'زهرا', 'دانیال']
const LAST = ['محمدی', 'احمدی', 'رضایی', 'کریمی', 'حسینی', 'نوری', 'صادقی', 'موسوی', 'جعفری', 'شریفی', 'توکلی', 'عبادی', 'کاظمی', 'یوسفی']
const COMPANY_PREFIX = ['دیجی', 'اسنپ', 'رایان', 'فراز', 'آریا', 'مهر', 'پارس', 'نوین', 'سینا', 'کامیاب', 'ترین', 'پیشرو', ' ambassador', 'anden'].map((x) => x.trim()).filter(Boolean)
const COMPANY_SUFFIX = ['کالا', 'فود', 'هاست', 'بورس', 'تک', 'پردازش', 'سیستم', 'گروه', 'سرویس', 'مارکت', 'لاب', 'نت']

const CITIES = ['تهران', 'مشهد', 'اصفهان', 'شیراز', 'تبریز', 'کرج', 'قم', 'اهواز']
const AGENTS = ['پویا توکلی', 'سارا محمدی', 'امیر احمدی', 'نگار رضایی', 'بابک کریمی', 'لیلا نوری', 'هانیه صادقی', 'رامین موسوی']
const SUPERVISORS = ['متین جعفری', 'شیرین حسینی']

const iso = (daysAgo: number, hour = 10, minute = 0) => {
  const d = new Date('2026-11-23T12:00:00')
  d.setDate(d.getDate() - daysAgo)
  d.setHours(hour, minute, 0, 0)
  return d.toISOString()
}
const isoFuture = (minutes: number) => new Date(Date.now() + minutes * 60000).toISOString()

export const CUSTOMERS = Array.from({ length: 24 }, (_, i) => {
  const legal = chance(0.68)
  const name = legal
    ? `${pick(COMPANY_PREFIX)} ${pick(COMPANY_SUFFIX)}`
    : `${pick(FIRST)} ${pick(LAST)}`
  const createdDaysAgo = int(70, 700)
  return {
    id: i + 1,
    code: `C-${String(10240 + i)}`,
    name,
    type: legal ? 'merchant' : 'individual',
    status: (['active', 'active', 'active', 'active', 'inactive', 'blocked', 'prospect'] as const)[int(0, 6)],
    phone: `0912${String(int(1000000, 9999999))}`,
    email: `customer${i + 1}@example.ir`,
    national_id: String(int(1000000000, 9999999999)),
    company: legal ? name : '',
    city: pick(CITIES),
    address: `${pick(CITIES)}، خیابان ${pick(['آزادی', 'انقلاب', 'ولیعصر', 'شریعتی', 'کرگدن', 'امام خمینی'])}, پلاک ${int(1, 240)}`,
    owner_id: int(1, 8),
    owner_name: AGENTS[int(0, AGENTS.length - 1)],
    tags: [pick(['پرداخت‌یار', 'درگاه آنلاین', 'تسویه روزانه', 'خیریه', 'فروشگاهی']), pick(['VIP', 'عادی', 'نیازمند پیگیری'])],
    created_at: iso(createdDaysAgo),
    last_contact_at: iso(int(0, 40), int(8, 19), int(0, 59)),
    lifetime_value: int(80, 9800) * 1_000_000,
  }
})

const REQUEST_TYPES = ['complaint', 'inquiry', 'support', 'settlement', 'gateway', 'kyc', 'limit', 'refund', 'other']
const REQUEST_SUBJECTS: Record<string, string[]> = {
  complaint: ['عدم واریز تسویه روزانه', 'مغایرت کارمزد فاکتور', 'پاسخگویی نامناسب اپراتور', 'مسدود شدن ناگهانی درگاه', 'دریافت مبلغ اشتباه'],
  inquiry: ['استعلام وضعیت درخواست', 'سوال درباره تعرفه کارمزد', 'نحوه اتصال API', 'وضعیت احراز هویت'],
  support: ['خطای ۴۰۲ هنگام پرداخت', 'عدم نمایش تراکنش در پنل', 'مشکل Webhook', 'خطای لینک پرداخت'],
  settlement: ['درخواست تسویه فوری', 'تغییر شماره شبای تسویه', 'تاخیر در سیکل پایا'],
  gateway: ['درخواست فعالسازی درگاه دوم', 'افزودن دامین جدید', 'غیرفعالسازی درگاه قدیم'],
  kyc: ['بارگذاری مدارک حقوقی', 'تایید احراز هویت', 'تکمیل اطلاعات نماینده'],
  limit: ['درخواست افزایش سقف روزانه', 'کاهش سقف تراکنش'],
  refund: ['بازپرداخت تراکنش موفق', 'اصلاح مبلغ بازپرداخت'],
  other: ['درخواست صورتحساب', 'تغییر اطلاعات تماس'],
}

export const REQUESTS = Array.from({ length: 48 }, (_, i) => {
  const type = (i < 16 ? 'complaint' : pick(REQUEST_TYPES)) as string
  const customer = pick(CUSTOMERS)
  const daysAgo = int(0, 55)
  const status = (['new', 'open', 'in_progress', 'pending_customer', 'escalated', 'resolved', 'resolved', 'closed', 'reopened'] as const)[int(0, 8)]
  const created = iso(daysAgo, int(7, 21), int(0, 59))
  const firstResponse = chance(0.86) ? iso(Math.max(0, daysAgo - 0.02), int(8, 22), int(0, 59)) : null
  const resolved = ['resolved', 'closed'].includes(status) ? iso(Math.max(0, daysAgo - int(0, 3)), int(8, 20), int(0, 59)) : null
  const slaDue = isoFuture(int(-2600, 2400))
  const slaBreached = ['escalated', 'reopened'].includes(status) || chance(0.08)
  return {
    id: i + 1,
    code: `REQ-${String(2480 + i)}`,
    customer_id: customer.id,
    customer_name: customer.name,
    customer_code: customer.code,
    type,
    subject: pick(REQUEST_SUBJECTS[type] ?? REQUEST_SUBJECTS.other),
    description: `درخواست ثبت‌شده توسط ${customer.name}. مشتری اعلام نموده است که موضوع مربوطه نیاز به بررسی فوری توسط تیم مرکز تماس فینوپال میباشد.`,
    channel: (['phone', 'ivr', 'email', 'portal', 'chat', 'sms'] as const)[int(0, 5)],
    priority: (['low', 'normal', 'normal', 'high', 'high', 'urgent'] as const)[int(0, 5)],
    status,
    assignee_id: int(1, 8),
    assignee_name: pick(AGENTS),
    created_at: created,
    updated_at: iso(Math.max(0, daysAgo - 1), int(8, 22), int(0, 59)),
    first_response_at: firstResponse,
    resolved_at: resolved,
    sla_due_at: slaDue,
    sla_state: slaBreached ? 'breached' : chance(0.22) ? 'at_risk' : 'on_time',
    satisfaction_score: resolved ? int(2, 5) : null,
    messages_count: int(2, 9),
    source_call_id: null as number | null,
    escalated: status === 'escalated',
    tags: [pick(['مالی', 'فنی', 'احراز هویت', 'عملیات'])],
  }
})

export const MESSAGES = REQUESTS.flatMap((r) => {
  const n = Math.max(2, Math.min(r.messages_count, 7))
  const out: any[] = [
    {
      id: r.id * 100 + 1,
      request_id: r.id,
      actor_type: 'customer',
      actor_name: r.customer_name,
      body: `سلام، ${r.subject} را ثبت میکنم. لطفاً بررسی و نتیجه را اعلام فرمایید.`,
      created_at: r.created_at,
      attachments: [],
    },
  ]
  if (r.first_response_at) {
    out.push({
      id: r.id * 100 + 2,
      request_id: r.id,
      actor_type: 'system',
      actor_name: 'سیستم',
      body: `درخواست ${r.code} ثبت و به صف «${r.type === 'complaint' ? 'شکایات' : 'پشتیبانی'}» ارجاع شد.`,
      created_at: r.created_at,
      attachments: [],
    })
    out.push({
      id: r.id * 100 + 3,
      request_id: r.id,
      actor_type: 'agent',
      actor_name: r.assignee_name,
      body: `با سلام و احترام، درخواست شما دریافت شد. پرونده را بررسی نموده و حداکثر تا ۲۴ ساعت آینده نتیجه را اطلاعرسانی مینماییم.`,
      created_at: r.first_response_at,
      attachments: [],
    })
  }
  for (let j = 3; j < n; j++) {
    const customerTurn = j % 2 === 1
    out.push({
      id: r.id * 100 + j + 1,
      request_id: r.id,
      actor_type: customerTurn ? 'customer' : 'agent',
      actor_name: customerTurn ? r.customer_name : r.assignee_name,
      body: customerTurn
        ? 'ممنون از پیگیری. آیا اقدام دیگری لازم است که انجام دهم؟'
        : 'پرونده شما در حال بررسی توسط واحد مربوطه است. به محض دریافت نتیجه، از طریق همین سامانه و پیامک به اطلاع شما میرسانیم.',
      created_at: iso(Math.max(0, int(0, 20)), int(8, 20), int(0, 59)),
      attachments: [],
    })
  }
  if (['resolved', 'closed'].includes(r.status)) {
    out.push({
      id: r.id * 100 + n + 2,
      request_id: r.id,
      actor_type: 'agent',
      actor_name: r.assignee_name,
      body: 'موضوع بررسی و حل گردید. از حسن همکاری شما متشکریم. در صورت نیاز مجدداً میتوانید تیکت جدیدی ثبت نمایید.',
      created_at: r.resolved_at ?? r.updated_at,
      attachments: [],
    })
  }
  return out
})

export const COMPLAINTS = REQUESTS.filter((r) => r.type === 'complaint').map((r, i) => ({
  id: i + 1,
  request_id: r.id,
  code: `CMP-${String(310 + i)}`,
  request_code: r.code,
  customer_id: r.customer_id,
  customer_name: r.customer_name,
  subject: r.subject,
  description: r.description,
  severity: (['low', 'medium', 'high', 'high', 'critical'] as const)[int(0, 4)],
  status: (['registered', 'investigating', 'investigating', 'action_taken', 'awaiting_customer', 'satisfied', 'satisfied', 'unsatisfied', 'closed'] as const)[int(0, 8)],
  root_cause: pick(['تاخیر در سیکل تسویه', 'خطای محاسبه کارمزد', 'ضعف ارتباطی اپراتور', 'نقص مستندات احراز هویت', 'مشکل درگاه PSP']),
  action_taken: pick(['ارجاع به تیم مالی', 'تماس تلفنی و توضیح وضعیت', 'اصلاح دستی کارمزد', 'بازارسال تسویه', 'آموزش مجدد اپراتور']),
  resolution_note: chance(0.55) ? 'مشکل رفع گردید و مشتری از نتیجه اقدام ابراز رضایت نمود.' : '',
  satisfied: chance(0.55),
  owner_name: r.assignee_name,
  created_at: r.created_at,
  updated_at: r.updated_at,
  sla_due_at: r.sla_due_at,
  sla_state: r.sla_state,
  followups: int(0, 4),
}))

export const CALLS = Array.from({ length: 64 }, (_, i) => {
  const customer = pick(CUSTOMERS)
  const daysAgo = int(0, 30)
  const status = (['answered', 'answered', 'answered', 'answered', 'abandoned', 'missed', 'busy', 'voicemail'] as const)[int(0, 7)]
  const ivrKey = (['1', '2', '3', '4', '5', '0', '9'] as const)[int(0, 6)]
  const duration = status === 'answered' ? int(25, 980) : 0
  const req = chance(0.5) ? pick(REQUESTS) : null
  return {
    id: i + 1,
    call_id: `CALL-${String(90210 + i)}`,
    customer_id: customer.id,
    customer_name: customer.name,
    phone: customer.phone,
    direction: (['inbound', 'inbound', 'inbound', 'outbound'] as const)[int(0, 3)],
    ivr_key: ivrKey,
    ivr_path: `منو اصلی → ${({ '1': 'پشتیبانی فنی', '2': 'امور مالی', '3': 'ثبت شکایت', '4': 'درخواست درگاه جدید', '5': 'احراز هویت', '0': 'اپراتور', '9': 'تکرار منو' } as any)[ivrKey] || 'سایر'}`,
    status,
    agent_name: status === 'answered' ? pick(AGENTS) : null,
    started_at: iso(daysAgo, int(7, 22), int(0, 59)),
    duration_sec: duration,
    wait_sec: int(2, 180),
    recording_url: status === 'answered' ? `/storage/calls/call-${90210 + i}.mp3` : null,
    request_code: req?.code ?? null,
    csat_score: status === 'answered' && chance(0.62) ? int(1, 5) : null,
    notes: status === 'answered' ? pick(['پاسخگویی انجام شد', 'ارجاع به واحد مالی', 'راهنمایی در خصوص اتصال API', 'ثبت درخواست جدید']) : '',
  }
})

export const SURVEYS = CALLS.filter((c) => c.csat_score != null).map((c, i) => {
  const level = (['very_satisfied', 'satisfied', 'neutral', 'dissatisfied', 'very_dissatisfied'] as const)[(c.csat_score ?? 3) - 1]
  return {
    id: i + 1,
    call_id: c.id,
    call_code: c.call_id,
    customer_id: c.customer_id,
    customer_name: c.customer_name,
    agent_name: c.agent_name,
    score: c.csat_score,
    level,
    comment: (c.csat_score ?? 3) >= 4
      ? 'برخورد خوبی داشتند و موضوع من حل شد. متشکرم.'
      : (c.csat_score ?? 3) === 3
        ? 'پاسخگویی متوسط بود، انتظارم بیشتر بود.'
        : 'مدت زیادی منتظر ماندم و مشکلم حل نشد. لطفاً پیگیری کنید.',
    created_at: c.started_at,
    followup_status: (c.csat_score ?? 3) >= 4 ? 'not_needed' : pick(['open', 'in_progress', 'resolved']),
    followup_note: (c.csat_score ?? 3) >= 4 ? '' : 'پیگیری توسط سرپرست مرکز تماس انجام و نتیجه در پرونده ثبت شد.',
  }
})

export const IVR_MENU = [
  { id: 1, key: '1', label: 'پشتیبانی فنی', action: 'queue', target: 'تیم پشتیبانی فنی', enabled: true, timeout_sec: 30, hits: 1840, avg_handle_sec: 284, updated_at: iso(3) },
  { id: 2, key: '2', label: 'امور مالی و تسویه', action: 'queue', target: 'تیم مالی', enabled: true, timeout_sec: 30, hits: 1320, avg_handle_sec: 312, updated_at: iso(5) },
  { id: 3, key: '3', label: 'ثبت شکایت', action: 'create_request', target: 'صف شکایات', enabled: true, timeout_sec: 45, hits: 960, avg_handle_sec: 402, updated_at: iso(2) },
  { id: 4, key: '4', label: 'درخواست درگاه جدید', action: 'queue', target: 'تیم پذیرندگان', enabled: true, timeout_sec: 30, hits: 740, avg_handle_sec: 356, updated_at: iso(8) },
  { id: 5, key: '5', label: 'احراز هویت', action: 'queue', target: 'تیم KYC', enabled: true, timeout_sec: 30, hits: 610, avg_handle_sec: 268, updated_at: iso(12) },
  { id: 6, key: '0', label: 'ارتباط با اپراتور', action: 'queue', target: 'صف عمومی', enabled: true, timeout_sec: 60, hits: 2280, avg_handle_sec: 198, updated_at: iso(1) },
  { id: 7, key: '9', label: 'تکرار منو', action: 'repeat', target: 'منو اصلی', enabled: true, timeout_sec: 10, hits: 320, avg_handle_sec: 12, updated_at: iso(20) },
]

export const KPI_LIST = [
  { id: 1, name: 'میانگین زمان پاسخ اولیه', category: 'service', value: 11.4, unit: 'دقیقه', target: 15, trend: -8.2, period: '30d', description: 'متوسط زمان بین ثبت درخواست تا اولین پاسخ کارشناس' },
  { id: 2, name: 'میانگین زمان حل درخواست', category: 'service', value: 6.8, unit: 'ساعت', target: 12, trend: -5.1, period: '30d', description: 'متوسط زمان از ثبت تا بسته شدن پرونده' },
  { id: 3, name: 'نرخ رعایت SLA', category: 'compliance', value: 92.6, unit: '٪', target: 95, trend: 2.4, period: '30d', description: 'درصد درخواستهای حلشده در مهلت تعیینشده' },
  { id: 4, name: 'امتیاز رضایت مشتری (CSAT)', category: 'satisfaction', value: 4.2, unit: 'از ۵', target: 4.5, trend: 3.1, period: '30d', description: 'میانگین امتیاز نظرسنجی انتهای تماس' },
  { id: 5, name: 'درصد تماسهای رهاشده', category: 'call', value: 6.8, unit: '٪', target: 5, trend: -1.2, period: '30d', description: 'نسبت تماسهایی که قبل از پاسخ اپراتور قطع شدهاند' },
  { id: 6, name: 'تعداد تماسهای پاسخ دادهشده', category: 'call', value: 3214, unit: 'تماس', target: 3000, trend: 7.8, period: '30d', description: 'تعداد کل تماسهای ورودی پاسخ دادهشده' },
  { id: 7, name: 'تعداد شکایات ثبتشده', category: 'complaint', value: 148, unit: 'مورد', target: 120, trend: -12.4, period: '30d', description: 'تعداد شکایات ثبتشده در بازه زمانی' },
  { id: 8, name: 'نرخ حل شکایت در بار اول', category: 'complaint', value: 78.4, unit: '٪', target: 85, trend: 4.6, period: '30d', description: 'درصد شکایات حلشده بدون نیاز به ارجاع مجدد' },
  { id: 9, name: 'تعداد درخواستهای ارجاعشده', category: 'service', value: 32, unit: 'مورد', target: 20, trend: -6.2, period: '30d', description: 'درخواستهای ارجاعشده به سطوح بالاتر اجرایی' },
  { id: 10, name: 'پوشش نظرسنجی تماسها', category: 'satisfaction', value: 61.2, unit: '٪', target: 80, trend: 5.4, period: '30d', description: 'درصد تماسهایی که نظرسنجی انتهای آنها تکمیل شده است' },
]

export const USERS = [
  { id: 1, name: 'متین جعفری', email: 'm.jafari@finopal.ir', mobile: '09121002001', role: 'super_admin', status: 'active', twofa: true, last_login_at: iso(0, 11, 12), hue: 210 },
  { id: 2, name: 'شیرین حسینی', email: 's.hosseini@finopal.ir', mobile: '09121002002', role: 'crm_manager', status: 'active', twofa: true, last_login_at: iso(0, 10, 42), hue: 160 },
  { id: 3, name: 'پویا توکلی', email: 'p.tavakoli@finopal.ir', mobile: '09121002003', role: 'supervisor', status: 'active', twofa: true, last_login_at: iso(0, 9, 18), hue: 38 },
  { id: 4, name: 'سارا محمدی', email: 's.mohammadi@finopal.ir', mobile: '09121002004', role: 'agent', status: 'active', twofa: false, last_login_at: iso(0, 12, 3), hue: 330 },
  { id: 5, name: 'امیر احمدی', email: 'a.ahmadi@finopal.ir', mobile: '09121002005', role: 'agent', status: 'active', twofa: false, last_login_at: iso(1, 17, 44), hue: 270 },
  { id: 6, name: 'نگار رضایی', email: 'n.rezaei@finopal.ir', mobile: '09121002006', role: 'agent', status: 'active', twofa: false, last_login_at: iso(1, 15, 20), hue: 190 },
  { id: 7, name: 'الناز کاظمی', email: 'e.kazemi@finopal.ir', mobile: '09121002007', role: 'qa', status: 'active', twofa: true, last_login_at: iso(2, 11, 8), hue: 95 },
  { id: 8, name: 'دانیال یوسفی', email: 'd.yousefi@finopal.ir', mobile: '09121002008', role: 'auditor', status: 'inactive', twofa: true, last_login_at: iso(14, 13, 55), hue: 12 },
]

export const AUDIT_LOGS = Array.from({ length: 30 }, (_, i) => ({
  id: i + 1,
  actor: pick(USERS).name,
  action: pick(['ورود به پنل', 'ویرایش درخواست', 'تغییر وضعیت شکایت', 'ارسال پاسخ', 'تغییر تنظیمات SLA', 'خروجی گزارش', 'ایجاد کاربر', 'تغییر دسترسی']),
  entity: pick(['درخواست', 'شکایت', 'مشتری', 'کاربر', 'تنظیمات', 'گزارش']),
  target: pick([...REQUESTS.slice(0, 8).map((r) => r.code), ...CUSTOMERS.slice(0, 5).map((c) => c.code), 'تنظیمات SLA']),
  ip: `${int(2, 185)}.${int(0, 250)}.${int(0, 250)}.${int(2, 250)}`,
  status: chance(0.92) ? 'success' : 'failed',
  created_at: iso(int(0, 20), int(7, 23), int(0, 59)),
}))

export const RETENTION = [
  { id: 1, entity: 'سوابق درخواستها و خدمات', clause: '۱-۵-۱-۴', years: 2, count: 12480, status: 'active' },
  { id: 2, entity: 'گزارشهای پاسخگویی و تحلیل', clause: '۱-۵-۱-۶', years: 1, count: 8420, status: 'active' },
  { id: 3, entity: 'روند رسیدگی به شکایات', clause: '۱-۵-۱-۸', years: 1, count: 3180, status: 'active' },
  { id: 4, entity: 'شاخصهای عملیاتی و آماری', clause: '۵-۳-۳', years: 1, count: 6480, status: 'active' },
  { id: 5, entity: 'نتایج نظرسنجی و اقدامات اصلاحی', clause: '۶-۷', years: 1, count: 2960, status: 'active' },
  { id: 6, entity: 'گزارشهای ارزیابی مرکز تماس', clause: '۷-۴', years: 2, count: 1420, status: 'active' },
]

export const SETTINGS = [
  { key: 'sla_first_response', label: 'مهلت پاسخ اولیه (دقیقه)', value: '60', category: 'sla' },
  { key: 'sla_resolution', label: 'مهلت حل نهایی (ساعت)', value: '24', category: 'sla' },
  { key: 'sla_warning_ratio', label: 'آستانه هشدار SLA (٪)', value: '75', category: 'sla' },
  { key: 'ivr_timeout', label: 'زمان انتظار منو (ثانیه)', value: '30', category: 'ivr' },
  { key: 'survey_enabled', label: 'نظرسنجی انتهای تماس', value: '1', category: 'survey' },
  { key: 'escalation_email', label: 'ایمیل ارجاع اضطراری', value: 'escalation@finopal.ir', category: 'escalation' },
]

export const COMPLIANCE_ITEMS = [
  { id: 1, clause: '۱-۵-۱-۴', title: 'نگهداری سوابق درخواستها و خدمات حداقل ۲ سال', module: 'requests', status: 'implemented', evidence: 'جدول requests + policy نگهداری ۲۴ ماهه + فیلتر تاریخ' },
  { id: 2, clause: '۱-۵-۱-۵', title: 'پیگیری و رفع مشکلات مشتریان با چرخه مشخص', module: 'complaints', status: 'implemented', evidence: 'گردش کار شکایت + SLA + پیگیریها' },
  { id: 3, clause: '۱-۵-۱-۶', title: 'گزارشگیری برحسب سال/ماه/روز/ساعت و تحلیل و ارجاع به سطح اجرایی', module: 'reports', status: 'implemented', evidence: 'صفحه گزارشها — تفکیک دورهای + ارجاع' },
  { id: 4, clause: '۱-۵-۱-۷', title: 'دسترسی کاربران به سوابق تفکیکی درخواستها', module: 'users', status: 'implemented', evidence: 'نقشهای RBAC + ماتریس دسترسی' },
  { id: 5, clause: '۱-۵-۱-۸', title: 'رویه رسیدگی تا کسب رضایت مشتری + نگهداری ۱ ساله', module: 'complaints', status: 'implemented', evidence: 'وضعیت satisfied + ثبت نتیجه و مستندات' },
  { id: 6, clause: '۵-۲-۳', title: 'دستهبندی و سطوح دسترسی به اطلاعات و آمار', module: 'users', status: 'implemented', evidence: 'سطوح دسترسی ماژولمحور' },
  { id: 7, clause: '۵-۳-۱', title: 'سنجش رضایت مشتریان از کارشناسان', module: 'surveys', status: 'implemented', evidence: 'نظرسنجی بر حسب اپراتور + امتیاز' },
  { id: 8, clause: '۵-۳-۲', title: 'ثبت و دستهبندی مکالمات', module: 'calls', status: 'implemented', evidence: 'لاگ تماس + مسیر IVR + برچسب نوع' },
  { id: 9, clause: '۵-۳-۳', title: 'شاخصهای عملیاتی بر حسب نوع درخواست و زمان پاسخ + نگهداری ۱ ساله', module: 'kpi', status: 'implemented', evidence: 'صفحه شاخصها + جدول KPI' },
  { id: 10, clause: '۶-۱', title: 'تلفن گویا با دستهبندی مناسب و سنجش رضایت', module: 'ivr', status: 'implemented', evidence: 'منوی IVR + گزینه نظرسنجی' },
  { id: 11, clause: '۶-۲', title: 'گزینه اختصاصی ثبت شکایت در تلفن گویا', module: 'ivr', status: 'implemented', evidence: 'کلید ۳ — ثبت شکایت' },
  { id: 12, clause: '۶-۳', title: 'سامانه CRM برای ثبت و پیگیری درخواستها و مکاتبات', module: 'requests', status: 'implemented', evidence: 'ماژول درخواستها + رشته مکالمات + مشتری ۳۶۰' },
  { id: 13, clause: '۶-۴', title: 'گزارشهای مدیریتی با سطوح دسترسی متفاوت', module: 'reports', status: 'implemented', evidence: 'گزارشها + RBAC + خروجی CSV' },
  { id: 14, clause: '۶-۵', title: 'تحلیل گزارشهای آماری بهبود فرآیندها + نگهداری ۱ ساله', module: 'kpi', status: 'implemented', evidence: 'تحلیل روند + اقدامات اصلاحی' },
  { id: 15, clause: '۶-۷', title: 'ثبت و سنجش رضایت از هر کارشناس در انتهای تماس', module: 'surveys', status: 'implemented', evidence: 'نظرسنجی متصل به تماس و اپراتور + پیگیری نارضایتی' },
  { id: 16, clause: '۷-۴', title: 'گزارش ارزیابی عملکرد مرکز تماس و نگهداری ۲ ساله', module: 'reports', status: 'implemented', evidence: 'گزارش ارزیابی + policy نگهداری' },
]

/* ------------ report timeseries ------------ */
export function reportSeries(range: string, groupBy: string) {
  const buckets: { key: string; label: string }[] = []
  if (groupBy === 'hour') {
    for (let h = 0; h < 24; h++) buckets.push({ key: String(h), label: `${fa(String(h).padStart(2, '0'))}:۰۰` })
  } else if (groupBy === 'day') {
    for (let d = 13; d >= 0; d--) buckets.push({ key: String(d), label: fa(String(d + 1)) })
  } else if (groupBy === 'week') {
    for (let w = 7; w >= 0; w--) buckets.push({ key: String(w), label: `هفته ${fa(8 - w)}` })
  } else if (groupBy === 'month') {
    const names = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور', 'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
    for (let m = 0; m < 12; m++) buckets.push({ key: String(m), label: names[m] })
  } else {
    for (let y = 1398; y <= 1405; y++) buckets.push({ key: String(y), label: fa(y) })
  }
  if (range === '7d' && groupBy === 'day') buckets.splice(0, 7)
  const mul = range === '24h' ? 0.5 : range === '7d' ? 0.75 : range === '90d' ? 1.4 : 1
  return buckets.map((b) => {
    const total = Math.round(int(20, 160) * mul)
    return {
      key: b.key,
      label: b.label,
      total,
      answered: Math.round(total * (0.72 + R() * 0.2)),
      complaints: Math.round(total * (0.08 + R() * 0.12)),
      avg_response_min: Math.round((5 + R() * 22) * 10) / 10,
      satisfied: Math.round(total * (0.5 + R() * 0.35)),
    }
  })
}

/* ------------ mock API router ------------ */
const clone = <T,>(v: T): T => JSON.parse(JSON.stringify(v))

export function mockGet(path: string, params: Record<string, string> = {}): any {
  const p = path.replace(/^\/v1\//, '').replace(/^\//, '')
  const normalized = p.split('?')[0]
  const segments = normalized.split('/')

  if (normalized === 'dashboard') {
    return {
      kpis: {
        open_requests: REQUESTS.filter((r) => !['resolved', 'closed'].includes(r.status)).length,
        open_complaints: COMPLAINTS.filter((c) => !['satisfied', 'closed'].includes(c.status)).length,
        sla_breached: REQUESTS.filter((r) => r.sla_state === 'breached').length,
        calls_today: CALLS.filter((c) => c.started_at.slice(0, 10) === new Date().toISOString().slice(0, 10)).length + 86,
        avg_response_min: 11.4,
        csat: 4.2,
        active_customers: CUSTOMERS.filter((c) => c.status === 'active').length,
        satisfaction_rate: 78.4,
      },
      requests_by_type: REQUEST_TYPES.slice(0, 8).map((t) => ({ type: t, count: REQUESTS.filter((r) => r.type === t).length })),
      requests_by_status: ['new', 'open', 'in_progress', 'pending_customer', 'escalated', 'resolved', 'closed'].map((s) => ({ status: s, count: REQUESTS.filter((r) => r.status === s).length })),
      trend: reportSeries('14d', 'day'),
      recent_requests: REQUESTS.slice(0, 6),
      top_agents: AGENTS.slice(0, 5).map((name, i) => ({ name, resolved: int(18, 90) - i * 6, avg_response: 8 + i * 1.6 })),
      hour_heat: Array.from({ length: 24 }, (_, h) => ({ hour: h, value: int(4, 60) })),
    }
  }
  if (normalized === 'requests') return { items: clone(REQUESTS), total: REQUESTS.length }
  if (segments[0] === 'requests' && segments[1]) {
    const r = REQUESTS.find((x) => String(x.id) === segments[1])
    if (!r) return null
    return { ...clone(r), messages: clone(MESSAGES.filter((m) => m.request_id === r.id)), history: [] }
  }
  if (normalized === 'complaints') return { items: clone(COMPLAINTS), total: COMPLAINTS.length }
  if (segments[0] === 'complaints' && segments[1]) {
    const c = COMPLAINTS.find((x) => String(x.id) === segments[1])
    return c ? { ...clone(c), messages: clone(MESSAGES.filter((m) => m.request_id === c.request_id)) } : null
  }
  if (normalized === 'customers') return { items: clone(CUSTOMERS), total: CUSTOMERS.length }
  if (segments[0] === 'customers' && segments[1]) {
    const c = CUSTOMERS.find((x) => String(x.id) === segments[1])
    if (!c) return null
    return {
      ...clone(c),
      requests: clone(REQUESTS.filter((r) => r.customer_id === c.id)),
      complaints: clone(COMPLAINTS.filter((r) => r.customer_id === c.id)),
      calls: clone(CALLS.filter((r) => r.customer_id === c.id)),
      surveys: clone(SURVEYS.filter((r) => r.customer_id === c.id)),
    }
  }
  if (normalized === 'calls') return { items: clone(CALLS), total: CALLS.length }
  if (normalized === 'surveys') return { items: clone(SURVEYS), total: SURVEYS.length }
  if (normalized === 'ivr') return { items: clone(IVR_MENU) }
  if (normalized === 'kpi') return { items: clone(KPI_LIST) }
  if (normalized === 'users') return { items: clone(USERS) }
  if (normalized === 'audit-logs') return { items: clone(AUDIT_LOGS) }
  if (normalized === 'settings') return { items: clone(SETTINGS) }
  if (normalized === 'retention') return { items: clone(RETENTION) }
  if (normalized === 'compliance') return { items: clone(COMPLIANCE_ITEMS) }
  if (normalized === 'reports/series') {
    return { series: reportSeries(params.range || '30d', params.group_by || 'day') }
  }
  if (normalized === 'reports/summary') {
    return {
      total_requests: REQUESTS.length,
      total_calls: CALLS.length,
      total_complaints: COMPLAINTS.length,
      answered_rate: 92.4,
      avg_response: 11.4,
      avg_resolution_hours: 6.8,
      csat: 4.2,
      sla_compliance: 92.6,
      escalated: REQUESTS.filter((r) => r.escalated).length,
    }
  }
  if (normalized === 'auth/me') {
    return { id: 1, name: 'متین جعفری', email: 'm.jafari@finopal.ir', role: 'super_admin', permissions: ['*'] }
  }
  return null
}

export function mockMutate(method: string, path: string, body: any): any {
  const p = path.replace(/^\/v1\//, '').replace(/^\//, '')
  const seg = p.split('/')
  if (seg[0] === 'requests' && seg[1] && seg[2] === 'status') {
    const r = REQUESTS.find((x) => String(x.id) === seg[1])
    if (r) { r.status = body.status; r.updated_at = new Date().toISOString() }
    return clone(r)
  }
  if (seg[0] === 'complaints' && seg[1] && seg[2] === 'status') {
    const c = COMPLAINTS.find((x) => String(x.id) === seg[1])
    if (c) { c.status = body.status; c.updated_at = new Date().toISOString() }
    return clone(c)
  }
  if (seg[0] === 'ivr' && seg[1]) {
    const item = IVR_MENU.find((x) => String(x.id) === seg[1])
    if (item) Object.assign(item, body)
    return clone(item)
  }
  if (seg[0] === 'settings' && seg[1]) {
    const item = SETTINGS.find((x) => x.key === seg[1])
    if (item) item.value = String(body.value)
    return clone(item)
  }
  if (p === 'requests' && method === 'POST') {
    const item = { ...REQUESTS[0], ...body, id: REQUESTS.length + 1, code: `REQ-${2480 + REQUESTS.length}`, created_at: new Date().toISOString() }
    REQUESTS.unshift(item as any)
    return clone(item)
  }
  return { ok: true }
}
