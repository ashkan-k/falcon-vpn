import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { Icon, type IconName } from '../components/icons'
import { useApp, useHotkey } from '../lib/store'
import { Badge, IconBtn, Kbd, Avatar, Toaster } from '../components/ui'
import { fa } from '../lib/labels'
import { apiGet, apiMutate, can, clearSession, getUser } from '../lib/api'

export interface NavItem { k: string; l: string; i: IconName; badge?: number }
export interface NavGroup { g: string; items: NavItem[] }

export const NAV: NavGroup[] = [
  { g: 'کلیات', items: [{ k: 'dashboard', l: 'نمای کلی', i: 'grid' }] },
  {
    g: 'ارتباط با مشتری',
    items: [
      { k: 'requests', l: 'درخواستها', i: 'ticket' },
      { k: 'complaints', l: 'شکایات', i: 'shieldAlert' },
      { k: 'customers', l: 'مشتریان', i: 'users' },
    ],
  },
  {
    g: 'مرکز تماس',
    items: [
      { k: 'calls', l: 'تماسها', i: 'headset' },
      { k: 'ivr', l: 'تلفن گویا', i: 'keypad' },
      { k: 'surveys', l: 'نظرسنجی و رضایت', i: 'smile' },
    ],
  },
  {
    g: 'گزارش و تحلیل',
    items: [
      { k: 'reports', l: 'گزارشها', i: 'chart' },
      { k: 'kpi', l: 'شاخصهای عملیاتی', i: 'target' },
    ],
  },
  {
    g: 'حاکمیت مرکز تماس',
    items: [
      { k: 'knowledge', l: 'پایگاه دانش و کانال‌ها', i: 'book' },
      { k: 'workforce', l: 'منابع انسانی و شیفت‌ها', i: 'usersRound' },
      { k: 'outsourcing', l: 'برون‌سپاری و نظارت', i: 'building' },
    ],
  },
  {
    g: 'مدیریت و انطباق',
    items: [
      { k: 'users', l: 'کاربران و دسترسیها', i: 'key' },
      { k: 'audit', l: 'لاگ ممیزی', i: 'eye' },
      { k: 'retention', l: 'نگهداری سوابق', i: 'archive' },
      { k: 'settings', l: 'تنظیمات', i: 'gear' },
      { k: 'compliance', l: 'نقشه انطباق', i: 'verify' },
    ],
  },
]

export const TITLES: Record<string, { t: string; g: string }> = {}
NAV.forEach((gr) => gr.items.forEach((it) => (TITLES[it.k] = { t: it.l, g: gr.g })))

export function Brand({ collapsed }: { collapsed?: boolean }) {
  return (
    <div className={`flex items-center gap-2.5 ${collapsed ? 'justify-center' : ''}`}>
      <span className="relative w-9 h-9 rounded-xl bg-gradient-to-br from-prime to-[#0d2b4d] flex items-center justify-center text-white shadow-lg shrink-0">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M4 12h5l2.5-6 3.5 12L17 12h3" />
        </svg>
        <span className="absolute -bottom-0.5 -end-0.5 w-3 h-3 rounded-full bg-accb border-2 border-side" />
      </span>
      {!collapsed && (
        <div className="leading-none">
          <span className="font-display text-[18px] text-white block">فینوپال</span>
          <span className="text-[9px] text-sidemut font-semibold tracking-wide block mt-1">مرکز تماس و ارتباط با مشتریان</span>
        </div>
      )}
    </div>
  )
}

function NavList({ collapsed }: { collapsed?: boolean }) {
  const { route, nav } = useApp()
  const navigate = useNavigate()
  const [unread, setUnread] = useState(0)
  const groups = useMemo(
    () =>
      NAV.map((gr) => ({ ...gr, items: gr.items.filter((it) => can(it.k)) })).filter((gr) => gr.items.length > 0),
    [],
  )

  useEffect(() => {
    void apiGet<{ unread: number }>('/notifications').then((d) => setUnread(d.unread ?? 0)).catch(() => undefined)
  }, [])

  return (
    <nav className="flex-1 overflow-y-auto px-3 pb-6 space-y-5">
      {groups.map((gr) => (
        <div key={gr.g}>
          {!collapsed && <p className="px-2.5 mb-1.5 text-[10px] font-extrabold text-sidemut/80 tracking-wider">{gr.g}</p>}
          {collapsed && <div className="h-px bg-sideline/60 mx-2 mb-2 first:hidden" />}
          <ul className="space-y-0.5">
            {gr.items.map((it) => {
              const active = route === it.k
              const badge = it.k === 'notifications' ? unread : it.badge
              return (
                <li key={it.k}>
                  <button
                    data-nav={it.k}
                    onClick={() => { nav(it.k); navigate(`/crm/${it.k}`) }}
                    title={collapsed ? it.l : undefined}
                    className={`focus-ring group relative w-full flex items-center gap-2.5 rounded-[10px] transition-all duration-150 cursor-pointer ${collapsed ? 'justify-center h-9.5 px-0' : 'px-2.5 h-9'} ${active ? 'bg-side2 text-white' : 'text-sideink/80 hover:bg-side2/60 hover:text-white'}`}
                  >
                    {active && <span className="absolute inset-y-1.5 start-0 w-[3px] rounded-full bg-accb" />}
                    <Icon n={it.i} s={17} c={active ? 'text-accb' : 'text-sidemut group-hover:text-sideink'} sw={active ? 2 : 1.7} />
                    {!collapsed && <span className="text-[12.5px] font-semibold truncate">{it.l}</span>}
                    {!collapsed && !!badge && badge > 0 && (
                      <span className="ms-auto min-w-4.5 h-4.5 px-1 rounded-md bg-accb/15 text-accb text-[9.5px] font-extrabold flex items-center justify-center tnum">{fa(badge)}</span>
                    )}
                  </button>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </nav>
  )
}

function useIdentity() {
  const user = getUser()
  const [tick, setTick] = useState(0)
  useEffect(() => {
    const h = () => setTick((n) => n + 1)
    window.addEventListener('storage', h)
    return () => window.removeEventListener('storage', h)
  }, [])
  void tick
  const roleLabels: Record<string, string> = {
    super_admin: 'مدیر ارشد',
    crm_manager: 'مدیر ارتباط با مشتریان',
    supervisor: 'سرپرست مرکز تماس',
    agent: 'کارشناس مرکز تماس',
    qa: 'تضمین کیفیت',
    auditor: 'حسابرس',
  }
  return {
    name: user?.name || 'کاربر فینوپال',
    role: roleLabels[user?.role] || 'کاربر',
    hue: user?.id ? (user.id * 47) % 360 : 210,
  }
}

export function Sidebar() {
  const { collapsed, setCollapsed, mobileNav, setMobileNav } = useApp()
  const identity = useIdentity()
  const inner = (isMobile?: boolean) => (
    <div className="flex flex-col h-full bg-side side-texture text-sideink">
      <div className={`flex items-center h-16 border-b border-sideline/70 shrink-0 ${collapsed && !isMobile ? 'justify-center' : 'px-4'}`}>
        <Brand collapsed={collapsed && !isMobile} />
        {isMobile && (
          <button onClick={() => setMobileNav(false)} className="ms-auto w-8 h-8 rounded-lg flex items-center justify-center text-sidemut hover:text-white hover:bg-side2">
            <Icon n="x" s={16} />
          </button>
        )}
      </div>
      <NavList collapsed={collapsed && !isMobile} />
      <div className="p-3 border-t border-sideline/70 shrink-0">
        {!isMobile ? (
          <button onClick={() => setCollapsed(!collapsed)} className="focus-ring w-full h-9 rounded-[10px] flex items-center justify-center gap-2 text-[11.5px] font-bold text-sidemut hover:text-white hover:bg-side2 transition-colors">
            <span className={`transition-transform duration-300 ${collapsed ? 'rotate-180' : ''}`}><Icon n="chevS" s={15} /></span>
            {!collapsed && 'جمع کردن منو'}
          </button>
        ) : (
          <div className="flex items-center gap-2.5 px-2">
            <Avatar name={identity.name} hue={identity.hue} s={32} status="ok" />
            <div className="leading-tight min-w-0">
              <p className="text-[12px] font-bold text-white truncate">{identity.name}</p>
              <p className="text-[10px] text-sidemut">{identity.role}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
  return (
    <>
      <aside className={`hidden lg:block shrink-0 h-screen sticky top-0 z-40 transition-[width] duration-300 border-e border-sideline ${collapsed ? 'w-[72px]' : 'w-[252px]'}`}>
        {inner()}
      </aside>
      {mobileNav && (
        <div className="lg:hidden fixed inset-0 z-[70]">
          <div className="absolute inset-0 bg-side/60 backdrop-blur-[2px] anim-fade" onClick={() => setMobileNav(false)} />
          <div className="absolute inset-y-0 start-0 w-[270px] shadow-2xl anim-slide" style={{ ['--sl' as string]: '24px' }}>{inner(true)}</div>
        </div>
      )}
    </>
  )
}

export function Topbar() {
  const identity = useIdentity()
  const { route, theme, toggleTheme, dir, toggleDir, setMobileNav, setPalette, nav, toast } = useApp()
  const [notifOpen, setNotifOpen] = useState(false)
  const [userOpen, setUserOpen] = useState(false)
  const [notifs, setNotifs] = useState<any[]>([])
  const [unread, setUnread] = useState(0)
  const meta = TITLES[route] ?? { t: route, g: '' }

  const load = () => {
    void apiGet<{ items: any[]; unread: number }>('/notifications')
      .then((d) => { setNotifs(d.items.slice(0, 5)); setUnread(d.unread ?? 0) })
      .catch(() => undefined)
  }
  useEffect(load, [])

  return (
    <header className="sticky top-0 z-50 h-16 bg-bg/85 backdrop-blur-md border-b border-line flex items-center gap-2 px-4 lg:px-6">
      <IconBtn icon="menu" label="منو" className="lg:hidden border border-line bg-surface" onClick={() => setMobileNav(true)} />
      <div className="hidden md:flex items-center gap-1.5 text-[12px] min-w-0">
        <button onClick={() => { nav('dashboard'); window.history.pushState({}, '', '/crm/dashboard') }} className="focus-ring text-mut hover:text-ink font-semibold transition-colors cursor-pointer">پنل فینوپال</button>
        <span className="text-faint">/</span>
        {meta.g && <><span className="text-mut font-semibold truncate">{meta.g}</span><span className="text-faint">/</span></>}
        <span className="font-bold text-ink truncate">{meta.t}</span>
      </div>
      <div className="flex-1" />
      <button onClick={() => setPalette(true)} className="focus-ring hidden sm:flex items-center gap-2 h-9 w-52 lg:w-64 px-3 rounded-xl bg-surface border border-line text-faint hover:border-line2 hover:text-mut transition-colors cursor-pointer">
        <Icon n="search" s={15} />
        <span className="text-[12px] flex-1 text-start">جستجو یا پرش به صفحه…</span>
        <Kbd>Ctrl</Kbd><Kbd>K</Kbd>
      </button>
      <IconBtn icon="search" label="جستجو" className="sm:hidden border border-line bg-surface" onClick={() => setPalette(true)} />

      <div className="relative">
        <IconBtn icon="bell" label="اعلانها" badge={unread} className="border border-line bg-surface" onClick={() => { setNotifOpen(!notifOpen); setUserOpen(false); load() }} />
        {notifOpen && (
          <>
            <div className="fixed inset-0 z-40" onClick={() => setNotifOpen(false)} />
            <div className="absolute top-full mt-2 end-0 w-[340px] max-w-[calc(100vw-2rem)] bg-surface border border-line rounded-2xl shadow-[var(--shadow-lg)] z-50 anim-pop overflow-hidden">
              <div className="flex items-center justify-between px-4 py-3 border-b border-line">
                <p className="font-bold text-[13px]">اعلانها {unread > 0 ? `(${fa(unread)})` : ''}</p>
                <button onClick={() => { void apiMutate('POST', '/notifications/read-all').catch(() => undefined); load(); toast('همه اعلانها خوانده شد') }} className="focus-ring text-[11px] font-bold text-prime cursor-pointer">خواندن همه</button>
              </div>
              <div className="max-h-80 overflow-y-auto">
                {notifs.length === 0 && <p className="px-4 py-8 text-center text-[12px] text-mut">اعلان خواندهنشدهای نیست.</p>}
                {notifs.map((n) => (
                  <button key={n.id} onClick={() => { setNotifOpen(false); if (n.link) window.location.assign(n.link) }} className={`w-full flex gap-3 px-4 py-3 text-start border-b border-line last:border-0 hover:bg-surface2 ${n.is_read ? 'opacity-55' : ''}`}>
                    <span className={`w-2 h-2 rounded-full mt-1.5 shrink-0 ${n.is_read ? 'bg-line2' : 'bg-prime pulse-dot'}`} />
                    <span className="min-w-0">
                      <span className="block text-[12px] font-bold text-ink leading-snug">{n.title}</span>
                      <span className="block text-[11px] text-mut mt-0.5 line-clamp-2">{n.body}</span>
                    </span>
                  </button>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
      <IconBtn icon={theme === 'light' ? 'moon' : 'sun'} label="تغییر تم" className="border border-line bg-surface" onClick={toggleTheme} />
      <IconBtn icon="dirToggle" label="چیدمان" className="hidden sm:inline-flex border border-line bg-surface" onClick={() => { toggleDir(); toast(`چیدمان به ${dir === 'rtl' ? 'چپبه راست' : 'راستبه چپ'} تغییر کرد`, 'info') }} />

      <div className="relative ms-1">
        <button onClick={() => { setUserOpen(!userOpen); setNotifOpen(false) }} className="focus-ring flex items-center gap-2.5 h-11 ps-1 pe-2.5 rounded-xl hover:bg-surface2 transition-colors">
          <Avatar name={identity.name} hue={identity.hue} s={32} status="ok" />
          <span className="hidden xl:block text-start leading-tight">
            <span className="block text-[12px] font-bold text-ink">{identity.name}</span>
            <span className="block text-[10px] text-faint">{identity.role}</span>
          </span>
          <Icon n="chevD" s={13} c="text-faint" />
        </button>
        {userOpen && (
          <>
            <div className="fixed inset-0 z-40" onClick={() => setUserOpen(false)} />
            <div className="absolute top-full mt-2 end-0 w-52 bg-surface border border-line rounded-xl shadow-[var(--shadow-lg)] z-50 anim-pop p-1.5">
              <button onClick={() => { setUserOpen(false); nav('users'); window.history.pushState({}, '', '/crm/users') }} className="focus-ring w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[12.5px] font-semibold text-ink hover:bg-surface2">
                <Icon n="users" s={15} c="text-mut" />کاربران و دسترسیها
              </button>
              <button onClick={() => { setUserOpen(false); nav('settings'); window.history.pushState({}, '', '/crm/settings') }} className="focus-ring w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[12.5px] font-semibold text-ink hover:bg-surface2">
                <Icon n="gear" s={15} c="text-mut" />تنظیمات
              </button>
              <div className="h-px bg-line my-1.5" />
              <button onClick={() => { clearSession(); window.location.replace('/crm/login') }} className="focus-ring w-full flex items-center gap-2.5 px-2.5 py-2 rounded-lg text-[12.5px] font-semibold text-dan hover:bg-dansoft">
                <Icon n="logout" s={15} />خروج از حساب
              </button>
            </div>
          </>
        )}
      </div>
    </header>
  )
}

export function CommandPalette() {
  const { palette, setPalette, nav, toggleTheme, toggleDir } = useApp()
  const [q, setQ] = useState('')
  const [idx, setIdx] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)

  const items = useMemo(() => {
    const all = NAV.flatMap((g) => g.items.map((it) => ({ ...it, g: g.g })))
    const acts = [
      { k: '__theme', l: 'تغییر تم روشن/تاریک', i: 'sun' as IconName, g: 'دستورات' },
      { k: '__dir', l: 'تغییر چیدمان راستبهچپ / چپبه راست', i: 'dirToggle' as IconName, g: 'دستورات' },
    ]
    const list = [...all, ...acts]
    return q ? list.filter((x) => x.l.includes(q) || x.g.includes(q)) : list
  }, [q])

  useEffect(() => { if (palette) { setQ(''); setIdx(0); setTimeout(() => inputRef.current?.focus(), 40) } }, [palette])
  useHotkey('k', () => setPalette(!palette))

  if (!palette) return null
  const run = (k: string) => {
    if (k === '__theme') toggleTheme()
    else if (k === '__dir') toggleDir()
    else { nav(k); window.history.pushState({}, '', `/crm/${k}`) }
    setPalette(false)
  }

  return (
    <div className="fixed inset-0 z-[90] flex items-start justify-center pt-[12vh] p-4">
      <div className="absolute inset-0 bg-side/60 backdrop-blur-[3px] anim-fade" onClick={() => setPalette(false)} />
      <div className="relative w-full max-w-xl bg-surface border border-line rounded-2xl shadow-[var(--shadow-lg)] anim-pop overflow-hidden">
        <div className="flex items-center gap-3 px-4 border-b border-line">
          <Icon n="search" s={18} c="text-faint" />
          <input ref={inputRef} value={q} onChange={(e) => { setQ(e.target.value); setIdx(0) }}
            onKeyDown={(e) => {
              if (e.key === 'ArrowDown') { e.preventDefault(); setIdx((i) => Math.min(items.length - 1, i + 1)) }
              if (e.key === 'ArrowUp') { e.preventDefault(); setIdx((i) => Math.max(0, i - 1)) }
              if (e.key === 'Enter' && items[idx]) run(items[idx].k)
              if (e.key === 'Escape') setPalette(false)
            }}
            placeholder="جستجوی صفحه، ماژول یا دستور…" className="flex-1 h-13 bg-transparent outline-none text-[14px] text-ink placeholder:text-faint py-4" />
          <Kbd>ESC</Kbd>
        </div>
        <div className="max-h-[46vh] overflow-y-auto p-2">
          {items.length === 0 && <p className="text-center text-[12.5px] text-mut py-8">نتیجهای برای «{q}» پیدا نشد.</p>}
          {items.map((it, i) => (
            <button key={it.k} onClick={() => run(it.k)} onMouseEnter={() => setIdx(i)} className={`focus-ring w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-start transition-colors ${i === idx ? 'bg-primesoft text-prime' : 'text-ink'}`}>
              <Icon n={it.i} s={16} c={i === idx ? 'text-prime' : 'text-faint'} />
              <span className="text-[13px] font-semibold flex-1">{it.l}</span>
              <span className="text-[10px] text-faint font-medium">{it.g}</span>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

export function Shell({ children }: { children: ReactNode }) {
  const { route } = useApp()
  return (
    <div className="min-h-screen flex bg-bg">
      <Sidebar />
      <div className="flex-1 min-w-0 flex flex-col">
        <Topbar />
        <main key={route} className="flex-1 p-4 lg:p-6 anim-rise">
          <div className="max-w-[1500px] mx-auto">{children}</div>
        </main>
        <footer className="px-6 py-4 border-t border-line flex flex-wrap items-center justify-between gap-2 text-[11px] text-faint">
          <span>فینوپال — مرکز تماس و مدیریت ارتباط با مشتریان · نسخه {fa('1.0.0')}</span>
          <span className="inline-flex items-center gap-1.5"><span className="w-1.5 h-1.5 rounded-full bg-ok pulse-dot" /> تمام سرویسها پایدار · مطابق استانداردهای شاپرک</span>
        </footer>
      </div>
      <CommandPalette />
      <Toaster />
    </div>
  )
}

const LIVE_ROUTES = new Set(NAV.flatMap((g) => g.items.map((i) => i.k)))

export function PageHead({ title, sub, actions, tabs, mark }: { title: ReactNode; sub?: ReactNode; actions?: ReactNode; tabs?: ReactNode; mark?: 'live' | 'template' | 'auto' }) {
  const { route } = useApp()
  const resolved = mark === 'live' || mark === 'template' ? mark : LIVE_ROUTES.has(route) ? 'live' : 'template'
  return (
    <div className="mb-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 flex-wrap">
            <h1 className="text-[20px] font-extrabold text-ink tracking-tight">{title}</h1>
            {resolved === 'live' ? <Badge tone="ok" dot className="!text-[10px]"><span className="pulse-dot inline-block w-1.5 h-1.5 rounded-full bg-ok" /> زنده</Badge> : <Badge tone="mut" className="!text-[10px]">قالب</Badge>}
          </div>
          {sub && <p className="text-[12.5px] text-mut mt-1">{sub}</p>}
        </div>
        {actions && <div className="flex items-center gap-2 flex-wrap">{actions}</div>}
      </div>
      {tabs && <div className="mt-4">{tabs}</div>}
    </div>
  )
}
