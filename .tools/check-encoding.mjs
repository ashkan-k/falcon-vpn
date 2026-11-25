import fs from 'node:fs'

const a = fs.readFileSync('frontend/src/components/ui.tsx', 'utf8')
const i = a.indexOf('IconBtn icon="x"')
console.log('UI:', JSON.stringify(a.slice(i, i + 80)))

const b = fs.readFileSync('backend/app/Models/Complaint.php', 'utf8')
const j = b.indexOf('getRequestCodeAttribute')
console.log('MODEL:', JSON.stringify(b.slice(j, j + 170)))

const codes = [...b.matchAll(/â€[\u0080-\u00bf]*/g)].map((m) => m[0])
console.log('dash-ish:', JSON.stringify(codes.slice(0, 5)))
const dash = b.includes('\u2014')
console.log('has em dash:', dash)
