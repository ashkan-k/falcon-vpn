import { Fragment, useEffect, useLayoutEffect, useMemo, useRef, useState, type ReactNode, type CSSProperties } from 'react'
import { createPortal } from 'react-dom'
import { Icon, type IconName } from './icons'
import { useApp, useCountUp, type ToastTone } from '../lib/store'
import { fa } from '../lib/labels'

/* ================= buttons ================= */
const btnV: Record<string, string> = {
  prime: 'bg-prime text-primeink hover:bg-prime2 shadow-sm',
  soft: 'bg-primesoft text-prime hover:brightness-95',
  acc: 'bg-accsoft text-acc hover:brightness-95',
  outline: 'border border-line2 bg-surface text-ink hover:bg-surface2',
  ghost: 'text-mut hover:bg-surface2 hover:text-ink',
  danger: 'bg-dan text-white hover:brightness-110',
  dangerSoft: 'bg-dansoft text-dan hover:brightness-95',
  dark: 'bg-side text-sideink hover:bg-side2 border border-sideline',
}
const btnS: Record<string, string> = {
  xs: 'h-7 px-2.5 text-[11.5px] gap-1.5 rounded-lg',
  sm: 'h-8.5 px-3 text-xs gap-1.5 rounded-[10px]',
  md: 'h-10 px-4 text-[13px] gap-2 rounded-xl',
  lg: 'h-11.5 px-5 text-sm gap-2 rounded-xl',
}

export function Btn({
  v = 'prime',
  s = 'md',
  icon,
  children,
  loading,
  disabled,
  className = '',
  onClick,
  type = 'button',
  title,
}: {
  v?: keyof typeof btnV
  s?: keyof typeof btnS
  icon?: IconName
  children?: ReactNode
  loading?: boolean
  disabled?: boolean
  className?: string
  onClick?: () => void
  type?: 'button' | 'submit'
  title?: string
}) {
  return (
    <button
      type={type}
      title={title}
      onClick={onClick}
      disabled={disabled || loading}
      className={`focus-ring inline-flex items-center justify-center font-medium transition-all duration-150 active:scale-[0.97] disabled:opacity-45 disabled:pointer-events-none whitespace-nowrap ${btnV[v]} ${btnS[s]} ${className}`}
    >
      {loading ? <Spinner s={s === 'xs' ? 12 : s === 'sm' ? 13 : 15} /> : icon ? <Icon n={icon} s={s === 'xs' ? 13 : s === 'sm' ? 14 : 16} /> : null}
      {children}
    </button>
  )
}

export function IconBtn({
  icon,
  label,
  v = 'ghost',
  s = 34,
  onClick,
  badge,
  className = '',
}: {
  icon: IconName
  label: string
  v?: keyof typeof btnV
  s?: number
  onClick?: () => void
  badge?: number
  className?: string
}) {
  return (
    <button
      onClick={onClick}
      title={label}
      aria-label={label}
      style={{ width: s, height: s }}
      className={`focus-ring relative inline-flex shrink-0 items-center justify-center rounded-[10px] transition-all duration-150 active:scale-95 ${btnV[v]} ${className}`}
    >
      <Icon n={icon} s={s * 0.5} />
      {!!badge && (
        <span className="absolute -top-1 -end-1 min-w-4 h-4 px-1 rounded-full bg-dan text-white text-[9.5px] font-bold flex items-center justify-center tnum">
          {fa(badge)}
        </span>
      )}
    </button>
  )
}

export function Spinner({ s = 16, c = 'currentColor' }: { s?: number; c?: string }) {
  return (
    <svg width={s} height={s} viewBox="0 0 24 24" className="spin" style={{ color: c }}>
      <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" fill="none" />
      <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" fill="none" strokeLinecap="round" />
    </svg>
  )
}

/* ================= badges / status ================= */
const tones: Record<string, string> = {
  ok: 'bg-oksoft text-ok',
  warn: 'bg-warnsoft text-warn',
  dan: 'bg-dansoft text-dan',
  info: 'bg-infosoft text-info',
  prime: 'bg-primesoft text-prime',
  acc: 'bg-accsoft text-acc',
  mut: 'bg-surface2 text-mut border border-line',
}
const dots: Record<string, string> = {
  ok: 'bg-ok',
  warn: 'bg-warn',
  dan: 'bg-dan',
  info: 'bg-info',
  prime: 'bg-prime',
  acc: 'bg-accb',
  mut: 'bg-faint',
}

export function Badge({ tone = 'mut', children, dot, className = '' }: { tone?: string; children: ReactNode; dot?: boolean; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-[11px] font-semibold whitespace-nowrap ${tones[tone]} ${className}`}>
      {dot && <span className={`w-1.5 h-1.5 rounded-full ${dots[tone]}`} />}
      {children}
    </span>
  )
}

export function Dot({ tone = 'mut', pulse }: { tone?: string; pulse?: boolean }) {
  return <span className={`inline-block w-2 h-2 rounded-full ${dots[tone]} ${pulse ? 'pulse-dot' : ''}`} />
}

/* ================= card ================= */
export function Card({ children, className = '', style, pad = true }: { children: ReactNode; className?: string; style?: CSSProperties; pad?: boolean }) {
  return (
    <div style={style} className={`bg-surface border border-line rounded-2xl transition-shadow hover:shadow-[var(--shadow)] ${pad ? 'p-5' : ''} ${className}`}>
      {children}
    </div>
  )
}

export function CardHead({ title, sub, actions, icon }: { title: ReactNode; sub?: ReactNode; actions?: ReactNode; icon?: IconName }) {
  return (
    <div className="flex items-start justify-between gap-3 mb-4">
      <div className="flex items-center gap-2.5 min-w-0">
        {icon && <span className="w-8 h-8 rounded-lg bg-primesoft text-prime flex items-center justify-center shrink-0"><Icon n={icon} s={16} /></span>}
        <div className="min-w-0">
          <h3 className="font-bold text-[14.5px] text-ink leading-tight truncate">{title}</h3>
          {sub && <p className="text-[11.5px] text-mut mt-0.5 truncate">{sub}</p>}
        </div>
      </div>
      {actions && <div className="flex items-center gap-1.5 shrink-0">{actions}</div>}
    </div>
  )
}

/* ================= forms ================= */
export function Field({ label, hint, error, children, req }: { label: ReactNode; hint?: ReactNode; error?: ReactNode; children: ReactNode; req?: boolean }) {
  return (
    <label className="block">
      <span className="block text-xs font-semibold text-ink mb-1.5">
        {label}
        {req && <span className="text-dan ms-0.5">*</span>}
      </span>
      {children}
      {error ? (
        <span className="block text-[11px] text-dan mt-1 font-medium">{error}</span>
      ) : hint ? (
        <span className="block text-[11px] text-faint mt-1">{hint}</span>
      ) : null}
    </label>
  )
}

export const inputCls = (err?: boolean) =>
  `focus-ring w-full h-10 px-3 rounded-xl bg-surface2 border text-[13px] text-ink placeholder:text-faint transition-colors outline-none ${err ? 'border-dan' : 'border-line focus:border-prime'}`

export function Input({
  v,
  set,
  ph,
  err,
  disabled,
  readOnly,
  prefix,
  suffix,
  type = 'text',
  ltr,
}: {
  v?: string
  set?: (s: string) => void
  ph?: string
  err?: boolean
  disabled?: boolean
  readOnly?: boolean
  prefix?: ReactNode
  suffix?: ReactNode
  type?: string
  ltr?: boolean
}) {
  const inner = (
    <input
      type={type}
      value={v ?? ''}
      placeholder={ph}
      disabled={disabled}
      readOnly={readOnly}
      dir={ltr ? 'ltr' : undefined}
      onChange={(e) => set?.(e.target.value)}
      className={`${inputCls(err)} ${disabled ? 'opacity-50 cursor-not-allowed' : ''} ${prefix ? 'ps-9' : ''} ${suffix ? 'pe-9' : ''} ${ltr ? 'text-left mono' : ''}`}
    />
  )
  if (!prefix && !suffix) return inner
  return (
    <div className="relative">
      {prefix && <span className="absolute inset-y-0 start-0 w-9 flex items-center justify-center text-faint">{prefix}</span>}
      {inner}
      {suffix && <span className="absolute inset-y-0 end-0 w-9 flex items-center justify-center text-faint">{suffix}</span>}
    </div>
  )
}

export function Textarea({ v, set, ph, rows = 4, max, err }: { v?: string; set?: (s: string) => void; ph?: string; rows?: number; max?: number; err?: boolean }) {
  return (
    <div>
      <textarea
        value={v ?? ''}
        placeholder={ph}
        rows={rows}
        maxLength={max}
        onChange={(e) => set?.(e.target.value)}
        className={`${inputCls(err).replace('h-10', '')} py-2.5 resize-y min-h-20`}
      />
      {max && <div className="text-[10.5px] text-faint text-end mt-1 tnum">{fa(v?.length ?? 0)} / {fa(max)}</div>}
    </div>
  )
}

export function Select({ v, set, opts, err, ph }: { v?: string; set?: (s: string) => void; opts: { v: string; l: string }[]; err?: boolean; ph?: string }) {
  return (
    <div className="relative">
      <select value={v ?? ''} onChange={(e) => set?.(e.target.value)} className={`${inputCls(err)} appearance-none pe-9 cursor-pointer`}>
        {ph && <option value="">{ph}</option>}
        {opts.map((o) => <option key={o.v} value={o.v}>{o.l}</option>)}
      </select>
      <span className="absolute inset-y-0 end-0 w-9 flex items-center justify-center text-faint pointer-events-none"><Icon n="chevD" s={14} /></span>
    </div>
  )
}

export function SearchSelect({
  v,
  set,
  opts,
  err,
  ph,
  searchPh = 'جستجو…',
}: {
  v?: string
  set?: (s: string) => void
  opts: { v: string; l: string }[]
  err?: boolean
  ph?: string
  searchPh?: string
}) {
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const [menuPos, setMenuPos] = useState<{ top: number; left: number; width: number } | null>(null)
  const rootRef = useRef<HTMLDivElement | null>(null)
  const btnRef = useRef<HTMLButtonElement | null>(null)
  const selected = opts.find((o) => o.v === v)
  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase()
    if (!s) return opts
    return opts.filter((o) => o.l.toLowerCase().includes(s) || o.v.toLowerCase().includes(s))
  }, [opts, q])

  const placeMenu = () => {
    const r = btnRef.current?.getBoundingClientRect()
    if (!r) return
    const maxH = 240
    const spaceBelow = window.innerHeight - r.bottom - 12
    const openUp = spaceBelow < maxH && r.top > spaceBelow
    setMenuPos({
      top: openUp ? Math.max(8, r.top - Math.min(maxH, r.top - 8) - 6) : r.bottom + 6,
      left: r.left,
      width: r.width,
    })
  }

  useEffect(() => {
    const onDoc = (e: MouseEvent) => {
      if (!rootRef.current?.contains(e.target as Node) && !(e.target as HTMLElement)?.closest?.('[data-search-select-menu]')) setOpen(false)
    }
    const onScroll = () => { if (open) placeMenu() }
    document.addEventListener('mousedown', onDoc)
    window.addEventListener('resize', onScroll)
    window.addEventListener('scroll', onScroll, true)
    return () => {
      document.removeEventListener('mousedown', onDoc)
      window.removeEventListener('resize', onScroll)
      window.removeEventListener('scroll', onScroll, true)
    }
  }, [open])

  return (
    <div className="relative" ref={rootRef}>
      <button
        ref={btnRef}
        type="button"
        className={`${inputCls(err)} flex items-center justify-between gap-2 text-start cursor-pointer`}
        onClick={() => {
          const next = !open
          setOpen(next)
          if (next) requestAnimationFrame(placeMenu)
        }}
      >
        <span className={selected ? 'text-ink truncate' : 'text-faint truncate'}>{selected?.l || ph || 'انتخاب…'}</span>
        <Icon n="chevD" s={14} c="text-faint shrink-0" />
      </button>
      {open && menuPos && createPortal(
        <div data-search-select-menu className="fixed z-[200] rounded-xl border border-line bg-surface shadow-lg overflow-hidden" style={{ top: menuPos.top, left: menuPos.left, width: menuPos.width }}>
          <div className="p-2 border-b border-line">
            <input autoFocus value={q} onChange={(e) => setQ(e.target.value)} placeholder={searchPh} className="w-full h-9 rounded-lg border border-line bg-surface2 px-3 text-[12.5px] outline-none focus:border-prime" />
          </div>
          <div className="max-h-56 overflow-auto py-1">
            <button type="button" className="w-full text-start px-3 py-2 text-[12.5px] text-mut hover:bg-surface2 cursor-pointer" onClick={() => { set?.(''); setOpen(false); setQ('') }}>{ph || '— بدون انتخاب —'}</button>
            {filtered.map((o) => (
              <button key={o.v} type="button" className={`w-full text-start px-3 py-2 text-[12.5px] cursor-pointer hover:bg-surface2 ${o.v === v ? 'bg-primesoft text-prime font-bold' : 'text-ink'}`} onClick={() => { set?.(o.v); setOpen(false); setQ('') }}>{o.l}</button>
            ))}
            {filtered.length === 0 && <p className="px-3 py-3 text-[12px] text-mut">موردی یافت نشد.</p>}
          </div>
        </div>,
        document.body,
      )}
    </div>
  )
}

export function Switch({ on, set, label, disabled }: { on: boolean; set?: (v: boolean) => void; label?: ReactNode; disabled?: boolean }) {
  return (
    <button type="button" disabled={disabled} onClick={() => set?.(!on)} aria-pressed={on} className={`focus-ring inline-flex items-center gap-2.5 ${disabled ? 'opacity-50' : ''}`}>
      <span className={`relative w-10 h-[22px] rounded-full transition-colors duration-200 ${on ? 'bg-prime' : 'bg-line2'}`}>
        <span className={`absolute top-[3px] w-4 h-4 rounded-full bg-white shadow transition-all duration-200 ${on ? 'start-[21px]' : 'start-[3px]'}`} />
      </span>
      {label && <span className="text-[12.5px] text-ink font-medium">{label}</span>}
    </button>
  )
}

export function Check({ on, set, label, indeterminate }: { on: boolean; set?: (v: boolean) => void; label?: ReactNode; indeterminate?: boolean }) {
  return (
    <label className="inline-flex items-center gap-2 cursor-pointer select-none group" onClick={(e) => { e.preventDefault(); set?.(!on) }}>
      <span className={`w-[17px] h-[17px] rounded-[5px] border flex items-center justify-center transition-all ${indeterminate ? 'bg-prime border-prime' : on ? 'bg-prime border-prime' : 'bg-surface border-line2 group-hover:border-prime'}`}>
        {indeterminate ? <span className="w-2 h-0.5 bg-white rounded" /> : on && <Icon n="check" s={11} c="text-white" sw={3} />}
      </span>
      {label && <span className="text-[12.5px] text-ink">{label}</span>}
    </label>
  )
}

/* ================= tabs / segmented ================= */
export function Segmented({ opts, v, set, size = 'md' }: { opts: { v: string; l: ReactNode; icon?: IconName }[]; v: string; set: (s: string) => void; size?: 'sm' | 'md' }) {
  return (
    <div className="inline-flex items-center bg-surface2 border border-line rounded-xl p-1 gap-0.5 flex-wrap">
      {opts.map((o) => (
        <button key={o.v} onClick={() => set(o.v)} className={`focus-ring inline-flex items-center gap-1.5 rounded-lg font-semibold transition-all ${size === 'sm' ? 'px-2.5 h-7 text-[11px]' : 'px-3.5 h-8 text-xs'} ${v === o.v ? 'bg-surface text-ink shadow-sm border border-line' : 'text-mut hover:text-ink'}`}>
          {o.icon && <Icon n={o.icon} s={13} />}{o.l}
        </button>
      ))}
    </div>
  )
}

export function Tabs({ opts, v, set }: { opts: { v: string; l: ReactNode; count?: number }[]; v: string; set: (s: string) => void }) {
  return (
    <div className="flex items-center gap-1 border-b border-line overflow-x-auto">
      {opts.map((o) => (
        <button key={o.v} onClick={() => set(o.v)} className={`focus-ring relative px-3.5 pb-2.5 pt-1 text-[13px] font-semibold whitespace-nowrap transition-colors ${v === o.v ? 'text-prime' : 'text-mut hover:text-ink'}`}>
          {o.l}
          {o.count !== undefined && <span className="ms-1.5 text-[10px] bg-surface2 border border-line rounded px-1 py-px tnum">{fa(o.count)}</span>}
          {v === o.v && <span className="absolute bottom-0 inset-x-1 h-0.5 bg-prime rounded-full" />}
        </button>
      ))}
    </div>
  )
}

/* ================= table ================= */
export interface Col {
  k: string
  l: ReactNode
  sort?: boolean
  align?: 'start' | 'end' | 'center'
  w?: string
  render?: (r: any) => ReactNode
}

export function DataTable({
  cols,
  rows,
  selectable,
  pageSize = 8,
  onRow,
  expand,
  empty,
  toolbar,
  footer,
  dense,
  highlight,
}: {
  cols: Col[]
  rows: any[]
  selectable?: boolean
  pageSize?: number
  onRow?: (r: any) => void
  expand?: (r: any) => ReactNode
  empty?: ReactNode
  toolbar?: ReactNode
  footer?: ReactNode
  dense?: boolean
  /** شناسهی ردیفی که باید بعد از ثبت/ویرایش برجسته و در دید باشد */
  highlight?: string | number | null
}) {
  const [sort, setSort] = useState<{ k: string; d: 1 | -1 } | null>(null)
  const [page, setPage] = useState(0)
  const [sel, setSel] = useState<Set<number>>(new Set())
  const [open, setOpen] = useState<number | null>(null)

  // با تغییر ردیف برجسته (بعد از ثبت جدید) به همان صفحه‌ای برو که ردیف در آن قرار دارد
  useEffect(() => {
    if (highlight === null || highlight === undefined) return
    const idx = rows.findIndex((r) => String(r?.id) === String(highlight))
    setPage(idx >= 0 ? Math.floor(idx / pageSize) : 0)
  }, [highlight, rows, pageSize])

  const sorted = [...rows]
  if (sort) sorted.sort((a, b) => { const x = a[sort.k], y = b[sort.k]; return (typeof x === 'number' ? x - y : String(x).localeCompare(String(y), 'fa')) * sort.d })
  const pages = Math.max(1, Math.ceil(sorted.length / pageSize))
  const cur = Math.min(page, pages - 1)
  const view = sorted.slice(cur * pageSize, (cur + 1) * pageSize)
  const allSel = selectable && view.length > 0 && view.every((_, i) => sel.has(cur * pageSize + i))
  const someSel = sel.size > 0

  return (
    <div className="bg-surface border border-line rounded-2xl overflow-hidden">
      {toolbar && <div className="flex flex-wrap items-center gap-2 px-4 py-3 border-b border-line bg-surface2/60">{toolbar}</div>}
      <div className="overflow-x-auto">
        <table className="w-full text-[12.5px] min-w-[640px]">
          <thead>
            <tr className="border-b border-line bg-surface2/70">
              {selectable && (
                <th className="w-10 px-3 py-2.5">
                  <Check on={!!allSel} indeterminate={someSel && !allSel} set={() => setSel(allSel ? new Set() : new Set(view.map((_, i) => cur * pageSize + i)))} />
                </th>
              )}
              {cols.map((c) => (
                <th key={c.k} style={c.w ? { width: c.w } : undefined} className={`px-3 py-2.5 font-bold text-[11px] text-mut whitespace-nowrap ${c.align === 'end' ? 'text-end' : c.align === 'center' ? 'text-center' : 'text-start'}`}>
                  {c.sort ? (
                    <button className="focus-ring inline-flex items-center gap-1 hover:text-ink transition-colors" onClick={() => setSort((s) => (s?.k === c.k ? (s.d === 1 ? { k: c.k, d: -1 } : null) : { k: c.k, d: 1 }))}>
                      {c.l}
                      <span className={`transition-transform ${sort?.k === c.k ? 'text-prime' : 'text-faint'} ${sort?.k === c.k && sort.d === -1 ? 'rotate-180' : ''}`}><Icon n="chevD" s={11} sw={2.4} /></span>
                    </button>
                  ) : c.l}
                </th>
              ))}
              {expand && <th className="w-10" />}
            </tr>
          </thead>
          <tbody>
            {view.map((r, i) => {
              const gi = cur * pageSize + i
              const isHot = highlight !== null && highlight !== undefined && String(r.id) === String(highlight)
              return (
                <Fragment key={r.id ?? gi}>
                  <tr onClick={() => onRow?.(r)} className={`border-b border-line last:border-0 transition-colors ${onRow ? 'cursor-pointer' : ''} ${isHot ? 'bg-oksoft ring-2 ring-inset ring-ok/40' : sel.has(gi) ? 'bg-primesoft/50' : i % 2 ? 'bg-surface2/40' : ''} hover:bg-primesoft/40`}>
                    {selectable && <td className="px-3 py-2.5" onClick={(e) => e.stopPropagation()}><Check on={sel.has(gi)} set={(v) => setSel((p) => { const n = new Set(p); if (v) n.add(gi); else n.delete(gi); return n })} /></td>}
                    {cols.map((c) => (
                      <td key={c.k} className={`px-3 ${dense ? 'py-1.5' : 'py-2.5'} align-middle whitespace-nowrap ${c.align === 'end' ? 'text-end' : c.align === 'center' ? 'text-center' : 'text-start'}`}>
                        {c.render ? c.render(r) : r[c.k]}
                      </td>
                    ))}
                    {expand && (
                      <td className="px-2" onClick={(e) => e.stopPropagation()}>
                        <button onClick={() => setOpen(open === gi ? null : gi)} className="focus-ring w-7 h-7 rounded-lg flex items-center justify-center text-mut hover:bg-surface2 hover:text-ink transition-all">
                          <span className={`transition-transform duration-200 ${open === gi ? 'rotate-180 text-prime' : ''}`}><Icon n="chevD" s={14} /></span>
                        </button>
                      </td>
                    )}
                  </tr>
                  {expand && open === gi && (
                    <tr className="border-b border-line bg-surface2/50">
                      <td colSpan={cols.length + (selectable ? 1 : 0) + 1} className="px-5 py-4 anim-fade">{expand(r)}</td>
                    </tr>
                  )}
                </Fragment>
              )
            })}
            {view.length === 0 && (
              <tr><td colSpan={cols.length + (selectable ? 1 : 0) + (expand ? 1 : 0)} className="py-12">{empty ?? <EmptyState icon="search" title="موردی یافت نشد" sub="فیلترها را تغییر دهید یا عبارت دیگری جستجو کنید." />}</td></tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2 px-4 py-2.5 border-t border-line bg-surface2/50">
        <div className="text-[11px] text-mut tnum">
          {fa(sorted.length)} رکورد {someSel && <span className="text-prime font-semibold">— {fa(sel.size)} انتخاب‌شده</span>}
        </div>
        <div className="flex items-center gap-1">
          {footer}
          <Pagination page={cur} pages={pages} set={setPage} />
        </div>
      </div>
    </div>
  )
}

export function Pagination({ page, pages, set }: { page: number; pages: number; set: (p: number) => void }) {
  const items: (number | string)[] = []
  for (let i = 0; i < pages; i++) {
    if (i === 0 || i === pages - 1 || Math.abs(i - page) <= 1) items.push(i)
    else if (items[items.length - 1] !== '…') items.push('…')
  }
  return (
    <div className="inline-flex items-center gap-1" dir="ltr">
      <button disabled={page === 0} aria-label="صفحهٔ قبل" onClick={() => set(page - 1)} className="focus-ring w-7 h-7 rounded-lg border border-line bg-surface disabled:opacity-40 flex items-center justify-center text-mut hover:text-ink transition-colors"><span className="rotate-180"><Icon n="chevS" s={13} /></span></button>
      {items.map((it, i) => typeof it === 'number' ? (
        <button key={i} aria-label={`صفحهٔ ${fa(it + 1)}`} onClick={() => set(it)} className={`focus-ring min-w-7 h-7 px-1 rounded-lg text-[11.5px] font-bold tnum transition-all ${it === page ? 'bg-prime text-primeink' : 'text-mut hover:bg-surface2'}`}>{fa(it + 1)}</button>
      ) : <span key={i} className="text-faint text-xs px-0.5">…</span>)}
      <button disabled={page === pages - 1} aria-label="صفحهٔ بعد" onClick={() => set(page + 1)} className="focus-ring w-7 h-7 rounded-lg border border-line bg-surface disabled:opacity-40 flex items-center justify-center text-mut hover:text-ink transition-colors"><Icon n="chevS" s={13} /></button>
    </div>
  )
}

/* ================= overlays ================= */
export function Modal({ open, onClose, title, children, footer, size = 'md' }: { open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; footer?: ReactNode; size?: 'sm' | 'md' | 'lg' }) {
  useEffect(() => {
    const h = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    if (open) window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [open, onClose])
  // قفل اسکرول پس‌زمینه تا مدال همیشه در دید بماند
  useEffect(() => {
    if (!open) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = prev }
  }, [open])
  if (!open) return null
  const w = size === 'sm' ? 'max-w-lg' : size === 'lg' ? 'max-w-3xl' : 'max-w-xl'
  // رندر در body: هر والدِ دارای transform/filter/overflow دیگر مدال را جابه‌جا یا برش نمی‌دهد
  return createPortal(
    <div className="fixed inset-0 z-[100] overflow-y-auto overscroll-contain" role="dialog" aria-modal="true" aria-label={typeof title === 'string' ? title : 'پنجره گفتگو'}>
      <div className="fixed inset-0 bg-side/60 backdrop-blur-[3px] anim-fade" onClick={onClose} />
      <div className="relative min-h-full flex items-start sm:items-center justify-center p-4 py-6 sm:py-10">
        <div className={`relative w-full ${w} bg-surface border border-line rounded-2xl shadow-[var(--shadow-lg)] anim-pop flex flex-col max-h-[calc(100vh-3rem)]`}>
          <div className="flex items-center justify-between px-5 py-4 border-b border-line shrink-0 rounded-t-2xl bg-surface">
            <h3 className="font-bold text-[15px]">{title}</h3>
            <IconBtn icon="x" label="بستن" onClick={onClose} s={30} />
          </div>
          <div className="p-5 overflow-y-auto flex-1">{children}</div>
          {footer && <div className="flex items-center justify-end gap-2 px-5 py-3.5 border-t border-line bg-surface2/50 rounded-b-2xl shrink-0">{footer}</div>}
        </div>
      </div>
    </div>,
    document.body,
  )
}

export function Drawer({ open, onClose, title, children, footer, w = 460 }: { open: boolean; onClose: () => void; title: ReactNode; children: ReactNode; footer?: ReactNode; w?: number }) {
  useEffect(() => {
    if (!open) return
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { document.body.style.overflow = prev }
  }, [open])
  if (!open) return null
  return createPortal(
    <div className="fixed inset-0 z-[100]" role="dialog" aria-modal="true" aria-label={typeof title === 'string' ? title : 'کشوی کناری'}>
      <div className="absolute inset-0 bg-side/55 backdrop-blur-[2px] anim-fade" onClick={onClose} />
      <div style={{ width: `min(${w}px, 94vw)` }} className="absolute inset-y-0 end-0 bg-surface border-s border-line shadow-[var(--shadow-lg)] anim-slide flex flex-col">
        <div className="flex items-center justify-between px-5 py-4 border-b border-line shrink-0">
          <h3 className="font-bold text-[15px]">{title}</h3>
          <IconBtn icon="x" label="بستن" onClick={onClose} s={30} />
        </div>
        <div className="flex-1 overflow-y-auto p-5">{children}</div>
        {footer && <div className="flex items-center gap-2 px-5 py-3.5 border-t border-line shrink-0">{footer}</div>}
      </div>
    </div>,
    document.body,
  )
}

export function Menu({ items, button, align = 'end' }: { items: { l: ReactNode; icon?: IconName; danger?: boolean; onClick?: () => void; div?: boolean }[]; button: ReactNode; align?: 'start' | 'end' }) {
  const [open, setOpen] = useState(false)
  const [pos, setPos] = useState<{ top: number; left: number } | null>(null)
  const btnRef = useRef<HTMLSpanElement>(null)
  const menuRef = useRef<HTMLDivElement>(null)
  const rootRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const h = (e: MouseEvent) => {
      const t = e.target as Node
      if (rootRef.current?.contains(t) || menuRef.current?.contains(t)) return
      setOpen(false)
    }
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [open])

  useLayoutEffect(() => {
    if (!open || !btnRef.current) return
    const place = () => {
      const r = btnRef.current!.getBoundingClientRect()
      const menuW = menuRef.current?.offsetWidth || 176
      const menuH = menuRef.current?.offsetHeight || 160
      let top = r.bottom + 6
      let left = align === 'end' ? r.right - menuW : r.left
      if (top + menuH > window.innerHeight - 8) top = Math.max(8, r.top - menuH - 6)
      if (left < 8) left = 8
      if (left + menuW > window.innerWidth - 8) left = window.innerWidth - menuW - 8
      setPos({ top, left })
    }
    place()
    requestAnimationFrame(place)
    const onScroll = () => place()
    window.addEventListener('scroll', onScroll, true)
    window.addEventListener('resize', onScroll)
    return () => {
      window.removeEventListener('scroll', onScroll, true)
      window.removeEventListener('resize', onScroll)
    }
  }, [open, align, items.length])

  return (
    <div className="relative inline-flex" ref={(node) => { rootRef.current = node }}>
      <span ref={btnRef} onClick={(e) => { e.stopPropagation(); setOpen((v) => !v) }}>{button}</span>
      {open && createPortal(
        <div ref={menuRef} role="menu" aria-label="عملیات" style={{ position: 'fixed', top: pos?.top ?? -9999, left: pos?.left ?? -9999, zIndex: 200, visibility: pos ? 'visible' : 'hidden' }} className="min-w-44 bg-surface border border-line rounded-xl shadow-[var(--shadow-lg)] p-1.5 anim-pop" onClick={(e) => e.stopPropagation()} onKeyDown={(e) => { if (e.key === 'Escape') setOpen(false) }}>
          {items.map((it, i) => it.div ? <div key={i} className="h-px bg-line my-1.5" /> : (
            <button key={i} type="button" role="menuitem" onClick={(e) => { e.stopPropagation(); setOpen(false); it.onClick?.() }} className={`focus-ring w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[12.5px] font-medium transition-colors cursor-pointer ${it.danger ? 'text-dan hover:bg-dansoft' : 'text-ink hover:bg-surface2'}`}>
              {it.icon && <Icon n={it.icon} s={15} c={it.danger ? 'text-dan' : 'text-mut'} />}{it.l}
            </button>
          ))}
        </div>,
        document.body,
      )}
    </div>
  )
}

export function Tip({ label, children }: { label: ReactNode; children: ReactNode }) {
  return (
    <span className="relative inline-flex group/tip">
      {children}
      <span className="pointer-events-none absolute bottom-full start-1/2 -translate-x-1/2 rtl:translate-x-1/2 mb-1.5 px-2 py-1 rounded-md bg-side text-sideink text-[10.5px] font-semibold whitespace-nowrap opacity-0 translate-y-1 group-hover/tip:opacity-100 group-hover/tip:translate-y-0 transition-all duration-150 z-50">
        {label}
      </span>
    </span>
  )
}

/* ================= avatars / progress / misc ================= */
export function Avatar({ name, hue = 210, s = 34, status, ring }: { name: string; hue?: number; s?: number; status?: 'ok' | 'mut' | 'warn' | 'dan'; ring?: boolean }) {
  const init = name.trim().split(/\s+/).slice(0, 2).map((w) => w[0]).join('')
  return (
    <span className="relative inline-flex shrink-0">
      <span style={{ width: s, height: s, background: `hsl(${hue} 42% 88%)`, color: `hsl(${hue} 58% 27%)`, fontSize: s * 0.36, boxShadow: ring ? '0 0 0 2px var(--surface), 0 0 0 3.5px var(--prime)' : undefined }} className="rounded-full font-bold flex items-center justify-center select-none">
        {init}
      </span>
      {status && <span className={`absolute -bottom-0.5 -end-0.5 w-2.5 h-2.5 rounded-full border-2 border-surface ${dots[status]}`} />}
    </span>
  )
}

export function Progress({ v, tone = 'prime', h = 6 }: { v: number; tone?: string; h?: number }) {
  return (
    <div className="w-full rounded-full bg-surface2 border border-line/60 overflow-hidden" style={{ height: h }}>
      <div className={`h-full rounded-full transition-all duration-700 ${dots[tone]}`} style={{ width: `${Math.min(100, Math.max(0, v))}%` }} />
    </div>
  )
}

export function Ring({ v, size = 76, tone = 'var(--prime)', label, sub }: { v: number; size?: number; tone?: string; label?: ReactNode; sub?: ReactNode }) {
  const r = size / 2 - 6
  const c = 2 * Math.PI * r
  return (
    <div className="relative inline-flex items-center justify-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} stroke="var(--line)" strokeWidth="7" fill="none" />
        <circle cx={size / 2} cy={size / 2} r={r} stroke={tone} strokeWidth="7" fill="none" strokeLinecap="round" strokeDasharray={c} strokeDashoffset={c * (1 - v / 100)} className="transition-all duration-1000" />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="font-extrabold text-[13px] tnum">{label ?? `${fa(Math.round(v))}٪`}</span>
        {sub && <span className="text-[9px] text-faint">{sub}</span>}
      </div>
    </div>
  )
}

export function Kbd({ children }: { children: ReactNode }) {
  return <kbd className="inline-flex items-center px-1.5 h-5 rounded-md bg-surface2 border border-line2 text-[10px] font-bold text-mut mono">{children}</kbd>
}

export function EmptyState({ icon = 'archive', title, sub, action }: { icon?: IconName; title: ReactNode; sub?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-10 px-4">
      <span className="w-14 h-14 rounded-2xl bg-surface2 border border-line flex items-center justify-center text-faint mb-3"><Icon n={icon} s={24} /></span>
      <p className="font-bold text-[14px] text-ink">{title}</p>
      {sub && <p className="text-[12px] text-mut mt-1 max-w-60">{sub}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

export function Skel({ className = '' }: { className?: string }) {
  return <div className={`skel ${className}`} />
}

export function Divider({ label }: { label?: ReactNode }) {
  return label ? (
    <div className="flex items-center gap-3 my-5"><span className="h-px flex-1 bg-line" /><span className="text-[10.5px] font-bold text-faint">{label}</span><span className="h-px flex-1 bg-line" /></div>
  ) : <div className="h-px bg-line my-5" />
}

export function Timeline({ items }: { items: { title: ReactNode; sub?: ReactNode; time: ReactNode; tone?: string }[] }) {
  return (
    <div className="relative">
      <div className="absolute top-1 bottom-1 start-[7px] w-px bg-line" />
      <div className="space-y-4">
        {items.map((it, i) => (
          <div key={i} className="relative ps-6">
            <span className={`absolute start-0.5 top-1 w-2.5 h-2.5 rounded-full ${dots[it.tone ?? 'prime']} ring-4 ring-surface`} />
            <div className="text-[12.5px] font-semibold text-ink">{it.title}</div>
            {it.sub && <div className="text-[11.5px] text-mut mt-0.5">{it.sub}</div>}
            <div className="text-[10.5px] text-faint mt-0.5 tnum">{it.time}</div>
          </div>
        ))}
      </div>
    </div>
  )
}

/* ================= stat card ================= */
export function StatCard({ label, value, unit, delta, up, icon, tone = 'prime', spark, prefix }: { label: ReactNode; value: number; unit?: ReactNode; delta?: string; up?: boolean; icon: IconName; tone?: string; spark?: number[]; prefix?: string }) {
  const v = useCountUp(value)
  return (
    <Card className="relative overflow-hidden group">
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-[11.5px] font-semibold text-mut">{label}</p>
          <p className="mt-1.5 font-extrabold text-[22px] leading-none text-ink tnum tracking-tight">
            {prefix && <span className="text-[13px] font-bold text-mut ms-1">{prefix}</span>}
            {fa(Math.round(v).toLocaleString('en-US'))}
            {unit && <span className="text-[11px] font-bold text-mut ms-1.5">{unit}</span>}
          </p>
        </div>
        <span className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 ${tones[tone]}`}><Icon n={icon} s={17} /></span>
      </div>
      <div className="mt-3 flex items-end justify-between gap-3">
        {delta && (
          <span className={`inline-flex items-center gap-1 text-[11px] font-bold tnum ${up ? 'text-ok' : 'text-dan'}`}>
            <span className={`inline-block ${up ? '' : 'rotate-180'}`}><Icon n="chevD" s={11} sw={2.6} /></span>
            {delta}
            <span className="text-faint font-medium">نسبت به دیروز</span>
          </span>
        )}
        {spark && <div className="w-24 h-8 shrink-0"><MiniSpark data={spark} tone={up === false ? 'var(--dan)' : 'var(--prime)'} /></div>}
      </div>
    </Card>
  )
}

export function MiniSpark({ data, tone = 'var(--prime)', h = 32 }: { data: number[]; tone?: string; h?: number }) {
  const w = 96
  const max = Math.max(...data)
  const min = Math.min(...data)
  const pts = data.map((v, i) => `${(i / (data.length - 1 || 1)) * w},${h - 3 - ((v - min) / (max - min || 1)) * (h - 6)}`).join(' ')
  return (
    <svg width={w} height={h} className="overflow-visible">
      <polyline points={pts} fill="none" stroke={tone} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="chart-line" style={{ ['--dash' as string]: 400 }} />
    </svg>
  )
}

/* ================= code block ================= */
export function CodeBlock({ code, lang = 'json' }: { code: string; lang?: string }) {
  const [copied, setCopied] = useState(false)
  const { toast } = useApp()
  return (
    <div className="relative group/code rounded-xl overflow-hidden border border-sideline bg-side my-2" dir="ltr">
      <div className="flex items-center justify-between px-3.5 py-2 border-b border-sideline bg-side2">
        <span className="text-[10px] font-bold text-sidemut uppercase tracking-wider mono">{lang}</span>
        <button onClick={() => { navigator.clipboard?.writeText(code); setCopied(true); toast('در حافظه کپی شد', 'info'); setTimeout(() => setCopied(false), 1600) }} className="focus-ring inline-flex items-center gap-1.5 text-[10.5px] font-semibold text-sidemut hover:text-sideink transition-colors">
          <Icon n={copied ? 'check' : 'copy'} s={12} />{copied ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre className="p-4 text-[11.5px] leading-relaxed text-[#c9ddf5] overflow-x-auto mono"><code>{code}</code></pre>
    </div>
  )
}

/* ================= toasts ================= */
const toastTone: Record<ToastTone, { icon: IconName; cls: string }> = {
  ok: { icon: 'check', cls: 'text-ok bg-oksoft' },
  dan: { icon: 'alertTri', cls: 'text-dan bg-dansoft' },
  warn: { icon: 'alertTri', cls: 'text-warn bg-warnsoft' },
  info: { icon: 'info', cls: 'text-info bg-infosoft' },
}

export function Toaster() {
  const { toasts } = useApp()
  return (
    <div className="fixed bottom-4 left-4 z-[100] flex flex-col gap-2 max-w-[calc(100vw-2rem)]">
      {toasts.map((t) => (
        <div key={t.id} className="anim-slide flex items-center gap-3 bg-surface border border-line rounded-xl shadow-[var(--shadow-lg)] px-4 py-3 min-w-64">
          <span className={`w-7 h-7 rounded-lg flex items-center justify-center shrink-0 ${toastTone[t.tone].cls}`}><Icon n={toastTone[t.tone].icon} s={14} sw={2.2} /></span>
          <p className="text-[12.5px] font-semibold text-ink">{t.msg}</p>
        </div>
      ))}
    </div>
  )
}

/* ================= misc display ================= */
export function KV({ k, v, mono }: { k: ReactNode; v: ReactNode; mono?: boolean }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2 border-b border-line last:border-0">
      <span className="text-[11.5px] text-mut font-medium">{k}</span>
      <span className={`text-[12px] font-semibold text-ink ${mono ? 'mono tnum' : ''}`}>{v}</span>
    </div>
  )
}

export function SectionTitle({ children, sub }: { children: ReactNode; sub?: ReactNode }) {
  return (
    <div className="mb-4">
      <h2 className="text-[17px] font-extrabold text-ink flex items-center gap-2">
        <span className="w-1 h-5 rounded-full bg-prime inline-block" />{children}
      </h2>
      {sub && <p className="text-[12px] text-mut mt-1 ms-3">{sub}</p>}
    </div>
  )
}

export function StatStrip({ items }: { items: { label: string; value: ReactNode; tone?: string }[] }) {
  return (
    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
      {items.map((it) => (
        <div key={it.label} className="bg-surface2/60 border border-line rounded-xl px-3.5 py-3">
          <p className="text-[10.5px] font-semibold text-mut">{it.label}</p>
          <p className={`mt-1 font-extrabold text-[16px] tnum ${it.tone ? `text-${it.tone}` : 'text-ink'}`}>{it.value}</p>
        </div>
      ))}
    </div>
  )
}
