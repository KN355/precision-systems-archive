import { useState } from 'react'
import { Panel, Seg, Slider, Stat, Table, nf } from '../lib/ui'

// Güç katı hesapları: IPC-2221 iz genişliği, şönt kaybı, termal via ve yalıtım mesafesi.
// IPC-2221: I = k · ΔT^0.44 · A^0.725  (A: mil², k: dış 0,048 / iç 0,024)

export const OZ_MIL = 1.378 // 1 oz/ft² bakır = 1,378 mil = 35 µm

export function ipcWidth(I: number, dT: number, oz: number, ext: boolean) {
  const k = ext ? 0.048 : 0.024
  const area = Math.pow(I / (k * Math.pow(dT, 0.44)), 1 / 0.725) // mil²
  const wMil = area / (oz * OZ_MIL)
  return { area, wMil, wMm: wMil * 0.0254 }
}

// Kare kesitli bakırın direnci (20 °C, ρ = 1,724e-8 Ω·m), 100 mm iz için mΩ
export function traceRes(wMm: number, oz: number, lenMm = 100) {
  const t = oz * 0.035e-3
  return (1.724e-8 * (lenMm * 1e-3)) / (wMm * 1e-3 * t) * 1000
}

// Kaplamalı via ısıl direnci: θ = L / (k · π · ((d/2)² − (d/2 − p)²)), bakır k = 385 W/mK
export function viaTheta(drillMm: number, platingUm: number, boardMm = 1.6) {
  const ro = drillMm / 2 / 1000
  const ri = ro - platingUm / 1e6
  const a = Math.PI * (ro * ro - ri * ri)
  return (boardMm / 1000) / (385 * a)
}

export default function Pcb03() {
  const [I, setI] = useState(30)
  const [dT, setDT] = useState(20)
  const [oz, setOz] = useState<'1' | '2' | '3'>('2')
  const [vias, setVias] = useState(24)
  const ozN = Number(oz)

  const ext = ipcWidth(I, dT, ozN, true)
  const inn = ipcWidth(I, dT, ozN, false)
  const rExt = traceRes(ext.wMm, ozN)
  const pShunt = I * I * 0.001
  const vShunt = I * 0.001 * 1000
  const th1 = viaTheta(0.3, 25)
  const thN = th1 / vias
  const pSw = 18 // anahtar başına iletim + anahtarlama kaybı (W), tasarım varsayımı
  const dTvia = pSw * thN

  const ozRows = [1, 2, 3].map((o) => {
    const e = ipcWidth(I, dT, o, true)
    const i = ipcWidth(I, dT, o, false)
    return [`${o} oz (${o * 35} µm)`, `${nf(e.wMm, 2)} mm`, `${nf(i.wMm, 2)} mm`, `${nf(traceRes(e.wMm, o), 2)} mΩ`]
  })

  // Yüzey sızma (creepage) ve hava aralığı: 560 V DC bara için tasarımda kullanılan referans değerler
  const creepNoSlot = 5.6
  const slot = 2.0
  const pcbGap = 3.2

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Dış katman iz" value={`${nf(ext.wMm, 2)} mm`} tone="accent" sub={`${nf(ext.wMil, 0)} mil · ${nf(ext.area, 0)} mil²`} />
        <Stat label="İç katman iz" value={`${nf(inn.wMm, 2)} mm`} sub={`k = 0,024 · dış iz ${nf(rExt, 2)} mΩ / 100 mm`} />
        <Stat label="Şönt kaybı" value={`${nf(pShunt, 2)} W`} tone={pShunt > 1 ? 'alert' : 'ok'} sub={`1 mΩ · ${nf(vShunt, 0)} mV tam akımda`} />
        <Stat label="Via dizisi ΔT" value={`${nf(dTvia, 1)} °C`} tone={dTvia > 15 ? 'alert' : 'ok'} sub={`${vias} via · ${nf(thN, 2)} K/W`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr_1.2fr]">
        <Panel title="IPC-2221 iz genişliği" right={<Seg size="sm" value={oz} onChange={setOz} options={[{ v: '1', l: '1 oz' }, { v: '2', l: '2 oz' }, { v: '3', l: '3 oz' }]} />}>
          <div className="space-y-4 p-4">
            <Slider label="Faz akımı" unit="A" value={I} min={1} max={60} onChange={setI} />
            <Slider label="İzin verilen sıcaklık artışı" unit="°C" value={dT} min={5} max={60} onChange={setDT} />
            <Slider label="Anahtar başına termal via" value={vias} min={4} max={60} onChange={setVias} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              A = (I / (k · ΔT<sup>0,44</sup>))<sup>1/0,725</sup><br />
              W = A / (kalınlık · 1,378 mil/oz)<br />
              Dış: A = (<span className="text-ink">{I}</span> / (0,048 · {dT}<sup>0,44</sup>))<sup>1,379</sup> = <span className="text-accent">{nf(ext.area, 0)} mil²</span>
            </div>
            <p className="text-xs leading-relaxed text-dim">Via: Ø0,3 mm matkap, 25 µm kaplama, 1,6 mm kart; tek via {nf(th1, 0)} K/W. Anahtar başına {pSw} W kayıp varsayımıyla ped–soğutucu farkı hesaplanır.</p>
          </div>
        </Panel>

        <Panel title="Bakır kalınlığına göre karşılaştırma">
          <Table head={['Bakır', 'Dış katman', 'İç katman', 'Direnç / 100 mm']} align={['l', 'r', 'r', 'r']} rows={ozRows} />
          <div className="border-t border-line p-4">
            <div className="mono mb-2 text-[11px] uppercase tracking-[0.1em] text-dim">Yalıtım: yüksek gerilim → kontrol tarafı</div>
            <svg viewBox="0 0 400 110" className="w-full" role="img" aria-label="Yalıtım yarığı kesiti">
              <rect x={10} y={40} width={170} height={22} fill="#1B2A1F" stroke="#2A3546" />
              <rect x={220} y={40} width={170} height={22} fill="#1B2A1F" stroke="#2A3546" />
              <rect x={150} y={34} width={30} height={6} fill="#C08040" />
              <rect x={220} y={34} width={30} height={6} fill="#C08040" />
              <text x={95} y={84} textAnchor="middle" fill="#94A3B8" fontSize={10} fontFamily="JetBrains Mono">560 V DC bara</text>
              <text x={305} y={84} textAnchor="middle" fill="#94A3B8" fontSize={10} fontFamily="JetBrains Mono">kapı sürücü / ölçüm</text>
              <path d="M180 37 L180 62 L220 62 L220 37" fill="none" stroke="#007CF0" strokeDasharray="3 3" />
              <line x1={180} x2={220} y1={22} y2={22} stroke="#F59E0B" />
              <text x={200} y={16} textAnchor="middle" fill="#F59E0B" fontSize={10} fontFamily="JetBrains Mono">{nf(slot, 1)} mm freze</text>
              <text x={200} y={104} textAnchor="middle" fill="#007CF0" fontSize={10} fontFamily="JetBrains Mono">yüzey yolu yarığın etrafından dolaşır</text>
            </svg>
            <div className="mt-2 grid grid-cols-3 gap-2 text-center">
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">Ped aralığı</div><div className="mono text-sm text-ink">{nf(pcbGap, 1)} mm</div></div>
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">Hedef creepage</div><div className="mono text-sm text-ink">{nf(creepNoSlot, 1)} mm</div></div>
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">Yarıkla yol</div><div className={`mono text-sm ${pcbGap + 2 * 1.6 >= creepNoSlot ? 'text-ok' : 'text-alert'}`}>{nf(pcbGap + 2 * 1.6, 1)} mm</div></div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  )
}
