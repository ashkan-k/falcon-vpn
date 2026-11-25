import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, Segmented, DataTable, Tabs } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { BarChart, LineChart, Donut } from '../components/charts'
import { Icon } from '../components/icons'
import { apiGet, downloadFile } from '../lib/api'
import { KpiBody } from './kpi'
import { useApp } from '../lib/store'
import { fa, faNum, percent, REQUEST_TYPE_LABELS, labelOf } from '../lib/labels'

export function ReportsPage() {
  const { toast } = useApp()
  const [range, setRange] = useState('30d')
  const [groupBy, setGroupBy] = useState('day')
  const [type, setType] = useState('all')
  const [series, setSeries] = useState<any[]>([])
  const [summary, setSummary] = useState<any>({})
  const [loading, setLoading] = useState(true)
  const [tab, setTab] = useState<'periodic' | 'kpi'>('periodic')

  const load = () => {
    setLoading(true)
    void Promise.all([
      apiGet<{ series: any[] }>('/reports/series', { range, group_by: groupBy, type }),
      apiGet<any>('/reports/summary'),
    ]).then(([s, su]) => { setSeries(s.series ?? []); setSummary(su) })
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [range, groupBy, type])

  const total = series.reduce((s, x) => s + (x.requests ?? 0), 0)
  const totalCalls = series.reduce((s, x) => s + (x.calls ?? 0), 0)
  const totalComplaints = series.reduce((s, x) => s + (x.complaints ?? 0), 0)

  return (
    <div className="space-y-5">
      <PageHead
        title="گزارشها"
        sub="گزارشگیری تفکیکی بر حسب سال، ماه، هفته، روز و ساعت — بند ۱-۵-۱-۶، ۶-۴ و ۷-۴"
        actions={
          <>
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>
            <ExportMenu dataset="reports" params={{ range, group_by: groupBy, type }} label="خروجی" />
          </>
        }
      />

      <Tabs v={tab} set={(v) => setTab(v as 'periodic' | 'kpi')} opts={[
        { v: 'periodic', l: 'گزارش دوره‌ای' },
        { v: 'kpi', l: 'شاخص‌های عملیاتی' },
      ]} />

      {tab === 'kpi' && <KpiBody embedded />}

      {tab === 'periodic' && (
      <>
      <Card className="bg-side text-sideink !border-sideline">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-2 text-[11.5px] font-bold text-white"><Icon n="filter" s={15} c="text-accb" /> فیلترهای گزارش</span>
          <Segmented size="sm" v={range} set={setRange} opts={[{ v: '24h', l: '۲۴ ساعت' }, { v: '7d', l: '۷ روز' }, { v: '30d', l: '۳۰ روز' }, { v: '90d', l: '۹۰ روز' }, { v: '1y', l: '۱ سال' }]} />
          <Segmented size="sm" v={groupBy} set={setGroupBy} opts={[{ v: 'hour', l: 'ساعت' }, { v: 'day', l: 'روز' }, { v: 'week', l: 'هفته' }, { v: 'month', l: 'ماه' }, { v: 'year', l: 'سال' }]} />
          <select value={type} onChange={(e) => setType(e.target.value)} className="h-7 px-2 rounded-lg bg-side2 border border-sideline text-[11px] text-sideink outline-none">
            <option value="all">همه انواع</option>
            {Object.entries(REQUEST_TYPE_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
          {loading && <span className="text-[10.5px] text-sidemut">در حال بارگذاری…</span>}
        </div>
      </Card>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[
          { l: 'درخواستها در بازه', v: faNum(total), tone: 'text-ink' },
          { l: 'تماسها در بازه', v: faNum(totalCalls), tone: 'text-info' },
          { l: 'شکایات در بازه', v: faNum(totalComplaints), tone: 'text-dan' },
          { l: 'رعایت SLA', v: percent(summary.sla_compliance ?? 0), tone: 'text-ok' },
        ].map((s, i) => <Card key={i} className="!p-4"><p className="text-[11px] text-mut font-semibold">{s.l}</p><p className={`mt-1 font-extrabold text-[19px] tnum ${s.tone}`}>{s.v}</p></Card>)}
      </div>

      <Card>
        <CardHead icon="chart" title={`گزارش تجمیعی — تفکیک ${({ hour: 'ساعتی', day: 'روزانه', week: 'هفتگی', month: 'ماهانه', year: 'سالانه' } as any)[groupBy]}`} sub={`${fa(series.length)} بازه زمانی · کلیه مبالغ و مقادیر بر اساس داده زنده`} />
        <BarChart
          data={series.map((s) => s.requests)}
          second={series.map((s) => s.calls)}
          labels={series.map((s) => s.label)}
          l1="درخواستها"
          l2="تماسها"
          h={260}
        />
      </Card>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card className="xl:col-span-2">
          <CardHead icon="clock" title="روند میانگین زمان پاسخ" sub="بر حسب بازه زمانی (دقیقه)" />
          <LineChart data={series.map((s) => s.avg_response_min || 0)} labels={series.map((s) => s.label)} h={210} id="resp" tone="var(--warn)" />
        </Card>
        <Card>
          <CardHead icon="smile" title="رضایت و نقض SLA" />
          <Donut parts={[
            { label: 'پاسخ در مهلت', value: total - series.reduce((s, x) => s + (x.sla_breached ?? 0), 0), color: 'var(--ok)' },
            { label: 'نقض SLA', value: series.reduce((s, x) => s + (x.sla_breached ?? 0), 0), color: 'var(--dan)' },
          ]} centerLabel={`${faNum(Math.round((summary.sla_compliance ?? 0)))}٪`} centerSub="رعایت SLA" />
        </Card>
      </div>

      <Card pad={false}>
        <CardHead icon="listLog" title="جدول تفصیلی دورهها" sub="قابل ارجاع به سطوح بالاتر اجرایی — بند ۱-۵-۱-۶" />
        <DataTable
          rows={series}
          dense
          pageSize={12}
          cols={[
            { k: 'label', l: 'بازه', render: (s) => <span className="font-bold text-ink">{s.label}</span> },
            { k: 'requests', l: 'درخواستها', align: 'end', render: (s) => <span className="tnum">{faNum(s.requests)}</span> },
            { k: 'calls', l: 'تماسها', align: 'end', render: (s) => <span className="tnum">{faNum(s.calls)}</span> },
            { k: 'answered', l: 'پاسخ دادهشده', align: 'end', render: (s) => <span className="tnum">{faNum(s.answered)}</span> },
            { k: 'complaints', l: 'شکایات', align: 'end', render: (s) => <span className="tnum text-dan">{faNum(s.complaints)}</span> },
            { k: 'sla_breached', l: 'نقض SLA', align: 'end', render: (s) => <span className="tnum text-warn">{faNum(s.sla_breached)}</span> },
            { k: 'avg_response_min', l: 'میانگین پاسخ', align: 'end', render: (s) => <span className="tnum">{faNum(s.avg_response_min)} دقیقه</span> },
            { k: 'csat', l: 'رضایت', align: 'end', render: (s) => <Badge tone={s.csat >= 4 ? 'ok' : s.csat >= 3 ? 'warn' : 'dan'}>{faNum(s.csat)}</Badge> },
          ]}
        />
      </Card>

      <Card>
        <CardHead icon="verify" title="گزارش ارزیابی مرکز تماس" sub="بند ۷-۴ — نگهداری سوابق به مدت حداقل ۲ سال" />
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
          {[
            ['درخواستها', faNum(summary.total_requests ?? 0)],
            ['تماسها', faNum(summary.total_calls ?? 0)],
            ['شکایات', faNum(summary.total_complaints ?? 0)],
            ['نرخ پاسخ', percent(summary.answered_rate ?? 0)],
            ['میانگین پاسخ', `${faNum(summary.avg_response ?? 0)} دقیقه`],
            ['رضایت کلی', `${faNum(summary.csat ?? 0)} / ۵`],
          ].map(([l, v], i) => (
            <div key={i} className="bg-surface2/60 border border-line rounded-xl px-3 py-3">
              <p className="text-[10.5px] text-mut">{l}</p>
              <p className="font-extrabold text-[15px] tnum mt-1">{v}</p>
            </div>
          ))}
        </div>
      </Card>
      </>
      )}
    </div>
  )
}
