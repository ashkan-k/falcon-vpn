import fs from 'node:fs'

/* ---------------- 1) صفحهٔ برون‌سپاری: ویرایش نتیجهٔ خودارزیابی + تاریخ شمسی ---------------- */
{
  const file = 'frontend/src/pages/outsourcing.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t

  t = t.replace(
    "import { Badge, Btn, Card, CardHead, DataTable, Progress, Ring, StatStrip, Tabs } from '../components/ui'",
    "import { Badge, Btn, Card, CardHead, DataTable, Field, Input, Modal, Progress, Ring, Select, StatStrip, Tabs } from '../components/ui'",
  )
  t = t.replace(
    "import { apiGet } from '../lib/api'",
    "import { apiGet, apiMutate } from '../lib/api'",
  )
  t = t.replace(
    "import { fa, faNum } from '../lib/labels'",
    "import { fa, faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
  )

  t = t.replace(
    "  const [aml, setAml] = useState<any>({ items: [], summary: {} })",
    `  const [aml, setAml] = useState<any>({ items: [], summary: {} })
  const [editRow, setEditRow] = useState<any>(null)
  const [savingAml, setSavingAml] = useState(false)
  const [amlForm, setAmlForm] = useState({ answer: 'yes', evidence: '', owner: '' })`,
  )

  t = t.replace(
    "  const s = outs.summary ?? {}",
    `  const openAml = (row: any) => {
    setAmlForm({ answer: row.answer ?? 'yes', evidence: row.evidence ?? '', owner: row.owner ?? '' })
    setEditRow(row)
  }

  const saveAml = async () => {
    if (!editRow) return
    setSavingAml(true)
    try {
      await apiMutate('PUT', \`/governance/aml/\${editRow.id}\`, amlForm)
      toast('نتیجه خودارزیابی بروزرسانی شد.')
      setEditRow(null)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSavingAml(false)
    }
  }

  const s = outs.summary ?? {}`,
  )

  /* تاریخ شمسی به‌جای تاریخ خام میلادی */
  t = t.replace(
    '<span className="text-[9.5px] text-faint tnum shrink-0">{x.assessed_on}</span>',
    '<span className="text-[9.5px] text-faint num-ltr shrink-0">{formatJalaliDate(x.assessed_on)}</span>',
  )

  /* دکمهٔ ویرایش در جدول شواهد */
  t = t.replace(
    "                { k: 'owner', l: 'مسئول', render: (r) => <span className=\"text-[10.5px] text-mut\">{r.owner}</span> },",
    "                { k: 'owner', l: 'مسئول', render: (r) => <span className=\"text-[10.5px] text-mut\">{r.owner || '—'}</span> },\n                { k: 'act', l: '', align: 'end', render: (r) => <Btn v=\"ghost\" s=\"xs\" icon=\"edit\" onClick={() => openAml(r)}>ویرایش</Btn> },",
  )

  /* مودال ویرایش */
  const modal = `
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
`
  const marker = "    </div>\n  )\n}\n"
  const last = t.lastIndexOf(marker)
  if (last < 0) throw new Error('outsourcing end not found')
  t = t.slice(0, last) + modal + t.slice(last)

  if (t === orig) throw new Error('outsourcing: no change')
  fs.writeFileSync(file, t, 'utf8')
  console.log('outsourcing.tsx patched')
}

/* ---------------- 2) صفحهٔ پایگاه دانش: ویرایش/آرشیو مقاله ---------------- */
{
  const file = 'frontend/src/pages/knowledge.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t
  console.log(t.slice(0, 1400))
  if (t === orig) fs.writeFileSync(file, t, 'utf8')
}
