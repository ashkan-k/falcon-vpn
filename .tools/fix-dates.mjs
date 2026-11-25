import fs from 'node:fs'
import path from 'node:path'

const dir = 'frontend/src/pages'
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.tsx'))
let total = 0

for (const f of files) {
  const p = path.join(dir, f)
  const lines = fs.readFileSync(p, 'utf8').split('\n')
  let changed = 0
  const out = lines.map((line) => {
    if (/formatJalali/.test(line) && /\btnum\b/.test(line) && !/num-ltr/.test(line)) {
      changed += 1
      return line.replace(/className="([^"]*)\btnum\b([^"]*)"/g, (m, a, b) => `className="${a}num-ltr tnum${b}"`)
    }
    return line
  })
  if (changed) {
    fs.writeFileSync(p, out.join('\n'), 'utf8')
    total += changed
    console.log(`${f}: ${changed} line(s)`)
  }
}
console.log('total', total)
