import { useMemo, useState } from 'react'
import { Download } from 'lucide-react'
import { Panel, Seg, Slider, Stat, Table, nf } from '../lib/ui'

// Sac tava açınımı: 600 × 400 taban, 210 duvar, 20 dönüş flanşı, dört kenarda 90° büküm (dış ölçü).
// Büküm payı BA = π/180 · θ · (R + K·T), dış geri çekme OSSB = (R + T) · tan(θ/2), büküm düşümü BD = 2·OSSB − BA.
// Açınım = dış ölçüler toplamı − büküm sayısı · BD. Kısa duvarlar köşede T + 0,5 mm içeri alınır (kaynak aralığı).

export function bend(theta: number, R: number, K: number, T: number) {
  const BA = (Math.PI / 180) * theta * (R + K * T)
  const OSSB = (R + T) * Math.tan(((theta / 2) * Math.PI) / 180)
  return { BA, OSSB, BD: 2 * OSSB - BA }
}

export const TABAN = { x: 600, y: 400 }
export const DUVAR = 210
export const FLANS = 20
export const ARALIK = 0.5

type Pt = [number, number]
export interface Cizgi { kat: 'KESIM' | 'BUKUM_YUKARI' | 'BUKUM_ASAGI'; a: Pt; b: Pt }

export function acinim(BD: number, T: number) {
  const w0 = TABAN.x - BD, h0 = TABAN.y - BD // taban düz boyu
  const dv = DUVAR - BD, fl = FLANS - BD / 2
  const ic = T + ARALIK // kısa duvar köşe içeri alma
  const x0 = -w0 / 2, x1 = w0 / 2, y0 = -h0 / 2, y1 = h0 / 2
  // Kontur, flanş pahlarıyla birlikte
  const kont: Pt[] = [
    [x0 + fl, y1 + dv + fl], [x1 - fl, y1 + dv + fl], [x1, y1 + dv], [x1, y1],
    [x1 + dv, y1 - ic], [x1 + dv + fl, y1 - ic - fl], [x1 + dv + fl, y0 + ic + fl], [x1 + dv, y0 + ic], [x1, y0],
    [x1, y0 - dv], [x1 - fl, y0 - dv - fl], [x0 + fl, y0 - dv - fl], [x0, y0 - dv], [x0, y0],
    [x0 - dv, y0 + ic], [x0 - dv - fl, y0 + ic + fl], [x0 - dv - fl, y1 - ic - fl], [x0 - dv, y1 - ic], [x0, y1],
    [x0, y1 + dv],
  ]
  const L: Cizgi[] = []
  kont.forEach((p, i) => L.push({ kat: 'KESIM', a: p, b: kont[(i + 1) % kont.length] }))
  // Taban–duvar büküm hatları (yukarı), duvar–flanş büküm hatları (aşağı: dışa dönüş)
  L.push({ kat: 'BUKUM_YUKARI', a: [x0, y1], b: [x1, y1] }, { kat: 'BUKUM_YUKARI', a: [x0, y0], b: [x1, y0] })
  L.push({ kat: 'BUKUM_YUKARI', a: [x1, y1 - ic], b: [x1, y0 + ic] }, { kat: 'BUKUM_YUKARI', a: [x0, y1 - ic], b: [x0, y0 + ic] })
  L.push({ kat: 'BUKUM_ASAGI', a: [x0, y1 + dv], b: [x1, y1 + dv] }, { kat: 'BUKUM_ASAGI', a: [x0, y0 - dv], b: [x1, y0 - dv] })
  L.push({ kat: 'BUKUM_ASAGI', a: [x1 + dv, y1 - ic], b: [x1 + dv, y0 + ic] }, { kat: 'BUKUM_ASAGI', a: [x0 - dv, y1 - ic], b: [x0 - dv, y0 + ic] })
  const W = w0 + 2 * (dv + fl), H = h0 + 2 * (dv + fl)
  return { L, W, H, w0, h0, dv, fl, ic }
}

const KAT_RENK = { KESIM: '#F8FAFC', BUKUM_YUKARI: '#007CF0', BUKUM_ASAGI: '#F59E0B', GRAVUR: '#22C55E' }
const KAT_ACI = { KESIM: 7, BUKUM_YUKARI: 5, BUKUM_ASAGI: 2, GRAVUR: 3 }

export function dxf(L: Cizgi[], yazi: { t: string; x: number; y: number; h: number }[]) {
  const o: string[] = []
  const g = (c: number | string, v: number | string) => o.push(String(c), typeof v === 'number' ? v.toFixed(4) : v)
  g(0, 'SECTION'); g(2, 'TABLES'); g(0, 'TABLE'); g(2, 'LAYER'); o.push('70', '4')
  for (const [ad, renk] of Object.entries(KAT_ACI)) { g(0, 'LAYER'); g(2, ad); o.push('70', '0', '62', String(renk)); g(6, 'CONTINUOUS') }
  g(0, 'ENDTAB'); g(0, 'ENDSEC')
  g(0, 'SECTION'); g(2, 'ENTITIES')
  for (const l of L) { g(0, 'LINE'); g(8, l.kat); g(10, l.a[0]); g(20, l.a[1]); g(30, 0); g(11, l.b[0]); g(21, l.b[1]); g(31, 0) }
  for (const t of yazi) { g(0, 'TEXT'); g(8, 'GRAVUR'); g(10, t.x); g(20, t.y); g(30, 0); g(40, t.h); g(1, t.t) }
  g(0, 'ENDSEC'); g(0, 'EOF')
  return o.join('\r\n')
}

export default function Cad02() {
  const [T, setT] = useState<'1.5' | '2' | '3'>('2')
  const [R, setR] = useState(2)
  const [K, setK] = useState(0.42)
  const [teta, setTeta] = useState(90)
  const t = Number(T)

  const b90 = bend(90, R, K, t)
  const bTeta = bend(teta, R, K, t)
  const a = useMemo(() => acinim(b90.BD, t), [b90.BD, t])
  const flatX = TABAN.x + 2 * DUVAR + 2 * FLANS - 4 * b90.BD
  const flatY = TABAN.y + 2 * DUVAR + 2 * FLANS - 4 * b90.BD
  const hata = 4 * (bend(90, R, 0.33, t).BD - b90.BD)
  const V = 8 * t
  const kuvvet = (1.33 * 400 * TABAN.x * t * t) / V / 1000 // kN, Rm 400 MPa, en uzun büküm

  const pad = 40
  const vb = `${-a.W / 2 - pad} ${-a.H / 2 - pad} ${a.W + 2 * pad} ${a.H + 2 * pad}`
  const yazi = [{ t: `TAVA-600 T${nf(t, 1)} K${nf(K, 2)}`, x: -110, y: -8, h: 14 }, { t: `ACINIM ${flatX.toFixed(2)} x ${flatY.toFixed(2)}`, x: -130, y: -32, h: 10 }]

  const indir = () => {
    const blob = new Blob([dxf(a.L, yazi)], { type: 'application/dxf' })
    const u = URL.createObjectURL(blob)
    const el = document.createElement('a')
    el.href = u
    el.download = `tava-600-T${t}.dxf`
    el.click()
    setTimeout(() => URL.revokeObjectURL(u), 1000)
  }

  const sira = [
    ['1–2', 'Kısa kenar flanşları', '90° dışa', `${nf(TABAN.y - 2 * a.ic, 0)} mm`, 'Flanş önce: duvar kalkınca kalıba girmez'],
    ['3–4', 'Uzun kenar flanşları', '90° dışa', `${nf(TABAN.x, 0)} mm`, 'Aynı kalıp, tek ayar'],
    ['5–6', 'Kısa duvarlar', '90° yukarı', `${nf(TABAN.y - 2 * a.ic, 0)} mm`, 'Parmak durdurucu flanşa dayanır'],
    ['7–8', 'Uzun duvarlar', '90° yukarı', `${nf(TABAN.x, 0)} mm`, `Bölmeli üst bıçak, ${nf(kuvvet, 0)} kN`],
  ]

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Açınım" value={`${nf(flatX, 2)} × ${nf(flatY, 2)}`} tone="accent" sub="mm · 8 büküm" />
        <Stat label="Büküm düşümü" value={`${nf(b90.BD, 3)} mm`} sub={`BA ${nf(b90.BA, 3)} · OSSB ${nf(b90.OSSB, 3)}`} />
        <Stat label="K = 0,33 alınsaydı" value={`${nf(hata, 2)} mm`} tone={Math.abs(hata) > 0.5 ? 'alert' : 'ok'} sub="her eksende toplam sapma" />
        <Stat label="Abkant kuvveti" value={`${nf(kuvvet, 0)} kN`} sub={`V = ${nf(V, 0)} mm · Rm 400 MPa · ${TABAN.x} mm`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <Panel
          title="Açınım · DXF katmanları"
          right={<button type="button" onClick={indir} className="flex items-center gap-1.5 rounded-md border border-line bg-base px-2.5 py-1 text-xs text-ink hover:border-accent"><Download size={13} />DXF indir</button>}
        >
          <div className="p-4">
            <svg viewBox={vb} className="w-full" role="img" aria-label="Sac tava açınımı">
              <g transform="scale(1,-1)">
                <polygon points={a.L.filter((l) => l.kat === 'KESIM').map((l) => l.a.join(',')).join(' ')} fill="#111827" />
                {a.L.map((l, i) => (
                  <line key={i} x1={l.a[0]} y1={l.a[1]} x2={l.b[0]} y2={l.b[1]} stroke={KAT_RENK[l.kat]} strokeWidth={l.kat === 'KESIM' ? 2 : 1.6} strokeDasharray={l.kat === 'KESIM' ? undefined : '10 6'} vectorEffect="non-scaling-stroke" />
                ))}
              </g>
              <text x={0} y={8} textAnchor="middle" fill="#22C55E" fontSize={16} fontFamily="JetBrains Mono">{yazi[0].t}</text>
              <text x={0} y={30} textAnchor="middle" fill="#22C55E" fontSize={12} fontFamily="JetBrains Mono">{yazi[1].t}</text>
              <text x={0} y={-a.H / 2 - 12} textAnchor="middle" fill="#94A3B8" fontSize={18} fontFamily="JetBrains Mono">{nf(a.W, 2)}</text>
              <text x={a.W / 2 + 14} y={0} fill="#94A3B8" fontSize={18} fontFamily="JetBrains Mono" transform={`rotate(90 ${a.W / 2 + 14} 0)`} textAnchor="middle">{nf(a.H, 2)}</text>
            </svg>
            <div className="mono mt-3 flex flex-wrap gap-x-4 gap-y-1 text-[11px]">
              {(['KESIM', 'BUKUM_YUKARI', 'BUKUM_ASAGI', 'GRAVUR'] as const).map((k) => (
                <span key={k} className="flex items-center gap-1.5 text-mute"><span className="inline-block h-0.5 w-4" style={{ background: KAT_RENK[k] }} />{k}</span>
              ))}
            </div>
          </div>
        </Panel>

        <Panel title="Büküm hesabı" right={<Seg size="sm" value={T} onChange={setT} options={[{ v: '1.5', l: '1,5 mm' }, { v: '2', l: '2 mm' }, { v: '3', l: '3 mm' }]} />}>
          <div className="space-y-4 p-4">
            <Slider label="İç büküm yarıçapı R" unit="mm" value={R} min={1} max={6} step={0.5} onChange={setR} fmt={(v) => nf(v, 1)} />
            <Slider label="K faktörü" value={K} min={0.3} max={0.5} step={0.01} onChange={setK} fmt={(v) => nf(v, 2)} />
            <Slider label="Tek büküm açısı θ" unit="°" value={teta} min={30} max={150} step={5} onChange={setTeta} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              BA = π/180 · θ · (R + K·T)<br />
              OSSB = (R + T) · tan(θ/2)<br />
              BD = 2·OSSB − BA<br />
              θ = {teta}°: BA = <span className="text-ink">{nf(bTeta.BA, 3)}</span> · OSSB = <span className="text-ink">{nf(bTeta.OSSB, 3)}</span> · BD = <span className="text-accent">{nf(bTeta.BD, 3)} mm</span><br />
              X: 600 + 2·210 + 2·20 − 4·{nf(b90.BD, 3)} = <span className="text-accent">{nf(flatX, 2)}</span>
            </div>
            <p className="text-xs leading-relaxed text-dim">K faktörü tezgâhta deneme bükümüyle ölçülür. Kataloğun genel değeri alınırsa hata her bükümde birikir ve kutu köşede kapanmaz.</p>
          </div>
        </Panel>
      </div>

      <Panel title="Büküm sırası">
        <Table head={['Adım', 'Büküm', 'Yön', 'Boy', 'Not']} align={['l', 'l', 'l', 'r', 'l']} rows={sira} />
      </Panel>
    </div>
  )
}
