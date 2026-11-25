/** آزمون واقعی گردش مدرک شاهد: بارگذاری → تغییر وضعیت بند → دانلود → حذف */
import fs from 'node:fs'

const BASE = 'http://127.0.0.1:8010/api/v1'
const login = await fetch(`${BASE}/auth/login`, {
  method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
  body: JSON.stringify({ email: 'm.jafari@finopal.ir', password: 'secret123' }),
})
const token = (await login.json()).data.token
const H = { Authorization: `Bearer ${token}` }

const before = (await (await fetch(`${BASE}/compliance`, { headers: { ...H, Accept: 'application/json' } })).json()).data
const clauseBefore = before.items.find((i) => i.clause === '۵-۱-۹')
console.log('قبل: وضعیت ۵-۱-۹ =', clauseBefore.status, '| مدارک =', clauseBefore.docs)

/* فایل نمونهٔ PDF */
const pdf = Buffer.from('%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n')
fs.writeFileSync('.tools/tmp-evidence.pdf', pdf)

const fd = new FormData()
fd.set('clause', '۵-۱-۹')
fd.set('title', 'گزارش تست نفوذ و مانور تداوم خدمت (نمونه)')
fd.set('effective_date', '2026-11-01')
fd.set('file', new Blob([pdf], { type: 'application/pdf' }), 'penetration-test.pdf')

const up = await fetch(`${BASE}/compliance/evidence`, { method: 'POST', headers: H, body: fd })
const upJson = await up.json()
console.log('بارگذاری:', up.status, upJson?.data?.id ?? upJson?.error?.message)

const mid = (await (await fetch(`${BASE}/compliance`, { headers: { ...H, Accept: 'application/json' } })).json()).data
const clauseMid = mid.items.find((i) => i.clause === '۵-۱-۹')
console.log('بعد: وضعیت ۵-۱-۹ =', clauseMid.status, '| مدارک =', clauseMid.docs, '| unlocked =', clauseMid.doc_unlocked ?? false)

const id = upJson?.data?.id
if (id) {
  const dl = await fetch(`${BASE}/compliance/evidence/${id}/download`, { headers: H })
  const buf = Buffer.from(await dl.arrayBuffer())
  console.log('دانلود:', dl.status, buf.length, 'بایت', buf.subarray(0, 5).toString())
  const del = await fetch(`${BASE}/compliance/evidence/${id}`, { method: 'DELETE', headers: { ...H, Accept: 'application/json' } })
  console.log('حذف:', del.status)
}

const after = (await (await fetch(`${BASE}/compliance`, { headers: { ...H, Accept: 'application/json' } })).json()).data
const clauseAfter = after.items.find((i) => i.clause === '۵-۱-۹')
console.log('پس از حذف: وضعیت ۵-۱-۹ =', clauseAfter.status, '| مدارک =', clauseAfter.docs)

/* ۷-۳ */
const fd2 = new FormData()
fd2.set('clause', '۷-۳')
fd2.set('title', 'NDA و SLA امضاشده (نمونه)')
fd2.set('file', new Blob([pdf], { type: 'application/pdf' }), 'nda-sla.pdf')
const up2 = await fetch(`${BASE}/compliance/evidence`, { method: 'POST', headers: H, body: fd2 })
const j2 = await up2.json()
const c2 = (await (await fetch(`${BASE}/compliance`, { headers: { ...H, Accept: 'application/json' } })).json()).data
console.log('۷-۳ پس از بارگذاری:', up2.status, '| وضعیت =', c2.items.find((i) => i.clause === '۷-۳').status)
if (j2?.data?.id) await fetch(`${BASE}/compliance/evidence/${j2.data.id}`, { method: 'DELETE', headers: { ...H, Accept: 'application/json' } })

fs.unlinkSync('.tools/tmp-evidence.pdf')
