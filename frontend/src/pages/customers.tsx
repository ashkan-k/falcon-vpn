import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Input, KV, Avatar, Modal, Field, Select, Textarea } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, labelOf, REQUEST_STATUS_LABELS, COMPLAINT_STATUS_LABELS, CALL_STATUS_LABELS, SATISFACTION_LABELS, CUSTOMER_TYPE_LABELS, CUSTOMER_STATUS_LABELS, CUSTOMER_STATUS_TONE, CHANNEL_LABELS } from '../lib/labels'
import { formatJalaliDate, formatJalaliDateTime, timeAgo } from '../lib/jalali'

export function CustomersPage() {
  const navigate = useNavigate()
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [modal, setModal] = useState(false)
  const [form, setForm] = useState({ name: '', type: 'merchant', phone: '', email: '', city: '', company: '' })
  const [newId, setNewId] = useState<number | null>(null)

  const load = () => {
    void apiGet<{ items: any[] }>('/customers', { q, status, per_page: 100 })
      .then((d) => setItems(d.items ?? [])).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [q, status])

  const create = async () => {
    if (!form.name.trim()) return
    try {
      const created = await apiMutate<any>('POST', '/customers', form)
      setModal(false); toast(`مشتری ${created.code} ثبت شد`); setNewId(created.id); load()
      setForm({ name: '', type: 'merchant', phone: '', email: '', city: '', company: '' })
    } catch (e: any) { toast(e.message, 'dan') }
  }

  return (
    <div className="space-y-5">
      <PageHead title="مشتریان" sub="پرونده ۳۶۰ درجه و سوابق کامل تعاملات — بند ۱-۵-۱-۴"
        actions={<><ExportMenu dataset="customers" params={{ status }} label="خروجی" /><Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn><Btn s="sm" icon="plus" onClick={() => setModal(true)}>مشتری جدید</Btn></>} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { l: 'کل مشتریان', v: items.length, tone: 'text-ink' },
          { l: 'فعال', v: items.filter((c) => c.status === 'active').length, tone: 'text-ok' },
          { l: 'پذیرندگان', v: items.filter((c) => c.type === 'merchant').length, tone: 'text-prime' },
          { l: 'دارای پرونده باز', v: items.filter((c) => (c.open_requests ?? 0) > 0).length, tone: 'text-warn' },
        ].map((s, i) => <Card key={i} className="!p-4"><p className="text-[11px] text-mut font-semibold">{s.l}</p><p className={`mt-1 font-extrabold text-[19px] tnum ${s.tone}`}>{fa(s.v)}</p></Card>)}
      </div>

      <Card pad={false}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">
          <div className="relative flex-1 min-w-52"><Icon n="search" s={15} c="text-faint absolute inset-y-0 start-3 my-auto" /><Input v={q} set={setQ} ph="جستجو بر اساس نام، کد یا تلفن…" /></div>
          <div className="w-40"><Select v={status} set={setStatus} opts={Object.entries(CUSTOMER_STATUS_LABELS).map(([v, l]) => ({ v, l }))} ph="همه وضعیتها" /></div>
        </div>
        <DataTable
          rows={items}
          dense
          pageSize={10}
          highlight={newId}
          onRow={(c) => navigate(`/crm/customers/${c.id}`)}
          cols={[
            { k: 'code', l: 'کد', render: (c) => <span className="mono cell-ltr text-[11px] font-bold text-prime">{c.code}</span> },
            { k: 'name', l: 'نام مشتری', render: (c) => <div className="flex items-center gap-2.5"><Avatar name={c.name} hue={c.id * 37 % 360} s={30} /><span className="font-bold text-ink">{c.name}</span></div> },
            { k: 'type', l: 'نوع', render: (c) => <span className="text-[11px] text-mut">{labelOf(CUSTOMER_TYPE_LABELS, c.type)}</span> },
            { k: 'status', l: 'وضعیت', render: (c) => <Badge tone={CUSTOMER_STATUS_TONE[c.status]} dot>{labelOf(CUSTOMER_STATUS_LABELS, c.status)}</Badge> },
            { k: 'phone', l: 'تلفن', render: (c) => <span className="mono cell-ltr text-[11px] text-mut">{c.phone}</span> },
            { k: 'city', l: 'شهر', render: (c) => <span className="text-[11px] text-mut">{c.city || '—'}</span> },
            { k: 'total_requests', l: 'درخواستها', align: 'end', render: (c) => <span className="tnum font-bold">{fa(c.total_requests)}</span> },
            { k: 'last_contact_at', l: 'آخرین تماس', align: 'end', render: (c) => <span className="text-[10.5px] text-faint tnum">{timeAgo(c.last_contact_at)}</span> },
          ]}
        />
      </Card>

      <Modal open={modal} onClose={() => setModal(false)} title="ثبت مشتری جدید"
        footer={<><Btn v="outline" s="sm" onClick={() => setModal(false)}>لغو</Btn><Btn s="sm" onClick={() => void create()}>ثبت مشتری</Btn></>}>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="نام مشتری" req><Input v={form.name} set={(v) => setForm({ ...form, name: v })} ph="نام یا نام شرکت" /></Field>
          <Field label="نوع"><Select v={form.type} set={(v) => setForm({ ...form, type: v })} opts={Object.entries(CUSTOMER_TYPE_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="تلفن"><Input v={form.phone} set={(v) => setForm({ ...form, phone: v })} ph="0912..." ltr /></Field>
          <Field label="ایمیل"><Input v={form.email} set={(v) => setForm({ ...form, email: v })} ph="name@example.ir" ltr /></Field>
          <Field label="شهر"><Input v={form.city} set={(v) => setForm({ ...form, city: v })} ph="تهران" /></Field>
          <Field label="شرکت"><Input v={form.company} set={(v) => setForm({ ...form, company: v })} ph="در صورت حقوقی" /></Field>
        </div>
      </Modal>
    </div>
  )
}

export function CustomerDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { toast } = useApp()
  const [data, setData] = useState<any>(null)
  const [pushing, setPushing] = useState(false)
  const [tab, setTab] = useState('timeline')
  const [editOpen, setEditOpen] = useState(false)
  const [savingEdit, setSavingEdit] = useState(false)
  const [editForm, setEditForm] = useState({ name: '', phone: '', email: '', city: '', company: '', type: 'merchant', status: 'active' })

  useEffect(() => {
    if (!id) return
    void apiGet<any>(`/customers/${id}`).then(setData).catch((e) => toast(e.message, 'dan'))
  }, [id])

  /** ارسال پروندهٔ مشتری به CRM نواتل */
  const pushToNovatel = async () => {
    if (!data?.id) return
    setPushing(true)
    try {
      const r = await apiMutate<any>('POST', `/integrations/novatel/customers/${data.id}`)
      toast(r?.sandbox ? 'مشتری در حالت آزمایشی به CRM نواتل ارسال شد' : `شناسهٔ مشتری در نواتل: ${r?.external_id ?? '—'}`, 'ok')
    } catch (e: any) {
      toast(e?.message || 'ارسال به نواتل ناموفق بود', 'dan')
    } finally {
      setPushing(false)
    }
  }

  const openEdit = () => {
    setEditForm({
      name: data.name ?? '',
      phone: data.phone ?? '',
      email: data.email ?? '',
      city: data.city ?? '',
      company: data.company ?? '',
      type: data.type ?? 'merchant',
      status: data.status ?? 'active',
    })
    setEditOpen(true)
  }

  const saveEdit = async () => {
    if (!editForm.name.trim()) {
      toast('نام مشتری الزامی است.', 'dan')
      return
    }
    setSavingEdit(true)
    try {
      await apiMutate('PUT', `/customers/${id}`, editForm)
      toast('اطلاعات مشتری بروزرسانی شد.')
      setEditOpen(false)
      void apiGet<any>(`/customers/${id}`).then(setData)
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSavingEdit(false)
    }
  }

  if (!data) return <div className="text-center py-20 text-mut text-[13px]">در حال بارگذاری پرونده مشتری…</div>

  const toneFor = (kind: string) => kind === 'request' ? 'prime' : kind === 'complaint' ? 'dan' : kind === 'call' ? 'info' : 'ok'
  const iconFor = (kind: string) => kind === 'request' ? 'ticket' : kind === 'complaint' ? 'shieldAlert' : kind === 'call' ? 'phone' : 'star'

  return (
    <div className="space-y-5">
      <PageHead
        title={<span className="flex items-center gap-3"><Avatar name={data.name} hue={data.id * 37 % 360} s={38} status="ok" />{data.name}</span>}
        sub={<span className="mono cell-ltr text-[11px]">{data.code} · {labelOf(CUSTOMER_TYPE_LABELS, data.type)}</span>}
        actions={<><Btn v="outline" s="sm" icon="send" loading={pushing} onClick={() => void pushToNovatel()}>ارسال به CRM نواتل</Btn><Btn v="soft" s="sm" icon="edit" onClick={openEdit}>ویرایش</Btn><Btn v="outline" s="sm" icon="chevS" onClick={() => navigate('/crm/customers')}>بازگشت</Btn><Badge tone={CUSTOMER_STATUS_TONE[data.status]} dot>{labelOf(CUSTOMER_STATUS_LABELS, data.status)}</Badge></>}
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 space-y-4">
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <Card className="!p-4"><p className="text-[11px] text-mut">کل درخواستها</p><p className="font-extrabold text-[18px] tnum mt-1">{fa(data.total_requests)}</p></Card>
            <Card className="!p-4"><p className="text-[11px] text-mut">پرونده باز</p><p className="font-extrabold text-[18px] tnum mt-1 text-warn">{fa(data.open_requests)}</p></Card>
            <Card className="!p-4"><p className="text-[11px] text-mut">شکایات</p><p className="font-extrabold text-[18px] tnum mt-1 text-dan">{fa(data.complaints?.length ?? 0)}</p></Card>
            <Card className="!p-4"><p className="text-[11px] text-mut">رضایت</p><p className="font-extrabold text-[18px] tnum mt-1 text-ok">{data.satisfaction ? fa(data.satisfaction) : '—'}</p></Card>
          </div>

          <Card pad={false}>
            <div className="px-4 pt-4 border-b border-line flex gap-1 overflow-x-auto">
              {[
                { k: 'timeline', l: 'تایم لاین تعاملات', n: data.timeline?.length ?? 0 },
                { k: 'requests', l: 'درخواستها', n: data.requests?.length ?? 0 },
                { k: 'calls', l: 'تماسها', n: data.calls?.length ?? 0 },
                { k: 'surveys', l: 'نظرسنجیها', n: data.surveys?.length ?? 0 },
              ].map((t) => (
                <button key={t.k} onClick={() => setTab(t.k)} className={`px-3.5 pb-3 pt-1 text-[12.5px] font-bold whitespace-nowrap relative ${tab === t.k ? 'text-prime' : 'text-mut hover:text-ink'}`}>
                  {t.l} <span className="text-[10px] text-faint">({fa(t.n)})</span>
                  {tab === t.k && <span className="absolute bottom-0 inset-x-1 h-0.5 bg-prime rounded-full" />}
                </button>
              ))}
            </div>
            <div className="p-5 min-h-[280px]">
              {tab === 'timeline' && (
                <div className="relative">
                  <div className="absolute top-1 bottom-1 start-[15px] w-px bg-line" />
                  <div className="space-y-4">
                    {(data.timeline ?? []).map((ev: any, i: number) => (
                      <div key={i} className="relative ps-11 flex gap-3 items-start">
                        <span className="absolute start-0 top-0 w-8 h-8 rounded-lg bg-surface2 border border-line flex items-center justify-center text-mut z-10"><Icon n={iconFor(ev.kind) as any} s={15} /></span>
                        <div className="flex-1 min-w-0 bg-surface2/60 border border-line rounded-xl px-3.5 py-2.5">
                          <div className="flex items-center justify-between gap-2">
                            <p className="text-[12px] font-bold text-ink truncate">{ev.title}</p>
                            <span className="text-[10px] text-faint tnum shrink-0">{timeAgo(ev.at)}</span>
                          </div>
                          <div className="mt-1"><Badge tone={toneFor(ev.kind)} className="!text-[9.5px]">{labelOf({ ...REQUEST_STATUS_LABELS, ...COMPLAINT_STATUS_LABELS, ...CALL_STATUS_LABELS, ...SATISFACTION_LABELS }, String(ev.status))}</Badge></div>
                        </div>
                      </div>
                    ))}
                    {(data.timeline ?? []).length === 0 && <p className="text-center text-mut text-[12px] py-10">تعاملهای ثبتشده نمایش داده میشود.</p>}
                  </div>
                </div>
              )}
              {tab === 'requests' && <DataTable rows={data.requests ?? []} pageSize={8} dense onRow={(r) => navigate(`/crm/requests/${r.id}`)} cols={[
                { k: 'code', l: 'کد', render: (r) => <span className="mono cell-ltr text-[11px] text-prime">{r.code}</span> },
                { k: 'subject', l: 'موضوع' },
                { k: 'status', l: 'وضعیت', render: (r) => <Badge tone={r.status === 'resolved' ? 'ok' : 'warn'}>{labelOf(REQUEST_STATUS_LABELS, r.status)}</Badge> },
                { k: 'created_at', l: 'تاریخ', align: 'end', render: (r) => <span className="num-ltr tnum text-[10.5px]">{formatJalaliDate(r.created_at)}</span> },
              ]} />}
              {tab === 'calls' && <DataTable rows={data.calls ?? []} pageSize={8} dense cols={[
                { k: 'call_id', l: 'کد تماس', render: (c) => <span className="mono cell-ltr text-[11px] text-prime">{c.call_id}</span> },
                { k: 'ivr_path', l: 'مسیر IVR' },
                { k: 'status', l: 'وضعیت', render: (c) => <Badge tone={c.status === 'answered' ? 'ok' : 'dan'}>{c.status === 'answered' ? 'پاسخ دادهشده' : c.status}</Badge> },
                { k: 'started_at', l: 'زمان', align: 'end', render: (c) => <span className="num-ltr tnum text-[10.5px]">{formatJalaliDateTime(c.started_at)}</span> },
              ]} />}
              {tab === 'surveys' && <DataTable rows={data.surveys ?? []} pageSize={8} dense cols={[
                { k: 'call_code', l: 'تماس' },
                { k: 'agent_name', l: 'کارشناس' },
                { k: 'score', l: 'امتیاز', render: (s) => <Badge tone={s.score >= 4 ? 'ok' : s.score >= 3 ? 'warn' : 'dan'}>{fa(s.score)} / ۵</Badge> },
                { k: 'comment', l: 'نظر', render: (s) => <span className="max-w-[220px] inline-block truncate text-mut">{s.comment}</span> },
              ]} />}
            </div>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHead icon="users" title="اطلاعات تماس و هویت" />
            <KV k="تلفن" v={<span className="mono cell-ltr text-[11px]">{data.phone || '—'}</span>} />
            <KV k="ایمیل" v={<span className="mono cell-ltr text-[10.5px]">{data.email || '—'}</span>} />
            <KV k="کد ملی" v={<span className="mono cell-ltr text-[11px]">{data.national_id || '—'}</span>} />
            <KV k="شرکت" v={data.company || '—'} />
            <KV k="شهر" v={data.city || '—'} />
            <KV k="آدرس" v={data.address || '—'} />
            <KV k="کارشناس مسئول" v={data.owner_name || '—'} />
            <KV k="تاریخ ثبت" v={<span className="num-ltr tnum text-[11px]">{formatJalaliDate(data.created_at)}</span>} />
          </Card>
          <Card>
            <CardHead icon="star" title="برچسبها" />
            <div className="flex flex-wrap gap-2">
              {(data.tags ?? []).map((t: string, i: number) => <Badge key={i} tone={i % 2 ? 'acc' : 'prime'}>{t}</Badge>)}
            </div>
          </Card>
          <Card>
            <CardHead icon="bank" title="ارزش طول عمر مشتری" />
            <p className="font-extrabold text-[20px] tnum text-ink">{faNum(Math.round((data.lifetime_value ?? 0) / 10))} <span className="text-[11px] text-faint font-medium">تومان</span></p>
          </Card>
        </div>
      </div>

      <Modal
        open={editOpen}
        onClose={() => setEditOpen(false)}
        title="ویرایش اطلاعات مشتری"
        footer={<><Btn v="outline" s="sm" onClick={() => setEditOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void saveEdit()} disabled={savingEdit}>{savingEdit ? 'در حال ذخیره…' : 'ذخیره تغییرات'}</Btn></>}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="نام" req><Input v={editForm.name} set={(v) => setEditForm({ ...editForm, name: v })} /></Field>
          <Field label="تلفن"><Input v={editForm.phone} set={(v) => setEditForm({ ...editForm, phone: v })} ltr /></Field>
          <Field label="ایمیل"><Input v={editForm.email} set={(v) => setEditForm({ ...editForm, email: v })} ltr /></Field>
          <Field label="شهر"><Input v={editForm.city} set={(v) => setEditForm({ ...editForm, city: v })} /></Field>
          <Field label="شرکت"><Input v={editForm.company} set={(v) => setEditForm({ ...editForm, company: v })} /></Field>
          <Field label="نوع مشتری"><Select v={editForm.type} set={(v) => setEditForm({ ...editForm, type: v })} opts={Object.entries(CUSTOMER_TYPE_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="وضعیت"><Select v={editForm.status} set={(v) => setEditForm({ ...editForm, status: v })} opts={Object.entries(CUSTOMER_STATUS_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
        </div>
      </Modal>
    </div>
  )
}
