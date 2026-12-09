import { useState } from 'react'
import { NumField, Panel, Seg, Slider, Stat, Table, nf } from '../lib/ui'

// Döküm rulman yatağı (EN-GJL-250, Rm 250 MPa). Radyal yük F = 12 kN iki yan ayağa eşit dağılır;
// her ayak e = 45 mm kolla eğilmeye çalışır: σ = 6 · (F/2 · e) / (b · t²), b = 70 mm. Hedef emniyet S ≥ 2,5.
// Yatak deliği Ø120 H7 (0 / +35 µm), rulman dış bileziği 0 / −15 µm → boşluk 0 … 50 µm.
// Döküm parçada işlenecek yüzeylere 3 mm talaş payı, 2° kalıp açısı ve R5 iç köşe yarıçapı verilir.

export const F = 12000
export const E_KOL = 45
export const B_AYAK = 70
export const RM = 250

export function ayakGerilme(t: number, f = F, e = E_KOL, b = B_AYAK) {
  const sigma = (6 * (f / 2) * e) / (b * t * t)
  return { sigma, S: RM / sigma }
}

// Delik ölçüsü (mm) → H7 içinde mi, rulmanla boşluk aralığı (µm)
export function gecme(delik: number) {
  const ust = 120.035, alt = 120.0
  const bMin = (delik - 120.0) * 1000
  const bMax = (delik - 119.985) * 1000
  return { h7: delik >= alt - 1e-9 && delik <= ust + 1e-9, bMin, bMax }
}

// Kütle: t = 16 mm'de CAD hacmi 2 028 cm³; her ayak 70 × 90 mm, iki ayak
export function kutle(t: number) {
  const hacim = 2028 + ((t - 16) * 2 * 70 * 90) / 1000
  return { hacim, kg: (hacim * 7.2) / 1000 }
}

export default function Cad03() {
  const [mod, setMod] = useState<'dokum' | 'isleme'>('isleme')
  const [t, setT] = useState(16)
  const [delik, setDelik] = useState(120.018)

  const eski = ayakGerilme(12)
  const yeni = ayakGerilme(t)
  const azalma = (1 - yeni.sigma / eski.sigma) * 100
  const g = gecme(delik)
  const m = kutle(t)
  const dokum = mod === 'dokum'

  // Kesit çizimi: 1 px = 1 mm, delik merkezi (200, 120)
  const rDelik = dokum ? 57 : 60
  const ayakL = 115, ayakR = 285

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Ayak gerilmesi" value={`${nf(yeni.sigma, 1)} MPa`} tone={yeni.S >= 2.5 ? 'ok' : 'alert'} sub={`t = ${t} mm · S = ${nf(yeni.S, 2)}`} />
        <Stat label="İlk tasarım (t = 12)" value={`${nf(eski.sigma, 1)} MPa`} tone="alert" sub={`S = ${nf(eski.S, 2)} · hedef ≥ 2,5`} />
        <Stat label="Gerilme azalması" value={`%${nf(azalma, 1)}`} tone="accent" sub="12 mm → seçilen kalınlık" />
        <Stat label="Kütle" value={`${nf(m.kg, 1)} kg`} sub={`${nf(m.hacim, 0)} cm³ × 7,2 g/cm³`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.2fr_1fr]">
        <Panel title="Kesit A–A" right={<Seg size="sm" value={mod} onChange={setMod} options={[{ v: 'dokum', l: 'Döküm ham' }, { v: 'isleme', l: 'İşlenmiş' }]} />}>
          <div className="p-4">
            <svg viewBox="40 20 320 260" className="w-full" role="img" aria-label="Rulman yatağı kesiti">
              <defs>
                <pattern id="tarama3" width={6} height={6} patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
                  <line x1={0} y1={0} x2={0} y2={6} stroke="#2A3546" strokeWidth={2} />
                </pattern>
              </defs>
              {/* taban ve ayaklar */}
              <rect x={70} y={225} width={260} height={25} fill="url(#tarama3)" stroke="#94A3B8" />
              <rect x={ayakL} y={120} width={t} height={105} fill="url(#tarama3)" stroke="#94A3B8" />
              <rect x={ayakR - t} y={120} width={t} height={105} fill="url(#tarama3)" stroke="#94A3B8" />
              <rect x={ayakL + t} y={120} width={ayakR - ayakL - 2 * t} height={105} fill="#0B0F17" />
              <circle cx={200} cy={120} r={85} fill="url(#tarama3)" stroke="#94A3B8" />
              <circle cx={200} cy={120} r={rDelik} fill="#0B0F17" stroke={dokum ? '#94A3B8' : '#007CF0'} strokeWidth={dokum ? 1 : 1.6} />
              <line x1={200} x2={200} y1={25} y2={215} stroke="#64748B" strokeDasharray="12 3 2 3" />
              <line x1={105} x2={295} y1={120} y2={120} stroke="#64748B" strokeDasharray="12 3 2 3" />

              {dokum ? (
                <g>
                  <circle cx={200} cy={120} r={58.5} fill="none" stroke="#F59E0B" strokeWidth={3} strokeOpacity={0.55} />
                  <rect x={70} y={250} width={260} height={3} fill="#F59E0B" fillOpacity={0.55} />
                  <path d={`M${ayakL} 225 L${ayakL - 3.7} 120`} stroke="#F59E0B" strokeDasharray="3 3" />
                  <path d={`M${ayakR} 225 L${ayakR + 3.7} 120`} stroke="#F59E0B" strokeDasharray="3 3" />
                  <circle cx={ayakL + t + 5} cy={220} r={5} fill="none" stroke="#F59E0B" />
                  <circle cx={ayakR - t - 5} cy={220} r={5} fill="none" stroke="#F59E0B" />
                  <text x={200} y={124} textAnchor="middle" fill="#F59E0B" fontSize={10} fontFamily="JetBrains Mono">Ø114 ham · +3 talaş</text>
                  <text x={200} y={268} textAnchor="middle" fill="#F59E0B" fontSize={10} fontFamily="JetBrains Mono">taban +3 · ayaklar 2° kalıp açısı · iç köşe R5</text>
                </g>
              ) : (
                <g>
                  <text x={200} y={110} textAnchor="middle" fill="#007CF0" fontSize={11} fontFamily="JetBrains Mono">Ø120 H7</text>
                  <text x={200} y={136} textAnchor="middle" fill="#94A3B8" fontSize={9} fontFamily="JetBrains Mono">Ra 1,6 · ⌭ 0,01</text>
                  <line x1={70} x2={330} y1={250} y2={250} stroke="#007CF0" strokeWidth={2} />
                  {[90, 310].map((x) => (
                    <g key={x}>
                      <rect x={x - 11} y={225} width={22} height={25} fill="#0B0F17" stroke="#007CF0" />
                      <line x1={x} x2={x} y1={218} y2={257} stroke="#64748B" strokeDasharray="6 2 1 2" />
                    </g>
                  ))}
                  <text x={200} y={268} textAnchor="middle" fill="#94A3B8" fontSize={10} fontFamily="JetBrains Mono">2 × Ø22 · taban Ra 3,2 · ▱ 0,05</text>
                </g>
              )}

              {/* yük ve kol */}
              <path d="M200 40 L200 58" stroke="#FF6347" strokeWidth={2} markerEnd="url(#ok3)" />
              <defs><marker id="ok3" markerWidth={6} markerHeight={6} refX={5} refY={3} orient="auto"><path d="M0 0 L6 3 L0 6z" fill="#FF6347" /></marker></defs>
              <text x={208} y={46} fill="#FF6347" fontSize={10} fontFamily="JetBrains Mono">F 12 kN</text>
              <line x1={ayakL + t / 2} x2={ayakL + t / 2} y1={225} y2={180} stroke="#94A3B8" strokeDasharray="2 2" />
              <text x={ayakL - 4} y={200} textAnchor="end" fill="#94A3B8" fontSize={9} fontFamily="JetBrains Mono">t {t}</text>
            </svg>
          </div>
        </Panel>

        <Panel title="Ayak kalınlığı ve geçme">
          <div className="space-y-4 p-4">
            <Slider label="Ayak kalınlığı t" unit="mm" value={t} min={10} max={22} onChange={setT} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              σ = 6 · (F/2 · e) / (b · t²)<br />
              = 6 · (6 000 · 45) / (70 · {t}²) = <span className={yeni.S >= 2.5 ? 'text-ok' : 'text-alert'}>{nf(yeni.sigma, 1)} MPa</span><br />
              S = {RM} / {nf(yeni.sigma, 1)} = <span className="text-ink">{nf(yeni.S, 2)}</span>
            </div>
            <NumField label="Ölçülen delik çapı" unit="mm" value={delik} step={0.001} min={119.95} max={120.08} onChange={setDelik} />
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">H7 sınırı</div><div className="mono text-sm text-ink">0 / +35 µm</div></div>
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">Boşluk</div><div className="mono text-sm text-ink">{nf(g.bMin, 0)} … {nf(g.bMax, 0)} µm</div></div>
              <div className="rounded border border-line bg-base p-2"><div className="mono text-[10px] text-dim">Karar</div><div className={`mono text-sm ${g.h7 ? 'text-ok' : 'text-alert'}`}>{g.h7 ? 'Kabul' : 'Ret'}</div></div>
            </div>
          </div>
        </Panel>
      </div>

      <Panel title="Döküm ve işleme farkı">
        <Table
          head={['Özellik', 'Döküm ham', 'İşlenmiş', 'Neden']}
          align={['l', 'l', 'l', 'l']}
          rows={[
            ['Yatak deliği', 'Ø114', 'Ø120 H7, Ra 1,6', 'Rulman dış bileziği kayar geçme ister'],
            ['Taban', '+3 mm talaş payı', 'Düz, Ra 3,2, düzlük 0,05', 'Gövdeye oturma yüzeyi'],
            ['Bağlantı delikleri', 'Yok (dolu)', '2 × Ø22 matkap', 'M20 cıvata için'],
            ['Ayak yüzleri', '2° kalıp açısı', 'İşlenmez', 'Model kalıptan çıkabilsin'],
            ['İç köşeler', 'R5', 'R5', 'Çentik etkisi ve büzülme çatlağı'],
          ]}
        />
      </Panel>
    </div>
  )
}
