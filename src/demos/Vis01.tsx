import { useEffect, useRef, useState } from 'react'
import { Panel, Seg, Stat, nf } from '../lib/ui'

// Kil (malzemesiz ışık denemesi) ile son render karşılaştırması. Işık önce kil üzerinde kurulur,
// malzeme sonra eklenir; böylece yansıma ve gölge hatası malzemeye karışmadan görülür.
// Histogram: parlaklık L = 0,2126 R + 0,7152 G + 0,0722 B (sRGB, 0–255). L ≥ 250 patlak, L ≤ 5 ezik sayılır.

export interface Hist { bins: number[]; patlak: number; ezik: number; ort: number; p5: number; p95: number }

export function histogram(data: Uint8ClampedArray): Hist {
  const bins = new Array(256).fill(0)
  let n = 0, top = 0
  for (let i = 0; i < data.length; i += 4) {
    const L = Math.round(0.2126 * data[i] + 0.7152 * data[i + 1] + 0.0722 * data[i + 2])
    bins[L]++
    top += L
    n++
  }
  const yuzde = (q: number) => {
    let c = 0
    for (let i = 0; i < 256; i++) { c += bins[i]; if (c >= q * n) return i }
    return 255
  }
  const patlak = bins.slice(250).reduce((a, b) => a + b, 0) / n
  const ezik = bins.slice(0, 6).reduce((a, b) => a + b, 0) / n
  return { bins, patlak, ezik, ort: top / n, p5: yuzde(0.05), p95: yuzde(0.95) }
}

// Aynı FreeCAD modeli, aynı kamera: kil (mat gri) ışık denemesi ve son malzemeli Cycles render'ı (hardware/blender).
const KAYNAK = { kil: 'render/reduktor-iki-kil-sm.webp', son: 'render/reduktor-iki-urun-sm.webp' }

function useHist(src: string) {
  const [h, setH] = useState<Hist | null>(null)
  useEffect(() => {
    let iptal = false
    const img = new Image()
    img.onload = () => {
      if (iptal) return
      const c = document.createElement('canvas')
      c.width = img.naturalWidth
      c.height = img.naturalHeight
      const ctx = c.getContext('2d', { willReadFrequently: true })
      if (!ctx) return
      ctx.drawImage(img, 0, 0)
      setH(histogram(ctx.getImageData(0, 0, c.width, c.height).data))
    }
    img.src = src
    return () => { iptal = true }
  }, [src])
  return h
}

function Grafik({ h, renk }: { h: Hist; renk: string }) {
  const max = Math.max(...h.bins.slice(6, 250))
  const d = h.bins.map((v, i) => `${i === 0 ? 'M' : 'L'}${i} ${100 - Math.min(100, (v / max) * 100)}`).join(' ')
  return (
    <svg viewBox="0 0 256 112" className="w-full" preserveAspectRatio="none" role="img" aria-label="Parlaklık histogramı">
      <rect x={0} y={0} width={6} height={100} fill="#F85149" fillOpacity={0.12} />
      <rect x={250} y={0} width={6} height={100} fill="#F85149" fillOpacity={0.12} />
      <path d={`${d} L255 100 L0 100 Z`} fill={renk} fillOpacity={0.25} stroke={renk} strokeWidth={1} vectorEffect="non-scaling-stroke" />
      <line x1={h.p5} x2={h.p5} y1={0} y2={100} stroke="#9A9A9A" strokeDasharray="2 2" vectorEffect="non-scaling-stroke" />
      <line x1={h.p95} x2={h.p95} y1={0} y2={100} stroke="#9A9A9A" strokeDasharray="2 2" vectorEffect="non-scaling-stroke" />
      <text x={2} y={110} fill="#6B6B6B" fontSize={8} fontFamily="JetBrains Mono">0</text>
      <text x={254} y={110} textAnchor="end" fill="#6B6B6B" fontSize={8} fontFamily="JetBrains Mono">255</text>
    </svg>
  )
}

export default function Vis01() {
  const [x, setX] = useState(50)
  const [hangi, setHangi] = useState<'son' | 'kil'>('son')
  const kutu = useRef<HTMLDivElement>(null)
  const surukle = useRef(false)
  const hKil = useHist(KAYNAK.kil)
  const hSon = useHist(KAYNAK.son)
  const h = hangi === 'son' ? hSon : hKil

  const konum = (clientX: number) => {
    const r = kutu.current?.getBoundingClientRect()
    if (!r) return
    setX(Math.max(0, Math.min(100, ((clientX - r.left) / r.width) * 100)))
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Patlak beyaz" value={h ? `%${nf(h.patlak * 100, 2)}` : '…'} tone={h && h.patlak > 0.005 ? 'alert' : 'ok'} sub="L ≥ 250 · sınır %0,5" />
        <Stat label="Ezik siyah" value={h ? `%${nf(h.ezik * 100, 2)}` : '…'} tone={h && h.ezik > 0.01 ? 'alert' : 'ok'} sub="L ≤ 5 · sınır %1" />
        <Stat label="Ortalama parlaklık" value={h ? nf(h.ort, 0) : '…'} sub="0–255" />
        <Stat label="Ton aralığı" value={h ? `${h.p5} – ${h.p95}` : '…'} tone="accent" sub="%5 – %95 dilim" />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Panel title="Kil ışık denemesi · son render">
          <div className="p-4">
            <div
              ref={kutu}
              className="relative aspect-[16/10] cursor-ew-resize touch-none select-none overflow-hidden rounded-md border border-line"
              onPointerDown={(e) => { surukle.current = true; e.currentTarget.setPointerCapture(e.pointerId); konum(e.clientX) }}
              onPointerMove={(e) => surukle.current && konum(e.clientX)}
              onPointerUp={() => { surukle.current = false }}
              role="slider"
              aria-label="Karşılaştırma çizgisi"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(x)}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'ArrowLeft') setX((v) => Math.max(0, v - 2))
                if (e.key === 'ArrowRight') setX((v) => Math.min(100, v + 2))
              }}
            >
              <img src="render/reduktor-iki-urun.webp" alt="Son render" className="absolute inset-0 h-full w-full object-cover" draggable={false} />
              <img src="render/reduktor-iki-kil.webp" alt="Kil ışık denemesi" className="absolute inset-0 h-full w-full object-cover" style={{ clipPath: `inset(0 ${100 - x}% 0 0)` }} draggable={false} />
              <div className="absolute inset-y-0 w-px bg-white/80" style={{ left: `${x}%` }}>
                <div className="absolute top-1/2 left-1/2 flex h-8 w-8 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-white/70 bg-base/80 text-[11px] text-ink">⇔</div>
              </div>
              <span className="mono absolute top-2 left-2 rounded bg-base/80 px-1.5 py-0.5 text-[10px] text-mute">KİL</span>
              <span className="mono absolute top-2 right-2 rounded bg-base/80 px-1.5 py-0.5 text-[10px] text-mute">SON</span>
            </div>
          </div>
        </Panel>

        <Panel title="Parlaklık histogramı" right={<Seg size="sm" value={hangi} onChange={setHangi} options={[{ v: 'son', l: 'Son' }, { v: 'kil', l: 'Kil' }]} />}>
          <div className="space-y-4 p-4">
            {h ? <Grafik h={h} renk={hangi === 'son' ? '#C6F135' : '#9A9A9A'} /> : <div className="h-28 animate-pulse rounded bg-line" />}
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              L = 0,2126 R + 0,7152 G + 0,0722 B<br />
              Kırmızı şeritler: patlak (≥ 250) ve ezik (≤ 5) bölge<br />
              Kesik çizgiler: %5 ve %95 dilimleri
            </div>
            <p className="text-xs leading-relaxed text-dim">Ölçüm tarayıcıda, görselin küçük sürümü üzerinden yapılır. Sınırı aşan render sunulmaz; ışık kil üzerinde yeniden kurulur.</p>
          </div>
        </Panel>
      </div>
    </div>
  )
}
