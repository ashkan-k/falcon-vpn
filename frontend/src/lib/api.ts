import { mockGet, mockMutate } from './mock'

const TOKEN_KEY = 'fp_crm_token'
const USER_KEY = 'fp_crm_user'

export type Envelope<T> = {
  success: boolean
  data: T
  meta: { request_id: string }
  error: null | { code: string; message: string }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function getUser(): any | null {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

/** آیا کاربر جاری به یک ماژول دسترسی دارد؟ (هم‌راستا با User::canAccess در بک‌اند) */
export function can(module: string): boolean {
  const perms: string[] = getUser()?.permissions ?? []
  if (perms.includes('*')) return true
  if (perms.length === 0) return false
  if (module === 'settings') return perms.includes('settings') || perms.includes('users')
  return perms.includes(module)
}

export function setSession(token: string, user: any) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function clearSession() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken()
  const res = await fetch(`/api/v1${path}`, {
    ...init,
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers ?? {}),
    },
  })
  if (res.status === 401) {
    clearSession()
    if (!window.location.pathname.startsWith('/crm/login')) {
      window.location.replace('/crm/login')
    }
    throw new Error('نشست شما منقضی شد. لطفاً دوباره وارد شوید.')
  }
  let json: Envelope<T>
  try {
    json = (await res.json()) as Envelope<T>
  } catch {
    throw new Error(`پاسخ نامعتبر از سرور (${res.status})`)
  }
  if (!res.ok || !json.success) {
    throw new Error(json.error?.message || `خطای سرور (${res.status})`)
  }
  return json.data
}

/** GET با fallback به دادهٔ دموی محلی وقتی بکند در دسترس نیست */
export async function apiGet<T>(path: string, params: Record<string, string | number | boolean | undefined> = {}): Promise<T> {
  const query = new URLSearchParams()
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== '' && v !== null) query.set(k, String(v))
  })
  const qs = query.toString()
  const full = `${path}${qs ? `?${qs}` : ''}`

  try {
    return await request<T>(full)
  } catch (error: any) {
    if (error?.message?.includes('منقضی')) throw error
    const local = mockGet(path, Object.fromEntries(query.entries()))
    if (local !== null) return local as T
    throw error
  }
}

export async function apiMutate<T = any>(method: 'POST' | 'PUT' | 'DELETE', path: string, body?: unknown): Promise<T> {
  return request<T>(path, { method, body: body === undefined ? undefined : JSON.stringify(body) })
}

export async function login(email: string, password: string) {
  const res = await fetch('/api/v1/auth/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
    body: JSON.stringify({ email, password }),
  })
  const json: Envelope<{ token: string; user: any }> = await res.json()
  if (!res.ok || !json.success) throw new Error(json.error?.message || 'ورود ناموفق')
  setSession(json.data.token, json.data.user)
  return json.data
}

/** دانلود فایل با احراز هویت — خروجی CSV و ضمائم */
export async function downloadFile(path: string, filename: string) {
  const token = getToken()
  const res = await fetch(`/api/v1${path}`, {
    headers: {
      Accept: '*/*',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
  })
  if (!res.ok) {
    let message = `خطای سرور (${res.status})`
    try {
      const j = await res.json()
      message = j?.error?.message || message
    } catch { /* ignore */ }
    throw new Error(message)
  }
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

/** بارگذاری فایل (multipart/form-data) با احراز هویت — مدارک انطباق */
export async function apiUpload<T = any>(path: string, form: FormData): Promise<T> {
  const token = getToken()
  const res = await fetch(`/api/v1${path}`, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      ...(token ? { Authorization: 'Bearer ' + token } : {}),
    },
    body: form,
  })
  if (res.status === 401) {
    clearSession()
    throw new Error('نشست شما منقضی شد. لطفاً دوباره وارد شوید.')
  }
  const json: Envelope<T> = await res.json()
  if (!res.ok || !json.success) {
    const first = (json as any)?.errors ? Object.values((json as any).errors)[0] : null
    throw new Error((Array.isArray(first) ? first[0] : null) || json.error?.message || `خطای سرور (${res.status})`)
  }
  return json.data
}

export async function logout() {  try {
    await apiMutate('POST', '/auth/logout')
  } catch {
    /* ignore */
  }
  clearSession()
}
