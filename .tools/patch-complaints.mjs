import fs from 'node:fs'

const file = 'frontend/src/pages/complaints.tsx'
let t = fs.readFileSync(file, 'utf8')
const before = t

// 1) دکمهٔ «ثبت شکایت» را کنار دکمهٔ تازه‌سازی اضافه کن
t = t.replace(
  /(actions=\{)(<Btn v="outline" s="sm" icon="refresh" onClick=\{load\}>[^<]*<\/Btn>)(\})/,
  (m, a, btn, z) => `${a}<><Btn s="sm" icon="plus" onClick={() => setCreateOpen(true)}>ثبت شکایت</Btn>${btn}</>${z}`,
)

// 2) مودال ثبت شکایت را قبل از مودال تغییر وضعیت اضافه کن
const anchor = '<Modal'
const idx = t.indexOf(anchor, t.indexOf('return ('))
if (idx < 0) throw new Error('modal anchor not found')

const modal = `<Modal
        open={createOpen}
        onClose={() => setCreateOpen(false)}
        title="ثبت شکایت جدید"
        footer={<><Btn v="outline" s="sm" onClick={() => setCreateOpen(false)}>لغو</Btn><Btn s="sm" onClick={() => void createComplaint()} disabled={saving}>{saving ? 'در حال ثبت…' : 'ثبت شکایت'}</Btn></>}
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="sm:col-span-2">
            <Field label="مشتری" req>
              <Select
                v={form.customer_id}
                set={(v) => setForm({ ...form, customer_id: v })}
                opts={customers.map((c) => ({ v: String(c.id), l: \`\${c.name} — \${c.code}\` }))}
                ph="انتخاب مشتری…"
              />
            </Field>
          </div>
          <Field label="شدت شکایت"><Select v={form.severity} set={(v) => setForm({ ...form, severity: v })} opts={SEVERITY_OPTS} /></Field>
          <Field label="موضوع" req><Input v={form.subject} set={(v) => setForm({ ...form, subject: v })} ph="خلاصه شکایت مشتری" /></Field>
          <div className="sm:col-span-2"><Field label="شرح شکایت"><Textarea v={form.description} set={(v) => setForm({ ...form, description: v })} ph="جزئیات، زمان و اثر مشاهده‌شده…" /></Field></div>
        </div>
      </Modal>

      `
t = t.slice(0, idx) + modal + t.slice(idx)

if (t === before) throw new Error('no change applied')
fs.writeFileSync(file, t, 'utf8')
console.log('complaints.tsx patched')
