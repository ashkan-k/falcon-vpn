import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Field, Input, Select, Textarea, Modal, KV, Timeline, Ring, Avatar } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Donut, HBar } from '../components/charts'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, labelOf, COMPLAINT_STATUS_LABELS, COMPLAINT_STATUS_TONE, SLA_STATE_LABELS, SLA_STATE_TONE, SEVERITY_LABELS, SEVERITY_TONE, ACTOR_LABELS, SATISFACTION_LABELS } from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

const statusOpts = Object.entries(COMPLAINT_STATUS_LABELS).map(([v, l]) => ({ v, l }))
const SEVERITY_OPTS = [
  { v: 'low', l: 'کم' },
  { v: 'medium', l: 'متوسط' },
  { v: 'high', l: 'بالا' },
  { v: 'critical', l: 'بحرانی' },
]

export function ComplaintsPage() {
  const navigate = useNavigate()
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [sla, setSla] = useState('')
  const [modal, setModal] = useState<any>(null)
  const [newStatus, setNewStatus] = useState('investigating')
  const [note, setNote] = useState('')
  const [satisfied, setSatisfied] = useState(false)
  const [createOpen, setCreateOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [newId, setNewId] = useState<number | null>(null)
  const [customers, setCustomers] = useState<any[]>([])
  const [form, setForm] = useState({ customer_id: '', subject: '', description: '', severity: 'medium' })

  useEffect(() => {
    if (!createOpen || customers.length) return
    void apiGet<{ items: any[] }>('/customers', { per_page: 100 })
      .then((d) => setCustomers(d.items ?? []))
      .catch(() => undefined)
  }, [createOpen, customers.length])

  const createComplaint = async () => {
    if (!form.customer_id || !form.subject.trim()) {
      toast('انتخاب مشتری و موضوع شکایت الزامی است.', 'dan')
      return
    }
    setSaving(true)
    try {
      const created = await apiMutate<any>('POST', '/complaints', {
        customer_id: Number(form.customer_id),
        subject: form.subject.trim(),
        description: form.description.trim() || null,
        severity: form.severity,
      })
      toast(`شکایت ${created.code} ثبت شد.`)
      setCreateOpen(false)
      setForm({ customer_id: '', subject: '', description: '', severity: 'medium' })
      setNewId(created.id)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSaving(false)
    }
  }

  const load = () => {
    void apiGet<{ items: any[] }>('/complaints', { q, status, sla_state: sla, per_page: 100 })
      .then((d) => setItems(d.items ?? []))
      .catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [q, status, sla])

  const update = async () => {
    if (!modal) return
    try {
      await apiMutate('POST', `/complaints/${modal.id}/status`, { status: newStatus, note, satisfied })
      toast(`وضعیت شکایت ${modal.code} بروزرسانی شد`)
      setModal(null); setNote(''); load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  const open = items.filter((c) => !['satisfied', 'closed'].includes(c.status))
  const satisfiedCount = items.filter((c) => c.satisfied).length
  const breached = items.filter((c) => c.sla_state === 'breached').length

  return (
    <div className="space-y-5">
      <PageHead title="شکایات" sub="چرخه رسیدگی و ثبت رضایت مشتری — بند ۱-۵-۱-۵ و ۱-۵-۱-۸" actions={<><ExportMenu dataset="complaints" params={{ status }} label="خروجی" /><Btn s="sm" icon="plus" onClick={() => setCreateOpen(true)}>ثبت شکایت</Btn><Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn></>} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">کل شکایات</p><p className="mt-1 font-extrabold text-[19px] tnum">{fa(items.length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">در حال رسیدگی</p><p className="mt-1 font-extrabold text-[19px] tnum text-warn">{fa(open.length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">رضایت کسبشده</p><p className="mt-1 font-extrabold text-[19px] tnum text-ok">{fa(satisfiedCount)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">نقض SLA</p><p className="mt-1 font-extrabold text-[19px] tnum text-dan">{fa(breached)}</p></Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card className="xl:col-span-2">
          <CardHead icon="shieldAlert" title="توزیع وضعیت شکایات" />
          <Donut
            parts={Object.entries(COMPLAINT_STATUS_LABELS).map(([key, label], i) => ({
              label,
              value: items.filter((c) => c.status === key).length,
              color: `var(--${['info', 'warn', 'prime', 'acc', 'mut', 'ok', 'dan', 'mut'][i]})`,
            }))}
            centerLabel={faNum(items.length)}
            centerSub="کل شکایات"
          />
        </Card>
        <Card>
          <CardHead icon="target" title="نرخ کسب رضایت" sub="بند ۱-۵-۱-۸" />
          <div className="flex items-center gap-5">
            <Ring v={items.length ? (satisfiedCount / items.length) * 100 : 0} size={110} tone="var(--ok)" label={`${faNum(items.length ? Math.round(satisfiedCount / items.length * 100) : 0)}٪`} sub="رضایت" />
            <div className="text-[11.5px] text-mut leading-6">
              <p>کلیه اقدامات انجامشده، نتایج و مستندات در پرونده مشتری ثبت و به مدت حداقل یک سال نگهداری میشود.</p>
            </div>
          </div>
        </Card>
      </div>

      <Card pad={false}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">
          <div className="relative flex-1 min-w-52"><Icon n="search" s={15} c="text-faint absolute inset-y-0 start-3 my-auto" /><Input v={q} set={setQ} ph="جستجو در شکایات…" /></div>
          <div className="w-44"><Select v={status} set={setStatus} opts={statusOpts} ph="همه وضعیتها" /></div>
          <div className="w-36"><Select v={sla} set={setSla} opts={Object.entries(SLA_STATE_LABELS).map(([v, l]) => ({ v, l }))} ph="همه SLA" /></div>
        </div>
        <DataTable
          rows={items}
          dense
          pageSize={10}
          highlight={newId}
          onRow={(c) => navigate(`/crm/complaints/${c.id}`)}
          cols={[
            { k: 'code', l: 'کد', render: (c) => <span className="mono cell-ltr text-[11px] font-bold text-prime">{c.code}</span> },
            { k: 'customer_name', l: 'مشتری', render: (c) => <span className="font-bold text-ink">{c.customer_name}</span> },
            { k: 'subject', l: 'موضوع شکایت', render: (c) => <span className="max-w-[230px] inline-block truncate text-mut">{c.subject}</span> },
            { k: 'severity', l: 'شدت', render: (c) => <Badge tone={SEVERITY_TONE[c.severity] ?? 'mut'}>{labelOf(SEVERITY_LABELS, c.severity)}</Badge> },
            { k: 'status', l: 'وضعیت', render: (c) => <Badge tone={COMPLAINT_STATUS_TONE[c.status]} dot>{labelOf(COMPLAINT_STATUS_LABELS, c.status)}</Badge> },
            { k: 'sla_state', l: 'SLA', render: (c) => <Badge tone={SLA_STATE_TONE[c.sla_state]}>{labelOf(SLA_STATE_LABELS, c.sla_state)}</Badge> },
            { k: 'satisfied', l: 'رضایت', render: (c) => c.satisfied ? <Badge tone="ok" dot>بله</Badge> : <Badge tone="mut">نامشخص</Badge> },
            { k: 'followups', l: 'پیگیری', align: 'end', render: (c) => <span className="tnum text-mut">{fa(c.followups?.length ?? 0)}</span> },
          ]}
        />
      </Card>

      <Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="ثبت شکایت جدید"
        footer={<><Btn v="outline" s="sm" onClick={() => setCreateOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void createComplaint()} disabled={saving}>{saving ? 'در حال ثبت…' : 'ثبت شکایت'}</Btn></>}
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
          <Field label="شدت شکایت"><Select v={form.severity} set={(v) => setForm({ ...form, severity: v })} opts={SEVERITY_OPTS} /></Field>
          <Field label="موضوع" req><Input v={form.subject} set={(v) => setForm({ ...form, subject: v })} ph="خلاصه شکایت مشتری" /></Field>
          <div className="sm:col-span-2"><Field label="شرح شکایت"><Textarea v={form.description} set={(v) => setForm({ ...form, description: v })} ph="جزئیات، زمان و اثر مشاهده‌شده…" /></Field></div>
        </div>
      </Modal>

      <Modal open={!!modal} onClose={() => setModal(null)} title={`رسیدگی به شکایت ${modal?.code ?? ''}`}
        footer={<><Btn v="outline" s="sm" onClick={() => setModal(null)}>لغو</Btn><Btn s="sm" onClick={() => void update()}>ثبت اقدام</Btn></>}>
        <div className="space-y-4">
          <Field label="وضعیت جدید" req><Select v={newStatus} set={setNewStatus} opts={statusOpts} /></Field>
          <Field label="اقدام انجامشده / نتیجه" hint="در پرونده مشتری و لاگ ممیزی ثبت میشود">
            <Textarea v={note} set={setNote} rows={4} ph="اقدامات انجامشده را شرح دهید…" />
          </Field>
          <label className="inline-flex items-center gap-2 text-[12px] text-ink cursor-pointer">
            <input type="checkbox" checked={satisfied} onChange={(e) => setSatisfied(e.target.checked)} className="accent-prime" />
            مشتری از نتیجه ابراز رضایت نموده است
          </label>
        </div>
      </Modal>
    </div>
  )
}

export function ComplaintDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { toast } = useApp()
  const [data, setData] = useState<any>(null)
  const [modal, setModal] = useState(false)
  const [status, setStatus] = useState('investigating')
  const [note, setNote] = useState('')
  const [followAction, setFollowAction] = useState('')

  const load = () => {
    if (!id) return
    void apiGet<any>(`/complaints/${id}`).then(setData).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [id])

  const update = async () => {
    try {
      await apiMutate('POST', `/complaints/${id}/status`, { status, note })
      setModal(false); setNote(''); toast('وضعیت شکایت بروزرسانی شد'); load()
    } catch (e: any) { toast(e.message, 'dan') }
  }
  const addFollowup = async () => {
    if (!followAction.trim()) return
    try {
      await apiMutate('POST', `/complaints/${id}/followup`, { action: followAction, note: 'اقدام پیگیری ثبت شد.' })
      setFollowAction(''); toast('پیگیری ثبت شد'); load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  if (!data) return <div className="text-center py-20 text-mut text-[13px]">در حال بارگذاری پرونده شکایت…</div>

  return (
    <div className="space-y-5">
      <PageHead
        title={<span className="flex items-center gap-2"><span className="mono cell-ltr text-prime">{data.code}</span><span className="text-mut text-[15px]">— {data.subject}</span></span>}
        sub="گردش کار رسیدگی به شکایت و مستندات اقدامات اصلاحی"
        actions={<><Btn v="outline" s="sm" icon="chevS" onClick={() => navigate('/crm/complaints')}>بازگشت</Btn><Btn s="sm" icon="workflow" onClick={() => setModal(true)}>تغییر وضعیت</Btn></>}
      />
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <div className="xl:col-span-2 space-y-4">
          <Card>
            <div className="flex flex-wrap gap-2 mb-4">
              <Badge tone={COMPLAINT_STATUS_TONE[data.status]} dot>{labelOf(COMPLAINT_STATUS_LABELS, data.status)}</Badge>
              <Badge tone={SEVERITY_TONE[data.severity] ?? 'mut'}>{labelOf(SEVERITY_LABELS, data.severity)}</Badge>
              <Badge tone={SLA_STATE_TONE[data.sla_state]}>{labelOf(SLA_STATE_LABELS, data.sla_state)}</Badge>
              {data.satisfied && <Badge tone="ok" dot>رضایت کسبشده</Badge>}
            </div>
            <p className="text-[12.5px] text-mut leading-7">{data.description}</p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-6 mt-4">
              <KV k="علت ریشهای" v={data.root_cause || '—'} />
              <KV k="اقدام انجامشده" v={data.action_taken || '—'} />
              <KV k="مسئول رسیدگی" v={data.owner_name || '—'} />
              <KV k="ثبت شکایت" v={<span className="num-ltr tnum text-[11px]">{formatJalaliDateTime(data.created_at)}</span>} />
              <KV k="مهلت SLA" v={<span className="num-ltr tnum text-[11px]">{formatJalaliDateTime(data.sla_due_at)}</span>} />
              <KV k="درخواست مرتبط" v={<button onClick={() => data.request_id && navigate(`/crm/requests/${data.request_id}`)} className="text-prime font-bold mono cell-ltr text-[11px]">{data.request_code}</button>} />
            </div>
          </Card>

          <Card>
            <CardHead icon="sms" title="مکالمات مرتبط" sub={`${fa(data.messages?.length ?? 0)} پیام`} />
            <div className="space-y-3 max-h-96 overflow-y-auto">
              {(data.messages ?? []).map((m: any) => (
                <div key={m.id} className="bg-surface2 border border-line rounded-xl px-3.5 py-2.5">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[11px] font-bold">{m.actor_name}</span>
                    <span className="text-[9.5px] text-faint">{labelOf(ACTOR_LABELS, m.actor_type)}</span>
                    <span className="text-[9.5px] text-faint tnum ms-auto">{timeAgo(m.created_at)}</span>
                  </div>
                  <p className="text-[12px] leading-6 text-mut">{m.body}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>

        <div className="space-y-4">
          <Card>
            <CardHead icon="users" title="مشتری" />
            <div className="flex items-center gap-3 mb-4">
              <Avatar name={data.customer_name} hue={200} s={42} status="ok" />
              <div><p className="font-bold text-[13px]">{data.customer_name}</p><p className="text-[10px] text-faint mono cell-ltr">{data.customer?.code}</p></div>
            </div>
            <Btn v="soft" s="xs" className="w-full" icon="eye" onClick={() => navigate(`/crm/customers/${data.customer_id}`)}>پرونده ۳۶۰ درجه</Btn>
          </Card>
          <Card>
            <CardHead icon="history" title="پیگیریها" sub={`${fa(data.followups?.length ?? 0)} اقدام`} />
            <Timeline items={(data.followups ?? []).map((f: any) => ({
              title: f.action, sub: f.note, time: `${f.actor_name} · ${timeAgo(f.created_at)}`, tone: 'warn',
            }))} />
            <div className="mt-4 pt-4 border-t border-line flex gap-2">
              <Input v={followAction} set={setFollowAction} ph="اقدام جدید…" />
              <Btn s="sm" icon="plus" onClick={() => void addFollowup()}>افزودن</Btn>
            </div>
          </Card>
          {data.resolution_note && (
            <Card>
              <CardHead icon="check" title="نتیجه اقدام" />
              <p className="text-[12px] text-mut leading-6">{data.resolution_note}</p>
            </Card>
          )}
        </div>
      </div>

      <Modal open={modal} onClose={() => setModal(false)} title="تغییر وضعیت شکایت"
        footer={<><Btn v="outline" s="sm" onClick={() => setModal(false)}>لغو</Btn><Btn s="sm" onClick={() => void update()}>تأیید و ثبت</Btn></>}>
        <div className="space-y-4">
          <Field label="وضعیت" req><Select v={status} set={setStatus} opts={statusOpts} /></Field>
          <Field label="نتیجه و مستندات"><Textarea v={note} set={setNote} rows={4} ph="اقدامات و نتایج ثبتشده…" /></Field>
        </div>
      </Modal>
    </div>
  )
}
