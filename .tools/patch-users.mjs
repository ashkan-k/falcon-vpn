import fs from 'node:fs'

const f = 'frontend/src/pages/users.tsx'
let t = fs.readFileSync(f, 'utf8')
const o = t

t = t.replace(
  "  const [items, setItems] = useState<any[]>([])",
  "  const [items, setItems] = useState<any[]>([])\n  const [newId, setNewId] = useState<number | null>(null)",
)

t = t.replace(
  `        await apiMutate('POST', '/users', {
          name: form.name,
          email: form.email,
          mobile: form.mobile,
          password: form.password,
          role: form.role,
        })
        toast('کاربر جدید ایجاد شد', 'ok')`,
  `        const created = await apiMutate<any>('POST', '/users', {
          name: form.name,
          email: form.email,
          mobile: form.mobile,
          password: form.password,
          role: form.role,
        })
        toast(\`کاربر «\${created.name}» ایجاد شد\`, 'ok')
        setNewId(created.id)`,
)

t = t.replace(
  `        <DataTable
          rows={filtered}
          cols={[`,
  `        <DataTable
          rows={filtered}
          highlight={newId}
          cols={[`,
)

if (t === o) throw new Error('no change')
fs.writeFileSync(f, t, 'utf8')
console.log('users patched')
