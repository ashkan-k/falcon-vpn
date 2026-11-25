import { useEffect, useState } from 'react'
import { PageHead } from '../admin/layout'
import { Badge, Btn, Card, CardHead, DataTable, Field, Input, Modal, Progress, Ring, Select, StatStrip, Tabs } from '../components/ui'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import { fa, faNum } from '../lib/labels'
import { formatJalaliDate } from '../lib/jalali'

const ANSWER: Record<string, { l: string; tone: string }> = {
  yes: { l: 'انطباق کامل', tone: 'ok' },
  partial: { l: 'انطباق نسبی', tone: 'warn' },
  no: { l: 'عدم انطباق', tone: 'dan' },
}

export function OutsourcingPage() {
  const { toast } = useApp()
  const [tab, setTab] = useState('contracts')
  const [outs, setOuts] = useState<any>({ items: [], summary: {} })
  const [aml, setAml] = useState<any>({ items: [], summary: {} })
  const [editRow, setEditRow] = useState<any>(null)
  const [savingAml, setSavingAml] = useState(false)
  const [amlForm, setAmlForm] = useState({ answer: 'yes', evidence: '', owner: '' })

  const load = () => {
    void apiGet<any>('/governance/outsourcing').then(setOuts).catch((e) => toast(e.message, 'dan'))
    void apiGet<any>('/governance/aml').then(setAml).catch((e) => toast(e.message, 'dan'))
  }
  useEffect(load, [])

  const openAml = (row: any) => {
    setAmlForm({ answer: row.answer ?? 'yes', evidence: row.evidence ?? '', owner: row.owner ?? '' })
    setEditRow(row)
  }

  const saveAml = async () => {
    if (!editRow) return
    setSavingAml(true)
    try {
      await apiMutate('PUT', `/governance/aml/${editRow.id}`, amlForm)
      toast('نتیجه خودارزیابی بروزرسانی شد.')
      setEditRow(null)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSavingAml(false)
    }
  }

  const s = outs.summary ?? {}
  const a = aml.summary ?? {}

  return (
    <div className="space-y-5">
      <PageHead
        title="برون‌سپاری، نظارت و امنیت"
        sub="بندهای ۷-۱ تا ۷-۵ و ۵-۱-۹ — قرارداد رازداری، سطح خدمت، نظارت شش‌ماهه و خودارزیابی امنیت اطلاعات"
        actions={<Btn v="outline" s="sm" icon="refresh" onClick={load}>تازه‌سازی</Btn>}
      />

      <StatStrip items={[
        { label: 'پیمانکاران ثبت‌شده', value: faNum(s.total ?? 0), tone: 'prime' },
        { label: 'قرارداد فعال', value: faNum(s.active ?? 0), tone: 'ok' },
        { label: 'NDA / SLA امضاشده', value: `${faNum(s.nda ?? 0)} / ${faNum(s.sla ?? 0)}`, tone: (s.nda === s.total && s.sla === s.total) ? 'ok' : 'warn' },
        { label: 'امتیاز خودارزیابی', value: `${faNum(a.score ?? 0)}٪`, tone: (a.score ?? 0) >= 90 ? 'ok' : 'warn' },
      ]} />

      <Tabs v={tab} set={setTab} opts={[
        { v: 'contracts', l: 'قرارداد و نظارت', count: s.total },
        { v: 'aml', l: 'خودارزیابی امنیت و AML', count: a.total },
      ]} />

      {tab === 'contracts' && (
        <>
          <Card>
            <CardHead icon="building" title="پیمانکاران مرکز تماس" sub="مسئولیت نهایی با شرکت پرداخت‌یار است — بندهای ۷-۱ و ۷-۲" actions={<Badge tone="prime">دورهٔ نظارت: شش‌ماهه</Badge>} />
            <DataTable
              rows={outs.items ?? []}
              pageSize={8}
              cols={[
                { k: 'vendor', l: 'پیمانکار', render: (r) => <div><p className="font-bold text-ink text-[12px]">{r.vendor}</p><p className="text-[9.5px] text-faint mono cell-ltr">{r.code}</p></div> },
                { k: 'scope', l: 'دامنهٔ خدمات', render: (r) => <span className="text-[11px] text-mut whitespace-normal block max-w-[190px] leading-5">{r.scope}</span> },
                { k: 'sla_hours', l: 'SLA', align: 'center', render: (r) => <Badge tone={r.sla_hours <= 24 ? 'ok' : 'warn'}>{faNum(r.sla_hours)} ساعت</Badge> },
                { k: 'nda_signed', l: 'NDA', align: 'center', render: (r) => <Badge tone={r.nda_signed ? 'ok' : 'dan'} dot>{r.nda_signed ? 'امضا شده' : 'ناقص'}</Badge> },
                { k: 'sla_signed', l: 'SLA', align: 'center', render: (r) => <Badge tone={r.sla_signed ? 'ok' : 'warn'} dot>{r.sla_signed ? 'امضا شده' : 'در جریان'}</Badge> },
                { k: 'contract', l: 'بازهٔ قرارداد', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{r.contract_from ? `${formatJalaliDate(r.contract_from)} تا ${formatJalaliDate(r.contract_to)}` : '—'}</span> },
                { k: 'last_audit_on', l: 'آخرین نظارت', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{r.last_audit_on ? formatJalaliDate(r.last_audit_on) : '—'}</span> },
                { k: 'next_audit_on', l: 'نظارت بعدی', align: 'center', render: (r) => <span className="num-ltr text-[10px] text-faint">{r.next_audit_on ? formatJalaliDate(r.next_audit_on) : '—'}</span> },
                { k: 'score', l: 'امتیاز', align: 'center', render: (r) => <Badge tone={r.score >= 85 ? 'ok' : 'mut'}>{r.score ? `${faNum(r.score)}٪` : '—'}</Badge> },
                { k: 'status', l: 'وضعیت', align: 'center', render: (r) => <Badge tone={r.status === 'active' ? 'ok' : 'warn'} dot>{r.status === 'active' ? 'فعال' : 'در حال راه‌اندازی'}</Badge> },
              ]}
            />
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <Card>
              <CardHead icon="calendar" title="نظارت بعدی" sub="حداقل دو بار در سال — بند ۷-۴" />
              <p className="text-[24px] font-extrabold text-prime tnum num-ltr">{s.next_audit ? formatJalaliDate(s.next_audit) : '—'}</p>
              <p className="text-[11px] text-mut mt-2 leading-6">سوابق ارزیابی و گزارش‌های نظارت حداقل دو سال برای ممیزی شاپرک نگهداری می‌شود.</p>
            </Card>
            <Card>
              <CardHead icon="verify" title="کیفیت نظارت" sub="میانگین امتیاز پیمانکاران فعال" />
              <div className="flex items-center gap-4">
                <Ring v={s.avg_score ?? 0} size={78} label={`${faNum(s.avg_score ?? 0)}٪`} />
                <p className="text-[11px] text-mut leading-6">ارزیابی بر پایهٔ کیفیت پاسخگویی، رعایت SLA و نتیجهٔ بازبینی مکالمات انجام می‌شود.</p>
              </div>
            </Card>
            <Card>
              <CardHead icon="shield" title="مسئولیت نهایی" sub="بندهای ۷-۱ و ۷-۵" />
              <p className="text-[11.5px] text-mut leading-7">برون‌سپاری، مسئولیت شرکت پرداخت‌یار را ساقط نمی‌کند؛ در صورت شناسایی مغایرت توسط شاپرک، پاسخگویی نهایی بر عهدهٔ شرکت است.</p>
            </Card>
          </div>
        </>
      )}

      {tab === 'aml' && (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
            <Card className="lg:col-span-1">
              <CardHead icon="shield" title="امتیاز انطباق" sub="خودارزیابی امنیت اطلاعات" />
              <div className="flex items-center gap-3">
                <Ring v={a.score ?? 0} size={88} label={`${faNum(a.score ?? 0)}٪`} />
                <div className="text-[11px] text-mut leading-6">
                  <p>{faNum(a.yes ?? 0)} مورد کامل</p>
                  <p>{faNum(a.partial ?? 0)} مورد نسبی</p>
                  <p>{faNum(a.no ?? 0)} مورد ناقص</p>
                </div>
              </div>
            </Card>
            <Card className="lg:col-span-3">
              <CardHead icon="lock" title="چک‌لیست بند ۵-۱-۹" sub="مبارزه با پولشویی، امنیت داده و عدم افشای اطلاعات" />
              <div className="space-y-2.5">
                {(aml.items ?? []).map((x: any) => (
                  <div key={x.id} className="flex items-center gap-3 border border-line rounded-xl px-3 py-2 bg-surface2/40">
                    <Badge tone={ANSWER[x.answer]?.tone ?? 'mut'} dot className="shrink-0">{ANSWER[x.answer]?.l ?? '—'}</Badge>
                    <p className="text-[11.5px] text-ink flex-1 leading-5">{x.item}</p>
                    <span className="text-[9.5px] text-faint num-ltr shrink-0">{formatJalaliDate(x.assessed_on)}</span>
                  </div>
                ))}
              </div>
            </Card>
          </div>

          <Card>
            <CardHead icon="file" title="شواهد و مسئول هر مورد" sub="سابقهٔ خودارزیابی برای ممیزی شاپرک" />
            <DataTable
              rows={aml.items ?? []}
              pageSize={10}
              cols={[
                { k: 'item', l: 'مورد کنترل', render: (r) => <span className="text-[11.5px] font-semibold text-ink whitespace-normal block max-w-sm leading-5">{r.item}</span> },
                { k: 'answer', l: 'نتیجه', align: 'center', render: (r) => <Badge tone={ANSWER[r.answer]?.tone ?? 'mut'}>{ANSWER[r.answer]?.l ?? '—'}</Badge> },
                { k: 'evidence', l: 'شاهد', render: (r) => <span className="text-[10.5px] text-mut whitespace-normal block max-w-md leading-5">{r.evidence}</span> },
                { k: 'owner', l: 'مسئول', render: (r) => <span className="text-[10.5px] text-mut">{r.owner || '—'}</span> },
                { k: 'act', l: '', align: 'end', render: (r) => <Btn v="ghost" s="xs" icon="edit" onClick={() => openAml(r)}>ویرایش</Btn> },
              ]}
            />
            <div className="mt-4">
              <p className="text-[10.5px] text-faint mb-1.5">نسبت موارد منطبق</p>
              <Progress v={a.score ?? 0} tone={(a.score ?? 0) >= 90 ? 'ok' : 'warn'} h={7} />
            </div>
          </Card>
        </>
      )}

      <Modal
        open={!!editRow}
        onClose={() => setEditRow(null)}
        title="بروزرسانی خودارزیابی امنیت"
        footer={<><Btn v="outline" s="sm" onClick={() => setEditRow(null)}>لغو</Btn><Btn s="sm" onClick={() => void saveAml()} disabled={savingAml}>{savingAml ? 'در حال ذخیره…' : 'ذخیره'}</Btn></>}
      >
        <p className="text-[11.5px] text-mut leading-6 mb-4">{editRow?.item}</p>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="نتیجه"><Select v={amlForm.answer} set={(v) => setAmlForm({ ...amlForm, answer: v })} opts={Object.entries(ANSWER).map(([v, o]) => ({ v, l: o.l }))} /></Field>
          <Field label="مسئول"><Input v={amlForm.owner} set={(v) => setAmlForm({ ...amlForm, owner: v })} /></Field>
          <div className="sm:col-span-2"><Field label="شاهد / توضیح"><Input v={amlForm.evidence} set={(v) => setAmlForm({ ...amlForm, evidence: v })} ph="سند، سامانه یا رویهٔ مرتبط" /></Field></div>
        </div>
      </Modal>
    </div>
  )
}
