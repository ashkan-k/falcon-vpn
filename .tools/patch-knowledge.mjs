import fs from 'node:fs'

const file = 'frontend/src/pages/knowledge.tsx'
let t = fs.readFileSync(file, 'utf8')
const orig = t

t = t.replace(
  "import { fa, faNum } from '../lib/labels'",
  "import { fa, faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
)

t = t.replace(
  "  const [busy, setBusy] = useState(false)",
  `  const [busy, setBusy] = useState(false)
  const [editOpen, setEditOpen] = useState(false)
  const [editForm, setEditForm] = useState({ id: 0, category: '', title: '', problem: '', resolution: '', keywords: '', escalation_level: '', status: 'published' })
  const [savingEdit, setSavingEdit] = useState(false)`,
)

t = t.replace(
  "  const markUsed = async (row: any) => {",
  `  const openEdit = (row: any) => {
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
      await apiMutate('PUT', \`/governance/knowledge/\${id}\`, payload)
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
      await apiMutate('DELETE', \`/governance/knowledge/\${row.id}\`, {})
      toast(\`مقاله «\${row.title}» بایگانی شد.\`)
      setArticle(null)
      load()
    } catch (e: any) {
      toast(e.message, 'dan')
    }
  }

  const markUsed = async (row: any) => {`,
)

/* دکمه‌های ویرایش/آرشیو روی کارت مقاله */
t = t.replace(
  '                  <Btn v="outline" s="xs" icon="check" onClick={() => void markUsed(a)}>ثبت استفاده</Btn>',
  '                  <Btn v="outline" s="xs" icon="check" onClick={() => void markUsed(a)}>ثبت استفاده</Btn>\n                  <Btn v="ghost" s="xs" icon="edit" onClick={() => openEdit(a)}>ویرایش</Btn>',
)

/* تاریخ شمسی مهلت اقدام اصلاحی */
t = t.replace(
  '<span className="tnum text-[10.5px] text-faint">{r.due_on}</span>',
  '<span className="num-ltr text-[10.5px] text-faint">{formatJalaliDate(r.due_on)}</span>',
)

/* فوتر مودال مشاهده: دکمهٔ ویرایش + آرشیو */
t = t.replace(
  'footer={<><Btn v="outline" s="sm" onClick={() => setArticle(null)}>بستن</Btn><Btn s="sm" icon="check" onClick={() => { void markUsed(article); setArticle(null) }}>ثبت استفاده از راهکار</Btn></>}>',
  'footer={<><Btn v="outline" s="sm" onClick={() => setArticle(null)}>بستن</Btn><Btn v="soft" s="sm" icon="edit" onClick={() => article && openEdit(article)}>ویرایش</Btn><Btn v="danger" s="sm" icon="trash" onClick={() => article && void archiveArticle(article)}>بایگانی</Btn><Btn s="sm" icon="check" onClick={() => { void markUsed(article); setArticle(null) }}>ثبت استفاده</Btn></>}>',
)

/* مودال ویرایش مقاله */
const modal = `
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
`
const marker = "    </div>\n  )\n}\n"
const last = t.lastIndexOf(marker)
if (last < 0) throw new Error('knowledge end not found')
t = t.slice(0, last) + modal + t.slice(last)

if (t === orig) throw new Error('no change')
fs.writeFileSync(file, t, 'utf8')
console.log('knowledge.tsx patched')
