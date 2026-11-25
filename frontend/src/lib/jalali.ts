/**
 * تبدیل تاریخ میلادی ↔ شمسی (پورت الگوریتم jalaali-js)
 * بدون وابستگی خارجی تا باندل سبک بماند.
 */

const div = (a: number, b: number) => ~~(a / b)
const mod = (a: number, b: number) => a - ~~(a / b) * b

const BREAKS = [
  -61, 9, 38, 199, 426, 686, 756, 818, 1111, 1181, 1210, 1635, 2060, 2097, 2192, 2262, 2324, 2394,
  2456, 3178,
]

function jalCal(jy: number) {
  const bl = BREAKS.length
  const gy = jy + 621
  let leapJ = -14
  let jp = BREAKS[0]
  let jm = 0
  let jump = 0
  let leap = 0
  let leapG = 0
  let march = 0
  let n = 0

  if (jy < jp || jy >= BREAKS[bl - 1]) throw new Error('Invalid Jalaali year ' + jy)

  for (let i = 1; i < bl; i += 1) {
    jm = BREAKS[i]
    jump = jm - jp
    if (jy < jm) break
    leapJ = leapJ + div(jump, 33) * 8 + div(mod(jump, 33), 4)
    jp = jm
  }
  n = jy - jp

  leapJ = leapJ + div(n, 33) * 8 + div(mod(n, 33) + 3, 4)
  if (mod(jump, 33) === 4 && jump - n === 4) leapJ += 1

  leapG = div(gy, 4) - div((div(gy, 100) + 1) * 3, 4) - 150
  march = 20 + leapJ - leapG

  if (jump - n < 6) n = n - jump + div(jump + 4, 33) * 33
  leap = mod(mod(n + 1, 33) - 1, 4)
  if (leap === -1) leap = 4

  return { leap, gy, march }
}

function g2d(gy: number, gm: number, gd: number) {
  let d =
    div((gy + div(gm - 8, 6) + 100100) * 1461, 4) + div(153 * mod(gm + 9, 12) + 2, 5) + gd - 34840408
  d = d - div(div(gy + 100100 + div(gm - 8, 6), 100) * 3, 4) + 752
  return d
}

function d2g(jdn: number) {
  let j = 4 * jdn + 139361631
  j = j + div(div(4 * jdn + 183187720, 146097) * 3, 4) * 4 - 3908
  const i = div(mod(j, 1461), 4) * 5 + 308
  const gd = div(mod(i, 153), 5) + 1
  const gm = mod(div(i, 153), 12) + 1
  const gy = div(j, 1461) - 100100 + div(8 - gm, 6)
  return { gy, gm, gd }
}

export function toJalali(gy: number, gm: number, gd: number) {
  return d2j(g2d(gy, gm, gd))
}

export function toGregorian(jy: number, jm: number, jd: number) {
  return d2g(j2d(jy, jm, jd))
}

function j2d(jy: number, jm: number, jd: number) {
  const r = jalCal(jy)
  return g2d(r.gy, 3, r.march) + (jm - 1) * 31 - div(jm, 7) * (jm - 7) + jd - 1
}

function d2j(jdn: number) {
  const gy = d2g(jdn).gy
  let jy = gy - 621
  const r = jalCal(jy)
  const jdn1f = g2d(gy, 3, r.march)
  let jd: number
  let jm: number
  let k = jdn - jdn1f

  if (k >= 0) {
    if (k <= 185) {
      jm = 1 + div(k, 31)
      jd = mod(k, 31) + 1
      return { jy, jm, jd }
    }
    k -= 186
  } else {
    jy -= 1
    k += 179
    if (r.leap === 1) k += 1
  }
  jm = 7 + div(k, 30)
  jd = mod(k, 30) + 1
  return { jy, jm, jd }
}

export const JALALI_MONTHS = [
  'فروردین',
  'اردیبهشت',
  'خرداد',
  'تیر',
  'مرداد',
  'شهریور',
  'مهر',
  'آبان',
  'آذر',
  'دی',
  'بهمن',
  'اسفند',
]

export const JALALI_MONTHS_SHORT = [
  'فرو',
  'ارد',
  'خرد',
  'تیر',
  'مرد',
  'شهر',
  'مهر',
  'آبا',
  'آذر',
  'دی',
  'بهم',
  'اسف',
]

export const WEEK_DAYS = ['شنبه', 'یک‌شنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنج‌شنبه', 'جمعه']

const pad = (n: number) => String(n).padStart(2, '0')

/** ارقام لاتین → فارسی برای نمایش تاریخ و ساعت */
const faDigits = (s: string) => s.replace(/[0-9]/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[+d])

/** "۱۴۰۵/۰۹/۰۲" — شمسی، آمادهٔ نمایش چپ‌به‌راست */
export function formatJalaliDate(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  const j = toJalali(d.getFullYear(), d.getMonth() + 1, d.getDate())
  return faDigits(`${j.jy}/${pad(j.jm)}/${pad(j.jd)}`)
}

/** "۰۲ آذر ۱۴۰۵" */
export function formatJalaliLong(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  const j = toJalali(d.getFullYear(), d.getMonth() + 1, d.getDate())
  return `${faDigits(pad(j.jd))} ${JALALI_MONTHS[j.jm - 1]} ${faDigits(String(j.jy))}`
}

/** "۱۵:۳۵" */
export function formatJalaliTime(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  return faDigits(`${pad(d.getHours())}:${pad(d.getMinutes())}`)
}

/** "۱۴۰۵/۰۹/۰۲ ۱۵:۳۵" — اول تاریخ، بعد ساعت (برای نمایش چپ‌به‌راست) */
export function formatJalaliDateTime(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  return `${formatJalaliDate(d)} ${formatJalaliTime(d)}`
}

/** "۰۲ آذر ۱۴۰۵ — ۱۵:۳۵" */
export function formatJalaliDateTimeLong(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  return `${formatJalaliLong(d)} — ${formatJalaliTime(d)}`
}

function parseInput(input: string | Date | null | undefined): Date | null {
  if (!input) return null
  if (input instanceof Date) return isNaN(input.getTime()) ? null : input
  // ISO بدون timezone را UTC تفسیر نکن
  const normalized = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?$/.test(input) ? input : input
  const d = new Date(normalized)
  return isNaN(d.getTime()) ? null : d
}

/** فاصله زمانی خوانا: "۳ دقیقه پیش" */
export function timeAgo(input: string | Date | null | undefined): string {
  const d = parseInput(input)
  if (!d) return '—'
  const diff = Date.now() - d.getTime()
  const abs = Math.abs(diff)
  const future = diff < 0
  const min = Math.round(abs / 60000)
  const hr = Math.round(abs / 3600000)
  const day = Math.round(abs / 86400000)

  let out: string
  if (abs < 60000) out = 'همین حالا'
  else if (min < 60) out = `${min} دقیقه`
  else if (hr < 24) out = `${hr} ساعت`
  else if (day < 30) out = `${day} روز`
  else if (day < 365) out = `${Math.round(day / 30)} ماه`
  else out = `${Math.round(day / 365)} سال`

  if (out === 'همین حالا') return out
  return faDigits(future ? `${out} بعد` : `${out} پیش`)
}

/** مدت زمان به دقیقه → "۲ ساعت و ۱۵ دقیقه" */
export function formatDuration(minutes: number | null | undefined): string {
  if (minutes == null || isNaN(minutes)) return '—'
  const m = Math.round(minutes)
  if (m < 1) return 'کمتر از ۱ دقیقه'
  if (m < 60) return `${faDigits(String(m))} دقیقه`
  const h = Math.floor(m / 60)
  const rest = m % 60
  if (h < 24) return faDigits(rest ? `${h} ساعت و ${rest} دقیقه` : `${h} ساعت`)
  const d = Math.floor(h / 24)
  return faDigits(`${d} روز و ${h % 24} ساعت`)
}

/** ثانیه → mm:ss برای مکالمه تلفنی */
export function formatClock(seconds: number | null | undefined): string {
  if (seconds == null || isNaN(seconds)) return '۰۰:۰۰'
  const s = Math.max(0, Math.round(seconds))
  return faDigits(`${pad(Math.floor(s / 60))}:${pad(s % 60)}`)
}
