import { useEffect, useRef, type ComponentType } from 'react'
import { Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { AppProvider, useApp } from './lib/store'
import { Shell, TITLES } from './admin/layout'
import { LoginPage } from './pages/LoginPage'
import { getToken, can } from './lib/api'
import { DashboardPage } from './pages/dashboard'
import { RequestsPage, RequestDetailPage } from './pages/requests'
import { ComplaintsPage, ComplaintDetailPage } from './pages/complaints'
import { CustomersPage, CustomerDetailPage } from './pages/customers'
import { CallsPage } from './pages/calls'
import { IvrPage } from './pages/ivr'
import { SurveysPage } from './pages/surveys'
import { ReportsPage } from './pages/reports'
import { UsersPage } from './pages/users'
import { AuditPage } from './pages/audit'
import { CompliancePage } from './pages/compliance'
import { SettingsPage } from './pages/settings'
import { KnowledgePage } from './pages/knowledge'
import { WorkforcePage } from './pages/workforce'
import { OutsourcingPage } from './pages/outsourcing'
import { IntegrationsPage } from './pages/integrations'

const PAGES: Record<string, ComponentType> = {
  dashboard: DashboardPage,
  requests: RequestsPage,
  complaints: ComplaintsPage,
  customers: CustomersPage,
  calls: CallsPage,
  ivr: IvrPage,
  surveys: SurveysPage,
  reports: ReportsPage,
  // شاخص‌های عملیاتی به تبِ «گزارش‌ها» منتقل شد (لینک قدیمی همچنان کار می‌کند)
  kpi: ReportsPage,
  users: UsersPage,
  audit: AuditPage,
  // نگهداری سوابق به تبِ «نقشه انطباق» منتقل شد
  retention: CompliancePage,
  settings: SettingsPage,
  compliance: CompliancePage,
  knowledge: KnowledgePage,
  workforce: WorkforcePage,
  outsourcing: OutsourcingPage,
  integrations: IntegrationsPage,
}

function keyFromPath(pathname: string): string {  const raw = pathname.replace(/^\/crm\/?/, '').split(/[/?#]/)[0] || ''
  return raw === '' ? 'dashboard' : raw
}

function keyToPath(key: string) {
  return `/crm/${key}`
}

function ForbiddenPage({ section }: { section: string }) {
  const navigate = useNavigate()
  const label = TITLES[section]?.t ?? 'این بخش'
  return (
    <div className="min-h-[60vh] flex flex-col items-center justify-center text-center gap-3" dir="rtl">
      <span className="w-14 h-14 rounded-2xl bg-dansoft text-dan flex items-center justify-center text-[22px] font-extrabold">۴۰۳</span>
      <h2 className="text-[17px] font-extrabold text-ink">دسترسی به «{label}» برای نقش شما مجاز نیست</h2>
      <p className="text-[12.5px] text-mut max-w-md leading-6">
        این محدودیت هم در سرور (سیاست دسترسی نقش‌ها) و هم در رابط کاربری اعمال شده است. برای دریافت دسترسی با مدیر سیستم تماس بگیرید.
      </p>
      <button onClick={() => navigate('/crm/dashboard')} className="mt-1 px-4 h-9 rounded-xl bg-prime text-white text-[12.5px] font-bold hover:brightness-110 transition">
        بازگشت به نمای کلی
      </button>
    </div>
  )
}

function CrmBridge() {
  const { route, nav } = useApp()
  const location = useLocation()
  const navigate = useNavigate()
  const synced = useRef(false)
  const updatingFromUrl = useRef(false)
  const hasToken = !!getToken()

  useEffect(() => {
    document.documentElement.setAttribute('dir', 'rtl')
    document.documentElement.lang = 'fa'
  }, [])

  useEffect(() => {
    const key = keyFromPath(location.pathname)
    synced.current = true
    if (key !== route) {
      updatingFromUrl.current = true
      nav(key)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [location.pathname])

  useEffect(() => {
    if (!synced.current || updatingFromUrl.current) {
      updatingFromUrl.current = false
      return
    }
    // فقط بخش اصلی مسیر را با وضعیت منو همگام میکنیم؛ مسیرهای جزئیات
    // مانند /crm/requests/12 نباید به لیست درخواستها برگردانده شوند.
    if (keyFromPath(location.pathname) !== route) {
      navigate(keyToPath(route), { replace: true })
    }
  }, [route, location.pathname, navigate])

  if (!hasToken) return <LoginPage />

  const parts = location.pathname.replace(/^\/crm\/?/, '').split('/').filter(Boolean)
  const section = parts[0] || 'dashboard'
  const detailId = parts[1]

  let Page: ComponentType = PAGES[route] ?? DashboardPage
  if (section === 'requests' && detailId) Page = RequestDetailPage
  if (section === 'complaints' && detailId) Page = ComplaintDetailPage
  if (section === 'customers' && detailId) Page = CustomerDetailPage

  if (!can(section)) {
    return (
      <Shell>
        <ForbiddenPage section={section} />
      </Shell>
    )
  }

  return (
    <Shell>
      <Page />
    </Shell>
  )
}

export default function App() {
  return (
    <AppProvider>
      <Routes>
        <Route path="/crm/login" element={<LoginPage />} />
        <Route path="/crm/requests/:id" element={<CrmBridge />} />
        <Route path="/crm/complaints/:id" element={<CrmBridge />} />
        <Route path="/crm/customers/:id" element={<CrmBridge />} />
        <Route path="/crm/*" element={<CrmBridge />} />
        <Route path="*" element={<CrmBridge />} />
      </Routes>
    </AppProvider>
  )
}
