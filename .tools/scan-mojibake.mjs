import fs from 'node:fs'
import path from 'node:path'

const roots = ['frontend/src', 'backend/app', 'backend/database', 'backend/routes', 'docs']
const exts = new Set(['.ts', '.tsx', '.php', '.md', '.json'])
const bad = /Ø|Ù|â€|Ã|ðŸ/
const found = []

function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (['node_modules', 'vendor', 'dist', '.git'].includes(entry.name)) continue
      walk(p)
    } else if (exts.has(path.extname(entry.name))) {
      const text = fs.readFileSync(p, 'utf8')
      const lines = text.split('\n')
      lines.forEach((line, i) => {
        if (bad.test(line)) found.push({ file: p.replace(/\\/g, '/'), line: i + 1, text: line.trim().slice(0, 140) })
      })
    }
  }
}

for (const r of roots) if (fs.existsSync(r)) walk(r)
console.log(`mojibake lines: ${found.length}`)
for (const f of found.slice(0, 60)) console.log(`${f.file}:${f.line}  ${f.text}`)
