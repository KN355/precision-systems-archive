import { useMemo, useState } from 'react'
import { AlertTriangle, Printer } from 'lucide-react'
import { NumField, Panel, Seg, Slider, Stat, nf, tl, yazdir } from '../lib/ui'

type Mat = 'st37' | 'ss304' | 'al5754'

// Kalınlığa bağlı kesim hızı (m/dk, 6 kW fiber, referans tablo) — log ara değerleme ile okunur.
const MATS: Record<Mat, { name: string; rho: number; eurKg: number; speed: [number, number][] }> = {
  st37: { name: 'St37 (S235JR)', rho: 7.85, eurKg: 0.95, speed: [[1, 30], [2, 18], [3, 10], [5, 5], [8, 2.8], [10, 2.2], [12, 1.6], [15, 1.1], [20, 0.7]] },
  ss304: { name: 'AISI 304', rho: 7.93, eurKg: 3.2, speed: [[1, 32], [2, 16], [3, 9], [5, 4], [8, 1.8], [10, 1.2], [12, 0.8], [15, 0.5], [20, 0.3]] },
  al5754: { name: 'Al 5754', rho: 2.66, eurKg: 3.6, speed: [[1, 35], [2, 20], [3, 12], [5, 5], [8, 2.2], [10, 1.5], [12, 1.0], [15, 0.6], [20, 0.35]] },
}

const SHEET = { w: 3000, h: 1500, edge: 10 }
const GAP = 8
const HOLE_D = 12
const LASER_EUR_H = 90
const BRAKE_EUR_H = 45
const BEND_SETUP_H = 0.25
const STROKE_S = 12

export function cutSpeed(m: Mat, t: number) {
  const tb = MATS[m].speed
  if (t <= tb[0][0]) return tb[0][1]
  for (let i = 1; i < tb.length; i++) {
    const [t1, v1] = tb[i - 1]
    const [t2, v2] = tb[i]
    if (t <= t2) {
      const k = (Math.log(t) - Math.log(t1)) / (Math.log(t2) - Math.log(t1))
      return Math.exp(Math.log(v1) + k * (Math.log(v2) - Math.log(v1)))
    }
  }
  return tb[tb.length - 1][1]
}

export function nest(w: number, h: number) {
  const uw = SHEET.w - 2 * SHEET.edge
  const uh = SHEET.h - 2 * SHEET.edge
  const fit = (a: number, b: number) => Math.floor((uw + GAP) / (a + GAP)) * Math.floor((uh + GAP) / (b + GAP))
  const p1 = fit(w, h)
  const p2 = fit(h, w)
  return p1 >= p2 ? { pps: p1, rot: false } : { pps: p2, rot: true }
}

export function quote(i: { mat: Mat; t: number; w: number; h: number; holes: number; bends: number; qty: number; rate: number; margin: number }) {
  const M = MATS[i.mat]
  const holeArea = i.holes * Math.PI * (HOLE_D / 2) ** 2
  const netArea = Math.max(0, i.w * i.h - holeArea) // mm²
  const netKg = (netArea * i.t * M.rho) / 1e6
  const { pps, rot } = nest(i.w, i.h)
  const sheetArea = SHEET.w * SHEET.h
  const sheetKg = (sheetArea * i.t * M.rho) / 1e6
  const sheetsFrac = pps > 0 ? i.qty / pps : Infinity
  const sheetsWhole = pps > 0 ? Math.ceil(i.qty / pps) : Infinity
  const grossKg = sheetKg * sheetsFrac
  const scrap = pps > 0 ? 1 - (netArea * pps) / sheetArea : 1
  const perim = 2 * (i.w + i.h) + i.holes * Math.PI * HOLE_D // mm
  const v = cutSpeed(i.mat, i.t)
  const pierceS = 0.3 + 0.08 * i.t ** 1.6
  const cutMinPart = perim / 1000 / v + ((i.holes + 1) * pierceS) / 60
  const cutH = (cutMinPart * i.qty) / 60
  const bendH = i.bends > 0 ? BEND_SETUP_H + (i.qty * i.bends * STROKE_S) / 3600 : 0
  const material = grossKg * M.eurKg * i.rate
  const cut = cutH * LASER_EUR_H * i.rate
  const bend = bendH * BRAKE_EUR_H * i.rate
  const cost = material + cut + bend
  const net = cost * (1 + i.margin / 100)
  const vat = net * 0.2
  return { netKg, grossKg, pps, rot, sheetsWhole, scrap, perim, v, pierceS, cutMinPart, cutH, bendH, material, cut, bend, cost, net, vat, total: net + vat, unit: net / i.qty }
}

export default function QuoteEngine() {
  const [mat, setMat] = useState<Mat>('st37')
  const [t, setT] = useState(3)
  const [w, setW] = useState(420)
  const [h, setH] = useState(260)
  const [holes, setHoles] = useState(6)
  const [bends, setBends] = useState(4)
  const [qty, setQty] = useState(120)
  const [rate, setRate] = useState(48.5)
  const [margin, setMargin] = useState(22)

  const q = useMemo(() => quote({ mat, t, w, h, holes, bends, qty, rate, margin }), [mat, t, w, h, holes, bends, qty, rate, margin])
  const warn: string[] = []
  if (q.pps === 0) warn.push('Parça 1500 × 3000 mm levhaya sığmıyor.')
  if (mat === 'al5754' && t > 15) warn.push('Al 5754 için 15 mm üzeri kesimde kenar kalitesi riski.')
  if (bends > 0 && t > 12) warn.push('12 mm üzeri bükümde abkant tonajı ayrıca kontrol edilmeli.')
  if (bends > 0 && Math.min(w, h) < 6 * t) warn.push('Kısa kenar, büküm için en az 6 × t olmalı.')

  const no = `T-${new Date().getFullYear()}-${String(Math.round(q.net) % 9000 + 1000)}`
  const today = new Date().toLocaleDateString('tr-TR')

  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,5fr)_minmax(0,7fr)]">
      <Panel title="Girdi parametreleri">
        <div className="space-y-5 p-4">
          <div>
            <div className="mono mb-1.5 text-[11px] uppercase tracking-[0.1em] text-dim">Malzeme</div>
            <Seg value={mat} onChange={setMat} options={[{ v: 'st37', l: 'St37' }, { v: 'ss304', l: 'AISI 304' }, { v: 'al5754', l: 'Al 5754' }]} />
          </div>
          <Slider label="Sac kalınlığı" value={t} min={1} max={20} step={0.5} unit="mm" onChange={setT} fmt={(v) => nf(v, 1)} />
          <div className="grid grid-cols-2 gap-3">
            <NumField label="Parça boyu" value={w} onChange={setW} unit="mm" min={10} max={3000} />
            <NumField label="Parça eni" value={h} onChange={setH} unit="mm" min={10} max={1500} />
            <NumField label={`Delik (Ø${HOLE_D})`} value={holes} onChange={setHoles} unit="ad" min={0} max={200} />
            <NumField label="Büküm sayısı" value={bends} onChange={setBends} unit="ad" min={0} max={20} />
            <NumField label="Adet" value={qty} onChange={setQty} unit="ad" min={1} max={100000} />
            <NumField label="Kur (€ → ₺)" value={rate} onChange={setRate} step={0.1} min={1} max={500} />
          </div>
          <Slider label="Kâr marjı" value={margin} min={0} max={60} unit="%" onChange={setMargin} />
          {warn.length > 0 && (
            <div className="space-y-1.5 rounded-md border border-alert/40 bg-alert/5 p-3">
              {warn.map((x) => (
                <div key={x} className="flex items-start gap-2 text-xs text-alert"><AlertTriangle size={14} className="mt-0.5 shrink-0" />{x}</div>
              ))}
            </div>
          )}
        </div>
      </Panel>

      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat label="Net ağırlık / parça" value={`${nf(q.netKg, 2)} kg`} />
          <Stat label="Levha firesi" value={`%${nf(q.scrap * 100, 1)}`} tone={q.scrap > 0.25 ? 'alert' : 'ok'} sub={`${q.pps} parça / levha${q.rot ? ' · döndürülmüş' : ''}`} />
          <Stat label="Kesim süresi" value={`${nf(q.cutMinPart * 60, 1)} sn`} sub={`v = ${nf(q.v, 2)} m/dk`} />
          <Stat label="Birim fiyat" value={tl(q.unit)} tone="accent" sub="KDV hariç" />
        </div>

        <div className="print-area overflow-hidden rounded-lg border border-line bg-[#F5F5F5] text-[#0A0A0A]">
          <div className="flex items-start justify-between border-b border-[#C9C9C9] px-6 py-5">
            <div>
              <div className="font-display text-xl font-semibold tracking-tight">Fiyat Teklifi</div>
              <div className="mono mt-1 text-[11px] text-[#6B6B6B]">Lazer kesim · Sac büküm</div>
            </div>
            <div className="mono text-right text-[11px] leading-5 text-[#6B6B6B]">
              <div>No <span className="text-[#0A0A0A]">{no}</span></div>
              <div>Tarih <span className="text-[#0A0A0A]">{today}</span></div>
              <div>Geçerlilik <span className="text-[#0A0A0A]">7 gün</span></div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-x-8 gap-y-1 border-b border-[#C9C9C9] px-6 py-4 text-[13px] md:grid-cols-4">
            {[['Malzeme', MATS[mat].name], ['Kalınlık', `${nf(t, 1)} mm`], ['Ölçü', `${nf(w)} × ${nf(h)} mm`], ['Adet', nf(qty)],
              ['Delik', `${holes} × Ø${HOLE_D}`], ['Büküm', `${bends} / parça`], ['Levha', `${q.sheetsWhole === Infinity ? '—' : q.sheetsWhole} ad 1500×3000`], ['Kesim yolu', `${nf(q.perim / 1000, 2)} m / parça`]].map(([k, v]) => (
              <div key={k}><div className="mono text-[10px] uppercase tracking-wider text-[#6B6B6B]">{k}</div><div className="mono tabular">{v}</div></div>
            ))}
          </div>
          <table className="w-full text-[13px]">
            <thead>
              <tr className="mono text-[10px] uppercase tracking-wider text-[#6B6B6B]">
                <th className="px-6 py-2 text-left font-medium">Kalem</th>
                <th className="px-3 py-2 text-right font-medium">Miktar</th>
                <th className="px-6 py-2 text-right font-medium">Tutar</th>
              </tr>
            </thead>
            <tbody className="mono tabular">
              <tr className="border-t border-[#E5E5E5]"><td className="px-6 py-2 font-sans">Malzeme (fire payı dahil)</td><td className="px-3 py-2 text-right">{nf(q.grossKg, 1)} kg</td><td className="px-6 py-2 text-right">{tl(q.material)}</td></tr>
              <tr className="border-t border-[#E5E5E5]"><td className="px-6 py-2 font-sans">Lazer kesim + delme</td><td className="px-3 py-2 text-right">{nf(q.cutH, 2)} sa</td><td className="px-6 py-2 text-right">{tl(q.cut)}</td></tr>
              <tr className="border-t border-[#E5E5E5]"><td className="px-6 py-2 font-sans">Abkant büküm (kurulum dahil)</td><td className="px-3 py-2 text-right">{nf(q.bendH, 2)} sa</td><td className="px-6 py-2 text-right">{tl(q.bend)}</td></tr>
              <tr className="border-t border-[#E5E5E5] text-[#6B6B6B]"><td className="px-6 py-2 font-sans">Kâr payı</td><td className="px-3 py-2 text-right">%{nf(margin)}</td><td className="px-6 py-2 text-right">{tl(q.net - q.cost)}</td></tr>
              <tr className="border-t border-[#C9C9C9]"><td className="px-6 py-2 font-sans font-medium">Ara toplam</td><td /><td className="px-6 py-2 text-right font-medium">{tl(q.net)}</td></tr>
              <tr className="text-[#6B6B6B]"><td className="px-6 py-1.5 font-sans">KDV %20</td><td /><td className="px-6 py-1.5 text-right">{tl(q.vat)}</td></tr>
              <tr className="bg-[#0A0A0A] text-[#F5F5F5]"><td className="px-6 py-3 font-sans font-semibold">Genel toplam</td><td className="px-3 py-3 text-right text-[11px] text-[#9A9A9A]">birim {tl(q.unit)}</td><td className="px-6 py-3 text-right text-base font-semibold">{tl(q.total)}</td></tr>
            </tbody>
          </table>
          <div className="flex items-center justify-between gap-4 px-6 py-3 text-[11px] text-[#6B6B6B]">
            <span>Kur 1 € = {nf(rate, 2)} ₺ · Fiyatlar teklif tarihindeki kura göre hesaplanmıştır.</span>
            <button type="button" onClick={(e) => yazdir(e.currentTarget.closest('.print-area'))} className="flex shrink-0 items-center gap-1.5 rounded-md bg-[#C6F135] px-3 py-1.5 text-xs font-medium text-[#0A0A0A] print:hidden"><Printer size={14} />Yazdır / PDF</button>
          </div>
        </div>
      </div>
    </div>
  )
}
