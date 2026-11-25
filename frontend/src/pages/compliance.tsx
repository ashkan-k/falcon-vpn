import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHead, TITLES } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Input, Modal, Ring, StatStrip, Tabs } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet, apiMutate, apiUpload, downloadFile } from '../lib/api'
import { RetentionBody } from './retention'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'
import { formatJalaliDate } from '../lib/jalali'

const GROUPS = [
  { v: '', l: 'همه بندها' },
  { v: '۵', l: 'الزامات مرکز تماس' },
  { v: '۶', l: 'سامانه CRM و گزارش‌ها' },
  { v: '۷', l: 'برون‌سپاری و نظارت' },
]

function groupOf(clause: string) {
  return clause.replace(/[^۰-۹]/g, '').charAt(0) || ''
}

const STATUS: Record<string, { l: string; tone: string }> = {
  implemented: { l: 'پیاده‌شده', tone: 'ok' },
  partial: { l: 'نیازمند تکمیل', tone: 'warn' },
  missing: { l: 'پیاده‌نشده', tone: 'dan' },
}

export function CompliancePage() {
  const [tab, setTab] = useState<'clauses' | 'retention'>('clauses')
  const { toast, nav } = useApp()
  const navigate = useNavigate()
  const [items, setItems] = useState<any[]>([])
  const [group, setGroup] = useState('')
  const [q, setQ] = useState('')
  const [detail, setDetail] = useState<any | null>(null)
  const [loading, setLoading] = useState(true)
  const [docs, setDocs] = useState<any[]>([])
  const [docBusy, setDocBusy] = useState(false)
  const [title, setTitle] = useState('')
  const [from, setFrom] = useState('')
  const [to, setTo] = useState('')
  const [file, setFile] = useState<File | null>(null)

  const loadDocs = (clause: string) => {
    void apiGet<any>('/compliance/evidence', { clause })
      .then((d) => setDocs(d.items ?? []))
      .catch(() => setDocs([]))
  }

  useEffect(() => {
    if (detail) {
      setDocs([])
      setTitle('')
      setFrom('')
      setTo('')
      setFile(null)
      loadDocs(detail.clause)
    }
  }, [detail?.clause])

  const submitDoc = async () => {
    if (!detail) return
    if (!title.trim() || !file) {
      toast('عنوان سند و فایل الزامی است.', 'dan')
      return
    }
    setDocBusy(true)
    try {
      const form = new FormData()
      form.append('clause', detail.clause)
      form.append('title', title.trim())
      if (from) form.append('effective_date', from)
      if (to) form.append('expires_at', to)
      form.append('file', file)
      await apiUpload('/compliance/evidence', form)
      toast('سند شاهد ثبت شد.', 'ok')
      setTitle('')
      setFrom('')
      setTo('')
      setFile(null)
      loadDocs(detail.clause)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setDocBusy(false)
    }
  }

  const removeDoc = async (row: any) => {
    setDocBusy(true)
    try {
      await apiMutate('DELETE', `/compliance/evidence/${row.id}`)
      toast('سند حذف شد.', 'ok')
      loadDocs(detail!.clause)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setDocBusy(false)
    }
  }

  const load = () => {
    setLoading(true)
    void apiGet<any>('/compliance')
      .then((d) => setItems(d.items ?? []))
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [])

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase()
    return items.filter((r) => {
      if (group && groupOf(r.clause) !== group) return false
      if (s && !`${r.clause} ${r.title} ${r.module} ${r.evidence}`.toLowerCase().includes(s)) return false
      return true
    })
  }, [items, group, q])

  const implemented = items.filter((r) => r.status === 'implemented').length
  const partial = items.filter((r) => r.status === 'partial').length
  const docTotal = items.reduce((n, r) => n + (r.docs ?? 0), 0)
  const percentValue = items.length ? (implemented / items.length) * 100 : 0
  const moduleCount = new Set(items.map((r) => r.module)).size

  const openModule = (key: string) => {
    if (!key || key === 'dashboard') return
    setDetail(null)
    nav(key)
    navigate(`/crm/${key}`)
  }

  return (
    <div className="space-y-5">
      <PageHead
        title="نقشه انطباق شاپرک"
        sub="مطابقت ۳۰ بند مستند «الزامات مرکز تماس» شاپرک با ماژول‌های پیاده‌سازی‌شده"
        actions={<><ExportMenu dataset="compliance" label="گزارش انطباق" /><Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn></>}
      />

      <Tabs v={tab} set={(v) => setTab(v as 'clauses' | 'retention')} opts={[
        { v: 'clauses', l: 'بندهای الزامات' },
        { v: 'retention', l: 'نگهداری سوابق' },
      ]} />

      {tab === 'retention' && <RetentionBody embedded />}

      {tab === 'clauses' && (
      <>
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <Card className="flex items-center gap-4 lg:col-span-1">
          <Ring v={percentValue} size={92} label={loading && !items.length ? '—' : `${faNum(Math.round(percentValue))}٪`} sub="پوشش" />
          <div>
            <p className="text-[12px] font-bold text-ink">انطباق کامل</p>
            <p className="text-[11px] text-mut mt-1 leading-5">{fa(implemented)} از {fa(items.length)} بند</p>
            <Badge tone={partial ? 'warn' : 'ok'} dot className="mt-2 !text-[10px]">
              {partial ? `${fa(partial)} بند نیازمند تکمیل` : 'آمادهٔ بررسی'}
            </Badge>
          </div>
        </Card>
        <div className="lg:col-span-3">
          <StatStrip
            items={[
              { label: 'کل بندهای مستند', value: faNum(items.length), tone: 'prime' },
              { label: 'پیاده‌شده', value: faNum(implemented), tone: 'ok' },
              { label: 'نیازمند تکمیل', value: faNum(partial), tone: partial ? 'warn' : 'ok' },
              { label: 'ماژول‌های درگیر', value: faNum(moduleCount), tone: 'info' },
              { label: 'مدارک شاهد', value: faNum(docTotal), tone: docTotal ? 'ok' : 'mut' },
            ]}
          />
        </div>
      </div>

      <Card>
        <CardHead
          icon="verify"
          title="ماتریس بندها و ماژول‌ها"
          sub="برای مشاهده شاهد پیاده‌سازی هر بند، روی ردیف کلیک کنید"
          actions={<Badge tone="ok" dot>منبع: مستند مرکز تماس شاپرک</Badge>}
        />
        <div className="flex flex-wrap items-center gap-2 mb-4">
          {GROUPS.map((g) => (
            <button
              key={g.v || 'all'}
              onClick={() => setGroup(g.v)}
              className={`px-3.5 h-8 rounded-xl text-[12px] font-bold border transition-colors ${group === g.v ? 'bg-prime text-primeink border-prime' : 'bg-surface border-line text-mut hover:text-ink'}`}
            >
              {g.l}
            </button>
          ))}
          <div className="ms-auto w-full sm:w-64">
            <Input v={q} set={setQ} ph="جستجوی بند یا ماژول…" prefix={<Icon n="search" s={15} />} />
          </div>
        </div>

        <DataTable
          rows={filtered}
          pageSize={12}
          onRow={setDetail}
          cols={[
            { k: 'clause', l: 'بند', render: (r) => <Badge tone="prime" className="!text-[11px]">{r.clause}</Badge> },
            { k: 'title', l: 'الزام شاپرک', render: (r) => <span className="font-semibold text-ink leading-5 block whitespace-normal">{r.title}</span> },
            {
              k: 'module', l: 'ماژول مربوطه',
              render: (r) => (
                <button
                  onClick={(e) => { e.stopPropagation(); openModule(r.module) }}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-primesoft text-prime text-[11px] font-bold hover:brightness-95"
                >
                  {TITLES[r.module]?.t ?? '—'}
                  <span className="rotate-180 inline-flex"><Icon n="chevS" s={11} /></span>
                </button>
              ),
            },
            {
              k: 'status', l: 'وضعیت', align: 'center',
              render: (r) => <Badge tone={STATUS[r.status]?.tone ?? 'mut'} dot>{STATUS[r.status]?.l ?? '—'}</Badge>,
            },
            {
              k: 'docs', l: 'مدارک', align: 'center',
              render: (r) =>
                r.docs > 0
                  ? <Badge tone="ok" dot>{faNum(r.docs)} سند</Badge>
                  : <span className="text-[11px] text-faint">—</span>,
            },
            {
              k: 'evidence', l: 'شاهد پیاده‌سازی',
              render: (r) => <span className="text-[11px] text-mut block whitespace-normal leading-5 max-w-md">{r.evidence}</span>,
            },
          ]}
          empty={
            <div className="py-10 text-[12px] text-mut">
              {loading ? 'در حال دریافت ۳۰ بند سند الزامات…' : 'بندی با این جستجو یافت نشد.'}
            </div>
          }
        />
      </Card>

      <Card className="bg-prime/5 border-prime/20">
        <div className="flex items-start gap-3">
          <span className="w-9 h-9 rounded-xl bg-prime text-primeink flex items-center justify-center shrink-0"><Icon n="file" s={18} /></span>
          <div>
            <p className="text-[13px] font-bold text-ink">دامنهٔ بررسی و روش شماره‌گذاری</p>
            <p className="text-[11.5px] text-mut mt-1 leading-6">
              تمام ۳۰ ردیف مستند «الزامات مرکز تماس» شاپرک با شمارهٔ کنترل اصلی (۵-۱-۱ تا ۷-۵) ثبت شده است. پیش‌تر پنج بند با ترتیب معکوس (۱-۵-۱-۴ به‌جای ۵-۱-۴) برچسب خورده بودند که اصلاح شد. بندهایی که پیاده‌سازی کامل آن‌ها به سند رسمی بیرونی یا اتصال به PBX واقعی وابسته است، به‌جای «پیاده‌شده» با وضعیت «نیازمند تکمیل» نمایش داده می‌شوند. برای دو بند وابسته به سند بیرونی (۵-۱-۹ و ۷-۳)، کافی است نسخهٔ اسکن‌شده را در بخش «مدارک» همان بند بارگذاری کنید تا وضعیت بند به‌صورت خودکار به «پیاده‌شده» ارتقا یابد.
            </p>
          </div>
        </div>
      </Card>

      <Modal
        open={!!detail}
        onClose={() => setDetail(null)}
        title={detail ? `بند ${detail.clause}` : ''}
        footer={
          <>
            <Btn v="outline" s="sm" onClick={() => setDetail(null)}>بستن</Btn>
            {detail && <Btn s="sm" icon="chevS" onClick={() => openModule(detail.module)}>باز کردن ماژول</Btn>}
          </>
        }
      >
        {detail && (
          <div className="space-y-4">
            <div className="bg-surface2/60 border border-line rounded-xl p-4">
              <p className="font-bold text-[14px] text-ink leading-6">{detail.title}</p>
              <div className="flex items-center gap-2 mt-3 flex-wrap">
                <Badge tone={STATUS[detail.status]?.tone ?? 'mut'} dot>{STATUS[detail.status]?.l ?? detail.status}</Badge>
                <Badge tone="prime">{TITLES[detail.module]?.t ?? detail.module}</Badge>
                <Badge tone="mut">بند {detail.clause}</Badge>
              </div>
            </div>
            <div>
              <p className="text-[11px] font-bold text-faint mb-1.5">شاهد پیاده‌سازی در سامانه</p>
              <p className="text-[12.5px] text-ink leading-7 bg-oksoft/40 border border-ok/20 rounded-xl p-3.5">{detail.evidence}</p>
            </div>
            <div className="grid grid-cols-2 gap-3 text-[11.5px]">
              <div className="bg-surface2/50 border border-line rounded-xl p-3">
                <p className="text-faint">ماژول مسئول</p>
                <p className="font-bold text-ink mt-1" dir="ltr" style={{ textAlign: 'start' }}>{detail.module}</p>
              </div>
              <div className="bg-surface2/50 border border-line rounded-xl p-3">
                <p className="text-faint">وضعیت نگهداری سوابق</p>
                <p className={`font-bold mt-1 ${detail.status === 'implemented' ? 'text-ok' : 'text-warn'}`}>
                  {detail.status === 'implemented' ? 'فعال و قابل ردیابی' : 'نیازمند تکمیل مستندات'}
                </p>
              </div>
            </div>

            <div className="border border-line rounded-xl overflow-hidden">
              <div className="flex items-center gap-2 px-3.5 py-2.5 bg-surface2/60 border-b border-line">
                <Icon n="file" s={15} />
                <p className="text-[12px] font-bold text-ink">مدارک و شواهد پیوست این بند</p>
                <Badge tone={docs.length ? 'ok' : 'mut'} className="ms-auto !text-[10px]">{faNum(docs.length)} سند</Badge>
              </div>

              {docs.length === 0 ? (
                <p className="px-3.5 py-3 text-[11.5px] text-mut">هنوز سندی برای این بند بارگذاری نشده است.</p>
              ) : (
                <ul className="divide-y divide-line">
                  {docs.map((d) => (
                    <li key={d.id} className="flex items-center gap-2 px-3.5 py-2.5">
                      <div className="min-w-0 flex-1">
                        <p className="text-[11.5px] font-bold text-ink truncate">{d.title}</p>
                        <p className="text-[10.5px] text-faint mt-0.5 mono cell-ltr">
                          {d.original_name} · {d.size_label}
                          {d.expires_at ? ` · اعتبار تا ${formatJalaliDate(d.expires_at)}` : ''}
                        </p>
                      </div>
                      {d.expired && <Badge tone="dan" className="!text-[10px]">منقضی</Badge>}
                      <button
                        onClick={() => void downloadFile(`/compliance/evidence/${d.id}/download`, d.original_name)}
                        className="focus-ring w-7 h-7 rounded-lg border border-line text-mut hover:text-prime flex items-center justify-center"
                        title="دانلود سند"
                      >
                        <Icon n="download" s={13} />
                      </button>
                      <button
                        disabled={docBusy}
                        onClick={() => void removeDoc(d)}
                        className="focus-ring w-7 h-7 rounded-lg border border-line text-mut hover:text-dan flex items-center justify-center disabled:opacity-40"
                        title="حذف سند"
                      >
                        <Icon n="trash" s={13} />
                      </button>
                    </li>
                  ))}
                </ul>
              )}

              <div className="px-3.5 py-3 bg-surface2/30 border-t border-line space-y-2">
                <p className="text-[11px] font-bold text-faint">بارگذاری سند جدید (PDF، تصویر، Word یا Excel — حداکثر ۱۰ مگابایت)</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                  <Input v={title} set={setTitle} ph="عنوان سند، مثلاً نسخهٔ امضاشدهٔ NDA" />
                  <input
                    type="date"
                    value={from}
                    onChange={(e) => setFrom(e.target.value)}
                    className="h-9 rounded-xl border border-line bg-surface px-3 text-[11.5px] text-ink"
                    title="تاریخ اعتبار از"
                  />
                  <input
                    type="date"
                    value={to}
                    onChange={(e) => setTo(e.target.value)}
                    className="h-9 rounded-xl border border-line bg-surface px-3 text-[11.5px] text-ink"
                    title="تاریخ انقضا"
                  />
                  <input
                    type="file"
                    accept=".pdf,.jpg,.jpeg,.png,.webp,.doc,.docx,.xls,.xlsx"
                    onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                    className="h-9 rounded-xl border border-line bg-surface px-2 text-[11px] text-mut file:me-2 file:rounded-lg file:border-0 file:bg-primesoft file:text-prime file:text-[11px] file:font-bold file:px-2.5 file:py-1"
                  />
                </div>
                <div className="flex items-center gap-2">
                  <Btn s="sm" icon="plus" onClick={() => void submitDoc()} disabled={docBusy}>
                    {docBusy ? 'در حال ثبت…' : 'ثبت سند'}
                  </Btn>
                  <span className="text-[10.5px] text-faint">هر بارگذاری در لاگ ممیزی ثبت می‌شود.</span>
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>
      </>
      )}
    </div>
  )
}
