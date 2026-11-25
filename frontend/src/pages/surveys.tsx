import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Input, Select, Field, Textarea, Modal, Ring, KV } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { BarChart } from '../components/charts'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, labelOf, SATISFACTION_LABELS } from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

const scoreTone = (s: number) => s >= 4 ? 'ok' : s === 3 ? 'warn' : 'dan'

export function SurveysPage() {
  const { toast } = useApp()
  const [data, setData] = useState<any>({ items: [], summary: {} })
  const [score, setScore] = useState('')
  const [status, setStatus] = useState('')
  const [modal, setModal] = useState<any>(null)
  const [note, setNote] = useState('')
  const [newStatus, setNewStatus] = useState('in_progress')

  const load = () => {
    void apiGet<any>('/surveys', { score, followup_status: status, per_page: 100 }).then(setData).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [score, status])

  const followup = async () => {
    if (!modal) return
    try {
      await apiMutate('POST', `/surveys/${modal.id}/followup`, { followup_status: newStatus, followup_note: note })
      toast('پیگیری نارضایتی ثبت شد'); setModal(null); setNote(''); load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  const summary = data.summary ?? {}
  const distribution = summary.distribution ?? {}

  return (
    <div className="space-y-5">
      <PageHead title="نظرسنجی و رضایت مشتری" sub="سنجش رضایت از هر کارشناس در انتهای تماس و پیگیری نارضایتی — بند ۵-۳-۱ و ۶-۷"
        actions={<><ExportMenu dataset="surveys" label="خروجی" /><Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn></>} />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card>
          <CardHead icon="smile" title="میانگین امتیاز" sub="CSAT کلی" />
          <div className="flex items-center gap-5">
            <Ring v={(summary.average ?? 0) / 5 * 100} size={112} tone="var(--ok)" label={`${faNum(summary.average ?? 0)} / ۵`} sub="امتیاز" />
            <div className="space-y-2 text-[11.5px] text-mut">
              <p>تعداد نظرسنجی: <b className="text-ink tnum">{faNum(summary.count ?? 0)}</b></p>
              <p>نیازمند پیگیری: <b className="text-dan tnum">{faNum(summary.needs_followup ?? 0)}</b></p>
              <p className="leading-5">بر اساس بند ۶-۷ کلیه نظرسنجیها به تماس و کارشناس متصل هستند.</p>
            </div>
          </div>
        </Card>
        <Card className="xl:col-span-2">
          <CardHead icon="chart" title="توزیع امتیازها" sub="از ۱ (خیلی ناراضی) تا ۵ (خیلی راضی)" />
          <BarChart data={[1, 2, 3, 4, 5].map((s) => Number(distribution[String(s)] ?? distribution[s] ?? 0))}
            labels={['۱', '۲', '۳', '۴', '۵']} h={180} />
        </Card>
      </div>

      {(summary.by_agent ?? []).length > 0 && (
        <Card>
          <CardHead icon="users" title="رضایت بر حسب کارشناس" sub="بند ۵-۳-۱ — سنجش عملکرد کارشناسان" />
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {summary.by_agent.slice(0, 8).map((a: any, i: number) => (
              <div key={i} className="bg-surface2/60 border border-line rounded-xl px-3.5 py-3">
                <p className="text-[11px] font-bold text-ink truncate">{a.name}</p>
                <p className="mt-1.5 font-extrabold text-[17px] tnum text-prime">{faNum(a.average)} <span className="text-[10px] text-faint">/ ۵</span></p>
                <p className="text-[10px] text-faint tnum">{faNum(a.count)} نظرسنجی</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Card pad={false}>
        <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">
          <div className="relative flex-1 min-w-52"><Icon n="search" s={15} c="text-faint absolute inset-y-0 start-3 my-auto" /><Input v="" set={() => undefined} ph="لیست کلیه نظرسنجیهای ثبتشده" /></div>
          <div className="w-36"><Select v={score} set={setScore} opts={[1, 2, 3, 4, 5].map((s) => ({ v: String(s), l: `${fa(s)} ستاره` }))} ph="همه امتیازها" /></div>
          <div className="w-44"><Select v={status} set={setStatus} opts={[{ v: 'open', l: 'پیگیری باز' }, { v: 'in_progress', l: 'در حال پیگیری' }, { v: 'resolved', l: 'حلشده' }, { v: 'not_needed', l: 'نیازی نیست' }]} ph="همه وضعیتها" /></div>
        </div>
        <DataTable
          rows={data.items ?? []}
          dense
          pageSize={10}
          cols={[
            { k: 'call_code', l: 'کد تماس', render: (s) => <span className="mono cell-ltr text-[11px] text-prime">{s.call_code || '—'}</span> },
            { k: 'customer_name', l: 'مشتری', render: (s) => <span className="font-bold text-ink">{s.customer_name}</span> },
            { k: 'agent_name', l: 'کارشناس', render: (s) => <span className="text-[11px] text-mut">{s.agent_name || 'ثبت دستی، بدون کارشناس'}</span> },
            { k: 'score', l: 'امتیاز', render: (s) => <Badge tone={scoreTone(s.score)}>{'★'.repeat(s.score)}<span className="text-faint">{'☆'.repeat(5 - s.score)}</span></Badge> },
            { k: 'level', l: 'سطح', render: (s) => <span className="text-[11px] text-mut">{labelOf(SATISFACTION_LABELS, s.level)}</span> },
            { k: 'followup_status', l: 'پیگیری', render: (s) => <Badge tone={['open', 'in_progress'].includes(s.followup_status) ? 'warn' : 'mut'}>{s.followup_status === 'open' ? 'باز' : s.followup_status === 'in_progress' ? 'در حال پیگیری' : s.followup_status === 'resolved' ? 'حلشده' : 'نیازی نیست'}</Badge> },
            { k: 'created_at', l: 'زمان', align: 'end', render: (s) => <span className="text-[10.5px] text-faint tnum">{timeAgo(s.created_at)}</span> },
          ]}
          footer={
            <Btn v="ghost" s="xs" icon="plus" onClick={() => {
              const target = (data.items ?? []).find((s: any) => ['open', 'in_progress'].includes(s.followup_status))
              if (target) { setModal(target); setNewStatus(target.followup_status === 'open' ? 'in_progress' : 'resolved') }
              else toast('موردی نیازمند پیگیری وجود ندارد', 'info')
            }}>پیگیری نارضایتی</Btn>
          }
        />
      </Card>

      <Modal open={!!modal} onClose={() => setModal(null)} title={`پیگیری نظرسنجی ${modal?.customer_name ?? ''}`}
        footer={<><Btn v="outline" s="sm" onClick={() => setModal(null)}>لغو</Btn><Btn s="sm" onClick={() => void followup()}>ثبت پیگیری</Btn></>}>
        <div className="space-y-4">
          <KV k="امتیاز مشتری" v={<Badge tone={scoreTone(modal?.score ?? 3)}>{fa(modal?.score ?? 3)} / ۵</Badge>} />
          <KV k="نظر مشتری" v={<span className="text-[11px] text-mut max-w-72">{modal?.comment}</span>} />
          <Field label="وضعیت پیگیری"><Select v={newStatus} set={setNewStatus} opts={[{ v: 'in_progress', l: 'در حال پیگیری' }, { v: 'resolved', l: 'حلشده' }]} /></Field>
          <Field label="اقدام انجامشده"><Textarea v={note} set={setNote} rows={3} ph="اقدام اصلاحی و نتیجه…" /></Field>
        </div>
      </Modal>
    </div>
  )
}
