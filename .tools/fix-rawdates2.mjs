import fs from 'node:fs'

/* ---------- workforce: ØªØ§Ø±ÛŒØ®â€ŒÙ‡Ø§ÛŒ Ø®Ø§Ù… -> Ø´Ù…Ø³ÛŒ ---------- */
{
  const file = 'frontend/src/pages/workforce.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t

  if (!/formatJalaliDate/.test(t)) {
    t = t.replace(
      "import { faNum } from '../lib/labels'",
      "import { faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
    )
  }

  // Ø³ØªÙˆÙ† Ø¢Ø®Ø±ÛŒÙ† Ø¨Ø±ÙˆØ²Ø±Ø³Ø§Ù†ÛŒ
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.updated_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.updated_on)}</span>',
  )
  // Ø³ØªÙˆÙ† Ø¨Ø±Ú¯Ø²Ø§Ø±ÛŒ Ø¯ÙˆØ±Ù‡
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.held_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.held_on)}</span>',
  )
  // Ø³ØªÙˆÙ† Ø¨Ø§Ø²Ø¨ÛŒÙ†ÛŒ Ø¨Ø¹Ø¯ÛŒ
  t = t.replace(
    /render: \(r\) => <span className="tnum text-\[10px\] text-faint">\{r\.next_due_on\}<\/span>/g,
    'render: (r) => <span className="num-ltr text-[10px] text-faint">{formatJalaliDate(r.next_due_on)}</span>',
  )
  // Ø®Ø· Ú©Ø§Ø±Øª Ø¯ÙˆØ±Ù‡
  t = t.replace('{t.held_on}', '{formatJalaliDate(t.held_on)}')

  if (t !== orig) {
    fs.writeFileSync(file, t, 'utf8')
    console.log('workforce.tsx patched')
  } else {
    console.log('workforce.tsx: no change (check patterns)')
  }
}

/* ---------- compliance: ØªØ§Ø±ÛŒØ® Ø§Ø¹ØªØ¨Ø§Ø± Ø³Ù†Ø¯ ---------- */
{
  const file = 'frontend/src/pages/compliance.tsx'
  let t = fs.readFileSync(file, 'utf8')
  const orig = t

  if (!/formatJalaliDate/.test(t)) {
    t = t.replace(
      "import { faNum } from '../lib/labels'",
      "import { faNum } from '../lib/labels'\nimport { formatJalaliDate } from '../lib/jalali'",
    )
  }
  t = t.replace('Ø§Ø¹ØªØ¨Ø§Ø± ØªØ§ ${d.expires_at}', 'Ø§Ø¹ØªØ¨Ø§Ø± ØªØ§ ${formatJalaliDate(d.expires_at)}')

  if (t !== orig) {
    fs.writeFileSync(file, t, 'utf8')
    console.log('compliance.tsx patched')
  } else {
    console.log('compliance.tsx: no change')
  }
}

