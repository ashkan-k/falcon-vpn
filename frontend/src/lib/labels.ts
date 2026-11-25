const FA = '۰۱۲۳۴۵۶۷۸۹'

/** ارقام لاتین → فارسی */
export const fa = (s: string | number) =>
  String(s)
    .replace(/[0-9]/g, (d) => FA[+d])
    .replace(/,/g, '٬')
    .replace(/\./g, '٫')

/** ارقام فارسی/عربی → لاتین (برای ورودی فرم) */
export const toLatinDigits = (s: string) =>
  s
    .replace(/[۰-۹]/g, (d) => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(d)))
    .replace(/[٠-٩]/g, (d) => String('٠١٢٣٤٥٦٧٨٩'.indexOf(d)))

/** ۱۲۳۴۵۶۷ → ۱۲۳٬۴۵۶ */
export const faNum = (n: number | null | undefined, digits = 0) => {
  if (n == null || isNaN(n)) return '۰'
  return fa(n.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits }))
}

/** مبلغ ریالی → تومان با جداکننده */
export const toman = (rial: number | null | undefined) => {
  if (rial == null || isNaN(rial)) return '۰'
  return faNum(Math.round(rial / 10))
}

export const tomanShort = (rial: number | null | undefined) => {
  const t = (rial ?? 0) / 10
  if (t >= 1_000_000_000) return `${fa((t / 1_000_000_000).toFixed(1))} میلیارد`
  if (t >= 1_000_000) return `${fa((t / 1_000_000).toFixed(1))} میلیون`
  if (t >= 1_000) return `${fa((t / 1_000).toFixed(0))} هزار`
  return fa(Math.round(t))
}

export const percent = (v: number | null | undefined, digits = 1) =>
  `${fa((v ?? 0).toFixed(digits))}٪`

/* ================= برچسب‌های دامنه ================= */

export type LabelMap = Record<string, string>

/**
 * برچسب فارسی یک مقدار شمارشی.
 * اگر مقدار در نقشه نبود، متن فارسی همان مقدار برگردانده می‌شود؛
 * اما مقدار لاتین خام هرگز نمایش داده نمی‌شود (طبق قاعدهٔ «همیشه معادل فارسی»).
 */
export const labelOf = (map: LabelMap, key: string | null | undefined) => {
  if (!key) return '—'
  const hit = map[key]
  if (hit) return hit
  // متن فارسی/غیرلاتین را همان‌طور نشان بده؛ مقدار لاتین ناشناخته را پنهان کن
  return /[\u0600-\u06FF]/.test(key) ? key : '—'
}

/* --- نقش‌ها --- */
export const ROLE_LABELS: LabelMap = {
  super_admin: 'مدیر ارشد',
  crm_manager: 'مدیر ارتباط با مشتریان',
  supervisor: 'سرپرست مرکز تماس',
  agent: 'کارشناس مرکز تماس',
  qa: 'کارشناس تضمین کیفیت',
  auditor: 'حسابرس',
}

/* --- کانال ارتباطی --- */
export const CHANNEL_LABELS: LabelMap = {
  phone: 'تلفن',
  ivr: 'تلفن گویا',
  email: 'ایمیل',
  sms: 'پیامک',
  chat: 'چت آنلاین',
  portal: 'پنل مشتری',
  social: 'شبکه اجتماعی',
  in_person: 'حضوری',
}

/* --- نوع درخواست --- */
export const REQUEST_TYPE_LABELS: LabelMap = {
  complaint: 'شکایت',
  inquiry: 'پرسش',
  support: 'پشتیبانی فنی',
  settlement: 'تسویه و مالی',
  gateway: 'درگاه پرداخت',
  kyc: 'احراز هویت',
  limit: 'سقف تراکنش',
  refund: 'بازپرداخت',
  other: 'سایر',
}

/* --- وضعیت درخواست --- */
export const REQUEST_STATUS_LABELS: LabelMap = {
  new: 'جدید',
  open: 'باز',
  in_progress: 'در حال بررسی',
  pending_customer: 'منتظر مشتری',
  escalated: 'ارجاع به سطح بالاتر',
  resolved: 'حل‌شده',
  closed: 'بسته‌شده',
  reopened: 'بازگشایی‌شده',
  cancelled: 'لغو‌شده',
}

export const REQUEST_STATUS_TONE: LabelMap = {
  new: 'info',
  open: 'prime',
  in_progress: 'warn',
  pending_customer: 'mut',
  escalated: 'dan',
  resolved: 'ok',
  closed: 'mut',
  reopened: 'dan',
  cancelled: 'mut',
}

/* --- اولویت --- */
export const PRIORITY_LABELS: LabelMap = {
  low: 'کم',
  normal: 'عادی',
  high: 'بالا',
  urgent: 'اضطرار‌ی',
}

export const PRIORITY_TONE: LabelMap = {
  low: 'mut',
  normal: 'info',
  high: 'warn',
  urgent: 'dan',
}

/* --- شدت شکایت (متمایز از اولویت) --- */
/** اقدام‌های منوی تلفن گویا — بند ۶-۱ و ۶-۲ */
export const IVR_ACTION_LABELS: Record<string, string> = {
  queue: 'انتقال به صف کارشناس',
  create_request: 'ایجاد درخواست/شکایت',
  complaint: 'ثبت شکایت',
  survey: 'نظرسنجی رضایت',
  repeat: 'تکرار منو',
  voicemail: 'صندوق پیام صوتی',
  play: 'پخش پیام صوتی',
  operator: 'اتصال به اپراتور',
}
export const IVR_ACTION_TONE: Record<string, string> = {
  queue: 'info',
  create_request: 'warn',
  complaint: 'dan',
  survey: 'ok',
  repeat: 'mut',
  voicemail: 'info',
  play: 'mut',
  operator: 'prime',
}

export const SEVERITY_LABELS: LabelMap = {
  low: 'کم',
  medium: 'متوسط',
  high: 'بالا',
  critical: 'بحرانی',
}

export const SEVERITY_TONE: LabelMap = {
  low: 'mut',
  medium: 'info',
  high: 'warn',
  critical: 'dan',
}

/* --- وضعیت قرارداد برون‌سپاری --- */
export const CONTRACT_STATUS_LABELS: LabelMap = {
  active: 'جاری',
  onboarding: 'در حال راه‌اندازی',
  expired: 'منقضی',
  suspended: 'معلق',
}

/* --- پاسخ خودارزیابی AML --- */
export const AML_ANSWER_LABELS: LabelMap = {
  yes: 'انطباق کامل',
  partial: 'انطباق نسبی',
  no: 'عدم انطباق',
}

export const AML_ANSWER_TONE: LabelMap = {
  yes: 'ok',
  partial: 'warn',
  no: 'dan',
}

/* --- وضعیت مقالهٔ پایگاه دانش --- */
export const KNOWLEDGE_STATUS_LABELS: LabelMap = {
  draft: 'پیش‌نویس',
  published: 'منتشرشده',
  archived: 'بایگانی‌شده',
}

/* --- وضعیت اقدام اصلاحی --- */
export const IMPROVEMENT_STATUS_LABELS: LabelMap = {
  open: 'باز',
  in_progress: 'در حال اجرا',
  done: 'انجام‌شده',
  cancelled: 'لغو‌شده',
}

export const IMPROVEMENT_STATUS_TONE: LabelMap = {
  open: 'info',
  in_progress: 'warn',
  done: 'ok',
  cancelled: 'mut',
}

/* --- وضعیت بند انطباق --- */
export const COMPLIANCE_STATUS_LABELS: LabelMap = {
  implemented: 'پیاده‌سازی‌شده',
  partial: 'جزئی',
  missing: 'نیازمند اقدام',
}

export const COMPLIANCE_STATUS_TONE: LabelMap = {
  implemented: 'ok',
  partial: 'warn',
  missing: 'dan',
}

/* --- وضعیت شکایت --- */
export const COMPLAINT_STATUS_LABELS: LabelMap = {
  registered: 'ثبت‌شده',
  investigating: 'در حال بررسی',
  action_taken: 'اقدام انجام‌شده',
  awaiting_customer: 'منتظر تأیید مشتری',
  satisfied: 'رضایت کسب‌شده',
  unsatisfied: 'نارضایتی',
  closed: 'بسته‌شده',
}

export const COMPLAINT_STATUS_TONE: LabelMap = {
  registered: 'info',
  investigating: 'warn',
  action_taken: 'prime',
  awaiting_customer: 'mut',
  satisfied: 'ok',
  unsatisfied: 'dan',
  closed: 'mut',
}

/* --- وضعیت تماس --- */
export const DIRECTION_LABELS: LabelMap = {
  inbound: 'ورودی',
  outbound: 'خروجی',
}

export const CALL_STATUS_LABELS: LabelMap = {
  answered: 'پاسخ داده‌شده',
  abandoned: 'رهاشده',
  missed: 'بی‌پاسخ',
  busy: 'مشغول',
  voicemail: 'پیام صوتی',
}

export const CALL_STATUS_TONE: LabelMap = {
  answered: 'ok',
  abandoned: 'dan',
  missed: 'warn',
  busy: 'mut',
  voicemail: 'info',
}

/* --- کانال ورودی IVR --- */
export const IVR_KEY_LABELS: LabelMap = {
  '1': '۱ — پشتیبانی فنی',
  '2': '۲ — امور مالی و تسویه',
  '3': '۳ — ثبت شکایت',
  '4': '۴ — درخواست درگاه جدید',
  '5': '۵ — احراز هویت',
  '0': '۰ — اپراتور',
  '9': '۹ — تکرار منو',
}

/* --- وضعیت رضایت --- */
export const SATISFACTION_LABELS: LabelMap = {
  very_satisfied: 'خیلی راضی',
  satisfied: 'راضی',
  neutral: 'بی‌نظر',
  dissatisfied: 'ناراضی',
  very_dissatisfied: 'خیلی ناراضی',
}

export const SATISFACTION_SCORE: Record<string, number> = {
  very_satisfied: 5,
  satisfied: 4,
  neutral: 3,
  dissatisfied: 2,
  very_dissatisfied: 1,
}

/* --- منبع مشتری --- */
export const CUSTOMER_TYPE_LABELS: LabelMap = {
  merchant: 'پذیرنده',
  individual: 'شخص حقیقی',
  legal: 'شخص حقوقی',
  agent: 'نماینده',
}

export const CUSTOMER_STATUS_LABELS: LabelMap = {
  active: 'فعال',
  inactive: 'غیرفعال',
  blocked: 'مسدود',
  prospect: 'سرنخ',
}

export const CUSTOMER_STATUS_TONE: LabelMap = {
  active: 'ok',
  inactive: 'mut',
  blocked: 'dan',
  prospect: 'info',
}

/* --- سطح SLA --- */
export const SLA_LABELS: LabelMap = {
  first_response: 'پاسخ اولیه',
  resolution: 'حل نهایی',
}

export const SLA_STATE_LABELS: LabelMap = {
  on_time: 'در محدوده',
  at_risk: 'نزدیک به انقضا',
  breached: 'نقض‌شده',
}

export const SLA_STATE_TONE: LabelMap = {
  on_time: 'ok',
  at_risk: 'warn',
  breached: 'dan',
}

/* --- نقش رویداد در تایم‌لاین --- */
export const ACTOR_LABELS: LabelMap = {
  customer: 'مشتری',
  agent: 'کارشناس',
  system: 'سیستم',
  supervisor: 'سرپرست',
}

/* --- دسترسی‌ها --- */
export const PERMISSION_MODULES = [
  { key: 'dashboard', label: 'داشبورد' },
  { key: 'requests', label: 'درخواست‌ها' },
  { key: 'complaints', label: 'شکایات' },
  { key: 'customers', label: 'مشتریان' },
  { key: 'calls', label: 'تماس‌ها' },
  { key: 'ivr', label: 'تلفن گویا' },
  { key: 'surveys', label: 'نظرسنجی' },
  { key: 'reports', label: 'گزارش‌ها' },
  { key: 'kpi', label: 'شاخص‌ها' },
  { key: 'knowledge', label: 'پایگاه دانش' },
  { key: 'workforce', label: 'منابع انسانی' },
  { key: 'outsourcing', label: 'برون‌سپاری' },
  { key: 'users', label: 'کاربران' },
  { key: 'audit', label: 'لاگ ممیزی' },
  { key: 'retention', label: 'نگهداری سوابق' },
  { key: 'integrations', label: 'اتصال به نواتل' },
  { key: 'settings', label: 'تنظیمات' },
  { key: 'compliance', label: 'انطباق' },
]

export const PERMISSION_ACTIONS = [
  { key: 'view', label: 'مشاهده' },
  { key: 'create', label: 'ایجاد' },
  { key: 'edit', label: 'ویرایش' },
  { key: 'delete', label: 'حذف' },
  { key: 'export', label: 'خروجی' },
]
