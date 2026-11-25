import fs from 'node:fs'
import path from 'node:path'

const dir = 'frontend/src/pages'
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.tsx'))
const re = /\.(?:[a-z0-9_]*_(?:on|at)|date|due|started|ended|created|updated)\b/g
for (const f of files) {
  const lines = fs.readFileSync(path.join(dir, f), 'utf8').split('\n')
  const hits = []
  lines.forEach((l, i) => {
    if (/formatJalali|timeAgo|formatTime|toJalali/.test(l)) return
    if (!/\.(?:[a-z0-9_]+_(?:on|at))\b/.test(l)) return
    hits.push(`${f}:${i + 1}: ${l.trim().slice(0, 150)}`)
  })
  if (hits.length) console.log(hits.join('\n'))
}
