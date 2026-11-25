import { useEffect, useMemo, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Modal, Progress, StatStrip } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'

function monthsOf(r: any) {
  if (typeof r.retention_months === 'number') return r.retention_months
  if (typeof r.years === 'number') return r.years * 12
  return 12
}

function countOf(r: any) {
  return Number(r.record_count ?? r.count ?? 0)
}

function periodLabel(months: number) {
  if (months % 12 === 0) return `${fa(months / 12)} سال`
  if (months < 12) return `${fa(months)} ماه`
  return `${fa(Math.floor(months / 12))} سال و ${fa(months % 12)} ماه`
}

export function RetentionBody({ embedded = false }: { embedded?: boolean }) {
  const { toast } = useApp()
  const [items, setItems] = useState<any[]>([])
  const [detail, setDetail] = useState<any | null>(null)

  const load = () => {
    void apiGet<any>('/retention')
      .then((d) => setItems(d.items ?? []))
      .catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const totalRecords = useMemo(() => items.reduce((s, r) => s + countOf(r), 0), [items])
  const longest = useMemo(() => Math.max(0, ...items.map(monthsOf)), [items])
  const active = items.filter((r) => (r.status ?? 'active') === 'active').length
  const shortTerm = items.filter((r) => monthsOf(r) <= 12).length

  return (
    <div className="space-y-5">
      <PageHead
        title="نگهداری سوابق"
        sub="سیاست نگهداری سوابق درخواستها، تماسها و گزارشها مطابق بندهای ۱-۵-۱-۴، ۱-۵-۱-۶ و ۵-۳-۳"
        actions={<Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>}
      />

      <StatStrip
        items={[
          { label: 'سیاستهای فعال', value: faNum(active), tone: 'ok' },
          { label: 'کل سوابق تحت پوشش', value: faNum(totalRecords), tone: 'prime' },
          { label: 'طولانیترین دوره نگهداری', value: periodLabel(longest), tone: 'info' },
          { label: 'سیاستهای یکساله', value: faNum(shortTerm), tone: 'warn' },
        ]}
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {items.map((r) => {
          const months = monthsOf(r)
          const activePolicy = (r.status ?? 'active') === 'active'
          return (
            <Card key={r.id} className="relative overflow-hidden">
              <div className="absolute -top-8 -end-8 w-28 h-28 rounded-full bg-primesoft/60 blur-xl" />
              <div className="relative">
                <div className="flex items-start justify-between gap-3">
                  <span className="w-9 h-9 rounded-xl bg-prime text-primeink flex items-center justify-center shrink-0"><Icon n="archive" s={17} /></span>
                  <Badge tone={activePolicy ? 'ok' : 'mut'} dot>{activePolicy ? 'فعال' : 'غیرفعال'}</Badge>
                </div>
                <p className="font-bold text-[13px] text-ink mt-3 leading-6 min-h-12">{r.entity}</p>
                <div className="flex items-end justify-between gap-2 mt-3">
                  <div>
                    <p className="text-[10.5px] text-faint">مدت نگهداری</p>
                    <p className="font-extrabold text-[18px] text-prime tnum mt-0.5">{periodLabel(months)}</p>
                  </div>
                  <div className="text-end">
                    <p className="text-[10.5px] text-faint">تعداد سوابق</p>
                    <p className="font-extrabold text-[15px] text-ink tnum mt-0.5">{faNum(countOf(r))}</p>
                  </div>
                </div>
                <div className="mt-4">
                  <Progress v={Math.min(100, (months / Math.max(longest, 1)) * 100)} />
                  <div className="flex items-center justify-between mt-2">
                    <Badge tone="mut" className="!text-[10px]">بند {r.clause}</Badge>
                    <button onClick={() => setDetail(r)} className="text-[11px] font-bold text-prime hover:underline">جزئیات</button>
                  </div>
                </div>
              </div>
            </Card>
          )
        })}
      </div>

      <Card>
        <CardHead
          icon="listLog"
          title="جدول سیاستها"
          sub="دوره نگهداری هر دسته از سوابق و تعداد رکوردهای تحت پوشش"
        />
          <DataTable
            rows={items}
            pageSize={8}
            cols={[
              {
                k: 'entity',
                l: 'دسته سوابق',
                render: (r) => <div className="flex items-center gap-2"><span className="w-7 h-7 rounded-lg bg-primesoft text-prime flex items-center justify-center"><Icon n="file" s={14} /></span><span className="font-bold text-ink">{r.entity}</span></div>,
              },
              { k: 'clause', l: 'بند شاپرک', render: (r) => <Badge tone="info">{r.clause}</Badge> },
              { k: 'months', l: 'مدت نگهداری', align: 'end', render: (r) => <span className="tnum font-bold text-ink">{periodLabel(monthsOf(r))}</span> },
              { k: 'records', l: 'تعداد سوابق', align: 'end', render: (r) => <span className="tnum text-mut">{faNum(countOf(r))}</span> },
              {
                k: 'status',
                l: 'وضعیت',
                align: 'center',
                render: (r) => <Badge tone={(r.status ?? 'active') === 'active' ? 'ok' : 'mut'} dot>{(r.status ?? 'active') === 'active' ? 'فعال' : 'غیرفعال'}</Badge>,
              },
              {
                k: 'actions',
                l: '',
                align: 'center',
                render: (r) => <Btn v="ghost" s="xs" icon="eye" onClick={() => setDetail(r)}>مشاهده</Btn>,
              },
            ]}
          />
      </Card>

      <Card className="bg-infosoft/40 border-info/20">
        <div className="flex items-start gap-3">
          <span className="w-9 h-9 rounded-xl bg-info text-white flex items-center justify-center shrink-0"><Icon n="clock" s={18} /></span>
          <div>
            <p className="text-[13px] font-bold text-ink">اجرای سیاست نگهداری</p>
            <p className="text-[11.5px] text-mut mt-1 leading-6">
              سوابق درخواستها و خدمات حداقل ۲۴ ماه، سوابق شکایات و نظرسنجیها حداقل ۱۲ ماه و گزارشهای ارزیابی مرکز تماس حداقل ۲۴ ماه نگهداری میشوند. پس از انقضای دوره، رکوردها مطابق سیاست بایگانی و از نمای عملیاتی حذف میگردند.
            </p>
          </div>
        </div>
      </Card>

      <Modal
        open={!!detail}
        onClose={() => setDetail(null)}
        title="جزئیات سیاست نگهداری"
        footer={<Btn v="outline" s="sm" onClick={() => setDetail(null)}>بستن</Btn>}
      >
        {detail && (
          <div className="space-y-4 text-[12.5px]">
            <div className="bg-surface2/60 border border-line rounded-xl p-4">
              <p className="font-bold text-ink text-[14px]">{detail.entity}</p>
              <p className="text-[11.5px] text-mut mt-1">بند {detail.clause} از الزامات شاپرک</p>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="bg-surface2/50 border border-line rounded-xl p-3.5">
                <p className="text-[10.5px] text-faint">دوره نگهداری</p>
                <p className="font-extrabold text-ink tnum mt-1">{periodLabel(monthsOf(detail))}</p>
              </div>
              <div className="bg-surface2/50 border border-line rounded-xl p-3.5">
                <p className="text-[10.5px] text-faint">تعداد رکورد</p>
                <p className="font-extrabold text-ink tnum mt-1">{faNum(countOf(detail))}</p>
              </div>
              <div className="bg-surface2/50 border border-line rounded-xl p-3.5">
                <p className="text-[10.5px] text-faint">وضعیت</p>
                <p className="font-extrabold text-ink mt-1">{(detail.status ?? 'active') === 'active' ? 'فعال' : 'غیرفعال'}</p>
              </div>
              <div className="bg-surface2/50 border border-line rounded-xl p-3.5">
                <p className="text-[10.5px] text-faint">شناسه سیاست</p>
                <p className="font-extrabold text-ink mono mt-1" dir="ltr">POL-{fa(String(detail.id).padStart(3, '0'))}</p>
              </div>
            </div>
            <p className="text-[11.5px] text-mut leading-6">
              این سیاست توسط سامانه به صورت خودکار اعمال میشود و تغییر آن نیاز به تأیید مدیر ارشد و ثبت رویداد در لاگ ممیزی دارد.
            </p>
          </div>
        )}
      </Modal>
    </div>
  )
}

export function RetentionPage() {
  return <RetentionBody />
}
