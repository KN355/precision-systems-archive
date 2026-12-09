import { useState } from 'react'
import { Panel, Slider, Stat, nf } from '../lib/ui'

// 6 katmanlı denetleyici kartı: katman görüntüleyici + simetrik dizilim + diferansiyel empedans.
// Mikroşerit (IPC-2141): Z0 = 87 / √(εr + 1,41) · ln(5,98·h / (0,8·w + t))
// Kuplajlı çift: Zdiff = 2·Z0·(1 − 0,48·e^(−0,96·s/h)). Geçerlilik: 0,1 < w/h < 2,0.

export function z0Micro(er: number, h: number, w: number, t: number) {
  return (87 / Math.sqrt(er + 1.41)) * Math.log((5.98 * h) / (0.8 * w + t))
}
export function zDiff(er: number, h: number, w: number, s: number, t: number) {
  return 2 * z0Micro(er, h, w, t) * (1 - 0.48 * Math.exp((-0.96 * s) / h))
}

// Dizilim (mm): bakır dış 0,045 (1 oz + kaplama), iç 0,035; toplam 1,6 mm
export const STACK = [
  { ad: 'Lehim maskesi', k: 0.02, tip: 'mask' },
  { ad: 'L1 Sinyal', k: 0.045, tip: 'cu' },
  { ad: 'Prepreg 2116', k: 0.12, tip: 'pp' },
  { ad: 'L2 GND', k: 0.035, tip: 'cu' },
  { ad: 'Çekirdek', k: 0.36, tip: 'core' },
  { ad: 'L3 Sinyal', k: 0.035, tip: 'cu' },
  { ad: 'Prepreg 7628×2', k: 0.37, tip: 'pp' },
  { ad: 'L4 Güç', k: 0.035, tip: 'cu' },
  { ad: 'Çekirdek', k: 0.36, tip: 'core' },
  { ad: 'L5 GND', k: 0.035, tip: 'cu' },
  { ad: 'Prepreg 2116', k: 0.12, tip: 'pp' },
  { ad: 'L6 Sinyal', k: 0.045, tip: 'cu' },
  { ad: 'Lehim maskesi', k: 0.02, tip: 'mask' },
] as const

type L = 'L1' | 'L2' | 'L3' | 'L4' | 'L5' | 'L6'
const KATMAN: { k: L; ad: string; renk: string }[] = [
  { k: 'L1', ad: 'Üst sinyal', renk: '#C08040' },
  { k: 'L2', ad: 'GND düzlemi', renk: '#58A6FF' },
  { k: 'L3', ad: 'İç sinyal', renk: '#14B8A6' },
  { k: 'L4', ad: 'Güç düzlemleri', renk: '#D29922' },
  { k: 'L5', ad: 'GND düzlemi', renk: '#6366F1' },
  { k: 'L6', ad: 'Alt sinyal', renk: '#E879F9' },
]

// Yerleşim (kart 220 × 140 mm ölçeğinde)
const DI = Array.from({ length: 16 }, (_, j) => {
  const ox = 16 + 6 * j // optokuplör üst pini
  const px = 101.5 + 1.15 * j // MCU alt pini
  const y = 86 + 1.2 * j // basamak yüksekliği: kesişmeyi önler
  return `M${ox} 112 L${ox} ${y} L${px} ${y} L${px} 80`
})
const MOS_X = Array.from({ length: 8 }, (_, j) => 134 + 6 * j)
const L3_ROUTES = Array.from({ length: 8 }, (_, i) => {
  const y = 62 + 2 * i
  const x = MOS_X[7 - i] + 2
  return `M120 ${y} L${x} ${y} L${x} 100`
})
const L6_ROUTES = MOS_X.map((x, j) => {
  const ry = 12.5 + 11 * j
  return `M${x + 2} 98 L${x + 2} ${ry} L190 ${ry}`
})
const VIAS = [...MOS_X.map((x) => [x + 2, 98] as const), ...MOS_X.map((x) => [x + 2, 100] as const), [96, 64], [96, 66], [140, 40], [150, 40], [60, 20], [80, 20], [180, 120], [200, 120]]

export default function Pcb01() {
  const [on, setOn] = useState<Record<L, boolean>>({ L1: true, L2: false, L3: true, L4: false, L5: false, L6: false })
  const [hl, setHl] = useState(true)
  const [w, setW] = useState(0.125)
  const [s, setS] = useState(0.15)
  const [h, setH] = useState(0.12)
  const [er, setEr] = useState(4.2)
  const t = 0.045

  const z0 = z0Micro(er, h, w, t)
  const zd = zDiff(er, h, w, s, t)
  const wh = w / h
  const gecerli = wh > 0.1 && wh < 2
  const tolOk = Math.abs(zd - 100) <= 10
  const toplam = STACK.reduce((a, x) => a + x.k, 0)

  const op = (k: L) => (on[k] ? 1 : 0)
  let yy = 0
  const scale = 150 / toplam

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Katman" value="6" sub={`${nf(toplam, 2)} mm toplam`} />
        <Stat label="Z0 tek uç" value={`${nf(z0, 1)} Ω`} sub={`w/h = ${nf(wh, 2)}`} />
        <Stat label="Zdiff" value={`${nf(zd, 1)} Ω`} tone={tolOk ? 'ok' : 'alert'} sub="hedef 100 Ω ±%10" />
        <Stat label="Model geçerliliği" value={gecerli ? 'Aralıkta' : 'Dışında'} tone={gecerli ? 'ink' : 'alert'} sub="0,1 < w/h < 2,0" />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.35fr_1fr]">
        <Panel
          title="Katman görüntüleyici · 220 × 140 mm"
          right={
            <button type="button" onClick={() => setHl((v) => !v)} aria-pressed={hl} className={`rounded-md border px-2.5 py-1 text-xs ${hl ? 'border-accent text-accent' : 'border-line text-mute hover:text-ink'}`}>
              Ethernet çiftini vurgula
            </button>
          }
        >
          <div className="space-y-3 p-4">
            <div className="flex flex-wrap gap-1.5">
              {KATMAN.map((k) => (
                <button
                  key={k.k}
                  type="button"
                  aria-pressed={on[k.k]}
                  onClick={() => setOn((o) => ({ ...o, [k.k]: !o[k.k] }))}
                  className={`mono flex items-center gap-1.5 rounded-md border px-2 py-1 text-[11px] ${on[k.k] ? 'border-line2 bg-base text-ink' : 'border-line text-dim'}`}
                >
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ background: k.renk, opacity: on[k.k] ? 1 : 0.3 }} />
                  {k.k} · {k.ad}
                </button>
              ))}
            </div>
            <svg viewBox="-4 -4 228 148" className="w-full rounded-md bg-base" role="img" aria-label="Kart katmanları">
              <rect x={0} y={0} width={220} height={140} rx={3} fill="#1B2A1F" stroke="#3A3A3A" strokeWidth={0.6} />

              {/* L6 alt sinyal */}
              <g opacity={op('L6') * 0.9} stroke="#E879F9" strokeWidth={0.7} fill="none">
                {L6_ROUTES.map((d, i) => <path key={i} d={d} />)}
              </g>
              {/* L5 GND */}
              <g opacity={op('L5') * 0.22}>
                <path d="M3 3 H217 V137 H3 Z M8 118 H114 V123 H8 Z" fill="#6366F1" fillRule="evenodd" />
              </g>
              {/* L4 güç bölgeleri */}
              <g opacity={op('L4')}>
                <rect x={3} y={3} width={60} height={20} fill="#D29922" opacity={0.28} />
                <rect x={130} y={3} width={87} height={92} fill="#D29922" opacity={0.22} />
                <rect x={78} y={44} width={48} height={42} fill="#FBBF24" opacity={0.3} />
                <rect x={40} y={26} width={36} height={30} fill="#FCD34D" opacity={0.24} />
                <rect x={8} y={124} width={106} height={13} fill="#F97316" opacity={0.28} />
                {[['24 V', 33, 15], ['24 V röle', 174, 90], ['3V3', 102, 84], ['5 V', 58, 53], ['24 V yalıtık saha', 61, 133]].map(([tx, x, y]) => (
                  <text key={tx as string} x={x as number} y={y as number} textAnchor="middle" fill="#D29922" fontSize={4} fontFamily="JetBrains Mono">{tx}</text>
                ))}
              </g>
              {/* L3 iç sinyal */}
              <g opacity={op('L3') * 0.9} stroke="#14B8A6" strokeWidth={0.6} fill="none">
                {L3_ROUTES.map((d, i) => <path key={i} d={d} />)}
              </g>
              {/* L2 GND: via çevresinde boşluk, yalıtım yarığında kesik */}
              <g opacity={op('L2') * 0.24}>
                <path d="M3 3 H217 V137 H3 Z M8 118 H114 V123 H8 Z" fill="#58A6FF" fillRule="evenodd" />
              </g>
              <g opacity={op('L2')}>
                {VIAS.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={1.1} fill="#1B2A1F" />)}
              </g>

              {/* bileşenler ve L1 */}
              <rect x={8} y={119.2} width={106} height={2.6} fill="#0A0A0A" />
              <g fill="#0F0F0F" stroke="#6B6B6B" strokeWidth={0.4}>
                <rect x={100} y={60} width={20} height={20} rx={0.6} />
                <rect x={52} y={32} width={16} height={16} rx={0.4} />
                <rect x={0} y={25} width={16} height={18} />
                <rect x={26} y={2} width={18} height={10} />
                {Array.from({ length: 16 }, (_, j) => <rect key={j} x={14 + 6 * j} y={112} width={4} height={16} />)}
                {Array.from({ length: 16 }, (_, j) => <rect key={'t' + j} x={14 + 6 * j} y={130} width={4} height={7} fill="#14532D" />)}
                {Array.from({ length: 8 }, (_, j) => <rect key={'r' + j} x={190} y={8 + 11 * j} width={24} height={9} />)}
                {MOS_X.map((x, j) => <rect key={'m' + j} x={x} y={100} width={4} height={6} />)}
              </g>
              <g opacity={op('L1') * 0.95} stroke="#C08040" strokeWidth={0.55} fill="none">
                {DI.map((d, i) => <path key={i} d={d} />)}
                <path d="M26 7 L20 7 L20 20 L40 20 L60 20 L80 20 L80 44" strokeWidth={1.6} />
              </g>
              <g opacity={op('L1')} stroke={hl ? '#F5F5F5' : '#C08040'} strokeWidth={hl ? 0.7 : 0.55} fill="none">
                <path d="M100 64 L90 64 L76 50 L76 41.5 L68 41.5" />
                <path d="M100 65.5 L89.4 65.5 L74.5 50.6 L74.5 43 L68 43" />
                <path d="M52 39 L30 39 L24 33 L16 33" />
                <path d="M52 40.5 L29.4 40.5 L23.4 34.5 L16 34.5" />
              </g>
              <g opacity={on.L1 || on.L6 || on.L3 ? 1 : 0.6}>
                {VIAS.map(([x, y], i) => <circle key={i} cx={x} cy={y} r={0.6} fill="#C08040" stroke="#0A0A0A" strokeWidth={0.2} />)}
              </g>
              {[[6, 6], [214, 6], [6, 134], [214, 134]].map(([x, y], i) => <circle key={i} cx={x} cy={y} r={2.4} fill="#0A0A0A" stroke="#C08040" strokeWidth={0.5} />)}

              <g fill="#9A9A9A" fontSize={3.6} fontFamily="JetBrains Mono" textAnchor="middle">
                <text x={110} y={71}>MCU</text>
                <text x={110} y={75}>LQFP-144</text>
                <text x={60} y={41}>PHY</text>
                <text x={8} y={47}>RJ45</text>
                <text x={35} y={8.5}>24 V</text>
                <text x={202} y={99}>8 × röle</text>
                <text x={155} y={111}>MOSFET</text>
                <text x={61} y={109.5}>16 × optokuplör</text>
                <text x={61} y={117} fill="#D29922">yalıtım yarığı 2,0 mm</text>
              </g>
            </svg>
            <p className="text-xs leading-relaxed text-dim">16 dijital giriş izi basamaklı yönlendirilir: j. iz y = 86 + 1,2·j hizasında döner, böylece aynı katmanda hiçbir iz kesişmez. GND düzlemleri yalıtım yarığında kesilir; saha tarafı kendi beslemesinden çalışır.</p>
          </div>
        </Panel>

        <Panel title="Dizilim ve diferansiyel empedans">
          <div className="space-y-4 p-4">
            <svg viewBox="0 0 360 160" className="w-full" role="img" aria-label="Katman dizilimi">
              {STACK.map((x, i) => {
                const hh = Math.max(x.k * scale, x.tip === 'cu' || x.tip === 'mask' ? 4 : 6)
                const y0 = yy
                yy += hh
                const fill = x.tip === 'cu' ? '#C08040' : x.tip === 'mask' ? '#166534' : x.tip === 'core' ? '#3F3A2A' : '#57502F'
                return (
                  <g key={i}>
                    <rect x={10} y={y0 + 2} width={170} height={hh} fill={fill} opacity={x.tip === 'cu' ? 0.95 : 0.8} />
                    <text x={190} y={y0 + 2 + hh / 2 + 3} fill={x.tip === 'cu' ? '#F5F5F5' : '#9A9A9A'} fontSize={9} fontFamily="JetBrains Mono">{x.ad}</text>
                    <text x={350} y={y0 + 2 + hh / 2 + 3} textAnchor="end" fill="#6B6B6B" fontSize={9} fontFamily="JetBrains Mono">{nf(x.k, 3)}</text>
                  </g>
                )
              })}
            </svg>
            <Slider label="İz genişliği w" unit="mm" value={w} min={0.08} max={0.25} step={0.005} onChange={setW} fmt={(v) => nf(v, 3)} />
            <Slider label="Çift aralığı s" unit="mm" value={s} min={0.08} max={0.3} step={0.005} onChange={setS} fmt={(v) => nf(v, 3)} />
            <Slider label="Dielektrik h (L1–L2)" unit="mm" value={h} min={0.08} max={0.2} step={0.005} onChange={setH} fmt={(v) => nf(v, 3)} />
            <Slider label="εr" value={er} min={3.6} max={4.6} step={0.05} onChange={setEr} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              Z0 = 87 / √(εr + 1,41) · ln(5,98h / (0,8w + t))<br />
              Zdiff = 2·Z0·(1 − 0,48·e<sup>−0,96·s/h</sup>)<br />
              = 2 · {nf(z0, 2)} · (1 − 0,48·e<sup>−{nf((0.96 * s) / h, 2)}</sup>) = <span className={tolOk ? 'text-ok' : 'text-alert'}>{nf(zd, 1)} Ω</span>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  )
}
