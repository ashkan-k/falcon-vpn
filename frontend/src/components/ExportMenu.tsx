import { useState } from 'react'
import { Btn } from './ui'
import { Icon } from './icons'
import { downloadFile } from '../lib/api'
import { useApp } from '../lib/store'

export type ExportDataset =
  | 'requests'
  | 'complaints'
  | 'calls'
  | 'customers'
  | 'users'
  | 'audit'
  | 'surveys'
  | 'knowledge'
  | 'outsourcing'
  | 'aml'
  | 'improvements'
  | 'compliance'
  | 'ivr'
  | 'reports'

type Opt = { format: 'xlsx' | 'pdf' | 'csv'; label: string; hint: string; icon: 'grid' | 'file' | 'download' }

const OPTS: Opt[] = [
  { format: 'xlsx', label: 'اکسل (Excel)', hint: 'xlsx — قابل ویرایش', icon: 'grid' },
  { format: 'pdf', label: 'پی‌دی‌اف (PDF)', hint: 'برای ارائه و بایگانی', icon: 'file' },
  { format: 'csv', label: 'سی‌اس‌وی (CSV)', hint: 'متن ساده برای سیستم‌های دیگر', icon: 'download' },
]

/**
 * منوی خروجی یکپارچه — اکسل، پی‌دی‌اف و CSV برای همهٔ فهرست‌ها.
 * فایل سمت سرور با ستون‌های فارسی، تاریخ شمسی و مقادیر ترجمه‌شده ساخته می‌شود.
 */
export function ExportMenu({
  dataset,
  params = {},
  label = 'خروجی',
  size = 'sm',
  variant = 'outline',
}: {
  dataset: ExportDataset
  params?: Record<string, string | number | undefined>
  label?: string
  size?: 'sm' | 'md'
  variant?: 'outline' | 'soft' | 'prime'
}) {
  const { toast } = useApp()
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState<string | null>(null)

  const run = async (format: Opt['format']) => {
    setOpen(false)
    setBusy(format)
    const qs = new URLSearchParams({ format })
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && `${v}` !== '') qs.set(k, String(v))
    })
    const name = `finopal-${dataset}.${format}`
    try {
      await downloadFile(`/export/${dataset}?${qs.toString()}`, name)
      toast(`خروجی ${format === 'xlsx' ? 'اکسل' : format === 'pdf' ? 'پی‌دی‌اف' : 'CSV'} آماده شد`, 'ok')
    } catch (e: any) {
      toast(e?.message || 'ساخت خروجی ناموفق بود', 'dan')
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="relative">
      <Btn
        v={variant as any}
        s={size}
        icon="download"
        loading={!!busy}
        onClick={() => setOpen((v) => !v)}
      >
        {label}
      </Btn>
      {open && (
        <>
          <div className="fixed inset-0 z-[60]" onClick={() => setOpen(false)} />
          <div role="menu" aria-label="خروجی گرفتن" className="absolute end-0 mt-2 w-64 rounded-xl border border-line bg-surface shadow-[var(--shadow-lg)] p-1.5 z-[70] anim-pop">
            {OPTS.map((o) => (
              <button
                key={o.format}
                role="menuitem"
                onClick={() => void run(o.format)}
                className="w-full flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-start hover:bg-surface2"
              >
                <span className="w-7 h-7 rounded-lg bg-primesoft text-prime flex items-center justify-center shrink-0">
                  <Icon n={o.icon} s={14} />
                </span>
                <span className="min-w-0">
                  <span className="block text-[12px] font-semibold text-ink">{o.label}</span>
                  <span className="block text-[10px] text-faint" dir="ltr" style={{ textAlign: 'start' }}>
                    {o.hint}
                  </span>
                </span>
              </button>
            ))}
            <p className="px-2.5 pt-1.5 pb-1 text-[9.5px] text-faint leading-4">
              همهٔ خروجی‌ها با تاریخ شمسی و عنوان‌های فارسی ساخته می‌شوند.
            </p>
          </div>
        </>
      )}
    </div>
  )
}
