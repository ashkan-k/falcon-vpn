import fs from 'node:fs'

const file = 'frontend/src/pages/customers.tsx'
let t = fs.readFileSync(file, 'utf8')
const orig = t

/* 1) برچسب فارسی برای وضعیت در تایم‌لاین */
t = t.replace(
  '{ev.status}</Badge>',
  "{labelOf({ ...REQUEST_STATUS_LABELS, ...COMPLAINT_STATUS_LABELS, ...CALL_STATUS_LABELS, ...SATISFACTION_LABELS }, String(ev.status))}</Badge>",
)

/* 2) ایمپورت‌های لازم */
t = t.replace(
  "import { fa, faNum, labelOf,",
  "import { fa, faNum, labelOf, REQUEST_STATUS_LABELS, COMPLAINT_STATUS_LABELS, CALL_STATUS_LABELS,",
)

/* 3) state ویرایش در صفحهٔ جزئیات */
t = t.replace(
  "  const [tab, setTab] = useState('timeline')",
  `  const [tab, setTab] = useState('timeline')
  const [editOpen, setEditOpen] = useState(false)
  const [savingEdit, setSavingEdit] = useState(false)
  const [editForm, setEditForm] = useState({ name: '', phone: '', email: '', city: '', company: '', type: 'merchant', status: 'active' })`,
)

/* 4) تابع ذخیرهٔ ویرایش */
t = t.replace(
  "  if (!data) return <div",
  `  const openEdit = () => {
    setEditForm({
      name: data.name ?? '',
      phone: data.phone ?? '',
      email: data.email ?? '',
      city: data.city ?? '',
      company: data.company ?? '',
      type: data.type ?? 'merchant',
      status: data.status ?? 'active',
    })
    setEditOpen(true)
  }

  const saveEdit = async () => {
    if (!editForm.name.trim()) {
      toast('نام مشتری الزامی است.', 'dan')
      return
    }
    setSavingEdit(true)
    try {
      await apiMutate('PUT', \`/customers/\${id}\`, editForm)
      toast('اطلاعات مشتری بروزرسانی شد.')
      setEditOpen(false)
      void apiGet<any>(\`/customers/\${id}\`).then(setData)
    } catch (e: any) {
      toast(e.message, 'dan')
    } finally {
      setSavingEdit(false)
    }
  }

  if (!data) return <div`,
)

/* 5) دکمهٔ ویرایش در هدر */
t = t.replace(
  '(?<chevS" onClick={() => navigate(\'/crm/customers\')}>[^<]*</Btn>)',
  '',
) // no-op guard

t = t.replace(
  "<Btn v=\"outline\" s=\"sm\" icon=\"chevS\" onClick={() => navigate('/crm/customers')}>",
  "<Btn v=\"soft\" s=\"sm\" icon=\"edit\" onClick={openEdit}>ویرایش</Btn><Btn v=\"outline\" s=\"sm\" icon=\"chevS\" onClick={() => navigate('/crm/customers')}>",
)

/* 6) مودال ویرایش در انتهای صفحهٔ جزئیات */
const modal = `
      <Modal
        open={editOpen}
        onClose={() => setEditOpen(false)}
        title="ویرایش اطلاعات مشتری"
        footer={<><Btn v="outline" s="sm" onClick={() => setEditOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void saveEdit()} disabled={savingEdit}>{savingEdit ? 'در حال ذخیره…' : 'ذخیره تغییرات'}</Btn></>}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Field label="نام" req><Input v={editForm.name} set={(v) => setEditForm({ ...editForm, name: v })} /></Field>
          <Field label="تلفن"><Input v={editForm.phone} set={(v) => setEditForm({ ...editForm, phone: v })} ltr /></Field>
          <Field label="ایمیل"><Input v={editForm.email} set={(v) => setEditForm({ ...editForm, email: v })} ltr /></Field>
          <Field label="شهر"><Input v={editForm.city} set={(v) => setEditForm({ ...editForm, city: v })} /></Field>
          <Field label="شرکت"><Input v={editForm.company} set={(v) => setEditForm({ ...editForm, company: v })} /></Field>
          <Field label="نوع مشتری"><Select v={editForm.type} set={(v) => setEditForm({ ...editForm, type: v })} opts={Object.entries(CUSTOMER_TYPE_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
          <Field label="وضعیت"><Select v={editForm.status} set={(v) => setEditForm({ ...editForm, status: v })} opts={Object.entries(CUSTOMER_STATUS_LABELS).map(([v, l]) => ({ v, l }))} /></Field>
        </div>
      </Modal>
`

// قبل از بستهٔ پایانی تابع صفحهٔ جزئیات
const marker = "    </div>\n  )\n}\n"
const last = t.lastIndexOf(marker)
if (last < 0) throw new Error('detail page end not found')
t = t.slice(0, last) + modal + t.slice(last)

if (t === orig) throw new Error('no changes')
fs.writeFileSync(file, t, 'utf8')
console.log('customers.tsx patched')
