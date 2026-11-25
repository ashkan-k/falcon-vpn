import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, IconBtn, Input, Select, Modal, Field, KV } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Donut, HBar } from '../components/charts'
import { Icon } from '../components/icons'
import { apiGet, apiMutate, downloadFile } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, labelOf, CALL_STATUS_LABELS, CALL_STATUS_TONE, CHANNEL_LABELS, DIRECTION_LABELS, IVR_KEY_LABELS } from '../lib/labels'
import { formatJalaliDateTime, formatJalaliDate, formatClock, timeAgo } from '../lib/jalali'

export function CallsPage() {
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [status, setStatus] = useState('')
  const [ivrKey, setIvrKey] = useState('')
  const [modal, setModal] = useState(false)
  const [newId, setNewId] = useState<number | null>(null)
  const [saving, setSaving] = useState(false)
  const [dialing, setDialing] = useState<number | null>(null)
  const [form, setForm] = useState({ phone: '', customer_code: '', ivr_key: '0', status: 'answered', duration_sec: '120', notes: '' })

  const load = () => {
    void apiGet<{ items: any[] }>('/calls', { q, status, ivr_key: ivrKey, per_page: 100 })
      .then((d) => setItems(d.items ?? [])).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [q, status, ivrKey])

  const dial = async (call: any) => {
    setDialing(call.id)
    try {
      const r = await apiMutate<any>('POST', '/integrations/novatel/dial', { to: call.phone })
      toast(`تماس با ${call.phone} از شمارهٔ ${r.from} برقرار شد`, 'ok')
    } catch (e: any) {
      toast(e?.message || 'برقراری تماس ناموفق بود', 'dan')
    } finally {
      setDialing(null)
    }
  }

  const playRecording = (call: any) => {
    void downloadFile(`/calls/${call.id}/recording`, `${call.call_id}.mp3`)
      .then(() => toast('فایل ضبط مکالمه دانلود شد', 'ok'))
      .catch((e: any) => toast(e?.message || 'دانلود ضبط مکالمه ناموفق بود', 'dan'))
  }

  const create = async () => {
    if (!form.phone.trim()) {
      toast('شمارهٔ تماس الزامی است.', 'dan')
      return
    }
    setSaving(true)
    try {
      const created = await apiMutate<any>('POST', '/calls', {
        phone: form.phone.trim(),
        customer_code: form.customer_code.trim() || null,
        ivr_key: form.ivr_key,
        ivr_path: `منو اصلی → ${labelOf(IVR_KEY_LABELS, form.ivr_key)}`,
        status: form.status,
        duration_sec: Number(form.duration_sec) || 0,
        notes: form.notes,
      })
      toast(`تماس ${created.call_id} ثبت شد و در ابتدای فهرست قرار گرفت.`)
      setModal(false)
      setForm({ phone: '', customer_code: '', ivr_key: '0', status: 'answered', duration_sec: '120', notes: '' })
      setQ('')
      setStatus('')
      setIvrKey('')
      setNewId(created.id)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSaving(false)
    }
  }

  const answered = items.filter((c) => c.status === 'answered')
  const avgDuration = answered.length ? answered.reduce((s, c) => s + (c.duration_sec ?? 0), 0) / answered.length : 0

  return (
    <div className="space-y-5">
      <PageHead title="تماسها" sub="لاگ کامل مکالمات، مسیر تلفن گویا و نتایج — بند ۵-۳-۲ و ۶-۱"
        actions={<><ExportMenu dataset="calls" params={{ status }} label="خروجی" /><Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn><Btn s="sm" icon="plus" onClick={() => setModal(true)}>ثبت تماس</Btn></>} />

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">کل تماسها</p><p className="font-extrabold text-[19px] tnum mt-1">{fa(items.length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">پاسخ دادهشده</p><p className="font-extrabold text-[19px] tnum mt-1 text-ok">{fa(answered.length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">رهاشده / بیپاسخ</p><p className="font-extrabold text-[19px] tnum mt-1 text-dan">{fa(items.filter((c) => ['abandoned', 'missed'].includes(c.status)).length)}</p></Card>
        <Card className="!p-4"><p className="text-[11px] text-mut font-semibold">میانگین مدت مکالمه</p><p className="font-extrabold text-[19px] tnum mt-1">{formatClock(avgDuration)}</p></Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card className="xl:col-span-2">
          <CardHead icon="keypad" title="توزیع تماسها بر حسب منوی IVR" sub="بند ۶-۱ و ۶-۲" />
          <HBar items={Object.entries(IVR_KEY_LABELS).map(([key, label]) => ({
            label,
            value: items.filter((c) => c.ivr_key === key).length,
          }))} />
        </Card>
        <Card>
          <CardHead icon="phone" title="وضعیت پاسخگویی" />
          <Donut parts={Object.entries(CALL_STATUS_LABELS).map(([key, label], i) => ({
            label, value: items.filter((c) => c.status === key).length,
            color: `var(--${['ok', 'dan', 'warn', 'mut', 'info'][i]})`,
          }))} centerLabel={faNum(items.length)} centerSub="تماس" />
        </Card>
      </div>

      <Card pad={false}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">
          <div className="relative flex-1 min-w-52"><Icon n="search" s={15} c="text-faint absolute inset-y-0 start-3 my-auto" /><Input v={q} set={setQ} ph="جستجو بر اساس شماره، کد تماس یا مشتری…" /></div>
          <div className="w-40"><Select v={status} set={setStatus} opts={Object.entries(CALL_STATUS_LABELS).map(([v, l]) => ({ v, l }))} ph="همه وضعیتها" /></div>
          <div className="w-44"><Select v={ivrKey} set={setIvrKey} opts={Object.entries(IVR_KEY_LABELS).map(([v, l]) => ({ v, l }))} ph="همه گزینهها" /></div>
        </div>
        <DataTable
          rows={items}
          dense
          pageSize={10}
          highlight={newId}
          cols={[
            { k: 'call_id', l: 'کد تماس', render: (c) => <span className="mono cell-ltr text-[11px] font-bold text-prime">{c.call_id}</span> },
            { k: 'customer_name', l: 'مشتری', render: (c) => <span className="font-bold text-ink">{c.customer_name || c.phone}</span> },
            { k: 'phone', l: 'شماره', render: (c) => <span className="mono cell-ltr text-[11px] text-mut">{c.phone}</span> },
            { k: 'direction', l: 'جهت', render: (c) => <Badge tone="mut">{labelOf(DIRECTION_LABELS, c.direction)}</Badge> },
            { k: 'ivr_key', l: 'مسیر IVR', render: (c) => <span className="text-[11px] text-mut">{labelOf(IVR_KEY_LABELS, c.ivr_key)}</span> },
            { k: 'agent_name', l: 'کارشناس', render: (c) => <span className="text-[11px] text-mut">{c.agent_name || '—'}</span> },
            { k: 'status', l: 'وضعیت', render: (c) => <Badge tone={CALL_STATUS_TONE[c.status]} dot>{labelOf(CALL_STATUS_LABELS, c.status)}</Badge> },
            { k: 'recording_path', l: 'ضبط مکالمه', align: 'center', render: (c) => c.recording_path ? <button onClick={() => playRecording(c)} className="leading-4 group" title="دانلود فایل ضبط"><Badge tone="ok" dot>ذخیره‌شده</Badge><p className="text-[9px] text-faint num-ltr mt-0.5 group-hover:text-prime">تا {c.recording_until ? formatJalaliDate(c.recording_until) : '—'}</p></button> : <Badge tone="dan">ندارد</Badge> },
            { k: 'duration_sec', l: 'مدت', align: 'end', render: (c) => <span className="tnum mono text-[11px]">{formatClock(c.duration_sec)}</span> },
            { k: 'csat_score', l: 'رضایت', align: 'end', render: (c) => c.csat_score ? <Badge tone={c.csat_score >= 4 ? 'ok' : 'dan'}>{fa(c.csat_score)}</Badge> : <span className="text-faint">—</span> },
            { k: 'started_at', l: 'زمان تماس', align: 'end', render: (c) => <span className="text-[10.5px] text-faint num-ltr">{formatJalaliDateTime(c.started_at)}</span> },
            { k: 'actions', l: '', align: 'center', render: (c) => <IconBtn icon="phone" label="تماس کلیکی" className={dialing === c.id ? 'opacity-50 pointer-events-none' : ''} onClick={() => void dial(c)} s={28} /> },
          ]}
        />
      </Card>

      <Modal open={modal} onClose={() => setModal(false)} title="ثبت تماس جدید"
        footer={<><Btn v="outline" s="sm" onClick={() => setModal(false)}>لغو</Btn><Btn s="sm" onClick={() => void create()} disabled={saving}>{saving ? 'در حال ثبت…' : 'ثبت تماس'}</Btn></>}>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="شماره تماس" req><Input v={form.phone} set={(v) => setForm({ ...form, phone: v })} ph="09121234567" ltr /></Field>
          <Field label="کد مشتری (اختیاری)"><Input v={form.customer_code} set={(v) => setForm({ ...form, customer_code: v })} ph="C-10240" ltr /></Field>
          <Field label="گزینه IVR"><Select v={form.ivr_key} set={(v) => setForm({ ...form, ivr_key: v })} opts={Object.entries(IVR_KEY_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="وضعیت"><Select v={form.status} set={(v) => setForm({ ...form, status: v })} opts={Object.entries(CALL_STATUS_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="مدت تماس (ثانیه)"><Input v={form.duration_sec} set={(v) => setForm({ ...form, duration_sec: v })} ltr /></Field>
          <div className="sm:col-span-2"><Field label="یادداشت"><Input v={form.notes} set={(v) => setForm({ ...form, notes: v })} ph="خلاصه مکالمه…" /></Field></div>
        </div>
      </Modal>
    </div>
  )
}
