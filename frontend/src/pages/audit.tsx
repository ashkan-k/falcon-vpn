import { useEffect, useMemo, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Input, Select, StatStrip } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

/** کلیدهای فنی تنظیمات که ممکن است در لاگ ممیزی به‌عنوان هدف ثبت شوند */
const SETTING_LABELS: Record<string, string> = {
  sla_first_response: 'مهلت پاسخ اولیه (دقیقه)',
  sla_resolution: 'مهلت حل نهایی (ساعت)',
  sla_warning_ratio: 'آستانه هشدار SLA (٪)',
  ivr_timeout: 'زمان انتظار منوی تلفن گویا (ثانیه)',
  survey_enabled: 'نظرسنجی انتهای تماس',
  escalation_email: 'ایمیل ارجاع اضطراری',
}

const ACTION_OPTIONS = [
  { v: 'ورود', l: 'ورود به پنل' },
  { v: 'درخواست', l: 'درخواستها' },
  { v: 'شکایت', l: 'شکایات' },
  { v: 'پاسخ', l: 'ارسال پاسخ' },
  { v: 'تنظیمات', l: 'تنظیمات' },
  { v: 'کاربر', l: 'کاربران' },
  { v: 'گزارش', l: 'گزارشها' },
]

function downloadCsv(rows: any[]) {
  const head = ['زمان', 'کاربر', 'اقدام', 'موجودیت', 'هدف', 'آدرس IP', 'وضعیت']
  const esc = (v: unknown) => `"${String(v ?? '').replace(/"/g, '""')}"`
  const lines = [
    head.map(esc).join(','),
    ...rows.map((r) =>
      [
        r.created_at ?? '',
        r.actor_name ?? r.actor ?? '',
        r.action ?? '',
        r.entity ?? '',
        r.target ?? '',
        r.ip ?? '',
        r.status ?? '',
      ]
        .map(esc)
        .join(','),
    ),
  ]
  const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `finopal-audit-${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export function AuditPage() {
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [q, setQ] = useState('')
  const [action, setAction] = useState('')
  const [status, setStatus] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')

  const load = () => {
    void apiGet<any>('/audit-logs', { action, status, from, to })
      .then((d) => setItems(d.items ?? []))
      .catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [action, status, from, to])

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase()
    return items.filter((r) => {
      if (!s) return true
      return `${r.actor_name ?? r.actor} ${r.action} ${r.entity} ${r.target} ${r.ip}`.toLowerCase().includes(s)
    })
  }, [items, q])

  const success = filtered.filter((r) => r.status === 'success').length
  const failed = filtered.filter((r) => r.status === 'failed').length
  const actors = new Set(filtered.map((r) => r.actor_name ?? r.actor)).size
  const last24 = filtered.filter((r) => {
    const t = new Date(r.created_at).getTime()
    return Date.now() - t < 86400000
  }).length

  return (
    <div className="space-y-5">
      <PageHead
        title="لاگ ممیزی"
        sub="ثبت تمامی تغییرات و اقدامات حساس بر روی درخواستها، کاربران و تنظیمات — بند ۱-۵-۱-۴"
        actions={
          <>
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>
            <ExportMenu dataset="audit" params={{ action, status, from, to }} label="خروجی" />
          </>
        }
      />

      <StatStrip
        items={[
          { label: 'کل رویدادها', value: faNum(filtered.length), tone: 'prime' },
          { label: 'موفق', value: faNum(success), tone: 'ok' },
          { label: 'ناموفق', value: faNum(failed), tone: 'dan' },
          { label: '۲۴ ساعت اخیر', value: faNum(last24), tone: 'info' },
        ]}
      />

      <Card>
        <CardHead
          icon="eye"
          title="رخدادهای ثبتشده"
          sub={`${faNum(filtered.length)} رخداد — ${faNum(actors)} کاربر مؤثر`}
          actions={<Badge tone="mut" dot>غیرقابل ویرایش</Badge>}
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 mb-4">
          <div className="lg:col-span-2">
            <Input v={q} set={setQ} ph="جستجو در لاگ…" prefix={<Icon n="search" s={15} />} />
          </div>
          <Select v={action} set={setAction} ph="همه اقدامات" opts={ACTION_OPTIONS} />
          <Select
            v={status}
            set={setStatus}
            ph="همه وضعیتها"
            opts={[
              { v: 'success', l: 'موفق' },
              { v: 'failed', l: 'ناموفق' },
            ]}
          />
          <div className="flex items-center gap-2">
            <Input v={from} set={setFrom} type="date" ltr ph="از تاریخ" />
            <Input v={to} set={setTo} type="date" ltr ph="تا تاریخ" />
          </div>
        </div>

        <DataTable
          rows={filtered}
          pageSize={10}
          cols={[
            {
              k: 'created_at',
              l: 'زمان',
              render: (r) => (
                <div>
                  <p className="num-ltr tnum text-[11.5px] text-ink">{fa(formatJalaliDateTime(r.created_at))}</p>
                  <p className="text-[10px] text-faint">{timeAgo(r.created_at)}</p>
                </div>
              ),
            },
            {
              k: 'actor',
              l: 'کاربر',
              render: (r) => <span className="font-bold text-ink">{r.actor_name ?? r.actor ?? 'سیستم'}</span>,
            },
            {
              k: 'action',
              l: 'اقدام',
              render: (r) => (
                <Badge tone={r.action?.includes('حذف') ? 'dan' : r.action?.includes('تغییر') ? 'warn' : 'prime'}>
                  {r.action}
                </Badge>
              ),
            },
            { k: 'entity', l: 'موجودیت', render: (r) => <span className="text-mut">{r.entity ?? '—'}</span> },
            {
              k: 'target',
              l: 'هدف',
              render: (r) => <span className="text-[11px] text-ink">{SETTING_LABELS[String(r.target)] ?? (r.target && /[\u0600-\u06FF]/.test(String(r.target)) ? r.target : '—')}</span>,
            },
            {
              k: 'ip',
              l: 'آدرس IP',
              render: (r) => <span className="mono text-[11px] text-mut" dir="ltr" style={{ textAlign: 'start' }}>{r.ip ?? '—'}</span>,
            },
            {
              k: 'status',
              l: 'وضعیت',
              align: 'center',
              render: (r) => <Badge tone={r.status === 'success' ? 'ok' : 'dan'} dot>{r.status === 'success' ? 'موفق' : 'ناموفق'}</Badge>,
            },
          ]}
          expand={(r) => (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-[11.5px]">
              <div>
                <p className="text-[10.5px] font-bold text-faint mb-1">مرورگر / عامل کاربر</p>
                <p className="text-mut leading-5" dir="ltr" style={{ textAlign: 'start' }}>{r.user_agent || '—'}</p>
              </div>
              <div>
                <p className="text-[10.5px] font-bold text-faint mb-1">جزئیات تغییرات</p>
                <pre className="bg-surface border border-line rounded-lg p-2.5 text-[10.5px] text-mut overflow-x-auto mono" dir="ltr" style={{ textAlign: 'start' }}>
                  {r.meta ? JSON.stringify(r.meta, null, 2) : 'ثبت نشده'}
                </pre>
              </div>
            </div>
          )}
          empty={<div className="py-10 text-[12px] text-mut">رخدادی با این فیلترها یافت نشد.</div>}
        />
      </Card>

      <Card className="bg-warnsoft/40 border-warn/20">
        <div className="flex items-start gap-3">
          <span className="w-9 h-9 rounded-xl bg-warn text-white flex items-center justify-center shrink-0"><Icon n="lock" s={17} /></span>
          <div>
            <p className="text-[13px] font-bold text-ink">محافظت از سوابق ممیزی</p>
            <p className="text-[11.5px] text-mut mt-1 leading-6">
              رویدادها تنها توسط سامانه درج میشوند و از طریق رابط کاربری قابل حذف یا ویرایش نیستند. نگهداری این سوابق مطابق بند ۱-۵-۱-۴ حداقل ۲ سال و مطابق سیاست نگهداری سوابق است.
            </p>
          </div>
        </div>
      </Card>
    </div>
  )
}
