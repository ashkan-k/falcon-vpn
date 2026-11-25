import fs from 'node:fs'

/* ---------- workforce: تاریخ‌های خام -> شمسی ---------- */
{
  const file = 'frontend/src/pages/workforce.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t

  if (!/formatJalaliDate/.test(t)) {
    t = t.replace(
      "import { fa, faNum } from '../lib/labels'",
      "import { fa, faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
    )
  }

  // ستون آخرین بروزرسانی
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.updated_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.updated_on)}</span>',
  )
  // ستون برگزاری دوره
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.held_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.held_on)}</span>',
  )
  // ستون بازبینی بعدی
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.next_due_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.next_due_on)}</span>',
  )
  // خط کارت دوره
  t = t.replace('{t.held_on}', '{formatJalaliDate(t.held_on)}')

  if (t !== orig) {
    fs.writeFileSync(file, t, 'utf8')
    console.log('workforce.tsx patched')
  } else {
    console.log('workforce.tsx: no change (check patterns)')
  }
}

/* ---------- compliance: تاریخ اعتبار سند ---------- */
{
  const file = 'frontend/src/pages/compliance.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t

  if (!/formatJalaliDate/.test(t)) {
    t = t.replace(
      "import { fa, faNum } from '../lib/labels'",
      "import { fa, faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
    )
  }
  t = t.replace('اعتبار تا ${d.expires_at}', 'اعتبار تا ${formatJalaliDate(d.expires_at)}')

  if (t !== orig) {
    fs.writeFileSync(file, t, 'utf8')
    console.log('compliance.tsx patched')
  } else {
    console.log('compliance.tsx: no change')
  }
}
