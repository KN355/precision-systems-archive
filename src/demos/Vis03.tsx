import { useRef, useState } from 'react'
import { Printer } from 'lucide-react'
import { Panel, Seg, Stat, yazdir } from '../lib/ui'
import veri from '../data/donanim.json'

// Üç dilli A4 ürün veri sayfası: tek veri kaynağı, dil başına yalnız metin sözlüğü değişir.
// Sayılar Intl.NumberFormat ile yerel biçimde yazılır (tr-TR 1.234,5 · en-GB 1,234.5 · de-DE 1.234,5).
// Tork satırları T2max = 1,6 · T2N kuralıyla hesaplanır; tablo elle yazılmaz.

type Dil = 'tr' | 'en' | 'de'
const YEREL: Record<Dil, string> = { tr: 'tr-TR', en: 'en-GB', de: 'de-DE' }

export const ORANLAR = [3, 4, 5, 7, 10]
export const T2N = [40, 45, 45, 45, 40]
export const J1 = [0.16, 0.14, 0.13, 0.12, 0.11]
export const t2max = (t: number) => Math.round(t * 1.6)

const S: Record<Dil, Record<string, string>> = {
  tr: {
    baslik: 'Hassas planet redüktör', alt: 'Tek kademe · 90 mm flanş', oran: 'Çevrim oranı', t2n: 'Anma çıkış torku', t2m: 'En yüksek çıkış torku',
    j1: 'Atalet momenti (girişe indirgenmiş)', genel: 'Genel değerler', bosluk: 'Dişli boşluğu', verim: 'Verim', nmax: 'En yüksek giriş devri',
    gurultu: 'Ses basınç seviyesi', omur: 'Ömür', koruma: 'Koruma sınıfı', kutle: 'Kütle', olcu: 'Ölçü resmi', not: 'Değerler 3000 d/dk giriş devri ve 20 °C ortam için geçerlidir. Teknik değişiklik hakkı saklıdır.', sayfa: 'Sayfa 1 / 1',
  },
  en: {
    baslik: 'Precision planetary gearbox', alt: 'Single stage · 90 mm flange', oran: 'Ratio', t2n: 'Nominal output torque', t2m: 'Maximum output torque',
    j1: 'Mass moment of inertia (input)', genel: 'General data', bosluk: 'Backlash', verim: 'Efficiency', nmax: 'Maximum input speed',
    gurultu: 'Sound pressure level', omur: 'Service life', koruma: 'Protection class', kutle: 'Weight', olcu: 'Dimension drawing', not: 'Values apply at 3000 rpm input speed and 20 °C ambient. Subject to technical change.', sayfa: 'Page 1 / 1',
  },
  de: {
    baslik: 'Präzisions-Planetengetriebe', alt: 'Einstufig · 90-mm-Flansch', oran: 'Übersetzung', t2n: 'Nenn-Abtriebsmoment', t2m: 'Max. Abtriebsmoment',
    j1: 'Massenträgheitsmoment (antriebsseitig)', genel: 'Allgemeine Daten', bosluk: 'Verdrehspiel', verim: 'Wirkungsgrad', nmax: 'Max. Antriebsdrehzahl',
    gurultu: 'Schalldruckpegel', omur: 'Lebensdauer', koruma: 'Schutzart', kutle: 'Gewicht', olcu: 'Maßzeichnung', not: 'Werte gelten bei 3000 min⁻¹ Antriebsdrehzahl und 20 °C Umgebung. Technische Änderungen vorbehalten.', sayfa: 'Seite 1 / 1',
  },
}
const DEVIR: Record<Dil, string> = { tr: 'd/dk', en: 'rpm', de: 'min⁻¹' }
const SAAT: Record<Dil, string> = { tr: 'sa', en: 'h', de: 'h' }

function Olcu() {
  const c = '#141414'
  return (
    <svg viewBox="0 0 300 140" className="w-full" aria-hidden>
      <g stroke={c} fill="none" strokeWidth={0.8}>
        <rect x={30} y={62} width={30} height={16} />
        <rect x={60} y={27} width={100} height={86} />
        <rect x={160} y={25} width={14} height={90} />
        <rect x={174} y={45} width={10} height={50} />
        <rect x={184} y={59} width={36} height={22} />
      </g>
      <line x1={20} x2={235} y1={70} y2={70} stroke={c} strokeWidth={0.4} strokeDasharray="8 2 1 2" />
      <g fill={c} fontSize={7} fontFamily="JetBrains Mono" textAnchor="middle">
        <text x={167} y={20}>□90</text>
        <text x={117} y={22}>118</text>
        <text x={179} y={40}>Ø70 h7</text>
        <text x={202} y={54}>Ø22 k6</text>
        <text x={202} y={95}>36</text>
        <text x={45} y={56}>Ø14</text>
        <text x={117} y={133}>4 × M8 · Ø100</text>
      </g>
      <line x1={60} x2={174} y1={124} y2={124} stroke={c} strokeWidth={0.4} />
    </svg>
  )
}

export default function Vis03() {
  const [dil, setDil] = useState<Dil>('tr')
  const [sec, setSec] = useState(2)
  const kagit = useRef<HTMLDivElement>(null)
  const t = S[dil]
  const f = (v: number, d = 0) => new Intl.NumberFormat(YEREL[dil], { minimumFractionDigits: d, maximumFractionDigits: d }).format(v)

  const genel: [string, string][] = [
    [t.bosluk, `≤ ${f(3)} arcmin`],
    [t.verim, `≥ ${f(97)} %`],
    [t.nmax, `${f(6000)} ${DEVIR[dil]}`],
    [t.gurultu, `≤ ${f(62)} dB(A)`],
    [t.omur, `${f(20000)} ${SAAT[dil]}`],
    [t.koruma, 'IP65'],
    [t.kutle, `${f(veri.reduktorTek.kutle_kg, 1)} kg`], // FreeCAD modelinden: hacim × yoğunluk
  ]

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Seçili oran" value={`i = ${ORANLAR[sec]}`} tone="accent" sub="tablo sütunu vurgulanır" />
        <Stat label="Anma / en yüksek tork" value={`${T2N[sec]} / ${t2max(T2N[sec])} Nm`} sub="T2max = 1,6 · T2N" />
        <Stat label="Dil" value={YEREL[dil]} sub="Intl.NumberFormat" />
        <Stat label="Çıktı" value="A4 · 12 mm" sub="tarayıcı yazdırma / PDF" />
      </div>

      <Panel
        title="Ürün veri sayfası"
        right={
          <div className="flex items-center gap-2">
            <Seg size="sm" value={dil} onChange={setDil} options={[{ v: 'tr', l: 'TR' }, { v: 'en', l: 'EN' }, { v: 'de', l: 'DE' }]} />
            <button type="button" onClick={() => yazdir(kagit.current)} className="flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-on-accent"><Printer size={13} />Yazdır / PDF</button>
          </div>
        }
      >
        <div className="overflow-x-auto bg-base/60 p-4">
          <div ref={kagit} className="print-area mx-auto w-[794px] max-w-none bg-white p-10 text-[#141414] shadow-xl" lang={dil}>
            <div className="flex items-start justify-between border-b-2 border-[#141414] pb-3">
              <div>
                <div className="font-display text-2xl font-semibold">{t.baslik}</div>
                <div className="text-sm text-[#6B6B6B]">{t.alt}</div>
              </div>
              <div className="mono text-right text-[10px] text-[#6B6B6B]">{t.sayfa}</div>
            </div>

            <div className="mt-5 grid grid-cols-[1.1fr_1fr] gap-5">
              <img src="render/reduktor-tek-urun-sm.webp" alt="" className="aspect-[4/3] w-full rounded object-cover" />
              <img src="render/reduktor-tek-patlatilmis-sm.webp" alt="" className="aspect-[4/3] w-full rounded object-cover" />
            </div>

            <table className="mono mt-6 w-full border-collapse text-[11px]">
              <thead>
                <tr className="border-b border-[#141414]">
                  <th className="py-1.5 text-left font-semibold">{t.oran}</th>
                  {ORANLAR.map((o, i) => (
                    <th key={o} className={`cursor-pointer py-1.5 text-right font-semibold ${i === sec ? 'bg-[#E0EFFF]' : ''}`} onClick={() => setSec(i)}>i = {o}</th>
                  ))}
                  <th className="py-1.5 pl-2 text-left font-normal text-[#6B6B6B]" />
                </tr>
              </thead>
              <tbody>
                {[
                  [t.t2n, T2N.map((v) => f(v)), 'Nm'],
                  [t.t2m, T2N.map((v) => f(t2max(v))), 'Nm'],
                  [t.j1, J1.map((v) => f(v, 2)), 'kgcm²'],
                ].map(([ad, vals, birim]) => (
                  <tr key={ad as string} className="border-b border-[#C9C9C9]">
                    <td className="py-1.5 font-sans">{ad as string}</td>
                    {(vals as string[]).map((v, i) => <td key={i} className={`py-1.5 text-right ${i === sec ? 'bg-[#E0EFFF]' : ''}`}>{v}</td>)}
                    <td className="py-1.5 pl-2 text-[#6B6B6B]">{birim as string}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="mt-6 grid grid-cols-2 gap-6">
              <div>
                <div className="mb-1.5 text-xs font-semibold tracking-wide uppercase">{t.genel}</div>
                <table className="w-full text-[11px]">
                  <tbody>
                    {genel.map(([a, v]) => (
                      <tr key={a} className="border-b border-[#E5E5E5]"><td className="py-1">{a}</td><td className="mono py-1 text-right">{v}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div>
                <div className="mb-1.5 text-xs font-semibold tracking-wide uppercase">{t.olcu}</div>
                <Olcu />
              </div>
            </div>

            <p className="mt-6 border-t border-[#C9C9C9] pt-2 text-[9px] text-[#6B6B6B]">{t.not}</p>
          </div>
        </div>
      </Panel>
    </div>
  )
}
