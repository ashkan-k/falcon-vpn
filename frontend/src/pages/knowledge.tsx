import { useEffect, useMemo, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Field, Input, Modal, Progress, Select, StatStrip, Tabs, Textarea } from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'
import { formatJalaliDate } from '../lib/jalali'

const CHANNEL_TONE: Record<string, string> = {
  phone: 'prime', ivr: 'info', email: 'mut', portal: 'ok', chat: 'warn', onsite: 'mut',
}

const STATUS_LABELS: Record<string, string> = {
  open: 'باز', in_progress: 'در حال اجرا', done: 'انجام‌شده',
}

export function KnowledgePage() {
  const { toast } = useApp()
  const [tab, setTab] = useState('kb')
  const [channels, setChannels] = useState<any>({ items: [], summary: {} })
  const [kb, setKb] = useState<any>({ items: [], categories: [], summary: {} })
  const [improvements, setImprovements] = useState<any>({ items: [], summary: {} })
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [article, setArticle] = useState<any | null>(null)
  const [addOpen, setAddOpen] = useState(false)
  const [form, setForm] = useState({ category: 'درگاه پرداخت', title: '', problem: '', resolution: '', keywords: '', escalation_level: 'کارشناس ارشد' })
  const [busy, setBusy] = useState(false)
  const [freshId, setFreshId] = useState<number | null>(null)
  const [editOpen, setEditOpen] = useState(false)
  const [editForm, setEditForm] = useState({ id: 0, category: '', title: '', problem: '', resolution: '', keywords: '', escalation_level: '', status: 'published' })
  const [savingEdit, setSavingEdit] = useState(false)

  const load = () => {
    void apiGet<any>('/governance/channels').then(setChannels).catch((e) => toast(e.message, 'dan'))
    void apiGet<any>('/governance/knowledge').then(setKb).catch((e) => toast(e.message, 'dan'))
    void apiGet<any>('/governance/improvements').then(setImprovements).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const articles = useMemo(() => {
    const s = q.trim().toLowerCase()
    const list = (kb.items ?? []).filter((a: any) => {
      if (category && a.category !== category) return false
      if (s && !`${a.title} ${a.keywords} ${a.problem} ${a.resolution}`.toLowerCase().includes(s)) return false
      return true
    })
    // مقالهٔ تازه‌ثبت‌شده ابتدای فهرست بیاید
    return list.sort((a: any, b: any) => (String(a.id) === String(freshId) ? -1 : String(b.id) === String(freshId) ? 1 : 0))
  }, [kb.items, q, category, freshId])

  const createArticle = async () => {
    if (!form.title.trim() || !form.problem.trim() || !form.resolution.trim()) {
      toast('عنوان، مشکل و راهکار الزامی است', 'warn')
      return
    }
    setBusy(true)
    try {
      const created = await apiMutate<any>('POST', '/governance/knowledge', form)
      toast(`مقاله ${created.code} به پایگاه دانش اضافه شد`)
      setFreshId(created.id)
      setQ(''); setCategory('')
      // مقالهٔ تازه بلافاصله ابتدای فهرست قرار می‌گیرد تا کاربر ثبت را ببیند
      setKb((prev: any) => ({
        ...prev,
        items: [created, ...((prev?.items ?? []).filter((i: any) => i.id !== created.id))],
        summary: { ...(prev?.summary ?? {}), total: (prev?.summary?.total ?? 0) + 1 },
      }))
      setAddOpen(false)
      setForm({ category: 'درگاه پرداخت', title: '', problem: '', resolution: '', keywords: '', escalation_level: 'کارشناس ارشد' })
      // فهرست و شمارنده‌ها همان‌جا با رکورد تازه همگام می‌شوند؛ بارگذاری مجدد لازم نیست
    } catch (e: any) { toast(e.message, 'dan') } finally { setBusy(false) }
  }

  const openEdit = (row: any) => {
    setEditForm({
      id: row.id,
      category: row.category ?? '',
      title: row.title ?? '',
      problem: row.problem ?? '',
      resolution: row.resolution ?? '',
      keywords: row.keywords ?? '',
      escalation_level: row.escalation_level ?? '',
      status: row.status ?? 'published',
    })
    setEditOpen(true)
  }

  const saveArticle = async () => {
    if (!editForm.title.trim() || !editForm.problem.trim() || !editForm.resolution.trim()) {
      toast('عنوان، مشکل و راهکار الزامی است', 'warn')
      return
    }
    setSavingEdit(true)
    try {
      const { id, ...payload } = editForm
      await apiMutate('PUT', `/governance/knowledge/${id}`, payload)
      toast('مقاله پایگاه دانش بروزرسانی شد.')
      setEditOpen(false)
      setArticle(null)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSavingEdit(false)
    }
  }

  const archiveArticle = async (row: any) => {
    try {
      await apiMutate('DELETE', `/governance/knowledge/${row.id}`, {})
      toast(`مقاله «${row.title}» بایگانی شد.`)
      setArticle(null)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    }
  }

  const markUsed = async (row: any) => {
    try {
      await apiMutate('POST', `/governance/knowledge/${row.id}/use`)
      toast(`استفاده از «${row.title}» ثبت شد`)
      load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  const setActionStatus = async (row: any, status: string) => {
    try {
      await apiMutate('PUT', `/governance/improvements/${row.id}`, { status })
      toast('وضعیت اقدام اصلاحی بروزرسانی شد')
      load()
    } catch (e: any) { toast(e.message, 'dan') }
  }

  return (
    <div className="space-y-5">
      <PageHead
        title="پایگاه دانش و کانال‌ها"
        sub="بندهای ۵-۱-۳، ۵-۱-۷، ۵-۳-۲، ۵-۳-۳ و ۶-۵ — مستند کانال‌های ارتباطی، مدیریت دانش و اقدامات اصلاحی"
        actions={<>
          <ExportMenu dataset="knowledge" label="خروجی" />
          <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn>
          <Btn s="sm" icon="plus" onClick={() => setAddOpen(true)}>مقاله جدید</Btn>
        </>}
      />

      <StatStrip items={[
        { label: 'کانال ارتباطی فعال', value: faNum(channels.summary?.active ?? 0), tone: 'prime' },
        { label: 'مقاله پایگاه دانش', value: faNum(kb.summary?.total ?? 0), tone: 'info' },
        { label: 'اقدام اصلاحی باز', value: faNum(improvements.summary?.open ?? 0), tone: 'warn' },
        { label: 'اقدام تکمیل‌شده', value: faNum(improvements.summary?.done ?? 0), tone: 'ok' },
      ]} />

      <Tabs
        v={tab}
        set={setTab}
        opts={[
          { v: 'kb', l: 'پایگاه دانش', count: kb.summary?.total },
          { v: 'channels', l: 'کانال‌های ارتباطی', count: channels.summary?.total },
          { v: 'improve', l: 'اقدامات اصلاحی', count: improvements.summary?.total },
        ]}
      />

      {tab === 'kb' && (
        <>
          <Card>
            <CardHead icon="book" title="جستجو در دانش مرکز تماس" sub="دسته‌بندی، سطح ارجاع و راهکار رفع مشکل" />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="sm:col-span-2">
                <Input v={q} set={setQ} ph="جستجو بر اساس عنوان، کلیدواژه یا متن راهکار…" prefix={<Icon n="search" s={15} />} />
              </div>
              <Select v={category} set={setCategory} ph="همه دسته‌بندی‌ها" opts={(kb.categories ?? []).map((c: string) => ({ v: c, l: c }))} />
            </div>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {articles.map((a: any) => (
              <Card key={a.id} className="!p-4 hover:shadow-[var(--shadow-md)] transition-shadow">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="text-[13px] font-extrabold text-ink leading-6">{a.title}</p>
                    <div className="flex items-center gap-2 mt-1.5 flex-wrap">
                      <Badge tone="prime">{a.category}</Badge>
                      <span className="text-[10px] text-faint mono cell-ltr">{a.code}</span>
                      <span className="text-[10px] text-faint">· {faNum(a.usage_count)} بار استفاده</span>
                    </div>
                  </div>
                  <span className="w-9 h-9 rounded-xl bg-primesoft text-prime grid place-items-center shrink-0"><Icon n="book" s={17} /></span>
                </div>
                <p className="text-[11.5px] text-mut mt-3 leading-6 line-clamp-2">{a.problem}</p>
                <div className="flex items-center gap-2 mt-3">
                  <Btn v="soft" s="xs" icon="eye" onClick={() => setArticle(a)}>مشاهده راهکار</Btn>
                  <Btn v="outline" s="xs" icon="check" onClick={() => void markUsed(a)}>ثبت استفاده</Btn>
                  <Btn v="ghost" s="xs" icon="edit" onClick={() => openEdit(a)}>ویرایش</Btn>
                </div>
              </Card>
            ))}
          </div>
          {articles.length === 0 && <Card><p className="text-center text-[12px] text-mut py-8">مقاله‌ای با این جستجو یافت نشد.</p></Card>}
        </>
      )}

      {tab === 'channels' && (
        <Card>
          <CardHead icon="headset" title="کاتالوگ کانال‌های ارتباطی" sub="ساعت دسترسی، مسئول و مهلت پاسخ هر کانال — بند ۵-۱-۳" />
          <DataTable
            rows={channels.items ?? []}
            pageSize={8}
            cols={[
              { k: 'name', l: 'کانال', render: (r) => <div className="flex items-center gap-2"><Badge tone={CHANNEL_TONE[r.type] ?? 'mut'}>{r.name}</Badge><span className="mono cell-ltr text-[10px] text-faint">{r.code}</span></div> },
              { k: 'description', l: 'شرح', render: (r) => <span className="text-[11.5px] text-mut whitespace-normal block max-w-sm leading-5">{r.description}</span> },
              { k: 'availability', l: 'دسترسی', render: (r) => <span className="text-[11px] text-ink">{r.availability}</span> },
              { k: 'contact', l: 'نشانی / شماره', render: (r) => <span className="mono cell-ltr text-[10.5px] text-mut">{r.contact}</span> },
              { k: 'sla_minutes', l: 'SLA پاسخ', align: 'center', render: (r) => <Badge tone={r.sla_minutes <= 60 ? 'ok' : 'warn'}>{faNum(r.sla_minutes)} دقیقه</Badge> },
              { k: 'owner', l: 'مسئول', render: (r) => <span className="text-[11px] text-mut">{r.owner}</span> },
            ]}
          />
        </Card>
      )}

      {tab === 'improve' && (
        <Card>
          <CardHead icon="target" title="اقدامات اصلاحی و پیشگیرانه" sub="کاهش تماس از دست رفته و زمان پاسخ — بندهای ۵-۳-۳ و ۶-۵" />
          <DataTable
            rows={improvements.items ?? []}
            pageSize={8}
            cols={[
              { k: 'clause', l: 'بند', render: (r) => <Badge tone="prime">{r.clause}</Badge> },
              { k: 'title', l: 'اقدام', render: (r) => <span className="text-[12px] font-semibold text-ink whitespace-normal block max-w-md leading-5">{r.title}</span> },
              { k: 'source', l: 'منبع تحلیل', render: (r) => <span className="text-[11px] text-mut">{r.source}</span> },
              { k: 'owner', l: 'مسئول', render: (r) => <span className="text-[11px] text-mut">{r.owner}</span> },
              { k: 'due_on', l: 'مهلت', align: 'center', render: (r) => <span className="num-ltr text-[10.5px] text-faint">{formatJalaliDate(r.due_on)}</span> },
              {
                k: 'status', l: 'وضعیت', align: 'center',
                render: (r) => (
                  <select
                    value={r.status}
                    onChange={(e) => void setActionStatus(r, e.target.value)}
                    className="h-7 rounded-lg border border-line bg-surface px-2 text-[10.5px] text-ink"
                  >
                    {Object.entries(STATUS_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                  </select>
                ),
              },
            ]}
          />
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-3">
            {(improvements.items ?? []).slice(0, 4).map((r: any) => (
              <div key={r.id} className="border border-line rounded-xl p-3 bg-surface2/40">
                <p className="text-[11px] font-bold text-ink leading-5">{r.title}</p>
                <p className="text-[10.5px] text-mut mt-1 leading-5">{r.result}</p>
              </div>
            ))}
          </div>
        </Card>
      )}

      <Modal open={!!article} onClose={() => setArticle(null)} title={article?.title ?? ''} size="lg"
        footer={<><Btn v="outline" s="sm" onClick={() => setArticle(null)}>بستن</Btn><Btn v="soft" s="sm" icon="edit" onClick={() => article && openEdit(article)}>ویرایش</Btn><Btn v="danger" s="sm" icon="trash" onClick={() => article && void archiveArticle(article)}>بایگانی</Btn><Btn s="sm" icon="check" onClick={() => { void markUsed(article); setArticle(null) }}>ثبت استفاده</Btn></>}>
        {article && (
          <div className="space-y-4">
            <div className="flex items-center gap-2 flex-wrap">
              <Badge tone="prime">{article.category}</Badge>
              <Badge tone="info">ارجاع به: {article.escalation_level}</Badge>
              <span className="text-[10px] text-faint mono cell-ltr">{article.code}</span>
            </div>
            <div>
              <p className="text-[11px] font-bold text-faint mb-1">شرح مشکل</p>
              <p className="text-[12.5px] text-ink leading-7 bg-surface2/50 border border-line rounded-xl p-3">{article.problem}</p>
            </div>
            <div>
              <p className="text-[11px] font-bold text-faint mb-1">راهکار و مراحل پیگیری</p>
              <p className="text-[12.5px] text-ink leading-7 bg-oksoft/40 border border-ok/20 rounded-xl p-3">{article.resolution}</p>
            </div>
            <div className="grid grid-cols-2 gap-3 text-[11.5px]">
              <div className="bg-surface2/50 border border-line rounded-xl p-3"><p className="text-faint">کلیدواژه‌ها</p><p className="text-ink mt-1">{article.keywords}</p></div>
              <div className="bg-surface2/50 border border-line rounded-xl p-3"><p className="text-faint">مسئول بازبینی</p><p className="text-ink mt-1">{article.owner}</p></div>
            </div>
          </div>
        )}
      </Modal>

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="افزودن مقاله به پایگاه دانش" size="lg"
        footer={<><Btn v="outline" s="sm" onClick={() => setAddOpen(false)}>لغو</Btn><Btn s="sm" loading={busy} onClick={() => void createArticle()}>ثبت مقاله</Btn></>}>
        <div className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <Field label="دسته‌بندی" req><Input v={form.category} set={(v) => setForm({ ...form, category: v })} /></Field>
            <Field label="سطح ارجاع"><Input v={form.escalation_level} set={(v) => setForm({ ...form, escalation_level: v })} /></Field>
          </div>
          <Field label="عنوان" req><Input v={form.title} set={(v) => setForm({ ...form, title: v })} ph="مثال: خطای ۴۰۲ هنگام پرداخت" /></Field>
          <Field label="شرح مشکل" req><Textarea v={form.problem} set={(v) => setForm({ ...form, problem: v })} rows={3} /></Field>
          <Field label="راهکار و مراحل پیگیری" req><Textarea v={form.resolution} set={(v) => setForm({ ...form, resolution: v })} rows={3} /></Field>
          <Field label="کلیدواژه‌ها" hint="با کاما جدا کنید"><Input v={form.keywords} set={(v) => setForm({ ...form, keywords: v })} /></Field>
        </div>
      </Modal>

      <Modal open={editOpen} onClose={() => setEditOpen(false)} title="ویرایش مقاله پایگاه دانش" size="lg"
        footer={<><Btn v="outline" s="sm" onClick={() => setEditOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void saveArticle()} disabled={savingEdit}>{savingEdit ? 'در حال ذخیره…' : 'ذخیره تغییرات'}</Btn></>}>
        <div className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <Field label="دسته‌بندی"><Input v={editForm.category} set={(v) => setEditForm({ ...editForm, category: v })} /></Field>
            <Field label="سطح ارجاع"><Input v={editForm.escalation_level} set={(v) => setEditForm({ ...editForm, escalation_level: v })} /></Field>
            <Field label="وضعیت">
              <Select v={editForm.status} set={(v) => setEditForm({ ...editForm, status: v })} opts={[
                { v: 'draft', l: 'پیش‌نویس' },
                { v: 'published', l: 'منتشرشده' },
                { v: 'archived', l: 'بایگانی‌شده' },
              ]} />
            </Field>
          </div>
          <Field label="عنوان" req><Input v={editForm.title} set={(v) => setEditForm({ ...editForm, title: v })} /></Field>
          <Field label="شرح مشکل" req><Textarea v={editForm.problem} set={(v) => setEditForm({ ...editForm, problem: v })} rows={3} /></Field>
          <Field label="راهکار و مراحل پیگیری" req><Textarea v={editForm.resolution} set={(v) => setEditForm({ ...editForm, resolution: v })} rows={3} /></Field>
          <Field label="کلیدواژه‌ها"><Input v={editForm.keywords} set={(v) => setEditForm({ ...editForm, keywords: v })} /></Field>
        </div>
      </Modal>
    </div>
  )
}
