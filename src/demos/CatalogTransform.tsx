import { useMemo, useState } from 'react'
import { ArrowRight, Download, Play } from 'lucide-react'
import { Panel, Seg, Stat, nf, rng } from '../lib/ui'

// Ham tedarikçi satırı: farklı kaynaklardan gelen bozuk kodlama, karışık birimler, tutarsız OEM kodları.
interface Raw { kod: string; ad: string; oem: string; fiyat: string; birim: string; stok: string }
interface Clean { sku: string; ad: string; oem: string; fiyat: number; birim: 'ADET' | 'MT' | 'KG'; stok: number; kusur: string[] }

const MOJIBAKE: [string, string][] = [['Ä±', 'ı'], ['ÅŸ', 'ş'], ['ÄŸ', 'ğ'], ['Ã¼', 'ü'], ['Ã¶', 'ö'], ['Ã§', 'ç'], ['Ä°', 'İ'], ['Ãœ', 'Ü'], ['Ã‡', 'Ç'], ['Åž', 'Ş'], ['Ã–', 'Ö']]
const toMoji = (s: string) => MOJIBAKE.reduce((a, [bad, good]) => a.split(good).join(bad), s)

const PARCA = ['Rulman', 'Keçe', 'O-Ring', 'Kaplin', 'Dişli Çark', 'Mil Somunu', 'Pul Seti', 'Hortum Rakoru', 'Yağ Keçesi', 'Kayış', 'Zincir Dişlisi', 'Burç']
const NITELIK = ['Çelik', 'Paslanmaz', 'Pirinç', 'Poliüretan', 'NBR', 'Viton', 'Dökme', 'Sertleştirilmiş']
const OLCU = ['6204-2RS', '25x47x7', 'Ø32', 'M16x1,5', 'Z18 1/2"', 'DN25', '8x1,5', 'L=1250']

export const ROWS = 10240

export function makeRaw(n: number, seed = 1729): Raw[] {
  const r = rng(seed)
  const pick = <T,>(a: T[]) => a[Math.floor(r() * a.length)]
  const out: Raw[] = []
  for (let i = 0; i < n; i++) {
    const ad = `${pick(PARCA)} ${pick(NITELIK)} ${pick(OLCU)}`
    const bozuk = r() < 0.18
    const oemBase = `${String.fromCharCode(65 + Math.floor(r() * 26))}${String.fromCharCode(65 + Math.floor(r() * 26))}${Math.floor(r() * 90000 + 10000)}`
    const oemVar = r()
    const oem = oemVar < 0.3 ? oemBase.toLowerCase() : oemVar < 0.55 ? `${oemBase.slice(0, 2)}-${oemBase.slice(2)}` : oemVar < 0.7 ? ` ${oemBase} ` : oemBase
    const fiyatN = 4 + r() * 2400
    const fv = r()
    const fiyat = fv < 0.4 ? fiyatN.toFixed(2).replace('.', ',') : fv < 0.7 ? fiyatN.toFixed(2) : fv < 0.85 ? `${fiyatN.toFixed(2).replace('.', ',')} TL` : `₺${Math.round(fiyatN)}`
    const birim = pick(['adet', 'AD', 'Adet', 'pcs', 'mt', 'MTR', 'metre', 'kg', 'KGM'])
    const stok = r() < 0.06 ? '' : r() < 0.1 ? '-' : String(Math.floor(r() * 800))
    out.push({ kod: `T${String(100000 + i)}`, ad: bozuk ? toMoji(ad) : ad, oem, fiyat, birim, stok })
  }
  // Yinelenen satırlar (aynı OEM iki tedarikçi kaydında)
  for (let i = 0; i < Math.floor(n * 0.012); i++) {
    const j = Math.floor(r() * n)
    out.push({ ...out[j], kod: `T${String(900000 + i)}` })
  }
  return out
}

export function clean(raw: Raw[]) {
  const seen = new Map<string, number>()
  const rows: Clean[] = []
  const map = new Int32Array(raw.length).fill(-1)
  const say = { kodlama: 0, oem: 0, fiyat: 0, birim: 0, stok: 0, yinelenen: 0 }
  for (let xi = 0; xi < raw.length; xi++) {
    const x = raw[xi]
    const kusur: string[] = []
    let ad = x.ad
    if (/[ÃÄÅ]/.test(ad)) { ad = MOJIBAKE.reduce((a, [bad, good]) => a.split(bad).join(good), ad); kusur.push('kodlama'); say.kodlama++ }
    const oem = x.oem.trim().toUpperCase().replace(/[^A-Z0-9]/g, '')
    if (oem !== x.oem) { kusur.push('oem'); say.oem++ }
    let f = x.fiyat.replace(/[₺TL\s]/g, '')
    if (f.includes(',')) f = f.replace(/\./g, '').replace(',', '.')
    const fiyat = Number(f)
    if (x.fiyat !== fiyat.toFixed(2)) { kusur.push('fiyat'); say.fiyat++ }
    const b = x.birim.toLowerCase()
    const birim: Clean['birim'] = b.startsWith('m') ? 'MT' : b.startsWith('k') ? 'KG' : 'ADET'
    if (x.birim !== birim) { say.birim++ }
    const stokN = /^\d+$/.test(x.stok) ? Number(x.stok) : 0
    if (!/^\d+$/.test(x.stok)) { kusur.push('stok'); say.stok++ }
    if (seen.has(oem)) { say.yinelenen++; continue }
    seen.set(oem, rows.length)
    map[xi] = rows.length
    rows.push({ sku: `SKU-${oem}`, ad, oem, fiyat, birim, stok: stokN, kusur })
  }
  return { rows, say, map }
}

function toCsv(rows: Clean[]) {
  const head = 'sku;ad;oem;fiyat;birim;stok'
  return [head, ...rows.map((r) => [r.sku, `"${r.ad.replace(/"/g, '""')}"`, r.oem, r.fiyat.toFixed(2), r.birim, r.stok].join(';'))].join('\n')
}
function toXml(rows: Clean[]) {
  const esc = (s: string) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/"/g, '&quot;')
  return `<?xml version="1.0" encoding="UTF-8"?>\n<katalog adet="${rows.length}">\n${rows.map((r) => `  <urun sku="${r.sku}" oem="${r.oem}" birim="${r.birim}" stok="${r.stok}" fiyat="${r.fiyat.toFixed(2)}">${esc(r.ad)}</urun>`).join('\n')}\n</katalog>\n`
}

function download(name: string, text: string, type: string) {
  const url = URL.createObjectURL(new Blob(['﻿' + text], { type }))
  const a = document.createElement('a')
  a.href = url; a.download = name; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

export default function CatalogTransform() {
  const raw = useMemo(() => makeRaw(ROWS), [])
  const [res, setRes] = useState<{ out: ReturnType<typeof clean>; ms: number } | null>(null)
  const [view, setView] = useState<'all' | 'fixed'>('fixed')

  const run = () => {
    const t0 = performance.now()
    const out = clean(raw)
    setRes({ out, ms: performance.now() - t0 })
  }

  const sample = useMemo(() => {
    if (!res) return raw.slice(0, 12).map((r) => ({ r, c: undefined as Clean | undefined }))
    const idx: number[] = []
    for (let i = 0; i < raw.length && idx.length < 12; i++) {
      const c = res.out.map[i] >= 0 ? res.out.rows[res.out.map[i]] : undefined
      if (view === 'all' || (c && c.kusur.length >= 2)) idx.push(i)
    }
    return idx.map((i) => ({ r: raw[i], c: res.out.map[i] >= 0 ? res.out.rows[res.out.map[i]] : undefined }))
  }, [res, raw, view])

  const s = res?.out.say
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-6">
        <Stat label="Ham satır" value={nf(raw.length)} />
        <Stat label="Temiz SKU" value={res ? nf(res.out.rows.length) : '—'} tone="ok" />
        <Stat label="Kodlama onarımı" value={s ? nf(s.kodlama) : '—'} sub="CP1254 → UTF-8" />
        <Stat label="OEM normalize" value={s ? nf(s.oem) : '—'} />
        <Stat label="Yinelenen atıldı" value={s ? nf(s.yinelenen) : '—'} tone={s ? 'alert' : 'ink'} />
        <Stat label="İşlem süresi" value={res ? `${nf(res.ms, 0)} ms` : '—'} tone="accent" sub="tarayıcıda, tek iş parçacığı" />
      </div>

      <Panel
        title={res ? 'Önce → Sonra (örnek satırlar)' : 'Ham tedarikçi verisi (ilk 12 satır)'}
        right={
          <div className="flex items-center gap-2">
            {res && <Seg size="sm" value={view} onChange={setView} options={[{ v: 'fixed', l: 'Düzeltilenler' }, { v: 'all', l: 'Tümü' }]} />}
            <button type="button" onClick={run} className="flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-xs font-medium text-on-accent hover:bg-accent-hi">
              <Play size={14} />{res ? 'Yeniden çalıştır' : `${nf(raw.length)} satırı dönüştür`}
            </button>
          </div>
        }
      >
        <div className="overflow-x-auto">
          <table className="w-full min-w-[880px] text-[12px]">
            <thead>
              <tr className="mono text-[10px] uppercase tracking-[0.12em] text-dim">
                <th className="px-3 py-2 text-left font-medium">Ham ad</th>
                <th className="px-3 py-2 text-left font-medium">Ham OEM</th>
                <th className="px-3 py-2 text-left font-medium">Ham fiyat</th>
                <th className="w-6" />
                <th className="px-3 py-2 text-left font-medium">SKU</th>
                <th className="px-3 py-2 text-left font-medium">Ad</th>
                <th className="px-3 py-2 text-right font-medium">Fiyat ₺</th>
                <th className="px-3 py-2 text-left font-medium">Birim</th>
              </tr>
            </thead>
            <tbody className="mono">
              {sample.map(({ r, c }) => (
                <tr key={r.kod} className="border-t border-line/60">
                  <td className={`px-3 py-1.5 ${/[ÃÄÅ]/.test(r.ad) ? 'text-alert' : 'text-mute'}`}>{r.ad}</td>
                  <td className="whitespace-pre px-3 py-1.5 text-mute">{JSON.stringify(r.oem).slice(1, -1)}</td>
                  <td className="px-3 py-1.5 text-mute">{r.fiyat}</td>
                  <td className="text-dim"><ArrowRight size={12} /></td>
                  {c ? (
                    <>
                      <td className="px-3 py-1.5 text-accent">{c.sku}</td>
                      <td className="px-3 py-1.5 font-sans text-ink">{c.ad}</td>
                      <td className="tabular px-3 py-1.5 text-right text-ink">{nf(c.fiyat, 2)}</td>
                      <td className="px-3 py-1.5 text-ink">{c.birim}</td>
                    </>
                  ) : (
                    <td colSpan={4} className="px-3 py-1.5 text-dim">dönüştürülmedi</td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      {res && (
        <div className="flex flex-wrap items-center gap-2">
          <button type="button" onClick={() => download('katalog.csv', toCsv(res.out.rows), 'text/csv;charset=utf-8')} className="flex items-center gap-1.5 rounded-md border border-line bg-card px-3 py-1.5 text-xs text-ink hover:border-accent"><Download size={14} />CSV ({nf(res.out.rows.length)} satır)</button>
          <button type="button" onClick={() => download('katalog.xml', toXml(res.out.rows), 'application/xml')} className="flex items-center gap-1.5 rounded-md border border-line bg-card px-3 py-1.5 text-xs text-ink hover:border-accent"><Download size={14} />XML</button>
          <span className="mono text-[11px] text-dim">Kurallar: kodlama onarımı · OEM büyük harf, ayraçsız · ondalık virgül → nokta · birim eşleme · boş stok → 0 · OEM'e göre tekilleştirme</span>
        </div>
      )}
    </div>
  )
}
