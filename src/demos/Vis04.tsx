import { useEffect, useRef, useState } from 'react'
import { Download, Pause, Play } from 'lucide-react'
import { Panel, Slider, Stat, nf } from '../lib/ui'

// Döner tabla ve pres istasyonu: dört yuvalı Malta haçı tablayı 90° döndürür, tabla dururken krank-biyel presi iner.
// Malta haçı: merkez uzaklığı c = 100, krank yarıçapı a = c · sin(π/4) = 70,71. Kavrama |θ| ≤ 45° iken:
//   φ = atan(a·sinθ / (c − a·cosθ)),  ω₂/ω₁ = a(c·cosθ − a) / (c² − 2ac·cosθ + a²)
// Krank-biyel: x = r·cosθp + √(l² − r²·sin²θp), r = 40 (strok 80), l = 140, θp = θ + 180° (alt ölü nokta tabla dururken).

export const C = 100
export const A = C * Math.sin(Math.PI / 4)
export const R_KRANK = 40
export const L_BIYEL = 140
const D = Math.PI / 180

// θ: sürücü açısı [−π, π), 0 = pim merkezler çizgisinde
export function genevaPhi(th: number) {
  return Math.atan2(A * Math.sin(th), C - A * Math.cos(th))
}
export function genevaOran(th: number) {
  const c = Math.cos(th)
  return (A * (C * c - A)) / (C * C - 2 * A * C * c + A * A)
}
export const wrap = (a: number) => ((((a + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI

// Toplam sürücü açısından (rad) tabla konumu (derece, birikimli)
export function tabla(alfa: number) {
  const k = Math.floor((alfa + Math.PI) / (2 * Math.PI))
  const th = wrap(alfa)
  if (th < -Math.PI / 4) return { psi: k * 90, kavrama: false, th }
  if (th > Math.PI / 4) return { psi: k * 90 + 90, kavrama: false, th }
  return { psi: k * 90 + 45 + genevaPhi(th) / D, kavrama: true, th }
}

export function pres(th: number) {
  const tp = th + Math.PI
  return R_KRANK * Math.cos(tp) + Math.sqrt(L_BIYEL ** 2 - (R_KRANK * Math.sin(tp)) ** 2)
}

const pol = (r: number, a: number): [number, number] => [r * Math.cos(a), r * Math.sin(a)]

function Sahne({ alfa, id, kucuk = false }: { alfa: number; id: string; kucuk?: boolean }) {
  const { psi, kavrama, th } = tabla(alfa)
  const beta = (225 - psi) * D
  const rl = A - 12
  const pin = pol(A, th)
  const x = pres(th)
  const xMin = L_BIYEL - R_KRANK
  const iner = x - xMin // 0 … 80
  return (
    <svg viewBox="-95 -120 420 240" className="w-full" role="img" aria-label="Malta haçı ve pres mekanizması">
      <defs>
        <mask id={`teker-${id}`}>
          <circle cx={0} cy={0} r={A} fill="#fff" />
          {[0, 1, 2, 3].map((j) => {
            const s = beta + j * (Math.PI / 2)
            return (
              <g key={j}>
                <rect x={C - A - 6} y={-6} width={A + 20} height={12} fill="#000" transform={`rotate(${s / D})`} />
                <circle cx={pol(C, s + Math.PI / 4)[0]} cy={pol(C, s + Math.PI / 4)[1]} r={rl + 2} fill="#000" />
              </g>
            )
          })}
        </mask>
        <mask id={`kilit-${id}`}>
          <circle cx={0} cy={0} r={rl} fill="#fff" />
          <circle cx={pol(C, th)[0]} cy={pol(C, th)[1]} r={A + 2} fill="#000" />
        </mask>
      </defs>
      <g transform={`translate(${kucuk ? 0 : 0} 0) scale(1 -1)`}>
        {/* sürücü */}
        <circle cx={0} cy={0} r={rl} fill="#262626" mask={`url(#kilit-${id})`} />
        <line x1={0} y1={0} x2={pin[0]} y2={pin[1]} stroke="#9A9A9A" strokeWidth={8} strokeLinecap="round" />
        <circle cx={pin[0]} cy={pin[1]} r={5.5} fill={kavrama ? '#D29922' : '#9A9A9A'} />
        <circle cx={0} cy={0} r={4} fill="#0A0A0A" stroke="#9A9A9A" />
        {/* tabla tekeri */}
        <g transform={`translate(${C} 0)`}>
          <circle cx={0} cy={0} r={A} fill={kavrama ? '#C6F135' : '#14B8A6'} fillOpacity={0.35} mask={`url(#teker-${id})`} />
          <circle cx={0} cy={0} r={4} fill="#0A0A0A" stroke="#9A9A9A" />
          <circle cx={pol(A * 0.7, beta + Math.PI / 4)[0]} cy={pol(A * 0.7, beta + Math.PI / 4)[1]} r={4} fill="#F5F5F5" />
        </g>
      </g>
      {/* pres: kranka bağlı, sağda dikey kızak */}
      {!kucuk && (
        <g transform="translate(250 -110)">
          <rect x={-22} y={0} width={44} height={8} fill="#3A3A3A" />
          <rect x={-4} y={8} width={8} height={40 + iner * 0.9} fill="#9A9A9A" />
          <rect x={-18} y={48 + iner * 0.9} width={36} height={14} fill={iner > 72 ? '#F85149' : '#6B6B6B'} />
          <rect x={-30} y={140} width={60} height={6} fill="#3A3A3A" />
          <text x={0} y={162} textAnchor="middle" fill="#9A9A9A" fontSize={10} fontFamily="JetBrains Mono">x {nf(x, 1)}</text>
        </g>
      )}
    </svg>
  )
}

function Zaman({ alfa }: { alfa: number }) {
  const th0 = wrap(alfa)
  const W = 360, H = 90
  const n = 181
  const ptsT: string[] = [], ptsP: string[] = []
  for (let i = 0; i < n; i++) {
    const th = -Math.PI + (i / (n - 1)) * 2 * Math.PI
    const t = tabla(th)
    const xx = (i / (n - 1)) * W
    ptsT.push(`${xx},${H - (t.psi / 90) * (H - 10) - 5}`)
    ptsP.push(`${xx},${H - ((pres(th) - (L_BIYEL - R_KRANK)) / (2 * R_KRANK)) * (H - 10) - 5}`)
  }
  const cx = ((th0 + Math.PI) / (2 * Math.PI)) * W
  return (
    <svg viewBox={`0 0 ${W} ${H + 16}`} className="w-full" role="img" aria-label="Zaman diyagramı">
      <rect x={W * 0.375} y={0} width={W * 0.25} height={H} fill="#C6F135" fillOpacity={0.08} />
      <polyline points={ptsT.join(' ')} fill="none" stroke="#C6F135" strokeWidth={1.6} />
      <polyline points={ptsP.join(' ')} fill="none" stroke="#D29922" strokeWidth={1.6} />
      <line x1={cx} x2={cx} y1={0} y2={H} stroke="#F5F5F5" strokeWidth={1} />
      {['−180°', '−45°', '+45°', '+180°'].map((l, i) => (
        <text key={l} x={[0, W * 0.375, W * 0.625, W][i]} y={H + 12} textAnchor={i === 0 ? 'start' : i === 3 ? 'end' : 'middle'} fill="#6B6B6B" fontSize={9} fontFamily="JetBrains Mono">{l}</text>
      ))}
    </svg>
  )
}

export default function Vis04() {
  const [alfa, setAlfa] = useState(-Math.PI / 2)
  const [oyna, setOyna] = useState(true)
  const [rpm, setRpm] = useState(30)
  const son = useRef<number | null>(null)
  const ana = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!oyna) { son.current = null; return }
    let id = 0
    const adim = (t: number) => {
      if (son.current != null) {
        const dt = Math.min(0.1, (t - son.current) / 1000)
        setAlfa((a) => a + dt * rpm * (2 * Math.PI) / 60)
      }
      son.current = t
      id = requestAnimationFrame(adim)
    }
    id = requestAnimationFrame(adim)
    return () => cancelAnimationFrame(id)
  }, [oyna, rpm])

  const { psi, kavrama, th } = tabla(alfa)
  const oran = kavrama ? genevaOran(th) : 0
  const tur = 60 / rpm
  const indexSure = tur * 0.25
  let enIvme = 0
  for (let i = -450; i <= 450; i++) {
    const t1 = (i / 10) * D, h = 0.001
    const ac = Math.abs((genevaOran(t1 + h) - genevaOran(t1 - h)) / (2 * h))
    if (ac > enIvme) enIvme = ac
  }

  const indir = () => {
    const svg = ana.current?.querySelector('svg')
    if (!svg) return
    const txt = '<?xml version="1.0" encoding="UTF-8"?>\n' + new XMLSerializer().serializeToString(svg).replace('<svg', '<svg xmlns="http://www.w3.org/2000/svg" style="background:#0A0A0A"')
    const u = URL.createObjectURL(new Blob([txt], { type: 'image/svg+xml' }))
    const a = document.createElement('a')
    a.href = u
    a.download = `malta-haci-${Math.round(wrap(alfa) / D)}.svg`
    a.click()
    setTimeout(() => URL.revokeObjectURL(u), 1000)
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Tabla konumu" value={`${nf(((psi % 360) + 360) % 360, 1)}°`} tone={kavrama ? 'accent' : 'ok'} sub={kavrama ? 'dönüyor' : 'kilitli, pres çalışabilir'} />
        <Stat label="Hız oranı ω₂/ω₁" value={nf(oran, 3)} sub={`en çok ${nf(A / (C - A), 3)} (θ = 0)`} />
        <Stat label="Dönme / bekleme" value={`${nf(indexSure, 2)} / ${nf(tur - indexSure, 2)} sn`} sub={`%25 / %75 · ${rpm} d/dk`} />
        <Stat label="En yüksek açısal ivme oranı" value={nf(enIvme, 2)} sub="α₂ / ω₁² · sayısal türev" />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Panel
          title="Malta haçı ve pres"
          right={
            <div className="flex items-center gap-2">
              <button type="button" onClick={() => setOyna((o) => !o)} className="flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-on-accent" aria-label={oyna ? 'Durdur' : 'Oynat'}>
                {oyna ? <Pause size={13} /> : <Play size={13} />}{oyna ? 'Durdur' : 'Oynat'}
              </button>
              <button type="button" onClick={indir} className="flex items-center gap-1.5 rounded-md border border-line bg-base px-2.5 py-1 text-xs text-ink hover:border-accent"><Download size={13} />SVG</button>
            </div>
          }
        >
          <div className="p-4" ref={ana}>
            <Sahne alfa={alfa} id="ana" />
          </div>
        </Panel>

        <Panel title="Zaman diyagramı">
          <div className="space-y-4 p-4">
            <Zaman alfa={alfa} />
            <div className="mono flex gap-4 text-[11px] text-mute">
              <span className="flex items-center gap-1.5"><span className="inline-block h-0.5 w-4 bg-accent" />tabla 0–90°</span>
              <span className="flex items-center gap-1.5"><span className="inline-block h-0.5 w-4" style={{ background: '#D29922' }} />pres 0–80 mm</span>
            </div>
            <Slider label="Krank devri" unit="d/dk" value={rpm} min={5} max={120} step={5} onChange={setRpm} />
            <Slider label="Sürücü açısı θ" unit="°" value={Math.round(wrap(alfa) / D)} min={-180} max={179} onChange={(v) => { setOyna(false); setAlfa(v * D) }} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              φ = atan(a·sinθ / (c − a·cosθ))<br />
              c = {C} · a = {nf(A, 2)} · kavrama |θ| ≤ 45°<br />
              x = r·cosθp + √(l² − r²·sin²θp), r {R_KRANK}, l {L_BIYEL}
            </div>
          </div>
        </Panel>
      </div>

      <Panel title="Kare şeridi · 45° aralık">
        <div className="grid grid-cols-4 gap-2 p-4 md:grid-cols-8">
          {Array.from({ length: 8 }, (_, i) => -Math.PI + i * (Math.PI / 4)).map((a, i) => (
            <button
              key={i}
              type="button"
              onClick={() => { setOyna(false); setAlfa(a) }}
              className="rounded border border-line bg-base p-1 hover:border-accent"
              aria-label={`θ = ${Math.round(a / D)}°`}
            >
              <Sahne alfa={a} id={`k${i}`} kucuk />
              <div className="mono text-center text-[10px] text-mute">{Math.round(a / D)}°</div>
            </button>
          ))}
        </div>
      </Panel>
    </div>
  )
}
