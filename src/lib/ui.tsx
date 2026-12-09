import type { ReactNode } from 'react'

export const nf = (v: number, d = 0) =>
  new Intl.NumberFormat('tr-TR', { minimumFractionDigits: d, maximumFractionDigits: d }).format(v)

export const tl = (v: number, d = 2) => `₺${nf(v, d)}`

// Tohumlu sözde rastgele üreteç: demolar her açılışta aynı veriyi üretir.
export function rng(seed: number) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

export const clamp = (v: number, lo: number, hi: number) => Math.min(hi, Math.max(lo, v))

export function Panel({ title, right, children, className = '' }: { title?: ReactNode; right?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={`rounded-lg border border-line bg-card ${className}`}>
      {title && (
        <div className="flex items-center justify-between gap-4 border-b border-line px-4 py-2.5">
          <div className="mono text-[11px] uppercase tracking-[0.12em] text-mute">{title}</div>
          {right}
        </div>
      )}
      {children}
    </div>
  )
}

export function Label({ children }: { children: ReactNode }) {
  return <div className="mono mb-1.5 text-[11px] uppercase tracking-[0.1em] text-dim">{children}</div>
}

export function Stat({ label, value, tone = 'ink', sub }: { label: string; value: ReactNode; tone?: 'ink' | 'accent' | 'alert' | 'ok'; sub?: ReactNode }) {
  const c = { ink: 'text-ink', accent: 'text-accent', alert: 'text-alert', ok: 'text-ok' }[tone]
  return (
    <div className="rounded-md border border-line bg-base/60 px-3 py-2.5">
      <div className="mono text-[10px] uppercase tracking-[0.12em] text-dim">{label}</div>
      <div className={`mono tabular mt-1 text-lg font-medium ${c}`}>{value}</div>
      {sub && <div className="mono mt-0.5 text-[11px] text-dim">{sub}</div>}
    </div>
  )
}

export function Seg<T extends string>({ value, options, onChange, size = 'md' }: { value: T; options: { v: T; l: string }[]; onChange: (v: T) => void; size?: 'sm' | 'md' }) {
  return (
    <div className="inline-flex flex-wrap rounded-md border border-line bg-base p-0.5">
      {options.map((o) => (
        <button
          key={o.v}
          type="button"
          onClick={() => onChange(o.v)}
          aria-pressed={value === o.v}
          className={`rounded-[5px] ${size === 'sm' ? 'px-2.5 py-1 text-xs' : 'px-3 py-1.5 text-sm'} transition-colors ${value === o.v ? 'bg-accent text-on-accent' : 'text-mute hover:text-ink'}`}
        >
          {o.l}
        </button>
      ))}
    </div>
  )
}

export function Slider({ label, value, min, max, step = 1, unit, onChange, fmt }: { label: string; value: number; min: number; max: number; step?: number; unit?: string; onChange: (v: number) => void; fmt?: (v: number) => string }) {
  return (
    <label className="block">
      <div className="mb-1.5 flex items-baseline justify-between">
        <span className="mono text-[11px] uppercase tracking-[0.1em] text-dim">{label}</span>
        <span className="mono tabular text-sm text-ink">{fmt ? fmt(value) : nf(value, step < 1 ? 2 : 0)}{unit && <span className="ml-1 text-dim">{unit}</span>}</span>
      </div>
      <input type="range" className="w-full" min={min} max={max} step={step} value={value} onChange={(e) => onChange(Number(e.target.value))} />
    </label>
  )
}

export function NumField({ label, value, onChange, unit, step = 1, min, max }: { label: string; value: number; onChange: (v: number) => void; unit?: string; step?: number; min?: number; max?: number }) {
  return (
    <label className="block">
      <Label>{label}</Label>
      <div className="flex items-center rounded-md border border-line bg-base focus-within:border-accent">
        <input
          type="number"
          className="mono tabular w-full min-w-0 bg-transparent px-3 py-2 text-sm outline-none"
          value={value}
          step={step}
          min={min}
          max={max}
          onChange={(e) => {
            const v = Number(e.target.value)
            if (Number.isFinite(v)) onChange(min !== undefined || max !== undefined ? clamp(v, min ?? -Infinity, max ?? Infinity) : v)
          }}
        />
        {unit && <span className="mono pr-3 text-xs text-dim">{unit}</span>}
      </div>
    </label>
  )
}

export function Table({ head, rows, align }: { head: string[]; rows: ReactNode[][]; align?: ('l' | 'r')[] }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr>
            {head.map((h, i) => (
              <th key={i} className={`mono border-b border-line px-3 py-2 text-[10px] font-medium uppercase tracking-[0.12em] text-dim ${align?.[i] === 'r' ? 'text-right' : 'text-left'}`}>{h}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line/60 last:border-0">
              {r.map((c, j) => (
                <td key={j} className={`px-3 py-2 ${align?.[j] === 'r' ? 'mono tabular text-right' : ''} text-ink/90`}>{c}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

// Yazdırma: kâğıdı body altındaki ayrı bir kaba kopyalar, sayfanın geri kalanını baskıdan çıkarır.
// Böylece uzun sayfanın arkasında boş sayfa kalmaz; kâğıt A4 genişliğine oturur.
export function yazdir(kaynak: Element | null) {
  if (!kaynak) { window.print(); return }
  const kap = document.createElement('div')
  kap.className = 'print-root'
  kap.appendChild(kaynak.cloneNode(true))
  document.body.appendChild(kap)
  document.documentElement.classList.add('yazdiriliyor')
  const bitti = () => {
    kap.remove()
    document.documentElement.classList.remove('yazdiriliyor')
    window.removeEventListener('afterprint', bitti)
  }
  window.addEventListener('afterprint', bitti)
  window.print()
}
