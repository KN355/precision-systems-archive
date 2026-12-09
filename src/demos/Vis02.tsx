import { useState } from 'react'
import { Download } from 'lucide-react'
import { Panel, Seg, Slider, Stat, nf } from '../lib/ui'

// Patlatılmış görünüm üzerinde parça listesi. Her işaret parça listesindeki satıra bağlıdır;
// satır seçilince işaret, işaret seçilince satır vurgulanır. İki kademeli redüktör:
// i = (68/17) · (50/16) = 12,5. Çıkış devri n₂ = n₁ / i, çıkış torku T₂ = 9550 · P / n₂ · η (η = 0,96).

export interface Parca { no: number; ad: string; malzeme: string; adet: number; yedek: boolean; gizli?: boolean; noktalar: [number, number][] }

export const BOM: Parca[] = [
  { no: 1, ad: 'Üst gövde', malzeme: 'EN-GJL-250', adet: 1, yedek: false, noktalar: [[50, 30]] },
  { no: 2, ad: 'Alt gövde', malzeme: 'EN-GJL-250', adet: 1, yedek: false, noktalar: [[50, 80]] },
  { no: 3, ad: 'Muayene kapağı ve conta', malzeme: 'S235 / NBR', adet: 1, yedek: true, noktalar: [[50, 9]] },
  { no: 4, ad: 'Giriş mili, pinyon z17', malzeme: '16MnCr5', adet: 1, yedek: false, noktalar: [[33, 64]] },
  { no: 5, ad: '1. kademe çarkı z68', malzeme: '16MnCr5', adet: 1, yedek: false, noktalar: [[47, 53]] },
  { no: 6, ad: 'Ara mil, pinyon z16', malzeme: '16MnCr5', adet: 1, yedek: false, noktalar: [[53, 46]] },
  { no: 7, ad: '2. kademe çarkı z50', malzeme: '42CrMo4', adet: 1, yedek: false, noktalar: [[63, 48]] },
  { no: 8, ad: 'Çıkış mili', malzeme: '42CrMo4', adet: 1, yedek: false, noktalar: [[69, 54]] },
  { no: 9, ad: 'Rulman 6206', malzeme: '100Cr6', adet: 2, yedek: true, noktalar: [[27, 65], [36, 52]] },
  { no: 10, ad: 'Rulman 6208 (ara mil)', malzeme: '100Cr6', adet: 2, yedek: true, gizli: true, noktalar: [] },
  { no: 11, ad: 'Konik makaralı rulman 30208', malzeme: '100Cr6', adet: 2, yedek: true, noktalar: [[73, 55], [63, 62]] },
  { no: 12, ad: 'Keçe ve yan kapak', malzeme: 'FKM / S235', adet: 2, yedek: true, noktalar: [[21, 69], [79, 57]] },
]

export const ORAN = (68 / 17) * (50 / 16)

export function csv(rows: Parca[]) {
  const bas = ['No', 'Parça', 'Malzeme', 'Adet', 'Yedek parça']
  const satir = rows.map((p) => [p.no, p.ad, p.malzeme, p.adet, p.yedek ? 'Evet' : 'Hayır'].join(';'))
  return [bas.join(';'), ...satir].join('\r\n')
}

export default function Vis02() {
  const [sec, setSec] = useState<number | null>(null)
  const [suz, setSuz] = useState<'hepsi' | 'yedek'>('hepsi')
  const [n1, setN1] = useState(1450)
  const [P, setP] = useState(4)

  const n2 = n1 / ORAN
  const T2 = ((9550 * P) / n2) * 0.96
  const liste = suz === 'yedek' ? BOM.filter((p) => p.yedek) : BOM
  const toplam = liste.reduce((s, p) => s + p.adet, 0)

  const indir = () => {
    const blob = new Blob(['﻿' + csv(liste)], { type: 'text/csv;charset=utf-8' })
    const u = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = u
    a.download = suz === 'yedek' ? 'reduktor-yedek-parca.csv' : 'reduktor-parca-listesi.csv'
    a.click()
    setTimeout(() => URL.revokeObjectURL(u), 1000)
  }

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Toplam çevrim oranı" value={`i = ${nf(ORAN, 2)}`} tone="accent" sub="68/17 · 50/16" />
        <Stat label="Çıkış devri" value={`${nf(n2, 0)} d/dk`} sub={`giriş ${nf(n1, 0)} d/dk`} />
        <Stat label="Çıkış torku" value={`${nf(T2, 0)} Nm`} sub={`${nf(P, 1)} kW · verim 0,96`} />
        <Stat label="Listede" value={`${liste.length} kalem`} sub={`${toplam} adet parça`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.3fr_1fr]">
        <Panel title="Patlatılmış görünüm">
          <div className="p-4">
            <div className="relative overflow-hidden rounded-md border border-line">
              <img src="/media/vis-02.webp" alt="İki kademeli redüktörün patlatılmış görünümü" className="block w-full" />
              {liste.flatMap((p) =>
                p.noktalar.map(([x, y], i) => {
                  const aktif = sec === p.no
                  return (
                    <button
                      key={`${p.no}-${i}`}
                      type="button"
                      onClick={() => setSec(aktif ? null : p.no)}
                      className={`mono absolute flex h-6 w-6 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border text-[10px] font-semibold shadow transition-transform ${aktif ? 'scale-125 border-white bg-accent text-white' : 'border-accent bg-base/85 text-ink hover:scale-110'}`}
                      style={{ left: `${x}%`, top: `${y}%` }}
                      aria-label={`${p.no}. ${p.ad}`}
                      aria-pressed={aktif}
                    >
                      {p.no}
                    </button>
                  )
                }),
              )}
            </div>
            <p className="mt-2 text-[11px] text-dim">Görsel yapay zekâ ile üretilmiş kavram görselidir; numaralar parça listesine bağlıdır.</p>
          </div>
        </Panel>

        <Panel
          title="Parça listesi"
          right={
            <div className="flex items-center gap-2">
              <Seg size="sm" value={suz} onChange={setSuz} options={[{ v: 'hepsi', l: 'Tümü' }, { v: 'yedek', l: 'Yedek' }]} />
              <button type="button" onClick={indir} className="flex items-center gap-1.5 rounded-md border border-line bg-base px-2.5 py-1 text-xs text-ink hover:border-accent"><Download size={13} />CSV</button>
            </div>
          }
        >
          <div className="max-h-[420px] overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-card">
                <tr className="mono border-b border-line text-[10px] tracking-wider text-dim uppercase">
                  <th className="px-3 py-2">No</th><th className="px-3 py-2">Parça</th><th className="px-3 py-2">Malzeme</th><th className="px-3 py-2 text-right">Adet</th>
                </tr>
              </thead>
              <tbody>
                {liste.map((p) => (
                  <tr
                    key={p.no}
                    onClick={() => setSec(sec === p.no ? null : p.no)}
                    className={`cursor-pointer border-b border-line/60 transition-colors ${sec === p.no ? 'bg-accent/15' : 'hover:bg-base'}`}
                  >
                    <td className="mono tabular px-3 py-2 text-mute">{p.no}</td>
                    <td className="px-3 py-2 text-ink">
                      {p.ad}
                      {p.yedek && <span className="mono ml-2 rounded border border-ok/40 px-1 text-[9px] text-ok">YEDEK</span>}
                      {p.gizli && <span className="mono ml-1 rounded border border-line px-1 text-[9px] text-dim">GÖRÜNMÜYOR</span>}
                    </td>
                    <td className="mono px-3 py-2 text-mute">{p.malzeme}</td>
                    <td className="mono tabular px-3 py-2 text-right text-ink">{p.adet}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="space-y-4 border-t border-line p-4">
            <Slider label="Motor devri n₁" unit="d/dk" value={n1} min={700} max={2900} step={50} onChange={setN1} fmt={(v) => nf(v, 0)} />
            <Slider label="Motor gücü P" unit="kW" value={P} min={0.75} max={11} step={0.25} onChange={setP} fmt={(v) => nf(v, 2)} />
          </div>
        </Panel>
      </div>
    </div>
  )
}
