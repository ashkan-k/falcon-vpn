import { useEffect, useState } from 'react'
import { PageHead, TITLES } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Progress, StatStrip, Tabs } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet } from '../lib/api'
import { useApp } from '../lib/store'
import { faNum } from '../lib/labels'
import { formatJalaliDate } from '../lib/jalali'

const DAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']

function minutes(time: string) {
  const [h, m] = time.split(':').map(Number)
  return h * 60 + (m || 0)
}

export function WorkforcePage() {
  const { toast } = useApp()
  const [tab, setTab] = useState('shifts')
  const [data, setData] = useState<any>({ shifts: [], jobs: [], trainings: [], summary: {} })

  const load = () => {
    void apiGet<any>('/governance/workforce').then(setData).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const s = data.summary ?? {}

  return (
    <div className="space-y-5">
      <PageHead
        title="منابع انسانی و شیفت‌ها"
        sub="بندهای ۵-۲-۱ تا ۵-۲-۵ — شیفت ۷×۲۴، شرح وظایف، سطوح دسترسی و آموزش کارشناسان"
        actions={<Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn>}
      />

      <StatStrip items={[
        { label: 'شیفت‌های تعریف‌شده', value: faNum(s.shifts ?? 0), tone: 'prime' },
        { label: 'پوشش روزهای هفته', value: `${faNum(s.week_coverage ?? 0)} از ۷`, tone: (s.week_coverage ?? 0) === 7 ? 'ok' : 'dan' },
        { label: 'کارشناسان شیفت‌ها', value: faNum(s.agents_total ?? 0), tone: 'info' },
        { label: 'نیروی جایگزین', value: faNum(s.backups_total ?? 0), tone: 'ok' },
      ]} />

      <Tabs v={tab} set={setTab} opts={[
        { v: 'shifts', l: 'شیفت‌بندی ۷×۲۴', count: s.shifts },
        { v: 'jobs', l: 'شرح وظایف و دسترسی', count: s.jobs },
        { v: 'trainings', l: 'آموزش و اثربخشی', count: s.trainings },
      ]} />

      {tab === 'shifts' && (
        <>
          <Card>
            <CardHead icon="clock" title="پوشش شبانه‌روزی صف" sub="سه شیفت اصلی، پوشش کامل ۲۴ ساعت — بند ۵-۲-۱" actions={<Badge tone="ok" dot>منتشرشده</Badge>} />
            <div className="relative h-10 rounded-xl bg-surface2 border border-line overflow-hidden">
              {(data.shifts ?? []).filter((x: any) => ['SH-M', 'SH-E', 'SH-N'].includes(x.code)).flatMap((x: any) => {
                const begin = minutes(x.start_time)
                const finish = minutes(x.end_time)
                const segments = finish > begin ? [[begin, finish]] : [[begin, 1440], [0, finish]]
                return segments.map(([s, e], i) => (
                  <div key={`${x.code}-${i}`} className="absolute inset-y-1 rounded-lg bg-prime/15 border border-prime/25 flex items-center justify-center text-[9.5px] font-bold text-prime overflow-hidden"
                    style={{ insetInlineStart: `${(s / 1440) * 100}%`, width: `${((e - s) / 1440) * 100}%` }}>
                    {i === 0 ? x.title : ''}
                  </div>
                ))
              })}
            </div>
            <div className="flex justify-between mt-1.5 text-[9.5px] text-faint tnum">
              {['۰۰', '۰۴', '۰۸', '۱۲', '۱۶', '۲۰', '۲۴'].map((t) => <span key={t}>{t}:۰۰</span>)}
            </div>
          </Card>

          <Card>
            <CardHead icon="calendar" title="جدول شیفت‌ها" sub="نیروی اصلی، جایگزین و سرپرست هر شیفت" />
            <DataTable
              rows={data.shifts ?? []}
              pageSize={8}
              cols={[
                { k: 'title', l: 'شیفت', render: (r) => <div><p className="font-bold text-ink text-[12px]">{r.title}</p><p className="mono cell-ltr text-[9.5px] text-faint">{r.code}</p></div> },
                { k: 'start_time', l: 'بازه', align: 'center', render: (r) => <span className="tnum text-[11px] text-ink">{r.start_time} — {r.end_time}</span> },
                { k: 'days', l: 'پوشش روزها', render: (r) => <span className="text-[10.5px] text-mut">{(r.days ?? []).length === 7 ? '۷ روز هفته' : `${faNum((r.days ?? []).length)} روز`}</span> },
                { k: 'agents_count', l: 'نیروی اصلی', align: 'center', render: (r) => <Badge tone="info">{faNum(r.agents_count)} نفر</Badge> },
                { k: 'backup_count', l: 'جایگزین', align: 'center', render: (r) => <Badge tone="ok">{faNum(r.backup_count)} نفر</Badge> },
                { k: 'supervisor', l: 'سرپرست', render: (r) => <span className="text-[11px] text-mut">{r.supervisor}</span> },
                { k: 'published', l: 'وضعیت', align: 'center', render: (r) => <Badge tone={r.published ? 'ok' : 'warn'} dot>{r.published ? 'منتشرشده' : 'پیش‌نویس'}</Badge> },
              ]}
            />
          </Card>

          <Card className="bg-primesoft/40 border-prime/15">
            <div className="flex items-start gap-3">
              <span className="w-9 h-9 rounded-xl bg-prime text-primeink grid place-items-center shrink-0"><Icon n="info" s={18} /></span>
              <div className="text-[11.5px] text-mut leading-6">
                برنامهٔ شیفت ماهانه شامل نیروی جایگزین برای هر شیفت است و در ابتدای هر ماه بازبینی می‌شود. روزهای تعطیل و پیک تراکنش با «شیفت ویژه تعطیلات» پوشش داده می‌شوند.
              </div>
            </div>
          </Card>
        </>
      )}

      {tab === 'jobs' && (
        <Card>
          <CardHead icon="users" title="شرح وظایف و سطوح دسترسی" sub="بندهای ۵-۲-۲ و ۵-۲-۳ — دسترسی هر نقش به سامانه‌ها و گزارش‌ها" />
          <DataTable
            rows={data.jobs ?? []}
            pageSize={8}
            cols={[
              { k: 'title', l: 'عنوان شغل', render: (r) => <div><p className="font-bold text-ink text-[12px]">{r.title}</p><p className="text-[9.5px] text-faint mono cell-ltr">{r.code}</p></div> },
              { k: 'responsibilities', l: 'شرح وظایف', render: (r) => <span className="text-[11px] text-mut whitespace-normal block max-w-sm leading-5">{r.responsibilities}</span> },
              { k: 'access_level', l: 'سطح دسترسی', render: (r) => <Badge tone="prime">{r.access_level}</Badge> },
              {
                k: 'modules', l: 'ماژول‌های مجاز',
                render: (r) => (
                  <div className="flex flex-wrap gap-1">
                    {(r.modules ?? []).slice(0, 4).map((m: string) => <Badge key={m} tone="mut" className="!text-[9.5px]">{TITLES[m]?.t ?? m}</Badge>)}
                    {(r.modules ?? []).length > 4 && <Badge tone="mut" className="!text-[9.5px]">+{faNum((r.modules ?? []).length - 4)}</Badge>}
                  </div>
                ),
              },
              { k: 'updated_on', l: 'آخرین بروزرسانی', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.updated_on)}</span> },
            ]}
          />
        </Card>
      )}

      {tab === 'trainings' && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <Card className="lg:col-span-1">
              <CardHead icon="target" title="میانگین اثربخشی" sub="ارزیابی هر ۶ ماه — بند ۵-۲-۵" />
              <p className="text-[34px] font-extrabold text-prime tnum leading-none">{faNum(s.avg_effectiveness ?? 0)}٪</p>
              <div className="mt-3"><Progress v={s.avg_effectiveness ?? 0} tone="ok" h={8} /></div>
              <p className="text-[11px] text-mut mt-3 leading-6">نتیجه با آزمون عملی و بازبینی نمونه مکالمات سنجیده و سوابق یک سال نگهداری می‌شود.</p>
            </Card>
            <Card className="lg:col-span-2">
              <CardHead icon="calendar" title="دوره‌های آموزشی برگزارشده" sub="سرفصل، تعداد شرکت‌کنندگان و تاریخ بازبینی بعدی" />
              <div className="space-y-2.5">
                {(data.trainings ?? []).map((t: any) => (
                  <div key={t.id} className="flex items-center gap-3 border border-line rounded-xl px-3 py-2.5 bg-surface2/40">
                    <span className="w-8 h-8 rounded-lg bg-primesoft text-prime grid place-items-center shrink-0"><Icon n="book" s={15} /></span>
                    <div className="min-w-0 flex-1">
                      <p className="text-[11.5px] font-bold text-ink truncate">{t.title}</p>
                      <p className="text-[9.5px] text-faint mt-0.5">{t.audience} · {faNum(t.participants)} نفر · {faNum(t.hours)} ساعت · {formatJalaliDate(t.held_on)}</p>
                    </div>
                    <div className="w-24 shrink-0">
                      <Progress v={t.effectiveness} tone={t.effectiveness >= 85 ? 'ok' : 'warn'} h={5} />
                      <p className="text-[9px] text-faint mt-1 text-center tnum">{faNum(t.effectiveness)}٪</p>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card>
            <CardHead icon="verify" title="جزئیات دوره‌ها" sub="تاریخ برگزاری و بازبینی سالانه" />
            <DataTable
              rows={data.trainings ?? []}
              pageSize={8}
              cols={[
                { k: 'title', l: 'دوره', render: (r) => <span className="text-[11.5px] font-semibold text-ink whitespace-normal block max-w-xs leading-5">{r.title}</span> },
                { k: 'topics', l: 'سرفصل‌ها', render: (r) => <div className="flex flex-wrap gap-1">{(r.topics ?? []).map((x: string) => <Badge key={x} tone="mut" className="!text-[9.5px]">{x}</Badge>)}</div> },
                { k: 'held_on', l: 'برگزاری', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.held_on)}</span> },
                { k: 'effectiveness', l: 'اثربخشی', align: 'center', render: (r) => <Badge tone={r.effectiveness >= 85 ? 'ok' : 'warn'}>{faNum(r.effectiveness)}٪</Badge> },
                { k: 'next_due_on', l: 'بازبینی بعدی', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.next_due_on)}</span> },
              ]}
            />
          </Card>
        </>
      )}
    </div>
  )
}
