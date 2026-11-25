import fs from 'node:fs'
import path from 'node:path'

const dir = 'frontend/src/pages'
const files = fs.readdirSync(dir).filter((f) => f.endsWith('.tsx'))

for (const f of files) {
  const lines = fs.readFileSync(path.join(dir, f), 'utf8').split('\n')
  lines.forEach((line, i) => {
    const hasJalali = /formatJalali/.test(line)
    const hasTnum = /\btnum\b/.test(line)
    if (hasJalali && hasTnum && !/num-ltr/.test(line)) {
      console.log(`JALALI_NOT_LTR ${f}:${i + 1} :: ${line.trim().slice(0, 130)}`)
    }
  })
}
