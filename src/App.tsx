import { Suspense, lazy, useEffect, useMemo, useSyncExternalStore } from 'react'
import type { ComponentType, LazyExoticComponent } from 'react'
import { ArrowLeft, ArrowRight, ChevronRight, Cpu, Box, Layers, Code2, Maximize2 } from 'lucide-react'
import { CASES, CATEGORIES } from './data/cases'
import type { CaseStudy, Category, DemoKey } from './data/cases'
import { LightboxProvider, useLightbox } from './components/Lightbox'
import { Panel } from './lib/ui'
import Anasayfa from './sections/Anasayfa'

// Demolar ayrı paketlere bölünür; yalnız açılan vakanın demosu indirilir.
const DEMOS: Record<DemoKey, LazyExoticComponent<ComponentType>> = {
  quote: lazy(() => import('./demos/QuoteEngine')),
  catalog: lazy(() => import('./demos/CatalogTransform')),
  finance: lazy(() => import('./demos/ProfitDashboard')),
  scale: lazy(() => import('./demos/ScaleBridge')),
  shop: lazy(() => import('./demos/ShopFloor')),
  cad01: lazy(() => import('./demos/Cad01')),
  cad02: lazy(() => import('./demos/Cad02')),
  cad03: lazy(() => import('./demos/Cad03')),
  cad04: lazy(() => import('./demos/Cad04')),
  vis01: lazy(() => import('./demos/Vis01')),
  vis02: lazy(() => import('./demos/Vis02')),
  vis03: lazy(() => import('./demos/Vis03')),
  vis04: lazy(() => import('./demos/Vis04')),
  pcb01: lazy(() => import('./demos/Pcb01')),
  pcb02: lazy(() => import('./demos/Pcb02')),
  pcb03: lazy(() => import('./demos/Pcb03')),
  pcb04: lazy(() => import('./demos/Pcb04')),
}

const CAT_ICON: Record<Category, ComponentType<{ size?: number; className?: string }>> = { sw: Code2, cad: Box, vis: Layers, pcb: Cpu }
const CAT_LABEL = Object.fromEntries(CATEGORIES.map((c) => [c.key, c.label])) as Record<Category | 'all', string>

// Adres çubuğundaki #VAKA-NO ile vaka açılır; geri tuşu çalışır, bağlantı paylaşılabilir.
const subscribe = (cb: () => void) => { window.addEventListener('hashchange', cb); return () => window.removeEventListener('hashchange', cb) }
const readHash = () => { const h = window.location.hash.slice(1); try { return decodeURIComponent(h) } catch { return h } }
const go = (id: string) => { window.location.hash = id; window.scrollTo({ top: 0 }) }
const pick = (k: Category | 'all') => { window.location.hash = k === 'all' ? 'arsiv' : `kategori-${k}` }

const sm = (src: string) => src.replace(/\.webp$/, '-sm.webp')

export default function App() {
  return (
    <LightboxProvider>
      <Shell />
    </LightboxProvider>
  )
}

function Shell() {
  const hash = useSyncExternalStore(subscribe, readHash, () => '')
  const current = CASES.find((c) => c.id === hash)
  const arsiv = hash === 'arsiv' || hash.startsWith('kategori-')
  // Ana sayfa bölüm bağlantıları (#projeler, #uygulamalar, #proje-...) karşılık gelen bölüme kaydırır.
  useEffect(() => {
    if (!hash || current || arsiv) return
    // tembel yüklenen 3B bölümler yüksekliği sonradan değiştirir: kısa aralıklarla yeniden hizalanır
    const git = (davranis: ScrollBehavior) => document.getElementById(hash)?.scrollIntoView({ behavior: davranis, block: 'start' })
    requestAnimationFrame(() => git('smooth'))
    const z = [700, 1600].map((ms) => window.setTimeout(() => git('auto'), ms))
    return () => z.forEach(clearTimeout)
  }, [hash, current, arsiv])
  const nav: [string, string][] = [['projeler', 'Projeler'], ['uygulamalar', 'Uygulamalar'], ['arsiv', 'Arşiv']]
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-line/70 bg-base/80 backdrop-blur-xl">
        <div className="container-wide flex h-14 items-center justify-between gap-4">
          <a href="#" onClick={(e) => { e.preventDefault(); go('') }} className="flex items-center gap-2.5">
            <span className="grid h-6 w-6 place-items-center rounded-md bg-accent"><span className="h-2 w-2 rounded-[2px] bg-on-accent" /></span>
            <span className="text-[15px] font-semibold tracking-tight"><span className="hidden sm:inline">Mühendislik </span>Portfolyo<span className="hidden sm:inline">su</span></span>
          </a>
          <nav className="flex items-center gap-1 text-[13px] text-mute sm:gap-4">
            {nav.map(([h, l]) => (
              <a key={h} href={`#${h}`} className={`rounded-full px-2.5 py-1 transition-colors hover:text-ink ${hash === h || (h === 'arsiv' && (arsiv || current)) ? 'text-ink' : ''}`}>{l}</a>
            ))}
          </nav>
        </div>
      </header>
      {current ? <Detail c={current} key={current.id} /> : arsiv ? <Home hash={hash} /> : <Anasayfa />}
      <footer className="border-t border-line">
        <div className="container-wide mono flex flex-wrap justify-between gap-3 py-8 text-[11px] text-dim">
          <span>Modeller FreeCAD ve KiCad ile betikle üretildi · görseller bu modellerden Blender Cycles ile render edildi</span>
          <span>{CASES.length} referans vaka · demolar tarayıcıda çalışır, veri dışarı gönderilmez</span>
        </div>
      </footer>
    </div>
  )
}

function Home({ hash }: { hash: string }) {
  const fromHash = hash.startsWith('kategori-') ? (hash.slice(9) as Category) : null
  const cat: Category | 'all' = fromHash && CAT_LABEL[fromHash] ? fromHash : 'all'
  const list = useMemo(() => (cat === 'all' ? CASES : CASES.filter((c) => c.cat === cat)), [cat])
  const count = (k: Category | 'all') => (k === 'all' ? CASES.length : CASES.filter((c) => c.cat === k).length)

  return (
    <main className="fade-in">
      <section className="grid-paper border-b border-line">
        <div className="container-wide py-14 md:py-20">
          <div>
          <div className="t-label text-accent">Vaka arşivi · Yazılım · Mekanik · Görselleştirme · Elektronik</div>
          <h1 className="t-display mt-4 max-w-4xl">Hesabı açık, demosu canlı.</h1>
          <p className="t-lead mt-5 max-w-2xl text-mute">
            {CASES.length} referans vaka. Her vakada sorun, mimari, araçlar, teslim edilenler ve tarayıcıda çalışan bir demo var; her rakamın kaynağı yanında yazar.
          </p>
          <div className="mt-8 grid max-w-2xl grid-cols-2 gap-3 sm:grid-cols-4">
            {CATEGORIES.filter((c) => c.key !== 'all').map((c) => {
              const Icon = CAT_ICON[c.key as Category]
              return (
                <button key={c.key} type="button" onClick={() => pick(c.key)} className="rounded-md border border-line bg-card/70 px-3 py-2.5 text-left transition-colors hover:border-accent">
                  <Icon size={15} className="text-accent" />
                  <div className="mono tabular mt-2 text-lg text-ink">{count(c.key)}</div>
                  <div className="text-[11px] leading-tight text-mute">{c.label}</div>
                </button>
              )
            })}
          </div>
          </div>
        </div>
      </section>

      <section className="container-wide py-10">
        <div className="mb-6 flex flex-wrap items-center gap-2" role="tablist" aria-label="Kategori">
          {CATEGORIES.map((c) => (
            <button
              key={c.key}
              type="button"
              role="tab"
              aria-selected={cat === c.key}
              onClick={() => pick(c.key)}
              className={`flex items-center gap-2 rounded-md border px-3 py-1.5 text-sm transition-colors ${cat === c.key ? 'border-accent bg-accent text-on-accent' : 'border-line bg-card text-mute hover:text-ink'}`}
            >
              {c.label}
              <span className={`mono tabular text-[11px] ${cat === c.key ? 'text-on-accent/70' : 'text-dim'}`}>{count(c.key)}</span>
            </button>
          ))}
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {list.map((c) => <Card key={c.id} c={c} />)}
        </div>
      </section>
    </main>
  )
}

function Card({ c }: { c: CaseStudy }) {
  const Icon = CAT_ICON[c.cat]
  const img = c.images[0]
  return (
    <a
      href={`#${c.id}`}
      onClick={(e) => { e.preventDefault(); go(c.id) }}
      className="group flex flex-col overflow-hidden rounded-lg border border-line bg-card transition-colors hover:border-accent/70"
    >
      <div className="relative aspect-[16/9] overflow-hidden border-b border-line bg-base">
        {img ? (
          <img src={sm(img.src)} alt={img.alt} loading="lazy" className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.03]" />
        ) : (
          <div className="grid-paper flex h-full w-full items-center justify-center">
            <Icon size={34} className="text-line2" />
          </div>
        )}
        <span className="mono absolute top-2.5 left-2.5 rounded bg-base/85 px-1.5 py-0.5 text-[10px] tracking-wider text-ink">{c.id}</span>
        {c.badge && <span className="mono absolute top-2.5 right-2.5 rounded border border-accent/50 bg-base/85 px-1.5 py-0.5 text-[10px] text-accent">{c.badge}</span>}
      </div>
      <div className="flex flex-1 flex-col p-4">
        <div className="mono flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-dim"><Icon size={12} />{CAT_LABEL[c.cat]}</div>
        <h3 className="font-display mt-2 text-[16px] font-semibold leading-snug text-ink">{c.title}</h3>
        <p className="mt-2 line-clamp-3 text-[13px] leading-relaxed text-mute">{c.short}</p>
        <div className="mt-auto flex flex-wrap gap-1.5 pt-4">
          {c.tags.slice(0, 3).map((t) => <span key={t} className="mono rounded border border-line px-1.5 py-0.5 text-[10px] text-mute">{t}</span>)}
        </div>
      </div>
    </a>
  )
}

function Detail({ c }: { c: CaseStudy }) {
  const { open } = useLightbox()
  const Demo = DEMOS[c.demo]
  const idx = CASES.indexOf(c)
  const prev = CASES[(idx - 1 + CASES.length) % CASES.length]
  const next = CASES[(idx + 1) % CASES.length]
  const Icon = CAT_ICON[c.cat]
  const items = c.images.map((i) => ({ kind: 'img' as const, src: i.src, alt: i.alt, caption: i.alt }))

  return (
    <main className="fade-in">
      <section className="border-b border-line">
        <div className="mx-auto max-w-7xl px-4 pt-6 pb-8 md:px-6">
          <nav className="mono flex items-center gap-1.5 text-[11px] text-dim" aria-label="Konum">
            <a href="#arsiv" onClick={(e) => { e.preventDefault(); go('arsiv') }} className="hover:text-ink">Arşiv</a>
            <ChevronRight size={12} />
            <a href={`#kategori-${c.cat}`} onClick={(e) => { e.preventDefault(); go(`kategori-${c.cat}`) }} className="hover:text-ink">{CAT_LABEL[c.cat]}</a>
            <ChevronRight size={12} />
            <span className="text-mute">{c.id}</span>
          </nav>
          <div className="mt-5 flex flex-wrap items-center gap-2">
            <span className="mono flex items-center gap-1.5 rounded border border-line bg-card px-2 py-0.5 text-[11px] text-mute"><Icon size={12} className="text-accent" />{c.id}</span>
            {c.badge && <span className="mono rounded border border-accent/50 px-2 py-0.5 text-[11px] text-accent">{c.badge}</span>}
          </div>
          <h1 className="font-display mt-3 max-w-4xl text-3xl font-semibold leading-tight tracking-tight md:text-4xl">{c.title}</h1>
          <p className="mt-3 max-w-3xl text-[15px] leading-relaxed text-mute">{c.short}</p>
          <div className="mt-4 flex flex-wrap gap-1.5">
            {c.tags.map((t) => <span key={t} className="mono rounded border border-line px-1.5 py-0.5 text-[11px] text-mute">{t}</span>)}
          </div>

          {c.images.length > 0 && (
            <div className={`mt-6 grid gap-3 ${c.images.length > 2 ? 'md:grid-cols-3' : c.images.length > 1 ? 'md:grid-cols-2' : 'md:max-w-3xl'}`}>
              {c.images.map((im, i) => (
                <figure key={im.src} className="m-0">
                  <button type="button" onClick={() => open(items, i)} className="group relative block w-full overflow-hidden rounded-lg border border-line" aria-label={`${im.alt} · büyüt`}>
                    <img src={im.src} alt={im.alt} className="aspect-[16/9] w-full object-cover" />
                    <span className="absolute right-2 bottom-2 grid h-7 w-7 place-items-center rounded bg-base/80 text-ink opacity-0 transition-opacity group-hover:opacity-100"><Maximize2 size={14} /></span>
                  </button>
                  <figcaption className="mt-1.5 text-[11px] text-dim">{im.alt}</figcaption>
                </figure>
              ))}
            </div>
          )}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-8 md:px-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="mono text-[11px] uppercase tracking-[0.14em] text-accent">Canlı demo</h2>
          <span className="mono text-[11px] text-dim">tarayıcıda hesaplanır</span>
        </div>
        <Suspense fallback={<div className="h-64 animate-pulse rounded-lg border border-line bg-card" />}>
          <Demo />
        </Suspense>
      </section>

      <section className="mx-auto grid max-w-7xl gap-4 px-4 pb-10 md:px-6 lg:grid-cols-[1.5fr_1fr]">
        <div className="space-y-4">
          <Panel title="Sorun">
            <p className="p-4 text-[14px] leading-relaxed text-ink/90">{c.problem}</p>
          </Panel>
          <Panel title="Mimari ve hesap yöntemi">
            <ol className="space-y-2.5 p-4">
              {c.architecture.map((a, i) => (
                <li key={a} className="grid grid-cols-[1.75rem_1fr] gap-2 text-[13.5px] leading-relaxed text-ink/90">
                  <span className="mono tabular pt-px text-[11px] text-accent">{String(i + 1).padStart(2, '0')}</span>
                  <span>{a}</span>
                </li>
              ))}
            </ol>
          </Panel>
          <div className="grid gap-4 md:grid-cols-2">
            <Panel title="Araçlar">
              <div className="flex flex-wrap gap-1.5 p-4">
                {c.toolchain.map((t) => <span key={t} className="rounded border border-line bg-base px-2 py-1 text-[12px] text-ink/90">{t}</span>)}
              </div>
            </Panel>
            <Panel title="Teslim edilenler">
              <ul className="space-y-1.5 p-4">
                {c.deliverables.map((d) => (
                  <li key={d} className="flex gap-2 text-[13px] text-ink/90"><span className="mt-[7px] h-1.5 w-1.5 shrink-0 rounded-sm bg-ok" />{d}</li>
                ))}
              </ul>
            </Panel>
          </div>
        </div>

        <div className="space-y-4">
          <Panel title="Ölçütler">
            <div className="divide-y divide-line">
              {c.metrics.map((m) => (
                <div key={m.label} className="px-4 py-3">
                  <div className="text-[12px] text-mute">{m.label}</div>
                  <div className="mt-0.5 flex items-baseline justify-between gap-3">
                    <span className="mono tabular text-[16px] text-ink">{m.value}</span>
                    <span className={`mono shrink-0 rounded border px-1.5 py-px text-[10px] ${m.basis === 'Tasarım hedefi' ? 'border-[#D29922]/50 text-[#D29922]' : 'border-ok/40 text-ok'}`}>{m.basis}</span>
                  </div>
                </div>
              ))}
            </div>
            <p className="border-t border-line px-4 py-2.5 text-[11px] leading-relaxed text-dim">
              <span className="text-ok">Demo hesabı</span> ve <span className="text-ok">model ölçüsü</span> yukarıdaki demonun kodundan gelir; <span className="text-[#D29922]">tasarım hedefi</span> sahada ölçülecek hedef değerdir.
            </p>
          </Panel>
          <Panel title="Teknik özellikler">
            <dl className="divide-y divide-line">
              {c.specs.map(([k, v]) => (
                <div key={k} className="grid grid-cols-[minmax(0,0.9fr)_minmax(0,1.1fr)] gap-3 px-4 py-2 text-[12.5px]">
                  <dt className="text-mute">{k}</dt>
                  <dd className="mono m-0 text-right text-ink">{v}</dd>
                </div>
              ))}
            </dl>
          </Panel>
        </div>
      </section>

      <nav className="border-t border-line" aria-label="Vakalar arası">
        <div className="mx-auto grid max-w-7xl grid-cols-2 gap-4 px-4 py-6 md:px-6">
          <a href={`#${prev.id}`} onClick={(e) => { e.preventDefault(); go(prev.id) }} className="group rounded-lg border border-line bg-card p-4 hover:border-accent/70">
            <div className="mono flex items-center gap-1.5 text-[10px] uppercase tracking-[0.12em] text-dim"><ArrowLeft size={12} />Önceki · {prev.id}</div>
            <div className="mt-1.5 line-clamp-2 text-[13.5px] text-ink">{prev.title}</div>
          </a>
          <a href={`#${next.id}`} onClick={(e) => { e.preventDefault(); go(next.id) }} className="group rounded-lg border border-line bg-card p-4 text-right hover:border-accent/70">
            <div className="mono flex items-center justify-end gap-1.5 text-[10px] uppercase tracking-[0.12em] text-dim">Sonraki · {next.id}<ArrowRight size={12} /></div>
            <div className="mt-1.5 line-clamp-2 text-[13.5px] text-ink">{next.title}</div>
          </a>
        </div>
      </nav>
    </main>
  )
}
