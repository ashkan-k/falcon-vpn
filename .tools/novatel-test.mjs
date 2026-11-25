import fs from 'node:fs'

const BASE = 'http://127.0.0.1:8010/api/v1'
let token = ''
const H = () => ({ Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', Accept: 'application/json' })

async function login() {
  const r = await fetch(`${BASE}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email: 'm.jafari@finopal.ir', password: 'secret123' }),
  })
  const j = await r.json()
  token = j.data.token
}
const call = async (m, p, body) => {
  const r = await fetch(BASE + p, { method: m, headers: H(), body: body ? JSON.stringify(body) : undefined })
  const j = await r.json().catch(() => ({}))
  return { status: r.status, j }
}
const log = (ok, label, extra = '') => console.log(`${ok ? 'PASS' : 'FAIL'}  ${label} ${extra}`)

await login()
const results = []

// 1) show
let r = await call('GET', '/integrations/novatel')
log(r.status === 200 && r.j?.data?.webhooks?.ringing, 'وضعیت اتصال نواتل', r.status)
results.push(['show', r.status === 200])

// 2) update settings (sandbox, enabled)
r = await call('PUT', '/integrations/novatel', { enabled: true, sandbox: true, tenant: 'fino.sandbox', admin_phone: '02191000000', api_key: 'test-webhook-key' })
log(r.status === 200 && r.j?.data?.settings?.enabled === true, 'ذخیرهٔ تنظیمات', JSON.stringify(r.j?.data?.settings ?? r.j).slice(0, 120))
results.push(['update', r.status === 200])

// 3) test connection
r = await call('POST', '/integrations/novatel/test')
const health = r.j?.data
log(r.status === 200 && health?.ok === true, 'آزمون اتصال', `${health?.mode} ops=${health?.operators} ${health?.latency_ms}ms`)
results.push(['test', health?.ok === true])

// 4) webhook ringing
const callId = 'SBX-' + Date.now()
let w = await fetch(`${BASE}/webhooks/novatel/voip/ringing`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', ApiKey: 'test-webhook-key' },
  body: JSON.stringify({ callID: callId, source: '989121234567', destination: '982191000000', direction: 'in', eventType: 'ringing', eventTime: '2026-11-25 10:00:00', linkedId: 'lnk-1' }),
})
let wj = await w.json()
log(w.status === 200 && wj?.data?.call_id, 'وب‌هوک ringing', `${w.status} ${wj?.data?.call_id ?? ''}`)
results.push(['webhook-ringing', w.status === 200])

// 5) webhook answer
w = await fetch(`${BASE}/webhooks/novatel/voip/answer`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', ApiKey: 'test-webhook-key' },
  body: JSON.stringify({ callID: callId, state: 'answered', eventType: 'answer', eventTime: '2026-11-25 10:00:05', linkedId: 'lnk-1' }),
})
wj = await w.json()
log(w.status === 200 && wj?.data?.status === 'answered', 'وب‌هوک answer', wj?.data?.status)
results.push(['webhook-answer', wj?.data?.status === 'answered'])

// 6) webhook endcall with recording
w = await fetch(`${BASE}/webhooks/novatel/voip/endcall`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json', ApiKey: 'test-webhook-key' },
  body: JSON.stringify({ callID: callId, state: 'answered', duration: 95, buildSeconds: 8, rec_file: 'nova-rec-1.mp3', endtime: '2026-11-25 10:01:40', linkedId: 'lnk-1' }),
})
wj = await w.json()
log(w.status === 200 && wj?.data?.recording === true, 'وب‌هوک endcall + ضبط', JSON.stringify(wj?.data))
results.push(['webhook-endcall', wj?.data?.recording === true])

// 7) wrong api key rejected
w = await fetch(`${BASE}/webhooks/novatel/voip/ringing`, { method: 'POST', headers: { 'Content-Type': 'application/json', ApiKey: 'wrong' }, body: JSON.stringify({ callID: 'x' }) })
log(w.status === 401, 'رد کلید نامعتبر', w.status)
results.push(['webhook-auth', w.status === 401])

// 8) sync
r = await call('POST', '/integrations/novatel/sync', { days: 1 })
const sync = r.j?.data
log(r.status === 200 && typeof sync?.created === 'number', 'همگام‌سازی تماس‌ها', JSON.stringify(sync))
results.push(['sync', r.status === 200 && typeof sync?.created === 'number'])

// 9) click to dial
r = await call('POST', '/integrations/novatel/dial', { to: '09121234567', from: '09121002001' })
log(r.status === 200 && r.j?.data?.result, 'تماس کلیکی', JSON.stringify(r.j?.data?.result ?? r.j).slice(0, 120))
results.push(['dial', r.status === 200])

// 10) recording download for the created call
const list = await call('GET', '/calls?per_page=200')
const created = (list.j?.data?.items ?? []).find((c) => c.provider_id === callId)
if (created) {
  const rr = await fetch(`${BASE}/calls/${created.id}/recording`, { headers: H() })
  const buf = Buffer.from(await rr.arrayBuffer())
  log(rr.status === 200 && buf.length > 100, 'دانلود فایل ضبط', `${rr.status} ${buf.length}b ${buf.subarray(0, 4).toString()}`)
  results.push(['recording', rr.status === 200 && buf.length > 100])
} else {
  log(false, 'دانلود فایل ضبط', 'call not found')
  results.push(['recording', false])
}

// 11) push customer to Novatel CRM
const cs = await call('GET', '/customers?per_page=1')
const cid = (cs.j?.data?.items ?? [])[0]?.id
if (cid) {
  r = await call('POST', `/integrations/novatel/customers/${cid}`)
  log(r.status === 200 && r.j?.data?.external_id, 'ارسال مشتری به CRM نواتل', r.j?.data?.external_id ?? JSON.stringify(r.j).slice(0, 120))
  results.push(['push-customer', r.status === 200])
} else {
  results.push(['push-customer', false])
}

// cleanup: delete the webhook test call
if (created) await call('DELETE', `/calls/${created.id}`).catch(() => {})

const pass = results.filter(([, ok]) => ok).length
console.log(`\n${pass}/${results.length} passed`)
fs.writeFileSync('.tools/out/novatel-report.json', JSON.stringify(results, null, 2))
