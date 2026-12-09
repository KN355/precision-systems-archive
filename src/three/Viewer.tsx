import { Bounds, Center, ContactShadows, OrbitControls, useBounds } from '@react-three/drei'
import { Canvas } from '@react-three/fiber'
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Box, Pause, Play, RotateCcw } from 'lucide-react'
import { Isiklar } from './Isiklar'
import { Model } from './Model'
import type { Parca } from './Model'

export interface ModelKaynak { url: string; konum?: [number, number, number]; grupPatlat?: [number, number, number] }
export interface BomSatir { no: number; ad: string; malzeme: string; adet: number }

interface Props {
  modeller: ModelKaynak[]
  bom?: BomSatir[]
  donus?: [number, number, number]
  kamera?: [number, number, number]
  baslik?: string
  ilkPatlat?: number
  yukseklik?: string
  /** Dışarıdan BOM numarası seçimi (ör. parça listesi tablosu). */
  seciliNo?: number | null
  onSeciliNo?: (no: number | null) => void
  liste?: boolean
  /** Kadraj payı: patlatılmış başlayan modellerde büyütülür. */
  kenar?: number
}

function Sifirla({ sayac }: { sayac: number }) {
  const api = useBounds()
  useEffect(() => { if (sayac) api.refresh().clip().fit() }, [sayac, api])
  return null
}

function useGorunur(ref: React.RefObject<HTMLElement | null>) {
  const [g, setG] = useState(false)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const io = new IntersectionObserver(([e]) => setG(e.isIntersecting), { rootMargin: '200px' })
    io.observe(el)
    return () => io.disconnect()
  }, [ref])
  return g
}

export default function Viewer({
  modeller, bom, donus, kamera = [0.32, 0.2, 0.42], baslik, ilkPatlat = 0, yukseklik = 'h-[440px] md:h-[560px]',
  seciliNo, onSeciliNo, liste = true, kenar = 1.2,
}: Props) {
  const kutu = useRef<HTMLDivElement>(null)
  const basis = useRef<{ x: number; y: number } | null>(null)
  const gorunur = useGorunur(kutu)
  const oran = useRef(ilkPatlat)
  const [patlat, setPatlat] = useState(ilkPatlat)
  const [doner, setDoner] = useState(true)
  const [sifir, setSifir] = useState(0)
  const [parcalar, setParcalar] = useState<Parca[]>([])
  const [icSecili, setIcSecili] = useState<number | null>(null)
  const [uzerNo, setUzerNo] = useState<number | null>(null)
  const secNo = seciliNo !== undefined ? seciliNo : icSecili
  const setSec = useCallback((n: number | null) => { if (onSeciliNo) onSeciliNo(n); else setIcSecili(n) }, [onSeciliNo])

  useEffect(() => { oran.current = patlat }, [patlat])
  const onHazir = useCallback((p: Parca[]) => setParcalar(p), [])
  const noIds = useMemo(() => {
    const m = new Map<number, string[]>()
    for (const p of parcalar) m.set(p.no, [...(m.get(p.no) ?? []), p.id])
    return m
  }, [parcalar])
  const idNo = useMemo(() => new Map(parcalar.map((p) => [p.id, p.no])), [parcalar])
  const secIds = secNo != null ? noIds.get(secNo) ?? null : null
  const uzerIds = uzerNo != null ? noIds.get(uzerNo) ?? null : null
  const secSatir = bom?.find((b) => b.no === secNo)

  return (
    <div className={`grid overflow-hidden rounded-2xl border border-line bg-surface ${liste && bom ? 'lg:grid-cols-[1fr_320px]' : ''}`}>
      <div ref={kutu} className={`relative ${yukseklik} touch-pan-y`} style={{ background: 'radial-gradient(120% 90% at 50% 0%, #1C1C1C 0%, #0F0F0F 55%, #0A0A0A 100%)' }}>
        <Canvas
          frameloop={gorunur ? 'always' : 'never'}
          dpr={[1, 1.75]}
          camera={{ position: kamera, fov: 30, near: 0.005, far: 20 }}
          gl={{ antialias: true, alpha: true }}
          onPointerDown={(e) => { basis.current = { x: e.clientX, y: e.clientY } }}
          onPointerMissed={(e) => {
            const b = basis.current
            if (!b || Math.hypot(e.clientX - b.x, e.clientY - b.y) < 5) setSec(null)
          }}
          role="img"
          aria-label={baslik ? `${baslik} · üç boyutlu model` : 'üç boyutlu model'}
        >
          <Isiklar />
          <Suspense fallback={null}>
            <Bounds fit clip observe margin={kenar}>
              <Sifirla sayac={sifir} />
              <Center top>
                <group rotation={donus}>
                  {modeller.map((m, i) => (
                    <Model
                      key={m.url}
                      url={m.url}
                      oran={oran}
                      konum={m.konum}
                      grupPatlat={m.grupPatlat}
                      secili={secIds}
                      uzerinde={uzerIds}
                      onUzerinde={i === 0 ? (id) => setUzerNo(id ? idNo.get(id) ?? null : null) : undefined}
                      onSec={i === 0 ? (id) => setSec(id ? idNo.get(id) ?? null : null) : undefined}
                      onHazir={i === 0 ? onHazir : undefined}
                    />
                  ))}
                </group>
              </Center>
            </Bounds>
            <ContactShadows position={[0, -0.0005, 0]} opacity={0.55} scale={1.2} blur={2.6} far={0.4} resolution={512} color="#000000" />
          </Suspense>
          <OrbitControls makeDefault enableDamping autoRotate={doner && secNo == null} autoRotateSpeed={0.55} minDistance={0.08} maxDistance={2.5} />
        </Canvas>

        {baslik && <div className="t-label pointer-events-none absolute top-4 left-4 flex items-center gap-2 text-mute"><Box size={13} className="text-accent" />{baslik}</div>}
        <div className="absolute top-3 right-3 flex gap-1.5">
          <button type="button" onClick={() => setDoner((d) => !d)} className="grid h-8 w-8 place-items-center rounded-full border border-line bg-base/70 text-mute backdrop-blur hover:text-ink" aria-label={doner ? 'Dönmeyi durdur' : 'Kendiliğinden döndür'}>
            {doner ? <Pause size={14} /> : <Play size={14} />}
          </button>
          <button type="button" onClick={() => { setSifir((s) => s + 1); setSec(null); setPatlat(ilkPatlat) }} className="grid h-8 w-8 place-items-center rounded-full border border-line bg-base/70 text-mute backdrop-blur hover:text-ink" aria-label="Görünümü sıfırla">
            <RotateCcw size={14} />
          </button>
        </div>
        {secSatir && (
          <div className="pointer-events-none absolute top-14 left-4 max-w-[70%] rounded-lg border border-line bg-base/80 px-3 py-2 backdrop-blur">
            <div className="mono text-[11px] text-accent">{String(secSatir.no).padStart(2, '0')} · {secSatir.adet} adet</div>
            <div className="text-[14px] text-ink">{secSatir.ad}</div>
            <div className="mono text-[11px] text-dim">{secSatir.malzeme}</div>
          </div>
        )}
        <div className="absolute inset-x-4 bottom-4 flex items-center gap-3 rounded-full border border-line bg-base/75 px-4 py-2 backdrop-blur">
          <span className="t-label text-mute">Patlat</span>
          <input type="range" min={0} max={1} step={0.01} value={patlat} onChange={(e) => setPatlat(Number(e.target.value))} className="flex-1" aria-label="Patlatma oranı" />
          <span className="mono tabular w-10 text-right text-[12px] text-ink">{Math.round(patlat * 100)}%</span>
        </div>
      </div>

      {liste && bom && (
        <div className="max-h-[560px] overflow-auto border-t border-line lg:border-t-0 lg:border-l">
          <div className="t-label sticky top-0 z-10 border-b border-line bg-surface px-4 py-3 text-mute">Parça listesi · {bom.length} kalem</div>
          <ul>
            {bom.map((b) => {
              const aktif = secNo === b.no
              return (
                <li key={b.no}>
                  <button
                    type="button"
                    onClick={() => setSec(aktif ? null : b.no)}
                    onMouseEnter={() => setUzerNo(b.no)}
                    onMouseLeave={() => setUzerNo(null)}
                    aria-pressed={aktif}
                    className={`grid w-full grid-cols-[2rem_1fr_auto] items-baseline gap-2 border-b border-line/60 px-4 py-2.5 text-left transition-colors ${aktif ? 'bg-accent/10' : 'hover:bg-raised'}`}
                  >
                    <span className={`mono text-[11px] ${aktif ? 'text-accent' : 'text-dim'}`}>{String(b.no).padStart(2, '0')}</span>
                    <span className="text-[13px] leading-snug text-ink">{b.ad}<span className="mono block text-[10.5px] text-dim">{b.malzeme}</span></span>
                    <span className="mono tabular text-[12px] text-mute">×{b.adet}</span>
                  </button>
                </li>
              )
            })}
          </ul>
        </div>
      )}
    </div>
  )
}
