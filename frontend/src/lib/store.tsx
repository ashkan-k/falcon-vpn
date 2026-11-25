import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from 'react'

export type ToastTone = 'ok' | 'dan' | 'warn' | 'info'
export interface Toast { id: number; msg: string; tone: ToastTone }

interface AppState {
  theme: 'light' | 'dark'
  dir: 'rtl' | 'ltr'
  route: string
  collapsed: boolean
  mobileNav: boolean
  palette: boolean
  toasts: Toast[]
  setTheme: (t: 'light' | 'dark') => void
  toggleTheme: () => void
  setDir: (d: 'rtl' | 'ltr') => void
  toggleDir: () => void
  nav: (r: string) => void
  setCollapsed: (v: boolean) => void
  setMobileNav: (v: boolean) => void
  setPalette: (v: boolean) => void
  toast: (msg: string, tone?: ToastTone) => void
}

const Ctx = createContext<AppState>(null as unknown as AppState)
export const useApp = () => useContext(Ctx)

let tid = 1

function initialRoute(): string {
  if (typeof window === 'undefined') return 'dashboard'
  const path = window.location.pathname
  const raw = path.replace(/^\/crm\/?/, '').split(/[/?#]/)[0] || ''
  return raw === '' ? 'dashboard' : raw
}

export function AppProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<'light' | 'dark'>(() =>
    (localStorage.getItem('fp-theme') as 'light' | 'dark') || 'light',
  )
  const [dir, setDir] = useState<'rtl' | 'ltr'>(() => (localStorage.getItem('fp-dir') as 'rtl' | 'ltr') || 'rtl')
  const [route, setRoute] = useState<string>(() => initialRoute())
  const [collapsed, setCollapsed] = useState(() => localStorage.getItem('fp-collapsed') === '1')
  const [mobileNav, setMobileNav] = useState(false)
  const [palette, setPalette] = useState(false)
  const [toasts, setToasts] = useState<Toast[]>([])

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('fp-theme', theme)
  }, [theme])
  useEffect(() => {
    document.documentElement.setAttribute('dir', dir)
    document.documentElement.lang = dir === 'rtl' ? 'fa' : 'en'
    localStorage.setItem('fp-dir', dir)
  }, [dir])
  useEffect(() => { localStorage.setItem('fp-route', route) }, [route])
  useEffect(() => { localStorage.setItem('fp-collapsed', collapsed ? '1' : '0') }, [collapsed])

  const toast = useCallback((msg: string, tone: ToastTone = 'ok') => {
    const id = tid++
    setToasts((t) => [...t, { id, msg, tone }])
    window.setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 3800)
  }, [])

  const nav = useCallback((r: string) => {
    setRoute(r)
    setMobileNav(false)
    setPalette(false)
    window.scrollTo({ top: 0 })
  }, [])

  return (
    <Ctx.Provider
      value={{
        theme, dir, route, collapsed, mobileNav, palette, toasts,
        setTheme,
        toggleTheme: () => setTheme((t) => (t === 'light' ? 'dark' : 'light')),
        setDir,
        toggleDir: () => setDir((d) => (d === 'rtl' ? 'ltr' : 'rtl')),
        nav, setCollapsed, setMobileNav, setPalette, toast,
      }}
    >
      {children}
    </Ctx.Provider>
  )
}

/* ---------- hooks ---------- */
export function useCountUp(target: number, dur = 900) {
  const [v, setV] = useState(0)
  useEffect(() => {
    let raf = 0
    const t0 = performance.now()
    const step = (t: number) => {
      const p = Math.min(1, (t - t0) / dur)
      setV(target * (1 - Math.pow(1 - p, 3)))
      if (p < 1) raf = requestAnimationFrame(step)
    }
    raf = requestAnimationFrame(step)
    return () => cancelAnimationFrame(raf)
  }, [target, dur])
  return v
}

export function useOutside(onOut: () => void) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const h = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) onOut() }
    document.addEventListener('mousedown', h)
    return () => document.removeEventListener('mousedown', h)
  }, [onOut])
  return ref
}

export function useHotkey(key: string, cb: () => void, withCtrl = true) {
  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      if (withCtrl ? (e.ctrlKey || e.metaKey) && e.key.toLowerCase() === key : e.key === key) {
        e.preventDefault()
        cb()
      }
    }
    window.addEventListener('keydown', h)
    return () => window.removeEventListener('keydown', h)
  }, [key, cb, withCtrl])
}
