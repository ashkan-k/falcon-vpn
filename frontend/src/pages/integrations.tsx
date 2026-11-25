import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, Field, Input, StatStrip, Switch } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'

type State = {
  settings: {
    enabled: boolean
    sandbox: boolean
    configured: boolean
    token_masked: string
    api_key_masked: string
    tenant: string
    admin_phone: string
    webhook_base: string
  }
  mode: 'live' | 'sandbox' | 'off'
  stats: {
    calls_total: number
    calls_from_provider: number
    recordings: number
    customers_linked: number
    operators_mapped: number
    last_sync: string | null
  }
  webhooks: { ringing: string; answer: string; hangup: string; header: string }
  operators: { id: number; name: string; mobile: string | null; role: string; mapped: boolean }[]
}

const ENDPOINTS = [
  { area: 'گزارش تماس‌ها (CDR)', name: 'cdrLogs', path: 'POST /cdr/api/v2/cdr/cdrLogs/{tenant}/{offset}', use: 'همگام‌سازی تماس‌ها' },
  { area: 'گزارش تماس‌ها (CDR)', name: 'cdrLogCount', path: 'POST /cdr/api/v1/cdr/cdrLogCount/{tenant}', use: 'شمارش رکوردها' },
  { area: 'گزارش تماس‌ها (CDR)', name: 'cdrFullLogs', path: 'POST /cdr/api/v2/cdr/cdrFullLogs/{tenant}/{offset}', use: 'گزارش پیشرفته' },
  { area: 'گزارش تماس‌ها (CDR)', name: 'operator stats', path: 'POST /cdr/api/v1/cdr/operator/stats', use: 'عملکرد اپراتور' },
  { area: 'گزارش تماس‌ها (CDR)', name: 'missed calls', path: 'POST /cdr/api/v1/cdr/canceled/noanswer/cumulative/{offset}', use: 'تماس‌های از دست رفته' },
  { area: 'تلفن گویا (IPBX)', name: 'click2dial', path: 'POST /ipbx/api/v1/click2dial/dial', use: 'تماس کلیکی از CRM' },
  { area: 'تلفن گویا (IPBX)', name: 'download', path: 'GET /ipbx/api/v1/download/{file}', use: 'دانلود ضبط مکالمه' },
  { area: 'تلفن گویا (IPBX)', name: 'voice-mail', path: 'GET /ipbx/api/v1/voice-mail', use: 'صندوق‌های صوتی' },
  { area: 'تلفن گویا (IPBX)', name: 'voice-mail messages', path: 'GET /ipbx/api/v1/voice-mail/{uuid}/message', use: 'پیام‌های صندوق' },
  { area: 'تلفن گویا (IPBX)', name: 'nnava-number', path: 'GET /ipbx/api/v1/nnava-number', use: 'لیست اپراتورها' },
  { area: 'CRM نواتل', name: 'people/create', path: 'POST /ci-biz/api/v1/people/create', use: 'ارسال مشتری حقیقی' },
  { area: 'CRM نواتل', name: 'companies/create', path: 'POST /ci-biz/api/v1/companies/create', use: 'ارسال مشتری حقوقی' },
  { area: 'CRM نواتل', name: 'lead/add', path: 'POST /lead/api/v1/add', use: 'ثبت لید' },
  { area: 'CRM نواتل', name: 'ticket/create', path: 'POST /ticket/api/v1/create', use: 'ثبت تیکت' },
  { area: 'وب‌هوک تماس', name: 'ringing', path: 'POST /webhooks/novatel/voip/ringing', use: 'زنگ خوردن' },
  { area: 'وب‌هوک تماس', name: 'answer', path: 'POST /webhooks/novatel/voip/answer', use: 'پاسخ داده‌شد' },
  { area: 'وب‌هوک تماس', name: 'hangup', path: 'POST /webhooks/novatel/voip/endcall', use: 'پایان تماس + فایل ضبط' },
]

export function IntegrationsPage() {
  const { toast } = useApp()
  const [data, setData] = useState<State | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [syncing, setSyncing] = useState(false)
  const [health, setHealth] = useState<any | null>(null)

  const [token, setToken] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [tenant, setTenant] = useState('')
  const [adminPhone, setAdminPhone] = useState('')
  const [webhookBase, setWebhookBase] = useState('')
  const [enabled, setEnabled] = useState(false)
  const [sandbox, setSandbox] = useState(true)

  const load = () => {
    setLoading(true)
    apiGet<State>('/integrations/novatel')
      .then((d) => {
        setData(d)
        setTenant(d.settings.tenant ?? '')
        setAdminPhone(d.settings.admin_phone ?? '')
        setWebhookBase(d.settings.webhook_base ?? '')
        setEnabled(!!d.settings.enabled)
        setSandbox(!!d.settings.sandbox)
        setToken('')
        setApiKey('')
      })
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [])

  const save = async () => {
    setSaving(true)
    try {
      await apiMutate('PUT', '/integrations/novatel', {
        token: token || null,
        api_key: apiKey || null,
        tenant,
        admin_phone: adminPhone,
        webhook_base: webhookBase,
        enabled,
        sandbox,
      })
      toast('تنظیمات اتصال نواتل ذخیره شد', 'ok')
      load()
    } catch (e: any) {
      toast(e?.message || 'ذخیره تنظیمات ناموفق بود', 'dan')
    } finally {
      setSaving(false)
    }
  }

  const test = async () => {
    setTesting(true)
    try {
      const r = await apiMutate<any>('POST', '/integrations/novatel/test')
      setHealth(r)
      toast(r.ok ? 'اتصال برقرار است' : r.message, r.ok ? 'ok' : 'dan')
    } catch (e: any) {
      toast(e?.message || 'آزمون اتصال ناموفق بود', 'dan')
    } finally {
      setTesting(false)
    }
  }

  const sync = async () => {
    setSyncing(true)
    try {
      const r = await apiMutate<any>('POST', '/integrations/novatel/sync', { days: 2 })
      toast(`همگام‌سازی انجام شد — جدید: ${fa(r.created)}، بروزرسانی: ${fa(r.updated)}`, 'ok')
      load()
    } catch (e: any) {
      toast(e?.message || 'همگام‌سازی ناموفق بود', 'dan')
    } finally {
      setSyncing(false)
    }
  }

  const copy = (text: string) => {
    void navigator.clipboard?.writeText(text).then(() => toast('آدرس کپی شد', 'ok')).catch(() => toast('کپی ناموفق بود', 'dan'))
  }

  const modeTone = data?.mode === 'live' ? 'ok' : data?.mode === 'sandbox' ? 'warn' : 'mut'
  const modeLabel = data?.mode === 'live' ? 'اتصال واقعی' : data?.mode === 'sandbox' ? 'حالت آزمایشی' : 'متصل نشده'

  return (
    <div className="space-y-5">
      <PageHead
        title="اتصال به مرکز تماس نواتل"
        sub="CCaaS نسخهٔ ۲.۴.۲ و CRM API نسخهٔ ۲.۲ — ضبط مکالمات، تماس کلیکی، همگام‌سازی گزارش و ارسال مشتری"
        actions={
          <>
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn>
            <Btn s="sm" icon="wifi" loading={saving} onClick={() => void save()}>ذخیره تنظیمات</Btn>
          </>
        }
      />

      <StatStrip
        items={[
          { label: 'وضعیت اتصال', value: modeLabel, tone: modeTone as any },
          { label: 'تماس‌های دریافتی از نواتل', value: faNum(data?.stats.calls_from_provider ?? 0), tone: 'prime' },
          { label: 'مکالمه‌های ضبط‌شده', value: faNum(data?.stats.recordings ?? 0), tone: 'ok' },
          { label: 'آخرین همگام‌سازی', value: data?.stats.last_sync ?? '—', tone: 'info' },
        ]}
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <Card className="lg:col-span-2">
          <CardHead icon="wifi" title="تنظیمات اتصال" sub="توکن و کلید از پنل نواتل دریافت می‌شود" actions={<Badge tone={modeTone as any} dot>{modeLabel}</Badge>} />
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="توکن احراز هویت (Authorization)" hint={data?.settings.configured ? `ذخیره‌شده: ${data.settings.token_masked}` : 'بدون توکن، حالت آزمایشی استفاده می‌شود'}>
              <Input v={token} set={setToken} ph="توکن نواتل…" ltr />
            </Field>
            <Field label="کلید وب‌هوک (ApiKey)" hint={data?.settings.api_key_masked ? `ذخیره‌شده: ${data.settings.api_key_masked}` : 'برای اعتبارسنجی رویدادهای ورودی'}>
              <Input v={apiKey} set={setApiKey} ph="کلید وب‌هوک…" ltr />
            </Field>
            <Field label="نام مستأجر (Tenant)" hint="در مسیر گزارش‌های CDR استفاده می‌شود">
              <Input v={tenant} set={setTenant} ph="nava.sgas.ir" ltr />
            </Field>
            <Field label="شمارهٔ ادمین مرکز تلفن" hint="برای Click-to-Dial">
              <Input v={adminPhone} set={setAdminPhone} ph="9821…" ltr />
            </Field>
          </div>
          <div className="mt-4">
            <Field label="آدرس عمومی سامانه (برای ثبت وب‌هوک در پنل نواتل)" hint="مثال: https://crm.finopal.ir — باید از اینترنت قابل دسترس و HTTPS باشد">
              <Input v={webhookBase} set={setWebhookBase} ph="https://crm.finopal.ir" ltr />
            </Field>
          </div>
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="bg-surface2/60 border border-line rounded-xl p-3.5">
              <Switch on={enabled} set={setEnabled} label="اتصال نواتل فعال باشد" />
              <p className="text-[10.5px] text-faint mt-2">با غیرفعال بودن، وب‌هوک‌ها ثبت نمی‌شوند و تماس کلیکی کار نمی‌کند.</p>
            </div>
            <div className="bg-surface2/60 border border-line rounded-xl p-3.5">
              <Switch on={sandbox} set={setSandbox} label="حالت آزمایشی (بدون توکن واقعی)" />
              <p className="text-[10.5px] text-faint mt-2">برای آزمون جریان کار پیش از دریافت توکن از نواتل.</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2 mt-4">
            <Btn v="outline" s="sm" icon="verify" loading={testing} onClick={() => void test()}>آزمون اتصال</Btn>
            <Btn v="outline" s="sm" icon="refresh" loading={syncing} onClick={() => void sync()}>همگام‌سازی تماس‌ها (۲ روز)</Btn>
            {health && (
              <span className={`text-[11px] font-bold ${health.ok ? 'text-ok' : 'text-dan'}`}>
                {health.ok ? `اتصال برقرار — ${fa(health.operators)} اپراتور، ${fa(health.latency_ms)} میلی‌ثانیه` : health.message}
              </span>
            )}
          </div>
        </Card>

        <Card>
          <CardHead icon="info" title="آدرس وب‌هوک برای پنل نواتل" sub="هدر ApiKey الزامی است" />
          <div className="space-y-2">
            {[
              { l: 'رویداد زنگ خوردن', u: data?.webhooks.ringing },
              { l: 'رویداد پاسخ‌دادن', u: data?.webhooks.answer },
              { l: 'رویداد پایان تماس', u: data?.webhooks.hangup },
            ].map((w) => (
              <div key={w.l} className="border border-line rounded-xl p-2.5 bg-surface2/40">
                <p className="text-[10.5px] text-faint font-bold mb-1">{w.l}</p>
                <div className="flex items-center gap-2">
                  <code className="text-[10px] text-ink break-all flex-1" dir="ltr" style={{ textAlign: 'start' }}>{w.u ?? '—'}</code>
                  <button onClick={() => w.u && copy(w.u)} className="shrink-0 w-7 h-7 rounded-lg bg-surface border border-line text-mut hover:text-ink flex items-center justify-center" aria-label="کپی">
                    <Icon n="copy" s={13} />
                  </button>
                </div>
              </div>
            ))}
          </div>
          {data?.webhooks.ringing?.includes('localhost') && (
            <p className="text-[10px] text-dan leading-5 mt-2 font-semibold">
              آدرس فعلی از دامنهٔ محلی ساخته شده است؛ پیش از ثبت در پنل نواتل، «آدرس عمومی سامانه» را وارد کنید.
            </p>
          )}
          <p className="text-[10.5px] text-mut leading-5 mt-3">
            در پنل نواتل فقط دامنهٔ سامانه (YOUR_URL) ثبت می‌شود و مسیرها را همین آدرس‌ها تشکیل می‌دهند.
          </p>
        </Card>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <Card>
          <CardHead icon="usersRound" title="نگاشت کارشناسان" sub="شمارهٔ موبایل کارشناس = شمارهٔ داخلی نواتل" actions={<Badge tone="info">{faNum(data?.operators?.length ?? 0)} کارشناس</Badge>} />
          <div className="space-y-1.5">
            {(data?.operators ?? []).map((o) => (
              <div key={o.id} className="flex items-center gap-2 border border-line rounded-xl px-3 py-2 bg-surface2/40">
                <span className="text-[12px] font-semibold text-ink flex-1">{o.name}</span>
                <span className="num-ltr text-[11px] text-mut tnum">{o.mobile ? fa(o.mobile) : '—'}</span>
                <Badge tone={o.mapped ? 'ok' : 'warn'} dot>{o.mapped ? 'نگاشت‌شده' : 'بدون شماره'}</Badge>
              </div>
            ))}
            {(data?.operators ?? []).length === 0 && <p className="text-[11.5px] text-mut py-4 text-center">کارشناسی یافت نشد.</p>}
          </div>
        </Card>

        <Card>
          <CardHead icon="workflow" title="وضعیت پیاده‌سازی سرویس‌های نواتل" sub="مطابق دو مستند CCaaS و CRM" actions={<Badge tone="ok" dot>{faNum(ENDPOINTS.length)} سرویس</Badge>} />
          <div className="space-y-1 max-h-[320px] overflow-y-auto pe-1">
            {ENDPOINTS.map((e) => (
              <div key={e.path} className="flex items-start gap-2 border border-line rounded-lg px-2.5 py-1.5 bg-surface2/30">
                <span className="w-4 h-4 rounded bg-oksoft text-ok flex items-center justify-center shrink-0 mt-0.5"><Icon n="check" s={9} sw={3} /></span>
                <div className="min-w-0 flex-1">
                  <p className="text-[10.5px] font-bold text-ink">{e.use}</p>
                  <p className="text-[9.5px] text-faint mono break-all" dir="ltr" style={{ textAlign: 'start' }}>{e.path}</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  )
}
