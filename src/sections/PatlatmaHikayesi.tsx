import { Html } from '@react-three/drei'
import { Canvas, createPortal, useFrame, useThree } from '@react-three/fiber'
import { motion, useMotionValueEvent, useScroll, useTransform } from 'motion/react'
import type { MotionValue } from 'motion/react'
import { Fragment, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { Isiklar } from '../three/Isiklar'
import { Model } from '../three/Model'
import type { Parca } from '../three/Model'
import veri from '../data/donanim.json'

// Kaydırmayla ilerleyen patlatma (yapışkan sahne). 0-0,08 bekle · 0,08-0,70 ayrıl · 0,70-0,86 tut · 0,86-1 birleş.
const smooth = (x: number) => { const t = Math.min(1, Math.max(0, x)); return t * t * t * (t * (t * 6 - 15) + 10) }
export const asama = (v: number) => (v < 0.08 ? 0 : v < 0.7 ? smooth((v - 0.08) / 0.62) : v < 0.86 ? 1 : 1 - smooth((v - 0.86) / 0.14))

const ETIKET: Record<string, string> = {
  'cikis-govde': 'Çıkış gövdesi · □90 flanş, Ø70 h7',
  'halka-govde': 'Halka dişli z72',
  'gezegen-1': 'Gezegen dişli z27 × 3',
  'giris-mili': 'Güneş dişli z18 · giriş Ø14',
  'tasiyici': 'Taşıyıcı · çıkış Ø22 k6',
  'rulman-cikis-1': 'Rulman 6005 × 2',
  'arka-kapak': 'Arka kapak',
}
const ADIMLAR = [
  'Tek kademe planet redüktör. FreeCAD betiğiyle gerçek ölçülerde modellendi.',
  'Arka kapak ve altı M3 cıvata çözülür; giriş mili Ø14 ile güneş dişli z18 tek parça.',
  'Halka dişli z72 gövdeyle bir: i = 1 + 72/18 = 5.',
  'Üç gezegen z27, Ø8 pimlerle taşıyıcıya bağlı; montaj koşulu (18 + 72) / 3 = 30.',
  'Taşıyıcı çıkış miline dönüşür: Ø22 k6 × 36, DIN 6885 kama.',
  'Çıkış gövdesi iki 6005 rulman taşır; □90 flanş, Ø70 h7 pilot, 4 × M8 Ø100.',
]

function Sahne({ ilerleme, genis }: { ilerleme: MotionValue<number>; genis: boolean }) {
  const oran = useRef(0)
  const [parcalar, setParcalar] = useState<Parca[]>([])
  const etiketler = useRef<(HTMLDivElement | null)[]>([])
  const grup = useRef<THREE.Group>(null)
  const { camera, size } = useThree()
  const onHazir = useCallback((p: Parca[]) => setParcalar(p), [])
  const secilen = useMemo(() => parcalar.filter((p) => ETIKET[p.id]), [parcalar])

  useFrame(() => {
    const v = ilerleme.get()
    const e = asama(v)
    oran.current = e
    // kamera patlarken geri çekilir ve 3/4 açıya döner
    // dar (dikey) ekranlarda model kadraja sığsın diye kamera uzaklaşır
    const asp = size.width / Math.max(1, size.height)
    const yaricap = (0.42 + 0.34 * e) * Math.min(2.4, Math.max(1, 1.35 / asp))
    const aci = -0.35 - 0.75 * Math.min(1, v / 0.7)
    // başlık görünürken model kadrajın alt yarısında durur, sonra merkeze gelir
    const bas = 1 - smooth(v / 0.09)
    camera.position.set(Math.sin(aci) * yaricap, 0.12 + 0.06 * e + 0.05 * bas, Math.cos(aci) * yaricap)
    camera.lookAt(0, 0.05 * bas, 0)
    secilen.forEach((_p, i) => {
      const el = etiketler.current[i]
      if (el) el.style.opacity = String(smooth((e - 0.45) / 0.15))
    })
  })

  return (
    <>
      <Isiklar />
      <group ref={grup} rotation={[0, 0, -Math.PI / 2]} position={[0.03, 0, 0]}>
        <group position={[0, -0.064, 0]}>
          <Model url="./models/reduktor-tek.glb" oran={oran} onHazir={onHazir} hiz={14} />
        </group>
      </group>
      {genis && secilen.map((p, i) => <Fragment key={p.id}>{createPortal(
        <Html center zIndexRange={[20, 0]} style={{ pointerEvents: 'none' }}>
          <div ref={(el) => { etiketler.current[i] = el }} style={{ opacity: 0 }} className="whitespace-nowrap rounded-full border border-line bg-base/85 px-3 py-1 text-[12px] text-ink backdrop-blur">
            <span className="mono mr-1.5 text-accent">{String(p.no).padStart(2, '0')}</span>{ETIKET[p.id]}
          </div>
        </Html>,
        p.obj,
      )}</Fragment>)}
    </>
  )
}

export default function PatlatmaHikayesi() {
  const ref = useRef<HTMLDivElement>(null)
  const { scrollYProgress } = useScroll({ target: ref, offset: ['start start', 'end end'] })
  const [genis, setGenis] = useState(() => typeof window !== 'undefined' && window.innerWidth >= 900)
  const [adim, setAdim] = useState(0)
  const [gorunur, setGorunur] = useState(false)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const io = new IntersectionObserver(([e]) => setGorunur(e.isIntersecting))
    io.observe(el)
    return () => io.disconnect()
  }, [])
  const [azHareket] = useState(() => typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches)
  useEffect(() => {
    const f = () => setGenis(window.innerWidth >= 900)
    window.addEventListener('resize', f)
    return () => window.removeEventListener('resize', f)
  }, [])
  useMotionValueEvent(scrollYProgress, 'change', (v) => {
    const i = Math.min(ADIMLAR.length - 1, Math.max(0, Math.floor(((v - 0.04) / 0.8) * ADIMLAR.length)))
    setAdim(i)
  })
  const baslikOp = useTransform(scrollYProgress, (v) => (v <= 0.03 ? 1 : Math.max(0, 1 - (v - 0.03) / 0.06)))
  const baslikY = useTransform(scrollYProgress, [0, 0.09], [0, -40])
  const cubuk = useTransform(scrollYProgress, [0.08, 0.86], [0, 1])
  const cikis = useTransform(scrollYProgress, (v) => Math.max(0, Math.min(1, (v - 0.9) / 0.06)))
  const t = veri.reduktorTek

  if (azHareket) {
    return (
      <section className="container-wide py-24">
        <img src="./render/reduktor-tek-patlatilmis.webp" alt="Tek kademe planet redüktörün patlatılmış görünümü" className="w-full rounded-2xl border border-line" />
        <ol className="mt-6 grid gap-2 md:grid-cols-2">{ADIMLAR.map((a, i) => <li key={a} className="text-[15px] text-mute"><span className="mono mr-2 text-accent">{i + 1}</span>{a}</li>)}</ol>
      </section>
    )
  }

  return (
    <section ref={ref} className="relative h-[480vh] md:h-[720vh]" aria-label="Planet redüktör, kaydırarak patlatılmış görünüm">
      <div className="sticky top-0 h-[100svh] overflow-hidden">
        <Canvas frameloop={gorunur ? 'always' : 'never'} dpr={[1, 1.5]} camera={{ fov: 30, near: 0.005, far: 20, position: [0, 0.12, 0.42] }} gl={{ antialias: true, alpha: true }}>
          <Suspense fallback={null}><Sahne ilerleme={scrollYProgress} genis={genis} /></Suspense>
        </Canvas>
        <motion.div style={{ opacity: baslikOp, y: baslikY }} className="pointer-events-none absolute inset-x-0 top-[12svh] text-center">
          <div className="t-label text-accent">İçine bakın</div>
          <h2 className="t-display mx-auto mt-3 max-w-[14ch]">Her parça, gerçek ölçüsünde.</h2>
          <p className="t-lead mx-auto mt-4 max-w-xl text-mute">Aşağı kaydırın: redüktör {t.parca.length} parçasına ayrılır.</p>
        </motion.div>
        <div className="pointer-events-none absolute inset-x-0 bottom-0 pb-8">
          <div className="container-wide">
            <p key={adim} className="fade-in mx-auto max-w-2xl text-center text-[15px] leading-relaxed text-ink md:text-[17px]">
              <span className="mono mr-2 text-accent">{String(adim + 1).padStart(2, '0')}</span>{ADIMLAR[adim]}
            </p>
            <div className="mx-auto mt-5 h-px max-w-md bg-line">
              <motion.div style={{ scaleX: cubuk }} className="h-px origin-left bg-accent" />
            </div>
          </div>
        </div>
        <motion.div style={{ opacity: cikis }} className="pointer-events-none absolute inset-x-0 top-[14svh] text-center">
          <div className="t-headline">i = {String(t.oran).replace('.', ',')} · {String(t.kutle_kg).replace('.', ',')} kg</div>
          <p className="t-lead mt-3 text-mute">Toplam boy {String(t.uzunluk_mm).replace('.0', '')} mm · girişim denetimi temiz</p>
        </motion.div>
      </div>
    </section>
  )
}
