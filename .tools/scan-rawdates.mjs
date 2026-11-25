import fs from 'node:fs'
import path from 'node:path'

const dir = 'frontend/src/pages'
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.tsx'))) {
  const lines = fs.readFileSync(path.join(dir, f), 'utf8').split('\n')
  lines.forEach((line, i) => {
    // فیلدهای تاریخ/زمانی که مستقیم از API رندر می‌شوند
    const m = line.match(/\{[a-zA-Z_$][\w$.]*(?:_at|_on)\}/g)
    if (m) console.log(`${f}:${i + 1} ${m.join(',')} :: ${line.trim().slice(0, 120)}`)
  })
}
