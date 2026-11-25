import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Field, Input, Select, Modal, Textarea, KV, Timeline, Avatar, Segmented } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet, apiMutate, downloadFile } from '../lib/api'
import { useApp } from '../lib/store'
import {
  fa,
  labelOf,
  REQUEST_STATUS_LABELS,
  REQUEST_STATUS_TONE,
  REQUEST_TYPE_LABELS,
  PRIORITY_LABELS,
  PRIORITY_TONE,
  CHANNEL_LABELS,
  SLA_STATE_LABELS,
  SLA_STATE_TONE,
  ACTOR_LABELS,
} from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

type ListData = { items: any[]; total: number }

const statusOpts = Object.entries(REQUEST_STATUS_LABELS).map(([v, l]) => ({ v, l }))
const typeOpts = Object.entries(REQUEST_TYPE_LABELS).map(([v, l]) => ({ v, l }))

export function RequestsPage() {
  const navigate = useNavigate()
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [type, setType] = useState('')
  const [sla, setSla] = useState('')
  const [statusModal, setStatusModal] = useState<any>(null)
  const [newStatus, setNewStatus] = useState('in_progress')
  const [note, setNote] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [newId, setNewId] = useState<number | null>(null)
  const [customers, setCustomers] = useState<any[]>([])
  const [form, setForm] = useState({ customer_id: '', type: 'inquiry', subject: '', description: '', priority: 'normal', channel: 'phone' })

  useEffect(() => {
    if (!createOpen || customers.length) return
    void apiGet<{ items: any[] }>('/customers', { per_page: 100 })
      .then((d) => setCustomers(d.items ?? []))
      .catch(() => undefined)
  }, [createOpen, customers.length])

  const createRequest = async () => {
    if (!form.customer_id || !form.subject.trim()) {
      toast('انتخاب مشتری و نوشتن موضوع الزامی است.', 'dan')
      return
    }
    setSaving(true)
    try {
      const created = await apiMutate<any>('POST', '/requests', {
        customer_id: Number(form.customer_id),
        type: form.type,
        subject: form.subject.trim(),
        description: form.description.trim() || null,
        priority: form.priority,
        channel: form.channel,
      })
      toast(`درخواست ${created.code} ثبت شد.`)
      setCreateOpen(false)
      setForm({ customer_id: '', type: 'inquiry', subject: '', description: '', priority: 'normal', channel: 'phone' })
      setNewId(created.id)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSaving(false)
    }
  }

  const load = () => {
    setLoading(true)
    void apiGet<ListData>('/requests', { q, status, type, sla_state: sla, per_page: 100 })
      .then((d) => { setItems(d.items ?? []); setTotal(d.total ?? 0) })
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [q, status, type, sla])

  const changeStatus = async () => {
    if (!statusModal) return
    try {
      await apiMutate('POST', `/requests/${statusModal.id}/status`, { status: newStatus, note })
      toast(`وضعیت ${statusModal.code} به «${labelOf(REQUEST_STATUS_LABELS, newStatus)}» تغییر یافت`)
      setStatusModal(null)
      setNote('')
      load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  return (
    <div className="space-y-5">
      <PageHead
        title="درخواستها"
        sub="ثبت، پیگیری و رسیدگی متمرکز کلیه درخواستهای مشتریان — بند ۶-۳"
        actions={
          <>
            <Btn s="sm" icon="plus" onClick={() => setCreateOpen(true)}>درخواست جدید</Btn>
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>
            <Btn s="sm" icon="download" onClick={() => { void downloadFile('/reports/export', 'crm-requests.csv').then(() => toast('خروجی CSV دانلود شد')).catch((e) => toast(e.message, 'dan')) }}>خروجی CSV</Btn>
          </>
        }
      />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { l: 'کل درخواستها', v: total, tone: 'text-ink' },
          { l: 'جدید', v: items.filter((r) => r.status === 'new').length, tone: 'text-info' },
          { l: 'در حال بررسی', v: items.filter((r) => r.status === 'in_progress').length, tone: 'text-warn' },
          { l: 'نقض SLA', v: items.filter((r) => r.sla_state === 'breached').length, tone: 'text-dan' },
        ].map((s, i) => (
          <Card key={i} className="!p-4">
            <p className="text-[11px] font-semibold text-mut">{s.l}</p>
            <p className={`mt-1 font-extrabold text-[19px] tnum ${s.tone}`}>{fa(s.v)}</p>
          </Card>
        ))}
      </div>

      <Card pad={false}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">
          <div className="relative flex-1 min-w-52">
            <Icon n="search" s={15} c="text-faint absolute inset-y-0 start-3 my-auto" />
            <Input v={q} set={setQ} ph="جستجو بر اساس کد، موضوع یا مشتری…" />
          </div>
          <div className="w-40"><Select v={status} set={setStatus} opts={statusOpts} ph="همه وضعیتها" /></div>
          <div className="w-40"><Select v={type} set={setType} opts={typeOpts} ph="همه انواع" /></div>
          <div className="w-36"><Select v={sla} set={setSla} opts={Object.entries(SLA_STATE_LABELS).map(([v, l]) => ({ v, l }))} ph="همه SLA" /></div>
        </div>
        <DataTable
          rows={items}
          dense
          pageSize={10}
          highlight={newId}
          onRow={(r) => navigate(`/crm/requests/${r.id}`)}
          cols={[
            { k: 'code', l: 'کد درخواست', render: (r) => <span className="mono cell-ltr text-[11px] font-bold text-prime">{r.code}</span> },
            { k: 'customer_name', l: 'مشتری', render: (r) => (<div><p className="font-bold text-ink">{r.customer_name}</p><p className="text-[10px] text-faint mono cell-ltr">{r.customer_code}</p></div>) },
            { k: 'subject', l: 'موضوع', render: (r) => <span className="max-w-[230px] inline-block truncate text-mut">{r.subject}</span> },
            { k: 'type', l: 'نوع', render: (r) => <span className="text-[11px] text-mut">{labelOf(REQUEST_TYPE_LABELS, r.type)}</span> },
            { k: 'priority', l: 'اولویت', render: (r) => <Badge tone={PRIORITY_TONE[r.priority]}>{labelOf(PRIORITY_LABELS, r.priority)}</Badge> },
            { k: 'status', l: 'وضعیت', render: (r) => <Badge tone={REQUEST_STATUS_TONE[r.status]} dot>{labelOf(REQUEST_STATUS_LABELS, r.status)}</Badge> },
            { k: 'sla_state', l: 'SLA', render: (r) => <Badge tone={SLA_STATE_TONE[r.sla_state]}>{labelOf(SLA_STATE_LABELS, r.sla_state)}</Badge> },
            { k: 'assignee_name', l: 'کارشناس', render: (r) => <span className="text-[11px] text-mut">{r.assignee_name}</span> },
            { k: 'created_at', l: 'ثبت', align: 'end', render: (r) => <span className="text-[10.5px] text-faint tnum">{timeAgo(r.created_at)}</span> },
          ]}
          toolbar={<span className="text-[11.5px] text-mut font-semibold">کلیه درخواستهای ثبتشده در سامانه</span>}
        />
      </Card>

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="ثبت درخواست جدید"
        footer={<><Btn v="outline" s="sm" onClick={() => setCreateOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void createRequest()} disabled={saving}>{saving ? 'در حال ثبت…' : 'ثبت درخواست'}</Btn></>}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <Field label="مشتری" req>
              <Select
                v={form.customer_id}
                set={(v) => setForm({ ...form, customer_id: v })}
                opts={customers.map((c) => ({ v: String(c.id), l: `${c.name} — ${c.code}` }))}
                ph="انتخاب مشتری…"
              />
            </Field>
          </div>
          <Field label="نوع درخواست"><Select v={form.type} set={(v) => setForm({ ...form, type: v })} opts={typeOpts} /></Field>
          <Field label="اولویت"><Select v={form.priority} set={(v) => setForm({ ...form, priority: v })} opts={Object.entries(PRIORITY_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="کانال دریافت"><Select v={form.channel} set={(v) => setForm({ ...form, channel: v })} opts={Object.entries(CHANNEL_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="موضوع" req><Input v={form.subject} set={(v) => setForm({ ...form, subject: v })} ph="خلاصه یک‌خطی درخواست" /></Field>
          <div className="sm:col-span-2"><Field label="شرح"><Textarea v={form.description} set={(v) => setForm({ ...form, description: v })} ph="توضیح کامل درخواست مشتری…" /></Field></div>
        </div>
      </Modal>

      <Modal
        open={!!statusModal}
        onClose={() => setStatusModal(null)}
        title={`تغییر وضعیت ${statusModal?.code ?? ''}`}
        footer={<><Btn v="outline" s="sm" onClick={() => setStatusModal(null)}>لغو</Btn><Btn s="sm" onClick={() => void changeStatus()}>ذخیره تغییرات</Btn></>}
      >
        <div className="space-y-4">
          <Field label="وضعیت جدید" req>
            <Select v={newStatus} set={setNewStatus} opts={statusOpts} />
          </Field>
          <Field label="یادداشت" hint="این یادداشت در تاریخچه پرونده ثبت میشود">
            <Textarea v={note} set={setNote} rows={3} ph="توضیح خود را وارد کنید…" />
          </Field>
        </div>
      </Modal>
    </div>
  )
}

export function RequestDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { toast } = useApp()
  const [data, setData] = useState<any>(null)
  const [reply, setReply] = useState('')
  const [internal, setInternal] = useState(false)
  const [busy, setBusy] = useState(false)
  const [statusModal, setStatusModal] = useState(false)
  const [newStatus, setNewStatus] = useState('in_progress')
  const [note, setNote] = useState('')

  const load = () => {
    if (!id) return
    void apiGet<any>(`/requests/${id}`)
      .then(setData)
      .catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [id])

  const doReply = async () => {
    if (!reply.trim()) return
    setBusy(true)
    try {
      await apiMutate('POST', `/requests/${id}/reply`, { body: reply, is_internal: internal })
      setReply('')
      toast('پاسخ با موفقیت ثبت شد')
      load()
    } catch (e: any) { toast(e.message, 'dan') } finally { setBusy(false) }
  }

  const doStatus = async () => {
    try {
      await apiMutate('POST', `/requests/${id}/status`, { status: newStatus, note })
      setStatusModal(false)
      toast('وضعیت بروزرسانی شد')
      load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  if (!data) return <div className="text-center py-20 text-mut text-[13px]">در حال بارگذاری پرونده…</div>

  return (
    <div className="space-y-5">
      <PageHead
        title={<span className="flex items-center gap-2"><span className="mono cell-ltr text-prime text-[17px]">{data.code}</span> <span className="text-mut font-medium text-[15px]">— {data.subject}</span></span>}
        sub="جزئیات درخواست، مکالمات و تاریخچه رسیدگی"
        actions={
          <>
            <Btn v="outline" s="sm" icon="chevS" onClick={() => navigate('/crm/requests')}>بازگشت</Btn>
            <Btn v="soft" s="sm" icon="workflow" onClick={() => setStatusModal(true)}>تغییر وضعیت</Btn>
            {data.customer_id && <Btn s="sm" icon="users" onClick={() => navigate(`/crm/customers/${data.customer_id}`)}>پروفایل مشتری</Btn>}
          </>
        }
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 space-y-4">
          <Card>
            <div className="flex flex-wrap items-center gap-2 mb-4">
              <Badge tone={REQUEST_STATUS_TONE[data.status]} dot>{labelOf(REQUEST_STATUS_LABELS, data.status)}</Badge>
              <Badge tone={PRIORITY_TONE[data.priority]}>{labelOf(PRIORITY_LABELS, data.priority)}</Badge>
              <Badge tone="info">{labelOf(REQUEST_TYPE_LABELS, data.type)}</Badge>
              <Badge tone="mut">{labelOf(CHANNEL_LABELS, data.channel)}</Badge>
              <Badge tone={SLA_STATE_TONE[data.sla_state]} dot>SLA: {labelOf(SLA_STATE_LABELS, data.sla_state)}</Badge>
              {data.escalated && <Badge tone="dan" dot>ارجاعشده</Badge>}
            </div>
            <p className="text-[12.5px] text-mut leading-7">{data.description}</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-6 mt-4">
              <KV k="زمان ثبت" v={<span className="num-ltr tnum text-[11px]">{formatJalaliDateTime(data.created_at)}</span>} />
              <KV k="اولین پاسخ" v={<span className="num-ltr tnum text-[11px]">{data.first_response_at ? formatJalaliDateTime(data.first_response_at) : '—'}</span>} />
              <KV k="زمان حل" v={<span className="num-ltr tnum text-[11px]">{data.resolved_at ? formatJalaliDateTime(data.resolved_at) : '—'}</span>} />
              <KV k="کارشناس مسئول" v={data.assignee_name} />
              <KV k="مهلت SLA" v={<span className="num-ltr tnum text-[11px]">{data.sla_due_at ? formatJalaliDateTime(data.sla_due_at) : '—'}</span>} />
              <KV k="امتیاز رضایت" v={data.satisfaction_score ? `${fa(data.satisfaction_score)} / ۵` : '—'} />
            </div>
          </Card>

          <Card>
            <CardHead icon="sms" title="مکالمات پرونده" sub={`${fa(data.messages?.length ?? 0)} پیام ثبتشده`} />
            <div className="space-y-3 max-h-[520px] overflow-y-auto pe-1">
              {(data.messages ?? []).map((m: any, i: number) => {
                const mine = m.actor_type === 'agent'
                return (
                  <div key={m.id ?? i} className={`flex gap-2.5 ${mine ? 'flex-row-reverse' : ''}`}>
                    <Avatar name={m.actor_name} hue={mine ? 210 : 25} s={30} />
                    <div className={`max-w-[82%] rounded-2xl px-3.5 py-2.5 border ${mine ? 'bg-primesoft border-prime/20' : 'bg-surface2 border-line'}`}>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-[11px] font-bold text-ink">{m.actor_name}</span>
                        <span className="text-[9.5px] text-faint">{labelOf(ACTOR_LABELS, m.actor_type)}</span>
                        <span className="text-[9.5px] text-faint tnum">{timeAgo(m.created_at)}</span>
                      </div>
                      <p className="text-[12px] leading-6 text-ink/90">{m.body}</p>
                    </div>
                  </div>
                )
              })}
            </div>
            <div className="mt-5 pt-4 border-t border-line space-y-3">
              <Textarea v={reply} set={setReply} rows={3} ph="پاسخ خود به مشتری را بنویسید…" />
              <div className="flex items-center justify-between gap-3 flex-wrap">
                <label className="inline-flex items-center gap-2 text-[11.5px] text-mut cursor-pointer">
                  <input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} className="accent-prime" />
                  یادداشت داخلی (برای مشتری ارسال نشود)
                </label>
                <Btn s="sm" icon="send" loading={busy} onClick={() => void doReply()} disabled={!reply.trim()}>ارسال پاسخ</Btn>
              </div>
            </div>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHead icon="users" title="اطلاعات مشتری" />
            <div className="flex items-center gap-3 mb-4">
              <Avatar name={data.customer_name} hue={190} s={44} status="ok" />
              <div className="min-w-0">
                <p className="font-bold text-[13px] text-ink truncate">{data.customer_name}</p>
                <p className="text-[10.5px] text-faint mono cell-ltr">{data.customer_code}</p>
              </div>
            </div>
            <KV k="تلفن" v={<span className="mono cell-ltr text-[11px]">{data.customer?.phone ?? '—'}</span>} />
            <KV k="شهر" v={data.customer?.city ?? '—'} />
            <KV k="نوع مشتری" v={data.customer?.type === 'merchant' ? 'پذیرنده' : 'شخص حقیقی'} />
            <Btn v="soft" s="xs" className="w-full mt-4" icon="eye" onClick={() => navigate(`/crm/customers/${data.customer_id}`)}>مشاهده پرونده ۳۶۰ درجه</Btn>
          </Card>

          <Card>
            <CardHead icon="history" title="تاریخچه تغییرات" sub="بند ۱-۵-۱-۴" />
            <Timeline items={(data.history ?? []).map((h: any) => ({
              title: h.action,
              sub: h.note || (h.from_value && h.to_value ? `${h.from_value} → ${h.to_value}` : h.to_value || ''),
              time: `${h.actor_name} · ${timeAgo(h.created_at)}`,
              tone: h.action.includes('پاسخ') ? 'ok' : 'prime',
            }))} />
          </Card>

          {data.call && (
            <Card>
              <CardHead icon="headset" title="تماس مرتبط" />
              <KV k="کد تماس" v={<span className="mono cell-ltr text-[11px]">{data.call.call_id}</span>} />
              <KV k="زمان" v={<span className="num-ltr tnum text-[11px]">{formatJalaliDateTime(data.call.started_at)}</span>} />
              <KV k="مدت" v={`${fa(Math.round(data.call.duration_sec / 60))} دقیقه`} />
            </Card>
          )}
        </div>
      </div>

      <Modal open={statusModal} onClose={() => setStatusModal(false)} title="تغییر وضعیت درخواست"
        footer={<><Btn v="outline" s="sm" onClick={() => setStatusModal(false)}>لغو</Btn><Btn s="sm" onClick={() => void doStatus()}>تأیید</Btn></>}>
        <div className="space-y-4">
          <Field label="وضعیت جدید" req><Select v={newStatus} set={setNewStatus} opts={statusOpts} /></Field>
          <Field label="یادداشت"><Textarea v={note} set={setNote} rows={3} ph="توضیح تغییر وضعیت…" /></Field>
        </div>
      </Modal>
    </div>
  )
}
