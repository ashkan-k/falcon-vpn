import fs from 'node:fs'
import path from 'node:path'

const BASE = 'http://127.0.0.1:8010/api/v1'
const OUT = '.tools/out'
fs.mkdirSync(OUT, { recursive: true })

let token = ''
async function login() {
  const r = await fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email: 'm.jafari@finopal.ir', password: 'secret123' }),
  })
  const j = await r.json()
  token = j?.data?.token ?? j?.data?.data?.token
  if (!token) throw new Error('login failed: ' + JSON.stringify(j).slice(0, 300))
}

const datasets = [
  'requests', 'complaints', 'calls', 'customers', 'users', 'audit',
  'surveys', 'knowledge', 'outsourcing', 'aml', 'improvements', 'compliance', 'ivr', 'reports',
]
const formats = ['csv', 'xlsx', 'pdf']

await login()
const results = []
for (const ds of datasets) {
  for (const fmt of formats) {
    const url = `${BASE}/export/${ds}?format=${fmt}`
    try {
      const r = await fetch(url, { headers: { Authorization: `Bearer ${token}`, Accept: '*/*' } })
      const buf = Buffer.from(await r.arrayBuffer())
      const ok = r.ok && buf.length > 200
      const magic = buf.subarray(0, 4).toString('hex')
      const sigOk =
        fmt === 'pdf' ? buf.subarray(0, 4).toString() === '%PDF' : fmt === 'xlsx' ? magic === '504b0304' : true
      const file = path.join(OUT, `${ds}.${fmt}`)
      if (ok) fs.writeFileSync(file, buf)
      results.push({ ds, fmt, status: r.status, bytes: buf.length, sigOk, ok: ok && sigOk })
      console.log(`${ok && sigOk ? 'PASS' : 'FAIL'}  ${ds.padEnd(13)} ${fmt.padEnd(4)} ${r.status} ${buf.length}b ${sigOk ? '' : 'BAD-SIG'}`)
    } catch (e) {
      results.push({ ds, fmt, ok: false, error: String(e) })
      console.log(`FAIL  ${ds} ${fmt} ${e}`)
    }
  }
}

const pass = results.filter((r) => r.ok).length
console.log(`\n${pass}/${results.length} passed`)
fs.writeFileSync('.tools/out/export-report.json', JSON.stringify(results, null, 2))
