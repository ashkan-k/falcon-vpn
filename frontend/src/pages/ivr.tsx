import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, Input, Select, Switch, Field, Modal, KV } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, labelOf, IVR_ACTION_LABELS, IVR_ACTION_TONE } from '../lib/labels'
import { formatJalaliDate, formatClock } from '../lib/jalali'

export function IvrPage() {
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [summary, setSummary] = useState<any>({})
  const [edit, setEdit] = useState<any>(null)
  const [form, setForm] = useState({ label: '', target: '', action: 'queue', timeout_sec: '30', enabled: true })
  const [complaintOpen, setComplaintOpen] = useState(false)
  const [customers, setCustomers] = useState<any[]>([])
  const [cform, setCform] = useState({ customer_id: '', subject: '', description: '', severity: 'high' })
  const key3 = items.find((i) => i.menu_key === '3')

  const load = () => {
    void apiGet<{ items: any[]; summary: any }>('/ivr').then((d) => { setItems(d.items ?? []); setSummary(d.summary ?? {}) }).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const openEdit = (item: any) => {
    setEdit(item)
    setForm({ label: item.label, target: item.target ?? '', action: item.action, timeout_sec: String(item.timeout_sec), enabled: item.enabled })
  }

  const save = async () => {
    if (!edit) return
    try {
      await apiMutate('PUT', `/ivr/${edit.id}`, { ...form, timeout_sec: Number(form.timeout_sec) })
      toast('تنظیمات منو ذخیره شد'); setEdit(null); load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  const openComplaint = () => {
    if (!key3) { toast('گزینهٔ ثبت شکایت (کلید ۳) یافت نشد', 'warn'); return }
    setComplaintOpen(true)
    setCform({ customer_id: '', subject: '', description: '', severity: 'high' })
    if (customers.length === 0) {
      void apiGet<any>('/customers', { per_page: 100 }).then((d) => setCustomers(d.items ?? [])).catch(() => undefined)
    }
  }

  const submitComplaint = async () => {
    if (!key3) return
    if (!cform.customer_id || !cform.subject.trim()) { toast('مشتری و موضوع شکایت الزامی است', 'warn'); return }
    try {
      const res = await apiMutate<any>('POST', `/ivr/${key3.id}/complaint`, cform)
      toast(`شکایت ${res.complaint.code} و پرونده ${res.request.code} ثبت شد`)
      setComplaintOpen(false)
      load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  return (
    <div className="space-y-5">
      <PageHead title="تلفن گویا (IVR)" sub="دسته‌بندی تماس‌ها و گزینه اختصاصی ثبت شکایت — بند ۶-۱ و ۶-۲"
        actions={<>
          <ExportMenu dataset="ivr" label="خروجی" />
          <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn>
          <Btn s="sm" icon="shieldAlert" onClick={openComplaint} disabled={!key3?.enabled}>ثبت شکایت از IVR</Btn>
        </>} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">گزینه‌های منو</p><p className="font-extrabold text-[19px] tnum mt-1">{fa(summary.total ?? items.length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">فعال</p><p className="font-extrabold text-[19px] tnum mt-1 text-ok">{fa(summary.active ?? 0)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">کل مراجعات</p><p className="font-extrabold text-[19px] tnum mt-1">{faNum(summary.hits ?? 0)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">میانگین زمان پردازش</p><p className="font-extrabold text-[19px] tnum mt-1">{formatClock(summary.avg_handle_sec ?? 0)}</p></Card>
      </div>

      <Card className="bg-side text-sideink !border-sideline">
        <div className="flex items-center gap-3 mb-4">
          <span className="w-9 h-9 rounded-xl bg-side2 flex items-center justify-center"><Icon n="headset" s={18} c="text-accb" /></span>
          <div><p className="font-bold text-[14px] text-white">منوی اصلی تلفن گویا</p><p className="text-[10.5px] text-sidemut">فینوپال — مسیرهای هدایت تماس ورودی</p></div>
        </div>
        <div className="rounded-xl bg-side2/70 border border-sideline p-4 font-mono text-[12px] leading-8 text-sideink" dir="ltr">
          <p className="text-accb">┌─ سلام، به مرکز تماس فینوپال خوش آمدید</p>
          {items.filter((i) => i.menu_key !== '9').map((it) => (
            <p key={it.id} className={it.enabled ? '' : 'opacity-40 line-through'}>│  {it.menu_key} → {it.label} {!it.enabled ? '(غیرفعال)' : ''}</p>
          ))}
          <p className="text-accb">└─ لطفاً گزینه مورد نظر خود را فشار دهید</p>
        </div>
      </Card>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {items.map((it) => (
          <Card key={it.id} className="relative overflow-hidden">
            <span className="absolute top-0 end-0 w-16 h-16 rounded-bl-3xl bg-primesoft/60 flex items-start justify-end p-2">
              <span className="font-extrabold text-[22px] text-prime/50 tnum mono">{it.menu_key}</span>
            </span>
            <div className="flex items-start gap-3 mb-4">
              <span className="w-10 h-10 rounded-xl bg-primesoft text-prime flex items-center justify-center shrink-0"><Icon n="keypad" s={19} /></span>
              <div className="min-w-0">
                <p className="font-bold text-[13.5px] text-ink truncate ps-12">{it.label}</p>
                <p className="text-[10.5px] text-mut mt-0.5 ps-12">{it.target}</p>
              </div>
            </div>
            <div className="flex items-center gap-2 mb-3">
              <Badge tone={it.enabled ? 'ok' : 'mut'} dot>{it.enabled ? 'فعال' : 'غیرفعال'}</Badge>
              <Badge tone={(IVR_ACTION_TONE[it.action] ?? 'mut') as any}>{labelOf(IVR_ACTION_LABELS, it.action)}</Badge>
            </div>
            <KV k="تعداد مراجعات" v={<span className="tnum">{faNum(it.hits)}</span>} />
            <KV k="میانگین زمان پردازش" v={<span className="tnum">{formatClock(it.avg_handle_sec)}</span>} />
            <KV k="زمان انتظار" v={`${fa(it.timeout_sec)} ثانیه`} />
            <KV k="آخرین بروزرسانی" v={<span className="num-ltr tnum text-[10.5px]">{formatJalaliDate(it.updated_at)}</span>} />
            <div className="flex items-center justify-between mt-4 pt-3 border-t border-line">
              <Switch on={it.enabled} set={(v) => { void apiMutate('PUT', `/ivr/${it.id}`, { enabled: v }).then(() => { toast('وضعیت منو تغییر یافت'); load() }) }} label="فعال" />
              <div className="flex items-center gap-2">
                {it.menu_key === '3' && <Btn v="soft" s="xs" icon="shieldAlert" onClick={openComplaint}>ثبت شکایت</Btn>}
                <Btn v="soft" s="xs" icon="pen" onClick={() => openEdit(it)}>ویرایش</Btn>
              </div>
            </div>
          </Card>
        ))}
      </div>

      <Card>
        <CardHead icon="verify" title="انطباق با الزامات شاپرک" sub="دو بند مرتبط با تلفن گویا" />
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {[
            { c: '۶-۱', t: 'تلفن گویا با دسته‌بندی مناسب و امکان سنجش رضایت', ok: true },
            { c: '۶-۲', t: 'گزینه اختصاصی «ثبت شکایت» (کلید ۳) با ثبت واقعی پرونده', ok: items.some((i) => i.menu_key === '3' && i.enabled) },
          ].map((x) => (
            <div key={x.c} className="flex items-start gap-3 bg-surface2/60 border border-line rounded-xl p-3.5">
              <Badge tone={x.ok ? 'ok' : 'dan'} dot>{x.ok ? 'منطبق' : 'عدم انطباق'}</Badge>
              <div><p className="text-[11px] font-bold text-ink">{x.c}</p><p className="text-[11px] text-mut mt-0.5">{x.t}</p></div>
            </div>
          ))}
        </div>
      </Card>

      <Modal open={complaintOpen} onClose={() => setComplaintOpen(false)} title="ثبت شکایت از کلید ۳ تلفن گویا"
        footer={<><Btn v="outline" s="sm" onClick={() => setComplaintOpen(false)}>لغو</Btn><Btn s="sm" icon="shieldAlert" onClick={() => void submitComplaint()}>ثبت شکایت و ایجاد پرونده</Btn></>}>
        <div className="space-y-4">
          <Field label="مشتری" req>
            <Select v={cform.customer_id} set={(v) => setCform({ ...cform, customer_id: v })} ph="انتخاب مشتری"
              opts={customers.map((c) => ({ v: String(c.id), l: `${c.name} — ${c.code}` }))} />
          </Field>
          <Field label="موضوع شکایت" req><Input v={cform.subject} set={(v) => setCform({ ...cform, subject: v })} ph="مثال: مغایرت مبلغ تراکنش" /></Field>
          <Field label="شدت">
            <Select v={cform.severity} set={(v) => setCform({ ...cform, severity: v })} opts={[{ v: 'low', l: 'کم' }, { v: 'medium', l: 'متوسط' }, { v: 'high', l: 'بالا' }, { v: 'critical', l: 'بحرانی' }]} />
          </Field>
          <Field label="توضیحات"><Input v={cform.description} set={(v) => setCform({ ...cform, description: v })} ph="شرح مشتری در تماس" /></Field>
          <p className="text-[10.5px] text-faint leading-6">با ثبت این فرم، یک پروندهٔ درخواست با کانال «تلفن گویا» و یک رکورد شکایت با مهلت SLA ۲۴ ساعته ایجاد می‌شود.</p>
        </div>
      </Modal>

      <Modal open={!!edit} onClose={() => setEdit(null)} title={`ویرایش گزینه ${edit?.menu_key ?? ''}`}
        footer={<><Btn v="outline" s="sm" onClick={() => setEdit(null)}>لغو</Btn><Btn s="sm" onClick={() => void save()}>ذخیره</Btn></>}>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2"><Field label="عنوان گزینه" req><Input v={form.label} set={(v) => setForm({ ...form, label: v })} /></Field></div>
          <Field label="مقصد"><Input v={form.target} set={(v) => setForm({ ...form, target: v })} /></Field>
          <Field label="نوع اقدام"><Select v={form.action} set={(v) => setForm({ ...form, action: v })} opts={Object.entries(IVR_ACTION_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="زمان انتظار (ثانیه)"><Input v={form.timeout_sec} set={(v) => setForm({ ...form, timeout_sec: v })} ltr /></Field>
          <div className="flex items-end"><Switch on={form.enabled} set={(v) => setForm({ ...form, enabled: v })} label="فعال بودن گزینه" /></div>
        </div>
      </Modal>
    </div>
  )
}
