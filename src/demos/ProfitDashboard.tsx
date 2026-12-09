import { useMemo, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import { Panel, Seg, Stat, Table, nf, rng, tl } from '../lib/ui'

// ERP'nin üstüne oturan okuma katmanı: fatura, tahsilat ve maliyet tablolarından
// iş emri kârlılığı, alacak yaşlandırma ve 30 günlük nakit projeksiyonu.
interface Inv { cari: string; tutar: number; vade: number; maliyet: number; grup: string }

const CARI = ['Cari 014', 'Cari 027', 'Cari 031', 'Cari 046', 'Cari 052', 'Cari 063', 'Cari 078', 'Cari 085', 'Cari 091', 'Cari 102', 'Cari 117', 'Cari 124']
const GRUP = ['Lazer kesim', 'Abkant büküm', 'Kaynaklı imalat', 'CNC talaşlı', 'Boya / kaplama']

function seedInvoices(): Inv[] {
  const r = rng(4242)
  return Array.from({ length: 180 }, () => {
    const grup = GRUP[Math.floor(r() * GRUP.length)]
    const tutar = Math.round(8000 + r() ** 2 * 240000)
    const marj = { 'Lazer kesim': 0.31, 'Abkant büküm': 0.27, 'Kaynaklı imalat': 0.18, 'CNC talaşlı': 0.24, 'Boya / kaplama': 0.09 }[grup]! + (r() - 0.5) * 0.14
    return { cari: CARI[Math.floor(r() ** 1.4 * CARI.length)], tutar, vade: Math.round(-130 + r() * 175), maliyet: tutar * (1 - marj), grup }
  })
}

const BUCKETS = [
  { k: 'Vadesi gelmemiş', lo: -Infinity, hi: 0 },
  { k: '0–30 gün', lo: 0, hi: 30 },
  { k: '31–60 gün', lo: 30, hi: 60 },
  { k: '61–90 gün', lo: 60, hi: 90 },
  { k: '90+ gün', lo: 90, hi: Infinity },
]
// Tahsil olasılığı (geçmiş tahsilat davranışından türetilmiş referans eğri)
const PCOL = [0.97, 0.9, 0.74, 0.52, 0.22]

export default function ProfitDashboard() {
  const inv = useMemo(seedInvoices, [])
  const [by, setBy] = useState<'grup' | 'cari'>('grup')

  // vade < 0 => vadesi henüz gelmemiş (gün sonra), vade >= 0 => o kadar gün gecikmiş
  const aging = BUCKETS.map((b, i) => {
    const xs = inv.filter((x) => x.vade > b.lo && x.vade <= b.hi || (b.lo === -Infinity && x.vade <= 0))
    const t = xs.reduce((a, x) => a + x.tutar, 0)
    return { ...b, t, n: xs.length, p: PCOL[i] }
  })
  // ilk kova ile ikinci kova sınırını tekilleştir
  aging[1].t = inv.filter((x) => x.vade > 0 && x.vade <= 30).reduce((a, x) => a + x.tutar, 0)
  aging[1].n = inv.filter((x) => x.vade > 0 && x.vade <= 30).length

  const toplam = aging.reduce((a, b) => a + b.t, 0)
  const beklenen = aging.reduce((a, b) => a + b.t * b.p, 0)
  const riskli = aging[3].t + aging[4].t

  const ciro = inv.reduce((a, x) => a + x.tutar, 0)
  const maliyet = inv.reduce((a, x) => a + x.maliyet, 0)

  const rows = useMemo(() => {
    const m = new Map<string, { ciro: number; mal: number; n: number; gec: number }>()
    for (const x of inv) {
      const k = x[by]
      const v = m.get(k) ?? { ciro: 0, mal: 0, n: 0, gec: 0 }
      v.ciro += x.tutar; v.mal += x.maliyet; v.n++; if (x.vade > 60) v.gec += x.tutar
      m.set(k, v)
    }
    return [...m.entries()].map(([k, v]) => ({ k, ...v, marj: (v.ciro - v.mal) / v.ciro })).sort((a, b) => b.ciro - a.ciro).slice(0, 8)
  }, [inv, by])

  // 30 günlük nakit projeksiyonu: vadesi gelmemiş faturalar vade gününde, gecikmişler olasılıkla dağıtılarak.
  const proj = useMemo(() => {
    const giris = new Array(30).fill(0)
    for (const x of inv) {
      if (x.vade <= 0 && -x.vade < 30) giris[-x.vade] += x.tutar * 0.97
      else if (x.vade > 0) {
        const p = x.vade > 90 ? 0.22 : x.vade > 60 ? 0.52 : x.vade > 30 ? 0.74 : 0.9
        for (let d = 0; d < 30; d++) giris[d] += (x.tutar * p) / 30 * 0.6
      }
    }
    const cikis = 112000
    let bakiye = 420000
    return giris.map((g, d) => { bakiye += g - cikis - (d % 15 === 14 ? 640000 : 0); return { d, g, bakiye } })
  }, [inv])
  const minB = Math.min(...proj.map((p) => p.bakiye))
  const maxB = Math.max(...proj.map((p) => p.bakiye))
  const W = 640, H = 180, pad = 8
  const y = (v: number) => pad + (H - 2 * pad) * (1 - (v - Math.min(0, minB)) / (maxB - Math.min(0, minB)))
  const path = proj.map((p, i) => `${i ? 'L' : 'M'}${(i / 29) * W},${y(p.bakiye).toFixed(1)}`).join(' ')
  const negGun = proj.find((p) => p.bakiye < 0)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Dönem cirosu" value={tl(ciro, 0)} />
        <Stat label="Brüt kâr marjı" value={`%${nf(((ciro - maliyet) / ciro) * 100, 1)}`} tone="ok" />
        <Stat label="Açık alacak" value={tl(toplam, 0)} sub={`beklenen tahsilat ${tl(beklenen, 0)}`} />
        <Stat label="60+ gün riskli" value={tl(riskli, 0)} tone="alert" sub={`%${nf((riskli / toplam) * 100, 1)} alacak`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Panel title="Alacak yaşlandırma">
          <div className="space-y-2.5 p-4">
            {aging.map((b, i) => (
              <div key={b.k} className="grid grid-cols-[110px_1fr_120px] items-center gap-3">
                <span className="mono text-[11px] text-mute">{b.k}</span>
                <div className="h-5 overflow-hidden rounded-sm bg-base">
                  <div className="h-full rounded-sm" style={{ width: `${(b.t / toplam) * 100}%`, background: i >= 3 ? '#F85149' : i === 2 ? '#D29922' : '#C6F135', opacity: 0.85 }} />
                </div>
                <span className="mono tabular text-right text-xs text-ink">{tl(b.t, 0)}<span className="ml-1.5 text-dim">{b.n}</span></span>
              </div>
            ))}
            <div className="mono pt-1 text-[11px] text-dim">Tahsil olasılıkları: {PCOL.map((p) => `%${Math.round(p * 100)}`).join(' · ')}</div>
          </div>
        </Panel>

        <Panel title="30 günlük nakit projeksiyonu">
          <div className="p-4">
            <svg viewBox={`0 0 ${W} ${H}`} className="h-[180px] w-full" preserveAspectRatio="none" role="img" aria-label="Nakit bakiye projeksiyonu">
              {minB < 0 && <rect x={0} y={y(0)} width={W} height={H - y(0)} fill="#FF634712" />}
              <line x1={0} x2={W} y1={y(0)} y2={y(0)} stroke="#3A3A3A" strokeDasharray="4 4" />
              <path d={path} fill="none" stroke="#C6F135" strokeWidth={2} vectorEffect="non-scaling-stroke" />
            </svg>
            <div className="mono mt-2 flex justify-between text-[11px] text-dim"><span>Bugün</span><span>+15 gün (maaş/vergi)</span><span>+30 gün</span></div>
            {negGun ? (
              <div className="mt-3 flex items-center gap-2 rounded-md border border-alert/40 bg-alert/5 px-3 py-2 text-xs text-alert">
                <AlertTriangle size={14} />{negGun.d + 1}. günde bakiye eksiye düşüyor: {tl(negGun.bakiye, 0)}. 60+ gün alacaklar için tahsilat önceliği önerilir.
              </div>
            ) : (
              <div className="mt-3 text-xs text-ok">30 gün boyunca bakiye pozitif kalıyor.</div>
            )}
          </div>
        </Panel>
      </div>

      <Panel title="Kârlılık kırılımı" right={<Seg size="sm" value={by} onChange={setBy} options={[{ v: 'grup', l: 'İş grubu' }, { v: 'cari', l: 'Cari' }]} />}>
        <Table
          head={[by === 'grup' ? 'İş grubu' : 'Cari', 'Fatura', 'Ciro', 'Brüt kâr', 'Marj', '60+ gün']}
          align={['l', 'r', 'r', 'r', 'r', 'r']}
          rows={rows.map((r) => [
            r.k, r.n, tl(r.ciro, 0), tl(r.ciro - r.mal, 0),
            <span key="marj" className={r.marj < 0.12 ? 'text-alert' : r.marj > 0.25 ? 'text-ok' : ''}>%{nf(r.marj * 100, 1)}</span>,
            <span key="gec" className={r.gec > 0 ? 'text-alert' : 'text-dim'}>{r.gec ? tl(r.gec, 0) : '—'}</span>,
          ])}
        />
      </Panel>
    </div>
  )
}
