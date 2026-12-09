import { useEffect, useMemo, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'
import { Panel, Slider, Stat, Table, nf } from '../lib/ui'

// Hidrolik blok: 160 × 120 × 80 mm alüminyum gövde. Galeriler Ø10, x ekseni boyunca yandan delinir (x = 0 → 150).
// Port delikleri Ø6, üst yüzden (z = 80) aşağı doğru kendi galerisine iner. Et kalınlığı denetimi:
// birbirine bağlı olmayan her delik çifti için eksen doğruları arası en kısa mesafe − iki yarıçap.
// 250 bar için en az 4 mm et kalınlığı istenir; yüzeye olan mesafe de aynı ölçütle denetlenir.

export type V3 = [number, number, number]
export interface Hole { id: string; dev: Devre; d: number; a: V3; b: V3; bag?: string }
export type Devre = 'P' | 'T' | 'A' | 'B'

export const BLOK: V3 = [160, 120, 80]
export const MIN_ET = 4

const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const add = (a: V3, b: V3, s: number): V3 => [a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s]
const cl = (v: number) => Math.max(0, Math.min(1, v))

// İki doğru parçası arası en kısa mesafe ve en yakın noktalar
export function segDist(p1: V3, q1: V3, p2: V3, q2: V3) {
  const d1 = sub(q1, p1), d2 = sub(q2, p2), r = sub(p1, p2)
  const a = dot(d1, d1), e = dot(d2, d2), f = dot(d2, r)
  let s: number, t: number
  if (a < 1e-12 && e < 1e-12) { s = 0; t = 0 }
  else if (a < 1e-12) { s = 0; t = cl(f / e) }
  else {
    const c = dot(d1, r)
    if (e < 1e-12) { t = 0; s = cl(-c / a) }
    else {
      const b = dot(d1, d2), den = a * e - b * b
      s = den > 1e-12 ? cl((b * f - c * e) / den) : 0
      t = (b * s + f) / e
      if (t < 0) { t = 0; s = cl(-c / a) } else if (t > 1) { t = 1; s = cl((b - c) / a) }
    }
  }
  const c1 = add(p1, d1, s), c2 = add(p2, d2, t)
  const dd = sub(c1, c2)
  return { d: Math.sqrt(dot(dd, dd)), c1, c2 }
}

export function holes(ay: number): Hole[] {
  const gal = (dev: Devre, y: number, z: number): Hole => ({ id: `G-${dev}`, dev, d: 10, a: [0, y, z], b: [150, y, z] })
  const port = (id: string, dev: Devre, x: number, y: number, z: number): Hole => ({ id, dev, d: 6, a: [x, y, 80], b: [x, y, z], bag: `G-${dev}` })
  return [
    gal('P', 30, 20), gal('T', 90, 20), gal('A', ay, 55), gal('B', 74, 55),
    port('P1', 'P', 30, 30, 20), port('P2', 'P', 100, 30, 20),
    port('T1', 'T', 30, 90, 20), port('T2', 'T', 100, 90, 20),
    port('A1', 'A', 60, ay, 55), port('A2', 'A', 130, ay, 55),
    port('B1', 'B', 60, 74, 55), port('B2', 'B', 130, 74, 55),
  ]
}

export interface Et { a: string; b: string; et: number; c1: V3; c2: V3 }
export function minWall(hs: Hole[]) {
  const cifts: Et[] = []
  for (let i = 0; i < hs.length; i++) for (let j = i + 1; j < hs.length; j++) {
    const h = hs[i], k = hs[j]
    if (h.bag === k.id || k.bag === h.id || (h.dev === k.dev && h.bag && k.bag)) continue
    const r = segDist(h.a, h.b, k.a, k.b)
    cifts.push({ a: h.id, b: k.id, et: r.d - h.d / 2 - k.d / 2, c1: r.c1, c2: r.c2 })
  }
  // Yüzey mesafeleri: galeri yan ve alt yüzler, uç (x = 160); port yan yüzler
  const yuz: { id: string; et: number }[] = hs.map((h) => {
    const r = h.d / 2
    const xs = [h.a[0], h.b[0]], ys = [h.a[1], h.b[1]], zs = [h.a[2], h.b[2]]
    const m = [Math.min(...ys) - r, BLOK[1] - Math.max(...ys) - r, Math.min(...zs) - r, BLOK[0] - Math.max(...xs)]
    if (h.d === 6) m.push(Math.min(...xs) - r)
    return { id: h.id, et: Math.min(...m) }
  })
  cifts.sort((x, y) => x.et - y.et)
  return { cifts, yuz, enAz: Math.min(cifts[0]?.et ?? Infinity, ...yuz.map((y) => y.et)) }
}

const RENK: Record<Devre, string> = { P: '#FF6347', T: '#3B82F6', A: '#F59E0B', B: '#14B8A6' }
const AD: Record<Devre, string> = { P: 'Basınç', T: 'Tank', A: 'A hattı', B: 'B hattı' }

// Blok koordinatı (x, y, z yukarı) → three (x, z yukarı, y derinlik), merkezlenmiş
const toW = (p: V3) => new THREE.Vector3(p[0] - 80, p[2] - 40, p[1] - 60)

export default function Cad01() {
  const [ay, setAy] = useState(50)
  const [gor, setGor] = useState<Record<Devre, boolean>>({ P: true, T: true, A: true, B: true })
  const hs = useMemo(() => holes(ay), [ay])
  const sonuc = useMemo(() => minWall(hs), [hs])
  const kritik = sonuc.cifts[0]
  const carp = sonuc.cifts.filter((c) => c.et < MIN_ET)

  const host = useRef<HTMLDivElement>(null)
  const sahne = useRef<{ scene: THREE.Scene; grup: THREE.Group } | null>(null)

  useEffect(() => {
    const el = host.current!
    const scene = new THREE.Scene()
    const cam = new THREE.PerspectiveCamera(35, 1, 1, 2000)
    cam.position.set(210, 170, 260)
    const ren = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    ren.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    el.appendChild(ren.domElement)
    const ctl = new OrbitControls(cam, ren.domElement)
    ctl.enableDamping = true
    ctl.target.set(0, 0, 0)

    scene.add(new THREE.AmbientLight(0xffffff, 0.7))
    const dl = new THREE.DirectionalLight(0xffffff, 1.4)
    dl.position.set(150, 260, 180)
    scene.add(dl)

    const kutuG = new THREE.BoxGeometry(BLOK[0], BLOK[2], BLOK[1])
    const kutu = new THREE.Mesh(kutuG, new THREE.MeshStandardMaterial({ color: 0x94a3b8, transparent: true, opacity: 0.08, depthWrite: false, metalness: 0.3, roughness: 0.5 }))
    const kenar = new THREE.LineSegments(new THREE.EdgesGeometry(kutuG), new THREE.LineBasicMaterial({ color: 0x64748b }))
    scene.add(kutu, kenar)
    const grid = new THREE.GridHelper(320, 16, 0x1f2937, 0x1f2937)
    grid.position.y = -40.5
    scene.add(grid)

    const grup = new THREE.Group()
    scene.add(grup)
    sahne.current = { scene, grup }

    const boyut = () => {
      const w = el.clientWidth, h = el.clientHeight
      ren.setSize(w, h, false)
      ren.domElement.style.width = '100%'
      ren.domElement.style.height = '100%'
      cam.aspect = w / Math.max(h, 1)
      cam.updateProjectionMatrix()
    }
    const ro = new ResizeObserver(boyut)
    ro.observe(el)
    boyut()

    let raf = 0
    const dongu = () => { ctl.update(); ren.render(scene, cam); raf = requestAnimationFrame(dongu) }
    dongu()

    return () => {
      cancelAnimationFrame(raf)
      ro.disconnect()
      ctl.dispose()
      scene.traverse((o) => {
        const m = o as THREE.Mesh
        m.geometry?.dispose()
        const mat = m.material as THREE.Material | THREE.Material[] | undefined
        if (Array.isArray(mat)) mat.forEach((x) => x.dispose()); else mat?.dispose()
      })
      ren.dispose()
      el.removeChild(ren.domElement)
      sahne.current = null
    }
  }, [])

  useEffect(() => {
    const s = sahne.current
    if (!s) return
    const { grup } = s
    grup.children.slice().forEach((c) => {
      grup.remove(c)
      const m = c as THREE.Mesh
      m.geometry?.dispose()
      ;(m.material as THREE.Material)?.dispose()
    })
    for (const h of hs) {
      if (!gor[h.dev]) continue
      const a = toW(h.a), b = toW(h.b)
      const len = a.distanceTo(b)
      const g = new THREE.CylinderGeometry(h.d / 2, h.d / 2, len, 28)
      const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: RENK[h.dev], metalness: 0.2, roughness: 0.45, transparent: true, opacity: 0.9 }))
      m.position.copy(a.clone().add(b).multiplyScalar(0.5))
      m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize())
      grup.add(m)
    }
    for (const c of carp) {
      const mid = toW(c.c1).add(toW(c.c2)).multiplyScalar(0.5)
      const sp = new THREE.Mesh(new THREE.SphereGeometry(4.5, 20, 14), new THREE.MeshBasicMaterial({ color: 0xff6347, transparent: true, opacity: 0.55 }))
      sp.position.copy(mid)
      grup.add(sp)
    }
  }, [hs, gor, carp])

  const tablo = hs.map((h) => [
    <span key="id" className="mono" style={{ color: RENK[h.dev] }}>{h.id}</span>,
    AD[h.dev],
    `Ø${h.d}`,
    `${nf(h.a[0])}, ${nf(h.a[1])}, ${nf(h.a[2])}`,
    `${nf(Math.hypot(...sub(h.b, h.a)))} mm`,
    h.bag ?? (h.d === 10 ? 'yan yüz, tapa M14' : '—'),
  ])

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Blok" value="160 × 120 × 80" sub="EN AW-6082 T6 · mm" />
        <Stat label="Delik" value={String(hs.length)} sub="4 galeri Ø10 · 8 port Ø6" />
        <Stat label="En ince et" value={`${nf(sonuc.enAz, 1)} mm`} tone={sonuc.enAz < 0 ? 'alert' : sonuc.enAz < MIN_ET ? 'alert' : 'ok'} sub={kritik ? `${kritik.a} ↔ ${kritik.b}` : ''} />
        <Stat label="Çakışma / ince et" value={String(carp.length)} tone={carp.length ? 'alert' : 'ok'} sub={`sınır ${MIN_ET} mm · 250 bar`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.3fr_1fr]">
        <Panel
          title="Delik ağı · röntgen görünümü"
          right={
            <div className="flex gap-1">
              {(['P', 'T', 'A', 'B'] as Devre[]).map((d) => (
                <button key={d} type="button" onClick={() => setGor((g) => ({ ...g, [d]: !g[d] }))}
                  className={`mono rounded border px-2 py-0.5 text-[11px] ${gor[d] ? 'border-line2 text-ink' : 'border-line text-dim line-through'}`}
                  style={gor[d] ? { boxShadow: `inset 0 -2px 0 ${RENK[d]}` } : undefined}>{d}</button>
              ))}
            </div>
          }
        >
          <div ref={host} className="h-[360px] w-full cursor-grab active:cursor-grabbing" role="img" aria-label="Hidrolik blok delik ağının üç boyutlu görünümü" />
          <p className="border-t border-line px-4 py-3 text-xs leading-relaxed text-dim">Sürükleyerek döndür, tekerlekle yakınlaştır. Kırmızı küre, sınırın altına düşen en yakın noktayı gösterir.</p>
        </Panel>

        <Panel title="Et kalınlığı denetimi">
          <div className="space-y-4 p-4">
            <Slider label="A galerisi konumu (y)" unit="mm" value={ay} min={36} max={60} onChange={setAy} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              et = min |L₁(s) − L₂(t)| − r₁ − r₂<br />
              {kritik && <>En yakın çift: <span className="text-ink">{kritik.a}</span> ↔ <span className="text-ink">{kritik.b}</span> = <span className={kritik.et < MIN_ET ? 'text-alert' : 'text-accent'}>{nf(kritik.et, 2)} mm</span></>}
            </div>
            <div className="space-y-1.5">
              {sonuc.cifts.slice(0, 5).map((c) => (
                <div key={c.a + c.b} className="grid grid-cols-[1fr_1fr_64px] items-center gap-2">
                  <span className="mono text-[11px] text-mute">{c.a} ↔ {c.b}</span>
                  <div className="h-2 overflow-hidden rounded-sm bg-base">
                    <div className="h-full rounded-sm" style={{ width: `${Math.max(2, Math.min(100, (c.et / 20) * 100))}%`, background: c.et < 0 ? '#FF6347' : c.et < MIN_ET ? '#F59E0B' : '#22C55E' }} />
                  </div>
                  <span className={`mono tabular text-right text-xs ${c.et < MIN_ET ? 'text-alert' : 'text-ink'}`}>{nf(c.et, 1)} mm</span>
                </div>
              ))}
            </div>
            <p className="text-xs leading-relaxed text-dim">A galerisini P portlarına yaklaştır: y = 36 mm'de galeri, P portlarının içinden geçer. Denetim, tasarım kâğıda dökülmeden bu durumu yakalar.</p>
          </div>
        </Panel>
      </div>

      <Panel title="Delik tablosu">
        <Table head={['Delik', 'Devre', 'Çap', 'Başlangıç (x, y, z)', 'Boy', 'Bağlantı']} align={['l', 'l', 'r', 'r', 'r', 'l']} rows={tablo} />
      </Panel>
    </div>
  )
}
