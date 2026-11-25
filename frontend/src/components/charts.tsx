import type { ReactNode } from 'react'
import { fa, faNum } from '../lib/labels'

/* ================= bars ================= */
export function BarChart({
  data,
  second,
  labels,
  l1,
  l2,
  h = 220,
}: {
  data: number[]
  second?: number[]
  labels?: string[]
  l1?: string
  l2?: string
  h?: number
}) {
  const max = Math.max(...data, ...(second ?? []), 1)
  const w = 720
  const pad = 26
  const bw = (w - pad * 2) / Math.max(data.length, 1)
  const y = (v: number) => h - pad - (v / max) * (h - pad * 2)

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full min-w-[560px]" style={{ height: h }} preserveAspectRatio="none">
        {[0, 0.25, 0.5, 0.75, 1].map((p) => (
          <g key={p}>
            <line x1={pad} x2={w - pad} y1={y(max * p)} y2={y(max * p)} stroke="var(--line)" strokeWidth="1" strokeDasharray={p === 0 ? undefined : '3 4'} />
            <text x={pad - 6} y={y(max * p) + 3} textAnchor="end" fontSize="9" fill="var(--faint)" className="tnum">{faNum(Math.round(max * p))}</text>
          </g>
        ))}
        {data.map((v, i) => {
          const x = pad + i * bw + bw * 0.16
          const width = bw * (second ? 0.3 : 0.56)
          return (
            <g key={i}>
              <rect x={x} y={y(v)} width={width} height={Math.max(0, h - pad - y(v))} rx="3" fill="var(--prime)" opacity="0.88" className="chart-bar" style={{ animationDelay: `${i * 18}ms` }} />
              {second && (
                <rect x={x + width + 2} y={y(second[i] ?? 0)} width={width} height={Math.max(0, h - pad - y(second[i] ?? 0))} rx="3" fill="var(--acc-bright)" opacity="0.8" className="chart-bar" style={{ animationDelay: `${i * 18 + 60}ms` }} />
              )}
              {labels && (i % Math.ceil(data.length / 12) === 0 || i === data.length - 1) && (
                <text x={x + width / 2} y={h - 8} textAnchor="middle" fontSize="9" fill="var(--faint)">{labels[i]}</text>
              )}
            </g>
          )
        })}
      </svg>
      {(l1 || l2) && (
        <div className="flex items-center gap-4 px-5 pb-1 text-[10.5px] text-mut">
          {l1 && <span className="inline-flex items-center gap-1.5"><span className="w-2 h-2 rounded-sm bg-prime" />{l1}</span>}
          {l2 && <span className="inline-flex items-center gap-1.5"><span className="w-2 h-2 rounded-sm bg-accb" />{l2}</span>}
        </div>
      )}
    </div>
  )
}

/* ================= line ================= */
export function LineChart({ data, labels, fill = true, h = 200, id = 'line', tone = 'var(--prime)' }: { data: number[]; labels?: string[]; fill?: boolean; h?: number; id?: string; tone?: string }) {
  const w = 720
  const pad = 26
  const max = Math.max(...data, 1)
  const min = Math.min(...data, 0)
  const span = max - min || 1
  const pts = data.map((v, i) => `${pad + (i / Math.max(data.length - 1, 1)) * (w - pad * 2)},${h - pad - ((v - min) / span) * (h - pad * 2)}`)
  const line = pts.join(' ')
  const area = `${pad},${h - pad} ${line} ${w - pad},${h - pad}`

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${w} ${h}`} className="w-full min-w-[560px]" style={{ height: h }} preserveAspectRatio="none">
        <defs>
          <linearGradient id={`grad-${id}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={tone} stopOpacity="0.28" />
            <stop offset="100%" stopColor={tone} stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 0.5, 1].map((p) => (
          <line key={p} x1={pad} x2={w - pad} y1={h - pad - p * (h - pad * 2)} y2={h - pad - p * (h - pad * 2)} stroke="var(--line)" strokeDasharray="3 4" />
        ))}
        {fill && <polygon points={area} fill={`url(#grad-${id})`} />}
        <polyline points={line} fill="none" stroke={tone} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" className="chart-line" style={{ ['--dash' as string]: 1200 }} />
        {data.map((v, i) => (
          <circle key={i} cx={pad + (i / Math.max(data.length - 1, 1)) * (w - pad * 2)} cy={h - pad - ((v - min) / span) * (h - pad * 2)} r="2.6" fill={tone} />
        ))}
        {labels && labels.map((l, i) => (
          (i % Math.ceil(labels.length / 12) === 0 || i === labels.length - 1) && (
            <text key={i} x={pad + (i / Math.max(labels.length - 1, 1)) * (w - pad * 2)} y={h - 8} textAnchor="middle" fontSize="9" fill="var(--faint)">{l}</text>
          )
        ))}
      </svg>
    </div>
  )
}

/* ================= donut ================= */
export function Donut({
  parts,
  centerLabel,
  centerSub,
  size = 172,
}: {
  parts: { label: string; value: number; color: string }[]
  centerLabel?: ReactNode
  centerSub?: ReactNode
  size?: number
}) {
  const total = parts.reduce((s, p) => s + Math.max(0, p.value), 0) || 1
  const r = size / 2 - 14
  const c = 2 * Math.PI * r
  let offset = 0

  return (
    <div className="flex flex-col items-center gap-4 sm:flex-row sm:items-center sm:gap-5">
      <div className="relative shrink-0" style={{ width: size, height: size }}>
        <svg width={size} height={size} className="-rotate-90">
          <circle cx={size / 2} cy={size / 2} r={r} stroke="var(--surface2)" strokeWidth="16" fill="none" />
          {parts.map((p, i) => {
            const len = (Math.max(0, p.value) / total) * c
            const el = (
              <circle
                key={i}
                cx={size / 2}
                cy={size / 2}
                r={r}
                stroke={p.color}
                strokeWidth="16"
                fill="none"
                strokeDasharray={`${len} ${c - len}`}
                strokeDashoffset={-offset}
                strokeLinecap="butt"
              />
            )
            offset += len
            return el
          })}
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-extrabold text-[17px] text-ink tnum">{centerLabel ?? faNum(total)}</span>
          {centerSub && <span className="text-[10px] text-faint mt-0.5">{centerSub}</span>}
        </div>
      </div>
      <div className="flex-1 w-full space-y-2">
        {parts.map((p, i) => (
          <div key={i} className="flex items-center gap-2 text-[11.5px]">
            <span className="w-2.5 h-2.5 rounded-sm shrink-0" style={{ background: p.color }} />
            <span className="text-mut flex-1 truncate">{p.label}</span>
            <span className="font-bold text-ink tnum">{faNum(Math.round(p.value))}</span>
            <span className="text-faint tnum w-10 text-start">{fa(Math.round((p.value / total) * 100))}٪</span>
          </div>
        ))}
      </div>
    </div>
  )
}

/* ================= heat row ================= */
export function HeatRow({ data, labels, h = 54 }: { data: number[]; labels?: string[]; h?: number }) {
  const max = Math.max(...data, 1)
  return (
    <div className="flex items-end gap-[3px] overflow-x-auto pb-1" style={{ height: h + 22 }}>
      {data.map((v, i) => (
        <div key={i} className="flex flex-col items-center gap-1 shrink-0" style={{ width: 18 }}>
          <div
            className="w-full rounded-[3px] transition-all hover:opacity-80"
            style={{ height: Math.max(3, (v / max) * h), background: `color-mix(in srgb, var(--prime) ${25 + (v / max) * 75}%, var(--surface2))` }}
            title={`${labels?.[i] ?? i}: ${faNum(v)}`}
          />
          {labels && (i % 4 === 0 || i === data.length - 1) && <span className="text-[8px] text-faint tnum">{labels[i]}</span>}
        </div>
      ))}
    </div>
  )
}

/* ================= horizontal bars ================= */
export function HBar({ items, max }: { items: { label: string; value: number; tone?: string }[]; max?: number }) {
  const top = max ?? Math.max(...items.map((i) => i.value), 1)
  return (
    <div className="space-y-3">
      {items.map((it, i) => (
        <div key={i}>
          <div className="flex items-center justify-between text-[11.5px] mb-1.5">
            <span className="font-bold text-ink truncate">{it.label}</span>
            <span className="text-mut tnum">{faNum(it.value)}</span>
          </div>
          <div className="h-2 rounded-full bg-surface2 border border-line/60 overflow-hidden">
            <div className="h-full rounded-full transition-all duration-700" style={{ width: `${Math.min(100, (it.value / top) * 100)}%`, background: it.tone ?? 'var(--prime)' }} />
          </div>
        </div>
      ))}
    </div>
  )
}
