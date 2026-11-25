import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Icon } from '../components/icons'
import { Btn, Input, Field } from '../components/ui'
import { login } from '../lib/api'

export function LoginPage() {
  const navigate = useNavigate()
  const [email, setEmail] = useState('m.jafari@finopal.ir')
  const [password, setPassword] = useState('secret123')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(email, password)
      navigate('/crm/dashboard', { replace: true })
    } catch (err: any) {
      setError(err?.message || 'ورود ناموفق')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-screen grid place-items-center bg-bg paper-texture p-4" dir="rtl">
      <div className="w-full max-w-md">
        <div className="flex items-center justify-center gap-3 mb-7">
          <span className="w-11 h-11 rounded-2xl bg-gradient-to-br from-prime to-[#0d2b4d] flex items-center justify-center text-white shadow-lg">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round"><path d="M4 12h5l2.5-6 3.5 12L17 12h3" /></svg>
          </span>
          <div>
            <p className="font-display text-[24px] text-ink leading-none">فینوپال</p>
            <p className="text-[11px] text-mut mt-1">مرکز تماس و ارتباط با مشتریان</p>
          </div>
        </div>

        <form onSubmit={submit} className="bg-surface border border-line rounded-2xl shadow-[var(--shadow-lg)] p-6 space-y-5">
          <div>
            <h1 className="text-[18px] font-extrabold text-ink">ورود به پنل مدیریت</h1>
            <p className="text-[12px] text-mut mt-1">برای دسترسی به سامانه CRM و مرکز تماس وارد شوید.</p>
          </div>

          <Field label="ایمیل" req>
            <Input v={email} set={setEmail} type="email" ph="name@finopal.ir" ltr />
          </Field>
          <Field label="گذرواژه" req>
            <Input v={password} set={setPassword} type="password" ph="••••••••" ltr />
          </Field>

          {error && (
            <div className="flex items-center gap-2 bg-dansoft text-dan rounded-xl px-3 py-2.5 text-[12px] font-semibold">
              <Icon n="alertTri" s={16} />{error}
            </div>
          )}

          <Btn type="submit" s="lg" className="w-full" loading={busy} icon="logout">ورود به سامانه</Btn>

          <div className="bg-surface2 border border-line rounded-xl px-3.5 py-3 text-[11px] text-mut leading-relaxed">
            <p className="font-bold text-ink mb-1">حساب آزمایشی</p>
            <p dir="ltr" className="mono text-[10.5px]">m.jafari@finopal.ir / secret123</p>
          </div>
        </form>
        <p className="text-center text-[11px] text-faint mt-5">تمامی سوابق و عملیات مطابق استانداردهای شاپرک نگهداری میشود.</p>
      </div>
    </div>
  )
}
