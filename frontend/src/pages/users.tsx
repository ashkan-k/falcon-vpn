import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { PageHead } from '../admin/layout'
import {
  Avatar,
  Badge,
  Btn,
  Card,
  CardHead,
  DataTable,
  IconBtn,
  Drawer,
  Field,
  Input,
  Menu,
  Modal,
  Select,
  StatStrip,
  Switch,
} from '../components/ui'
import { ExportMenu } from '../components/ExportMenu'
import { Icon } from '../components/icons'
import { apiGet, apiMutate } from '../lib/api'
import { useApp } from '../lib/store'
import {
  fa,
  faNum,
  labelOf,
  PERMISSION_MODULES,
  ROLE_LABELS,
} from '../lib/labels'
import { formatJalaliDateTime, timeAgo } from '../lib/jalali'

const ALL_MODULES = PERMISSION_MODULES.map((m) => m.key)

const ROLE_PERMISSIONS: Record<string, string[]> = {
  super_admin: ALL_MODULES,
  crm_manager: ALL_MODULES,
  supervisor: ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'ivr', 'surveys', 'reports', 'kpi', 'compliance'],
  agent: ['dashboard', 'requests', 'complaints', 'customers', 'calls', 'surveys', 'compliance'],
  qa: ['dashboard', 'requests', 'complaints', 'calls', 'surveys', 'reports', 'compliance'],
  auditor: ['dashboard', 'reports', 'kpi', 'audit', 'retention', 'compliance'],
}

function permsOf(u: any): string[] {
  const p = u?.permissions
  if (Array.isArray(p)) return p.includes('*') ? ALL_MODULES : p
  return ROLE_PERMISSIONS[u?.role] ?? []
}

type FormState = {
  id?: number
  name: string
  email: string
  mobile: string
  password: string
  role: string
  status: string
  twofa: boolean
}

const emptyForm: FormState = {
  name: '',
  email: '',
  mobile: '',
  password: '',
  role: 'agent',
  status: 'active',
  twofa: false,
}

export function UsersPage() {
  const { toast, nav } = useApp()
  const navigate = useNavigate()
  const [items, setItems] = useState<any[]>([])
  const [newId, setNewId] = useState<number | null>(null)
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [role, setRole] = useState('')
  const [status, setStatus] = useState('')
  const [form, setForm] = useState<FormState>(emptyForm)
  const [modalOpen, setModalOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [matrixUser, setMatrixUser] = useState<any | null>(null)
  const [draftPerms, setDraftPerms] = useState<string[]>([])
  const [savingPerms, setSavingPerms] = useState(false)

  const load = () => {
    setLoading(true)
    void apiGet<any>('/users')
      .then((d) => setItems(d.items ?? []))
      .catch((e) => toast(e.message, 'dan'))
      .finally(() => setLoading(false))
  }
  useEffect(load, [])

  const filtered = useMemo(() => {
    const s = q.trim().toLowerCase()
    return items.filter((u) => {
      if (s && !`${u.name} ${u.email} ${u.mobile}`.toLowerCase().includes(s)) return false
      if (role && u.role !== role) return false
      if (status && u.status !== status) return false
      return true
    })
  }, [items, q, role, status])

  const openNew = () => {
    setForm({ ...emptyForm })
    setModalOpen(true)
  }

  const openEdit = (u: any) => {
    setForm({
      id: u.id,
      name: u.name ?? '',
      email: u.email ?? '',
      mobile: u.mobile ?? '',
      password: '',
      role: u.role ?? 'agent',
      status: u.status ?? 'active',
      twofa: !!u.twofa,
    })
    setModalOpen(true)
  }

  const openMatrix = (u: any) => {
    setMatrixUser(u)
    setDraftPerms(permsOf(u))
  }

  const togglePerm = (key: string) => {
    setDraftPerms((prev) => (prev.includes(key) ? prev.filter((k) => k !== key) : [...prev, key]))
  }

  const resetPerms = () => {
    if (!matrixUser) return
    setDraftPerms(permsOf({ role: matrixUser.role }))
  }

  const savePerms = async () => {
    if (!matrixUser) return
    if (draftPerms.length === 0) return toast('دست‌کم یک ماژول باید انتخاب شود', 'dan')
    setSavingPerms(true)
    try {
      await apiMutate('PUT', `/users/${matrixUser.id}`, { permissions: draftPerms })
      toast(`ماتریس دسترسی «${matrixUser.name}» ذخیره شد`, 'ok')
      setMatrixUser(null)
      load()
    } catch (e: any) {
      toast(e?.message || 'ذخیره ماتریس دسترسی ناموفق بود', 'dan')
    } finally {
      setSavingPerms(false)
    }
  }

  const clearPerms = async () => {
    if (!matrixUser) return
    setSavingPerms(true)
    try {
      await apiMutate('PUT', `/users/${matrixUser.id}`, { permissions: null })
      toast('دسترسی کاربر به پیش‌فرض نقش بازگشت', 'ok')
      setMatrixUser(null)
      load()
    } catch (e: any) {
      toast(e?.message || 'بازگردانی ناموفق بود', 'dan')
    } finally {
      setSavingPerms(false)
    }
  }

  const save = async () => {
    if (!form.name.trim()) return toast('نام کاربر الزامی است', 'dan')
    if (!form.id && !form.email.trim()) return toast('ایمیل کاربر الزامی است', 'dan')
    if (!form.id && form.password.length < 8) return toast('رمز عبور باید حداقل ۸ کاراکتر باشد', 'dan')

    setSaving(true)
    try {
      if (form.id) {
        await apiMutate('PUT', `/users/${form.id}`, {
          name: form.name,
          mobile: form.mobile,
          role: form.role,
          status: form.status,
          twofa_enabled: form.twofa,
        })
        toast('اطلاعات کاربر بهروز شد', 'ok')
      } else {
        const created = await apiMutate<any>('POST', '/users', {
          name: form.name,
          email: form.email,
          mobile: form.mobile,
          password: form.password,
          role: form.role,
        })
        toast(`کاربر «${created.name}» ایجاد شد`, 'ok')
        setNewId(created.id)
      }
      setModalOpen(false)
      load()
    } catch (e: any) {
      toast(e?.message || 'ذخیره کاربر ناموفق بود', 'dan')
    } finally {
      setSaving(false)
    }
  }

  const toggleField = async (u: any, patch: Record<string, unknown>, msg: string) => {
    try {
      await apiMutate('PUT', `/users/${u.id}`, patch)
      toast(msg, 'ok')
      load()
    } catch (e: any) {
      toast(e?.message || 'تغییر دسترسی ناموفق بود', 'dan')
    }
  }

  const active = items.filter((u) => u.status === 'active').length
  const twofa = items.filter((u) => u.twofa).length
  const roleCount = new Set(items.map((u) => u.role)).size

  return (
    <div className="space-y-5">
      <PageHead
        title="کاربران و دسترسیها"
        sub="مدیریت کاربران، نقشها و سطوح دسترسی ماژولمحور — بندهای ۱-۵-۱-۷ و ۵-۲-۳"
        actions={
          <>
            <ExportMenu dataset="users" label="خروجی" />
            <Btn v="outline" s="sm" icon="refresh" onClick={load}>تازهمسازی</Btn>
            <Btn s="sm" icon="plus" onClick={openNew}>کاربر جدید</Btn>
          </>
        }
      />

      <StatStrip
        items={[
          { label: 'کل کاربران', value: faNum(items.length), tone: 'prime' },
          { label: 'کاربران فعال', value: faNum(active), tone: 'ok' },
          { label: 'احراز هویت دو مرحلهای', value: faNum(twofa), tone: 'info' },
          { label: 'نقشهای تعریفشده', value: faNum(roleCount), tone: 'acc' },
        ]}
      />

      <Card>
        <CardHead
          icon="key"
          title="فهرست کاربران"
          sub={`${faNum(filtered.length)} کاربر براساس فیلترهای فعلی`}
          actions={
            <Badge tone="info" dot>
              RBAC ماژولمحور
            </Badge>
          }
        />
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4">
          <Input v={q} set={setQ} ph="جستجو: نام، ایمیل یا موبایل…" prefix={<Icon n="search" s={15} />} />
          <Select
            v={role}
            set={setRole}
            ph="همه نقشها"
            opts={Object.entries(ROLE_LABELS).map(([v, l]) => ({ v, l }))}
          />
          <Select
            v={status}
            set={setStatus}
            ph="همه وضعیتها"
            opts={[
              { v: 'active', l: 'فعال' },
              { v: 'inactive', l: 'غیرفعال' },
              { v: 'suspended', l: 'معلق' },
            ]}
          />
        </div>

        <DataTable
          rows={filtered}
          highlight={newId}
          cols={[
            {
              k: 'name',
              l: 'کاربر',
              render: (r) => (
                <div className="flex items-center gap-2.5">
                  <Avatar name={r.name} hue={r.hue ?? 210} s={34} status={r.status === 'active' ? 'ok' : 'mut'} />
                  <div className="min-w-0">
                    <p className="font-bold text-ink truncate">{r.name}</p>
                    <p className="text-[10.5px] text-mut truncate" dir="ltr" style={{ textAlign: 'start' }}>{r.email}</p>
                  </div>
                </div>
              ),
            },
            {
              k: 'role',
              l: 'نقش',
              render: (r) => <Badge tone={r.role === 'super_admin' ? 'dan' : r.role === 'crm_manager' ? 'prime' : r.role === 'supervisor' ? 'warn' : 'mut'}>{labelOf(ROLE_LABELS, r.role)}</Badge>,
            },
            {
              k: 'permissions',
              l: 'دسترسیها',
              align: 'center',
              render: (r) => <span className="tnum text-[11.5px] font-bold text-prime">{fa(permsOf(r).length)} ماژول</span>,
            },
            {
              k: 'twofa',
              l: 'دو مرحلهای',
              align: 'center',
              render: (r) => r.twofa ? <Badge tone="ok" dot>فعال</Badge> : <Badge tone="warn" dot>غیرفعال</Badge>,
            },
            {
              k: 'status',
              l: 'وضعیت',
              align: 'center',
              render: (r) => <Badge tone={r.status === 'active' ? 'ok' : 'mut'} dot>{r.status === 'active' ? 'فعال' : r.status === 'suspended' ? 'معلق' : 'غیرفعال'}</Badge>,
            },
            {
              k: 'last_login_at',
              l: 'آخرین ورود',
              render: (r) => (
                <div>
                  <p className="num-ltr tnum text-[11.5px] text-ink">{fa(formatJalaliDateTime(r.last_login_at))}</p>
                  <p className="text-[10px] text-faint">{timeAgo(r.last_login_at)}</p>
                </div>
              ),
            },
            {
              k: 'actions',
              l: '',
              align: 'center',
              render: (r) => (
                <Menu
                  button={<IconBtn icon="dots" label="عملیات کاربر" s={30} />}
                  items={[
                    { l: 'ویرایش کاربر', icon: 'pen', onClick: () => openEdit(r) },
                    { l: 'ماتریس دسترسی', icon: 'key', onClick: () => openMatrix(r) },
                    { l: '', div: true },
                    {
                      l: r.twofa ? 'غیرفعالسازی دو مرحلهای' : 'فعالسازی دو مرحلهای',
                      icon: 'shield',
                      onClick: () => toggleField(r, { twofa_enabled: !r.twofa }, r.twofa ? 'احراز هویت دو مرحلهای غیرفعال شد' : 'احراز هویت دو مرحلهای فعال شد'),
                    },
                    {
                      l: r.status === 'active' ? 'غیرفعالسازی کاربر' : 'فعالسازی کاربر',
                      icon: r.status === 'active' ? 'lock' : 'check',
                      danger: r.status === 'active',
                      onClick: () => toggleField(r, { status: r.status === 'active' ? 'inactive' : 'active' }, r.status === 'active' ? 'کاربر غیرفعال شد' : 'کاربر فعال شد'),
                    },
                  ]}
                />
              ),
            },
          ]}
          empty={<div className="py-10 text-[12px] text-mut">کاربری با این فیلترها یافت نشد.</div>}
        />
      </Card>

      <Card className="bg-primesoft/40 border-prime/20">
        <div className="flex items-start gap-3">
          <span className="w-9 h-9 rounded-xl bg-prime text-primeink flex items-center justify-center shrink-0"><Icon n="info" s={18} /></span>
          <div>
            <p className="text-[13px] font-bold text-ink">سطوح دسترسی مطابق بند ۵-۲-۳</p>
            <p className="text-[11.5px] text-mut mt-1 leading-6">
              دسترسی به سوابق و اطلاعات آماری براساس نقش کاربر تفکیک شده است. هر تغییر نقش یا وضعیت در لاگ ممیزی ثبت میشود و تمامی مسیرهای API توسط میانافزار بررسی مجوز محافظت میشوند.
            </p>
          </div>
        </div>
      </Card>

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={form.id ? 'ویرایش کاربر' : 'ایجاد کاربر جدید'}
        footer={
          <>
            <Btn v="outline" s="sm" onClick={() => setModalOpen(false)}>انصراف</Btn>
            <Btn s="sm" icon="check" loading={saving} onClick={() => void save()}>{form.id ? 'ذخیره تغییرات' : 'ایجاد کاربر'}</Btn>
          </>
        }
      >
        <div className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="نام کامل" req><Input v={form.name} set={(v) => setForm({ ...form, name: v })} ph="مثال: سارا محمدی" /></Field>
            <Field label="شماره موبایل"><Input v={form.mobile} set={(v) => setForm({ ...form, mobile: v })} ph="0912…" ltr /></Field>
          </div>
          <Field label="ایمیل سازمانی" req={!form.id}>
            <Input v={form.email} set={(v) => setForm({ ...form, email: v })} ph="name@finopal.ir" ltr disabled={!!form.id} />
          </Field>
          {!form.id && (
            <Field label="رمز عبور موقت" req hint="حداقل ۸ کاراکتر؛ کاربر میتواند پس از ورود آن را تغییر دهد">
              <Input v={form.password} set={(v) => setForm({ ...form, password: v })} type="password" ph="••••••••" ltr />
            </Field>
          )}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <Field label="نقش سازمانی">
              <Select
                v={form.role}
                set={(v) => setForm({ ...form, role: v })}
                opts={Object.entries(ROLE_LABELS).map(([v, l]) => ({ v, l }))}
              />
            </Field>
            <Field label="وضعیت حساب">
              <Select
                v={form.status}
                set={(v) => setForm({ ...form, status: v })}
                opts={[
                  { v: 'active', l: 'فعال' },
                  { v: 'inactive', l: 'غیرفعال' },
                  { v: 'suspended', l: 'معلق' },
                ]}
              />
            </Field>
          </div>
          <div className="bg-surface2/60 border border-line rounded-xl p-3.5">
            <Switch
              on={form.twofa}
              set={(v) => setForm({ ...form, twofa: v })}
              label="احراز هویت دو مرحلهای اجباری"
            />
            <p className="text-[10.5px] text-faint mt-2">برای حسابهای دارای دسترسی به گزارشها و لاگ ممیزی توصیه میشود.</p>
          </div>
          <div className="bg-infosoft/50 border border-info/20 rounded-xl p-3">
            <p className="text-[11px] text-info font-bold mb-1">دسترسیهای نقش «{labelOf(ROLE_LABELS, form.role)}»</p>
            <p className="text-[11px] text-mut leading-5">{fa(permsOf({ role: form.role }).length)} ماژول قابل دسترسی: {permsOf({ role: form.role }).map((k) => PERMISSION_MODULES.find((m) => m.key === k)?.label ?? k).join('، ')}</p>
          </div>
        </div>
      </Modal>

      <Drawer
        open={!!matrixUser}
        onClose={() => setMatrixUser(null)}
        title="ماتریس دسترسی کاربر"
        w={560}
        footer={
          <>
            <Btn v="outline" s="sm" onClick={() => setMatrixUser(null)}>انصراف</Btn>
            <Btn v="soft" s="sm" icon="refresh" loading={savingPerms} onClick={() => void clearPerms()}>بازگردانی به نقش</Btn>
            <Btn s="sm" icon="check" loading={savingPerms} onClick={() => void savePerms()}>ذخیره دسترسی‌ها</Btn>
          </>
        }
      >
        {matrixUser && (
          <div className="space-y-5">
            <div className="flex items-center gap-3 bg-surface2/60 border border-line rounded-xl p-3.5">
              <Avatar name={matrixUser.name} hue={matrixUser.hue ?? 210} s={42} />
              <div className="min-w-0">
                <p className="font-bold text-ink">{matrixUser.name}</p>
                <p className="text-[11px] text-mut" dir="ltr" style={{ textAlign: 'start' }}>{matrixUser.email}</p>
              </div>
              <span className="ms-auto flex flex-col items-end gap-1">
                <Badge tone="prime">{labelOf(ROLE_LABELS, matrixUser.role)}</Badge>
                {matrixUser.custom_perms ? (
                  <Badge tone="warn" dot>دسترسی اختصاصی</Badge>
                ) : (
                  <Badge tone="mut" dot>پیش‌فرض نقش</Badge>
                )}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <p className="text-[12px] font-bold text-ink">ماژول‌های قابل دسترسی</p>
              <span className="text-[11px] text-mut tnum">{fa(draftPerms.length)} از {fa(PERMISSION_MODULES.length)}</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
              {PERMISSION_MODULES.map((m) => {
                const allowed = draftPerms.includes(m.key)
                return (
                  <button
                    key={m.key}
                    onClick={() => togglePerm(m.key)}
                    className={`flex items-center gap-2 rounded-xl border px-2.5 py-2 text-start transition-colors ${allowed ? 'bg-oksoft/40 border-ok/30 hover:bg-oksoft' : 'bg-surface2/40 border-line hover:border-line2'}`}
                  >
                    <span className={`w-5 h-5 rounded-md flex items-center justify-center shrink-0 ${allowed ? 'bg-ok text-white' : 'bg-line2 text-muted'}`}>
                      <Icon n={allowed ? 'check' : 'x'} s={11} sw={2.6} />
                    </span>
                    <span className={`text-[11.5px] font-semibold flex-1 ${allowed ? 'text-ink' : 'text-mut'}`}>{m.label}</span>
                  </button>
                )
              })}
            </div>

            <div className="bg-primesoft/40 border border-prime/20 rounded-xl p-3.5">
              <div className="flex items-start gap-2">
                <Icon n="shield" s={16} c="text-prime mt-0.5 shrink-0" />
                <p className="text-[11px] text-mut leading-5">
                  مجوزها در سمت سرور با میان‌افزار <span className="mono" dir="ltr">crm.perm</span> اعمال می‌شوند؛ منوی سمت راست هم بر همین اساس فیلتر می‌شود. هر تغییر در لاگ ممیزی ثبت می‌گردد.
                  نقش «مدیر ارشد» همیشه دسترسی کامل دارد.
                </p>
              </div>
            </div>
          </div>
        )}
      </Drawer>
    </div>
  )
}

