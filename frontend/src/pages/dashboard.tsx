import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHead } from '../admin/layout'
import { Card, CardHead, StatCard, Badge, Btn, Progress } from '../components/ui'
import { Icon } from '../components/icons'
import { BarChart, Donut, HeatRow, LineChart, HBar } from '../components/charts'
import { useApp } from '../lib/store'
import { apiGet, getUser } from '../lib/api'
import { fa, faNum, labelOf, REQUEST_STATUS_LABELS, REQUEST_STATUS_TONE, REQUEST_TYPE_LABELS, toman } from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

type Dash = {
  kpis: Record<string, number>
  requests_by_type: Record<string, number>
  requests_by_status: Record<string, number>
  trend: { date: string; requests: number; calls: number; complaints: number }[]
  recent_requests: any[]
  top_agents: { name: string; resolved: number }[]
  hour_heat: Record<string, number>
}

export function DashboardPage() {
  const navigate = useNavigate()
  const { toast } = useApp()
  const [data, setData] = useState<Dash | null>(null)
  const [loading, setLoading] = useState(true)
  const [range, setRange] = useState('14d')
  const user = getUser()

  const load = () => {
    setLoading(true)
    void apiGet<Dash>('/dashboard')
      .then(setData)
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [])

  const k = data?.kpis ?? {}
  const trend = data?.trend ?? []
  const statusEntries = Object.entries(data?.requests_by_status ?? {})
  const typeEntries = Object.entries(data?.requests_by_type ?? {}).sort((a, b) => b[1] - a[1])
  const toneList = ['prime', 'acc', 'info', 'warn', 'ok', 'dan', 'mut']

  return (
    <div className="space-y-5">
      <PageHead
        title={<>سلام، {user?.name?.split(' ')[0] ?? 'مدیر'} 👋</>}
        sub="نمای کلی از عملیات مرکز تماس و ارتباط با مشتریان فینوپال"
        actions={
          <>
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>بهروزرسانی</Btn>
            <Btn s="sm" icon="plus" onClick={() => navigate('/crm/requests')}>مشاهده درخواستها</Btn>
          </>
        }
      />

      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 bg-side side-texture text-sideink rounded-2xl px-4 py-3">
        <span className="inline-flex items-center gap-2 text-[12px] font-bold text-white">
          <span className="w-2 h-2 rounded-full bg-ok pulse-dot" /> اتصال به سرویس CRM
        </span>
        <span className="text-[11px] text-sidemut">بند ۶-۳ الزامات شاپرک — ثبت و پیگیری متمرکز درخواستها</span>
        <span className="ms-auto inline-flex items-center gap-2">
          <Badge tone="ok" dot className="!bg-ok/15 !text-ok">زنده</Badge>
          <span className="text-[11px] text-sidemut tnum">نقض SLA: {fa(k.sla_breached ?? 0)}</span>
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 stagger">
        <StatCard label="درخواستهای باز" value={k.open_requests ?? 0} unit="مورد" icon="ticket" spark={trend.map((t) => t.requests)} />
        <StatCard label="شکایات در حال رسیدگی" value={k.open_complaints ?? 0} unit="مورد" icon="shieldAlert" tone="acc" spark={trend.map((t) => t.complaints)} />
        <StatCard label="تماسهای امروز" value={k.calls_today ?? 0} unit="تماس" icon="headset" tone="info" spark={trend.map((t) => t.calls)} />
        <StatCard label="امتیاز رضایت (CSAT)" value={k.csat ?? 0} unit="از ۵" icon="smile" tone="ok" spark={[3, 3.4, 3.8, 3.6, 4, 4.2]} />
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card className="xl:col-span-2">
          <CardHead icon="chart" title="روند ورودیها" sub="درخواستها و تماسها — ۱۴ روز اخیر"
            actions={<Badge tone="prime">{fa(range === '14d' ? 14 : 7)} روز</Badge>} />
          <BarChart
            data={trend.map((t) => t.requests)}
            second={trend.map((t) => t.calls)}
            labels={trend.map((t) => t.date.slice(5).replace('-', '/'))}
            l1="درخواستها"
            l2="تماسها"
            h={230}
          />
        </Card>
        <Card>
          <CardHead icon="ticket" title="توزیع وضعیت درخواستها" sub="نمای کلی صفها" />
          <Donut
            parts={statusEntries.map(([key, value], i) => ({
              label: labelOf(REQUEST_STATUS_LABELS, key),
              value,
              color: `var(--${toneList[i % toneList.length]})`,
            }))}
            centerLabel={faNum(k.total_requests ?? 0)}
            centerSub="کل درخواستها"
          />
        </Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card>
          <CardHead icon="listLog" title="انواع درخواست" sub="تفکیک بر حسب دستهبندی" />
          <HBar items={typeEntries.map(([key, value], i) => ({
            label: labelOf(REQUEST_TYPE_LABELS, key),
            value,
            tone: `var(--${toneList[i % toneList.length]})`,
          }))} />
        </Card>
        <Card>
          <CardHead icon="clock" title="تراکم تماسها در طول روز" sub="بر حسب ساعت" />
          <HeatRow
            data={Array.from({ length: 24 }, (_, h) => Number(data?.hour_heat?.[String(h)] ?? data?.hour_heat?.[h] ?? 0))}
            labels={Array.from({ length: 24 }, (_, h) => fa(h))}
          />
          <div className="mt-4 pt-4 border-t border-line grid grid-cols-2 gap-3">
            <div>
              <p className="text-[10.5px] text-mut font-semibold">میانگین پاسخ اولیه</p>
              <p className="font-extrabold text-[15px] tnum text-ink">{faNum(k.avg_response_min ?? 0)} <span className="text-[10px] text-faint">دقیقه</span></p>
            </div>
            <div>
              <p className="text-[10.5px] text-mut font-semibold">مشتریان فعال</p>
              <p className="font-extrabold text-[15px] tnum text-ok">{faNum(k.active_customers ?? 0)}</p>
            </div>
          </div>
        </Card>
        <Card>
          <CardHead icon="usersRound" title="کارشناسان برتر" sub="بر اساس تعداد پروندههای رسیدگی شده" />
          <div className="space-y-3">
            {(data?.top_agents ?? []).slice(0, 5).map((a, i) => (
              <div key={i}>
                <div className="flex items-center justify-between text-[11.5px] mb-1">
                  <span className="font-bold text-ink">{fa(i + 1)}. {a.name}</span>
                  <span className="text-mut tnum">{faNum(a.resolved)} پرونده</span>
                </div>
                <Progress v={(a.resolved / Math.max(data?.top_agents?.[0]?.resolved ?? 1, 1)) * 100} tone={toneList[i]} />
              </div>
            ))}
          </div>
        </Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-4">
        <Card pad={false} className="xl:col-span-2">
          <CardHead icon="listLog" title="آخرین درخواستها" sub="داده زنده از سامانه" actions={<Btn v="soft" s="xs" onClick={() => navigate('/crm/requests')}>مشاهده همه</Btn>} />
          <div className="overflow-x-auto">
            <table className="w-full text-[12px]">
              <thead>
                <tr className="border-b border-line text-mut">
                  <th className="ps-5 py-2 font-semibold">کد / مشتری</th>
                  <th className="py-2 font-semibold">موضوع</th>
                  <th className="py-2 font-semibold">وضعیت</th>
                  <th className="pe-5 py-2 font-semibold text-end">زمان</th>
                </tr>
              </thead>
              <tbody>
                {(data?.recent_requests ?? []).length === 0 && (
                  <tr><td colSpan={4} className="px-5 py-8 text-center text-mut">در حال بارگذاری…</td></tr>
                )}
                {(data?.recent_requests ?? []).slice(0, 6).map((r) => (
                  <tr key={r.id} onClick={() => navigate(`/crm/requests/${r.id}`)} className="border-t border-line hover:bg-surface2/60 cursor-pointer transition-colors">
                    <td className="ps-5 py-2.5">
                      <p className="font-bold text-ink">{r.customer_name}</p>
                      <p className="text-[10.5px] text-faint mono cell-ltr">{r.code}</p>
                    </td>
                    <td className="text-mut text-[11px] max-w-[220px] truncate">{r.subject}</td>
                    <td><Badge tone={REQUEST_STATUS_TONE[r.status] ?? 'mut'} dot>{labelOf(REQUEST_STATUS_LABELS, r.status)}</Badge></td>
                    <td className="pe-5 text-end text-[10.5px] text-faint tnum">{timeAgo(r.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 p-4 border-t border-line bg-surface2/40">
            <div className="col-span-2 sm:col-span-1">
              <p className="text-[10.5px] text-mut font-semibold">درخواستهای ارجاعشده</p>
              <p className="font-extrabold text-[15px] tnum text-dan">{faNum(k.escalated ?? 0)}</p>
            </div>
            <div>
              <p className="text-[10.5px] text-mut font-semibold">درخواستهای امروز</p>
              <p className="font-extrabold text-[15px] tnum">{faNum(k.requests_today ?? 0)}</p>
            </div>
            <div>
              <p className="text-[10.5px] text-mut font-semibold">کل پروندهها</p>
              <p className="font-extrabold text-[15px] tnum">{faNum(k.total_requests ?? 0)}</p>
            </div>
          </div>
        </Card>

        <div className="space-y-4">
          <Card>
            <CardHead icon="zap" title="دسترسی سریع" />
            <div className="grid grid-cols-2 gap-2">
              {[
                { l: 'درخواستها', i: 'ticket' as const, r: 'requests' },
                { l: 'شکایات', i: 'shieldAlert' as const, r: 'complaints' },
                { l: 'تماسها', i: 'headset' as const, r: 'calls' },
                { l: 'گزارشها', i: 'chart' as const, r: 'reports' },
                { l: 'مشتریان', i: 'users' as const, r: 'customers' },
                { l: 'انطباق', i: 'verify' as const, r: 'compliance' },
              ].map((a) => (
                <button key={a.r} onClick={() => { navigate(`/crm/${a.r}`); window.history.pushState({}, '', `/crm/${a.r}`) }}
                  className="focus-ring group flex flex-col items-center gap-2 py-3.5 rounded-xl border border-line bg-surface2/50 hover:border-prime/40 hover:bg-primesoft/60 transition-all active:scale-95">
                  <Icon n={a.i} s={18} c="text-mut group-hover:text-prime transition-colors" />
                  <span className="text-[11px] font-bold text-ink">{a.l}</span>
                </button>
              ))}
            </div>
          </Card>
          <Card>
            <CardHead icon="target" title="وضعیت انطباق" sub="استانداردهای حداقلی شاپرک" />
            <div className="flex items-center gap-4">
              <div className="flex-1">
                <p className="text-[12px] text-mut leading-relaxed">پوشش کامل بندهای عدم انطباق مرتبط با CRM و مرکز تماس در سامانه پیادهسازی شده است.</p>
                <Btn v="soft" s="xs" className="mt-3" onClick={() => navigate('/crm/compliance')}>مشاهده نقشه انطباق</Btn>
              </div>
              <span className="text-[22px] font-extrabold text-ok tnum">۱۶/۱۶</span>
            </div>
          </Card>
        </div>
      </div>
    </div>
  )
}
