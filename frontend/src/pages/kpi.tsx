import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Progress } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum, percent, labelOf, REQUEST_TYPE_LABELS } from '../lib/labels'

const categoryLabels: Record<string, string> = {
  service: 'خدمات',
  compliance: 'انطباق',
  satisfaction: 'رضایت',
  call: 'تماس',
  complaint: 'شکایت',
}

export function KpiBody({ embedded = false }: { embedded?: boolean }) {
  const { toast } = useApp()
  const [data, setData] = useState<any>({ items: [], by_type: [] })
  const [category, setCategory] = useState('')

  const load = () => { void apiGet<any>('/kpi').then(setData).catch((e) => toast(e.message, 'dan')) }
  useEffect(load, [])

  const items = (data.items ?? []).filter((k: any) => !category || k.category === category)

  return (
    <div className="space-y-5">
      <PageHead title="شاخصهای عملیاتی" sub="تحلیل عملکرد و روندها بر حسب نوع درخواست و زمان پاسخ — بند ۵-۳-۳ و ۶-۵"
        actions={<Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>} />

      <div className="flex flex-wrap gap-2">
        {['', ...(data.categories ?? [])].map((c: string) => (
          <button key={c || 'all'} onClick={() => setCategory(c)} className={`px-3.5 h-8 rounded-xl text-[12px] font-bold border transition-colors ${category === c ? 'bg-prime text-primeink border-prime' : 'bg-surface border-line text-mut hover:text-ink'}`}>
            {c ? categoryLabels[c] ?? c : 'همه شاخصها'}
          </button>
        ))}
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
        {items.map((k: any) => {
          const isPercent = k.unit === '٪'
          const achieved = k.target ? (isPercent ? k.value >= k.target : k.value <= k.target) : true
          const progress = k.target ? Math.min(100, (k.value / k.target) * 100) : 75
          const tone = achieved ? 'ok' : 'warn'
          return (
            <Card key={k.id} className="relative overflow-hidden">
              <div className="flex items-start justify-between gap-3 mb-3">
                <div className="min-w-0">
                  <p className="text-[12px] font-bold text-ink leading-snug">{k.name}</p>
                  <p className="text-[10px] text-faint mt-1">{categoryLabels[k.category] ?? k.category}</p>
                </div>
                <span className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${achieved ? 'bg-oksoft text-ok' : 'bg-warnsoft text-warn'}`}>
                  <Icon n={achieved ? 'check' : 'alertTri'} s={17} />
                </span>
              </div>
              <div className="flex items-end gap-2">
                <span className="font-extrabold text-[25px] tnum text-ink leading-none">{faNum(k.value, isPercent ? 1 : 0)}</span>
                <span className="text-[11px] text-mut mb-0.5">{k.unit}</span>
                <span className={`ms-auto text-[11px] font-bold tnum ${k.trend < 0 ? 'text-ok' : 'text-prime'}`}>
                  {k.trend < 0 ? '▼' : '▲'} {faNum(Math.abs(k.trend))}٪
                </span>
              </div>
              <div className="mt-4">
                <div className="flex items-center justify-between text-[10.5px] text-mut mb-1.5">
                  <span>هدف: {faNum(k.target, isPercent ? 1 : 0)} {k.unit}</span>
                  <span className={`font-bold text-${tone}`}>{faNum(Math.round(progress))}٪</span>
                </div>
                <Progress v={progress} tone={tone} />
              </div>
              <p className="text-[10.5px] text-faint mt-3 leading-5">{k.description}</p>
            </Card>
          )
        })}
      </div>

      <Card pad={false}>
        <CardHead icon="target" title="شاخصها بر حسب نوع درخواست" sub="زمان پاسخ، نرخ حل و ارجاع به سطوح بالاتر" />
        <DataTable
          rows={data.by_type ?? []}
          dense
          pageSize={12}
          cols={[
            { k: 'type', l: 'نوع درخواست', render: (r) => <span className="font-bold text-ink">{labelOf(REQUEST_TYPE_LABELS, r.type)}</span> },
            { k: 'total', l: 'تعداد', align: 'end', render: (r) => <span className="tnum">{faNum(r.total)}</span> },
            { k: 'responded', l: 'پاسخ دادهشده', align: 'end', render: (r) => <span className="tnum">{faNum(r.responded)}</span> },
            { k: 'resolved', l: 'حلشده', align: 'end', render: (r) => <span className="tnum text-ok">{faNum(r.resolved)}</span> },
            { k: 'escalated', l: 'ارجاعشده', align: 'end', render: (r) => <span className="tnum text-dan">{faNum(r.escalated)}</span> },
            { k: 'avg_response_min', l: 'میانگین پاسخ', align: 'end', render: (r) => <span className="tnum">{faNum(r.avg_response_min)} دقیقه</span> },
            { k: 'rate', l: 'نرخ پاسخ', align: 'end', render: (r) => <Badge tone={r.responded / Math.max(r.total, 1) > 0.8 ? 'ok' : 'warn'}>{percent(r.responded / Math.max(r.total, 1) * 100)}</Badge> },
          ]}
        />
      </Card>

      <Card>
        <CardHead icon="verify" title="اقدامات اصلاحی" sub="بند ۶-۵ — تحلیل گزارشهای آماری به منظور بهبود فرآیندها" />
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          {[
            { t: 'کاهش زمان پاسخ اولیه', d: 'میانگین زمان پاسخ در ۳۰ روز اخیر ۸٫۲٪ بهبود یافته است. ادامه آموزش کارشناسان جدید توصیه میشود.', tone: 'ok' },
            { t: 'پوشش نظرسنجی انتهای تماس', d: 'تنها ۶۱٪ تماسها دارای نظرسنجی هستند. هدفگذاری ۸۰٪ در دستور کار قرار گیرد.', tone: 'warn' },
            { t: 'کاهش تماسهای رهاشده', d: 'نسبت تماسهای رهاشده ۶٫۸٪ است؛ تنظیم مجدد زمان انتظار صف پیشنهاد میشود.', tone: 'info' },
          ].map((a, i) => (
            <div key={i} className="bg-surface2/60 border border-line rounded-xl p-4">
              <Badge tone={a.tone} dot>{a.t}</Badge>
              <p className="text-[11.5px] text-mut mt-2 leading-6">{a.d}</p>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}

export function KpiPage() {
  return <KpiBody />
}
