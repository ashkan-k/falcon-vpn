import { useEffect, useMemo, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, Input, StatStrip, Switch } from '../components/ui'
import { Icon, type IconName } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'

const CATEGORY_META: Record<string, { label: string; icon: IconName; tone: string; desc: string }> = {
  sla: { label: 'سطح خدمات (SLA)', icon: 'stopwatch', tone: 'prime', desc: 'مهلت پاسخ اولیه، حل نهایی و آستانه هشدار' },
  ivr: { label: 'تلفن گویا', icon: 'keypad', tone: 'info', desc: 'زمان انتظار و رفتار منوی صوتی' },
  survey: { label: 'نظرسنجی و رضایت', icon: 'smile', tone: 'ok', desc: 'سنجش رضایت مشتری در انتهای تماس' },
  escalation: { label: 'ارجاع اضطراری', icon: 'shieldAlert', tone: 'warn', desc: 'مقصد اعلانهای حساس و ارجاعشده' },
  general: { label: 'عمومی', icon: 'gear', tone: 'mut', desc: 'سایر تنظیمات سامانه' },
}

const VALUE_HINTS: Record<string, string> = {
  sla_first_response: 'حداکثر زمان مجاز تا اولین پاسخ کارشناس — توصیه شاپرک: ۶۰ دقیقه',
  sla_resolution: 'حداکثر زمان حل نهایی درخواست — توصیه شاپرک: ۲۴ ساعت',
  sla_warning_ratio: 'درصدی از مهلت SLA که پس از آن هشدار نمایش داده میشود',
  ivr_timeout: 'زمان انتظار انتخاب گزینه توسط مشتری بر حسب ثانیه',
  survey_enabled: 'فعالسازی نظرسنجی کوتاه پس از پایان تماس (بند ۵-۳-۱ و ۶-۷)',
  escalation_email: 'ایمیل سرپرست یا واحد ارجاع اضطراری برای موارد حساس',
}

export function SettingsPage() {
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [draft, setDraft] = useState<Record<string, string>>({})
  const [savingKey, setSavingKey] = useState('')

  const load = () => {
    void apiGet<any>('/settings')
      .then((d) => {
        const rows = d.items ?? []
        setItems(rows)
        setDraft(Object.fromEntries(rows.map((s: any) => [s.key, String(s.value ?? '')])))
      })
      .catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const grouped = useMemo(() => {
    const map = new Map<string, any[]>()
    items.forEach((s) => {
      const k = s.category || 'general'
      map.set(k, [...(map.get(k) ?? []), s])
    })
    return [...map.entries()]
  }, [items])

  const save = async (s: any) => {
    const value = draft[s.key] ?? ''
    if (s.key === 'escalation_email' && !/^\S+@\S+\.\S+$/.test(value)) {
      toast('ایمیل ارجاع اضطراری معتبر نیست', 'dan')
      return
    }
    if (['sla_first_response', 'sla_resolution', 'sla_warning_ratio', 'ivr_timeout'].includes(s.key)) {
      const n = Number(value)
      if (!Number.isFinite(n) || n <= 0) return toast('مقدار باید عددی مثبت باشد', 'dan')
    }
    setSavingKey(s.key)
    try {
      await apiMutate('PUT', `/settings/${s.key}`, { value })
      setItems((prev) => prev.map((x) => (x.key === s.key ? { ...x, value } : x)))
      toast(`تنظیم «${s.label}» ذخیره شد`, 'ok')
    } catch (e: any) {
      toast(e?.message || 'ذخیره تنظیمات ناموفق بود', 'dan')
    } finally {
      setSavingKey('')
    }
  }

  const isDirty = (s: any) => (draft[s.key] ?? '') !== String(s.value ?? '')

  const checks = [
    { ok: Number(draft.sla_first_response) <= 60, label: 'مهلت پاسخ اولیه ≤ ۶۰ دقیقه' },
    { ok: Number(draft.sla_resolution) <= 24, label: 'مهلت حل نهایی ≤ ۲۴ ساعت' },
    { ok: Number(draft.sla_warning_ratio) >= 70, label: 'هشدار SLA پیش از انقضاء' },
    { ok: draft.survey_enabled === '1', label: 'نظرسنجی انتهای تماس فعال' },
    { ok: /^\S+@\S+\.\S+$/.test(draft.escalation_email ?? ''), label: 'ایمیل ارجاع اضطراری معتبر' },
  ]
  const passed = checks.filter((c) => c.ok).length

  return (
    <div className="space-y-5">
      <PageHead
        title="تنظیمات سامانه"
        sub="پیکربندی مهلتهای پاسخگویی، تلفن گویا و نظرسنجی مطابق استانداردهای شاپرک"
        actions={<Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>}
      />

      <StatStrip
        items={[
          { label: 'کل تنظیمات', value: faNum(items.length), tone: 'prime' },
          { label: 'گروههای پیکربندی', value: faNum(grouped.length), tone: 'info' },
          { label: 'تنظیمات انطباقی تأمینشده', value: faNum(passed), tone: 'ok' },
          { label: 'موارد نیازمند بررسی', value: faNum(checks.length - passed), tone: checks.length === passed ? 'ok' : 'warn' },
        ]}
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-5">
        <div className="xl:col-span-2 space-y-5">
          {grouped.map(([cat, rows]) => {
            const meta = CATEGORY_META[cat] ?? CATEGORY_META.general
            return (
              <Card key={cat}>
                <CardHead icon={meta.icon} title={meta.label} sub={meta.desc} />
                <div className="space-y-2.5">
                  {rows.map((s) => {
                    const boolSetting = s.key === 'survey_enabled'
                    return (
                      <div key={s.key} className="border border-line rounded-xl bg-surface2/40 p-3.5">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div className="min-w-0 flex-1">
                            <div className="flex items-center gap-2 flex-wrap">
                              <p className="text-[12.5px] font-bold text-ink">{s.label}</p>
                              {isDirty(s) && <Badge tone="warn" className="!text-[10px]">تغییر نشده ذخیره</Badge>}
                            </div>
                            <p className="text-[10.5px] text-faint mt-1 leading-5">{VALUE_HINTS[s.key] ?? 'تنظیم قابل تغییر توسط مدیر ارشد'}</p>
                            <p className="text-[10px] text-faint mono mt-1" dir="ltr" style={{ textAlign: 'start' }}>{s.key}</p>
                          </div>
                          <div className="flex items-center gap-2 w-full sm:w-auto">
                            {boolSetting ? (
                              <div className="min-w-40">
                                <Switch
                                  on={draft[s.key] === '1'}
                                  set={(v) => setDraft({ ...draft, [s.key]: v ? '1' : '0' })}
                                  label={draft[s.key] === '1' ? 'فعال' : 'غیرفعال'}
                                />
                              </div>
                            ) : (
                              <div className="min-w-40 flex-1 sm:flex-none">
                                <Input
                                  v={draft[s.key] ?? ''}
                                  set={(v) => setDraft({ ...draft, [s.key]: v })}
                                  type={['sla_first_response', 'sla_resolution', 'sla_warning_ratio', 'ivr_timeout'].includes(s.key) ? 'number' : s.key === 'escalation_email' ? 'email' : 'text'}
                                  ltr
                                  ph="مقدار تنظیم"
                                />
                              </div>
                            )}
                            <Btn
                              v={isDirty(s) ? 'prime' : 'outline'}
                              s="sm"
                              icon="check"
                              loading={savingKey === s.key}
                              disabled={!isDirty(s)}
                              onClick={() => void save(s)}
                            >
                              ذخیره
                            </Btn>
                          </div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </Card>
            )
          })}
        </div>

        <div className="space-y-5">
          <Card>
            <CardHead icon="verify" title="وضعیت انطباق پیکربندی" sub={`${fa(passed)} از ${fa(checks.length)} الزام تنظیماتی تأمین شده است`} />
            <div className="space-y-2.5">
              {checks.map((c) => (
                <div key={c.label} className={`flex items-center gap-2.5 rounded-xl border px-3 py-2.5 ${c.ok ? 'bg-oksoft/40 border-ok/25' : 'bg-dansoft/40 border-dan/25'}`}>
                  <span className={`w-6 h-6 rounded-lg flex items-center justify-center shrink-0 text-white ${c.ok ? 'bg-ok' : 'bg-dan'}`}>
                    <Icon n={c.ok ? 'check' : 'x'} s={12} sw={2.5} />
                  </span>
                  <span className={`text-[11.5px] font-semibold ${c.ok ? 'text-ok' : 'text-dan'}`}>{c.label}</span>
                </div>
              ))}
            </div>
            <div className="mt-4 pt-4 border-t border-line">
              <div className="flex items-center justify-between text-[11px] text-mut mb-2">
                <span>درصد تکمیل</span>
                <span className="font-bold text-ink tnum">{faNum(Math.round((passed / checks.length) * 100))}٪</span>
              </div>
              <div className="h-2 rounded-full bg-surface2 border border-line overflow-hidden">
                <div className="h-full bg-ok rounded-full transition-all duration-700" style={{ width: `${(passed / checks.length) * 100}%` }} />
              </div>
            </div>
          </Card>

          <Card>
            <CardHead icon="info" title="تغییرات حساس" sub="هر تغییر تنظیمات در لاگ ممیزی ثبت میشود" />
            <ul className="space-y-3 text-[11.5px] text-mut leading-5">
              <li className="flex items-start gap-2"><Icon n="check" s={13} c="text-ok mt-0.5 shrink-0" />ثبت مقدار قبل و بعد تغییر در لاگ ممیزی</li>
              <li className="flex items-start gap-2"><Icon n="check" s={13} c="text-ok mt-0.5 shrink-0" />اعمال فوری مهلتهای SLA بر درخواستهای جدید</li>
              <li className="flex items-start gap-2"><Icon n="check" s={13} c="text-ok mt-0.5 shrink-0" />عدم حذف تنظیمات انطباقی از رابط کاربری</li>
            </ul>
          </Card>
        </div>
      </div>
    </div>
  )
}
