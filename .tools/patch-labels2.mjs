import fs from 'node:fs'

/* ---------- ۱) outsourcing: بدون مقدار لاتین خام ---------- */
{
  const f = 'frontend/src/pages/outsourcing.tsx'
  let t = fs.readFileSync(f, 'utf8')
  const o = t
  t = t.replace(/\{ANSWER\[x\.answer\]\?\.l \?\? x\.answer\}/g, "{ANSWER[x.answer]?.l ?? '—'}")
  t = t.replace(/\{ANSWER\[r\.answer\]\?\.l \?\? r\.answer\}/g, "{ANSWER[r.answer]?.l ?? '—'}")
  if (t !== o) { fs.writeFileSync(f, t, 'utf8'); console.log('outsourcing ok') }
}

/* ---------- ۲) compliance: وضعیت نامشخص ---------- */
{
  const f = 'frontend/src/pages/compliance.tsx'
  let t = fs.readFileSync(f, 'utf8')
  const o = t
  t = t.replace(/\{STATUS\[r\.status\]\?\.l \?\? r\.status\}/g, "{STATUS[r.status]?.l ?? '—'}")
  t = t.replace(/\{TITLES\[r\.module\]\?\.t \?\? r\.module\}/g, "{TITLES[r.module]?.t ?? '—'}")
  if (t !== o) { fs.writeFileSync(f, t, 'utf8'); console.log('compliance ok') }
}

/* ---------- ۳) customers: برجسته‌سازی مشتری تازه ---------- */
{
  const f = 'frontend/src/pages/customers.tsx'
  let t = fs.readFileSync(f, 'utf8')
  const o = t

  t = t.replace(
    "  const [form, setForm] = useState({ name: '', type: 'merchant', phone: '', email: '', city: '', company: '' })",
    "  const [form, setForm] = useState({ name: '', type: 'merchant', phone: '', email: '', city: '', company: '' })\n  const [newId, setNewId] = useState<number | null>(null)",
  )
  t = t.replace(
    "      await apiMutate('POST', '/customers', form)\n      setModal(false); toast('مشتری جدید ثبت شد'); load()",
    "      const created = await apiMutate<any>('POST', '/customers', form)\n      setModal(false); toast(`مشتری ${created.code} ثبت شد`); setNewId(created.id); load()",
  )
  t = t.replace(
    "          pageSize={10}\n          onRow={(c) => navigate(`/crm/customers/${c.id}`)}",
    "          pageSize={10}\n          highlight={newId}\n          onRow={(c) => navigate(`/crm/customers/${c.id}`)}",
  )
  if (t !== o) { fs.writeFileSync(f, t, 'utf8'); console.log('customers ok') }
}

/* ---------- ۴) knowledge: مقالهٔ تازه اول لیست ---------- */
{
  const f = 'frontend/src/pages/knowledge.tsx'
  let t = fs.readFileSync(f, 'utf8')
  const o = t

  t = t.replace(
    "  const [busy, setBusy] = useState(false)",
    "  const [busy, setBusy] = useState(false)\n  const [freshId, setFreshId] = useState<number | null>(null)",
  )
  t = t.replace(
    "      await apiMutate('POST', '/governance/knowledge', form)\n      toast('مقاله جدید به پایگاه دانش اضافه شد')",
    "      const created = await apiMutate<any>('POST', '/governance/knowledge', form)\n      toast(`مقاله ${created.code} به پایگاه دانش اضافه شد`)\n      setFreshId(created.id)\n      setQ(''); setCategory('')",
  )
  t = t.replace(
    "  const articles = useMemo(() => {\n    const s = q.trim().toLowerCase()\n    return (kb.items ?? []).filter((a: any) => {",
    "  const articles = useMemo(() => {\n    const s = q.trim().toLowerCase()\n    const list = (kb.items ?? []).filter((a: any) => {",
  )
  t = t.replace(
    "      return true\n    })\n  }, [kb.items, q, category])",
    "      return true\n    })\n    // مقالهٔ تازه‌ثبت‌شده ابتدای فهرست بیاید\n    return list.sort((a: any, b: any) => (a.id === freshId ? -1 : b.id === freshId ? 1 : 0))\n  }, [kb.items, q, category, freshId])",
  )
  if (t !== o) { fs.writeFileSync(f, t, 'utf8'); console.log('knowledge ok') }
}
