import { useMemo, useState } from 'react'
import { Panel, Slider, Stat, Table, nf } from '../lib/ui'

// Kontrol kutusu: gövde derinliği içinde kapak dudağı, kart ayağı, kart ve en uzun bileşen üst üste diziliyor.
// Boşluk = Σ (yön · anma), en kötü durum ±Σ|t|, istatistiksel (RSS) ±√Σt².
// Geçme tırnağı (dikdörtgen kesit konsol): ε = 1,5 · y · t / L², P = b · t² · E · ε / (6L), E = 2 400 MPa (PC/ABS).
// Takma kuvveti W = P · (μ + tan α) / (1 − μ · tan α), μ = 0,4.

export interface Halka { ad: string; yon: 1 | -1; anma: number; tol: number }
export const ZINCIR: Halka[] = [
  { ad: 'Gövde iç derinliği', yon: 1, anma: 45, tol: 0.1 },
  { ad: 'Kapak dudağı', yon: -1, anma: 3, tol: 0.08 },
  { ad: 'Kart ayağı', yon: -1, anma: 6, tol: 0.05 },
  { ad: 'Kart kalınlığı', yon: -1, anma: 1.6, tol: 0.16 },
  { ad: 'En uzun bileşen', yon: -1, anma: 33.5, tol: 0.2 },
]

export function yigin(z: Halka[]) {
  const anma = z.reduce((s, h) => s + h.yon * h.anma, 0)
  const ek = z.reduce((s, h) => s + h.tol, 0)
  const rss = Math.sqrt(z.reduce((s, h) => s + h.tol * h.tol, 0))
  return { anma, ek, rss, ekMin: anma - ek, rssMin: anma - rss }
}

export const E_MOD = 2400
export function tirnak(L: number, t: number, y: number, b: number, alfa = 30, mu = 0.4, geri = 45) {
  const eps = (1.5 * y * t) / (L * L)
  const P = (b * t * t * E_MOD * eps) / (6 * L)
  const tk = (a: number) => Math.tan((a * Math.PI) / 180)
  const W = (P * (mu + tk(alfa))) / (1 - mu * tk(alfa))
  const G = (P * (mu + tk(geri))) / (1 - mu * tk(geri))
  return { eps, P, W, G }
}

export default function Cad04() {
  const [tol, setTol] = useState(ZINCIR.map((h) => h.tol))
  const [L, setL] = useState(12)
  const [t, setT] = useState(1.6)
  const [y, setY] = useState(0.8)
  const b = 6

  const z = useMemo(() => ZINCIR.map((h, i) => ({ ...h, tol: tol[i] })), [tol])
  const s = yigin(z)
  const tr = tirnak(L, t, y, b)
  const epsOk = tr.eps * 100 <= 1.8
  const pay = z.map((h) => (h.tol * h.tol) / (s.rss * s.rss))

  // Konsol çizimi: kök x=40, uç x=40+L·k
  const k = 14
  const kx = 40, ky = 60
  const ux = kx + L * k
  const egim = (y * k * 1.6) / (L * k)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Anma boşluk" value={`${nf(s.anma, 2)} mm`} sub="bileşen tepesi ile kapak arası" />
        <Stat label="En kötü durum" value={`±${nf(s.ek, 2)}`} tone={s.ekMin > 0 ? 'ok' : 'alert'} sub={`en az ${nf(s.ekMin, 2)} mm`} />
        <Stat label="İstatistiksel (RSS)" value={`±${nf(s.rss, 3)}`} tone={s.rssMin > 0 ? 'ok' : 'alert'} sub={`en az ${nf(s.rssMin, 3)} mm`} />
        <Stat label="Tırnak takma kuvveti" value={`${nf(tr.W, 1)} N`} tone={epsOk ? 'accent' : 'alert'} sub={`ε %${nf(tr.eps * 100, 2)} · sınır %1,8`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.2fr_1fr]">
        <Panel title="Tolerans zinciri">
          <div className="space-y-3 p-4">
            {z.map((h, i) => (
              <div key={h.ad} className="grid grid-cols-[1fr_auto] items-center gap-3">
                <Slider
                  label={`${h.yon > 0 ? '+' : '−'} ${h.ad} · ${nf(h.anma, 1)} mm`}
                  value={tol[i]}
                  min={0.02}
                  max={0.3}
                  step={0.01}
                  unit="± mm"
                  fmt={(v) => nf(v, 2)}
                  onChange={(v) => setTol((o) => o.map((x, j) => (j === i ? v : x)))}
                />
                <div className="w-20">
                  <div className="h-1.5 overflow-hidden rounded bg-line"><div className="h-full bg-accent" style={{ width: `${pay[i] * 100}%` }} /></div>
                  <div className="mono mt-1 text-right text-[10px] text-dim">RSS payı %{nf(pay[i] * 100, 0)}</div>
                </div>
              </div>
            ))}
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              Boşluk = 45 − 3 − 6 − 1,6 − 33,5 = <span className="text-ink">{nf(s.anma, 2)}</span><br />
              En kötü: Σ|t| = <span className="text-ink">{nf(s.ek, 2)}</span> · RSS: √Σt² = <span className="text-ink">{nf(s.rss, 4)}</span><br />
              {s.ekMin <= 0 && s.rssMin > 0 ? 'En kötü durumda değiyor; seri üretimde istatistiksel olarak boşluk kalıyor.' : s.ekMin > 0 ? 'En kötü durumda bile boşluk kalıyor.' : 'İstatistiksel olarak da değme riski var: toleransı daralt.'}
            </div>
          </div>
        </Panel>

        <Panel title="Geçme tırnağı">
          <div className="space-y-4 p-4">
            <svg viewBox="0 0 280 120" className="w-full" role="img" aria-label="Geçme tırnağı konsol kirişi">
              <rect x={10} y={ky - 30} width={30} height={70} fill="#1F2937" stroke="#2A3546" />
              <path d={`M${kx} ${ky} L${ux} ${ky + egim * L * k * 0.5} L${ux} ${ky + egim * L * k * 0.5 + t * 6} L${kx} ${ky + t * 6} Z`} fill="#007CF0" fillOpacity={0.25} stroke="#007CF0" />
              <path d={`M${ux} ${ky + egim * L * k * 0.5 + t * 6} l0 ${-t * 6 - 12} l-10 ${12}`} fill="none" stroke="#007CF0" />
              <line x1={kx} x2={ux + 20} y1={ky} y2={ky} stroke="#64748B" strokeDasharray="3 3" />
              <text x={(kx + ux) / 2} y={ky + t * 6 + 22} textAnchor="middle" fill="#94A3B8" fontSize={10} fontFamily="JetBrains Mono">L {nf(L, 0)} · t {nf(t, 1)} · b {b}</text>
              <text x={ux + 6} y={ky + egim * L * k * 0.25} fill="#F59E0B" fontSize={10} fontFamily="JetBrains Mono">y {nf(y, 1)}</text>
            </svg>
            <Slider label="Konsol boyu L" unit="mm" value={L} min={8} max={20} step={0.5} onChange={setL} fmt={(v) => nf(v, 1)} />
            <Slider label="Kök kalınlığı t" unit="mm" value={t} min={1} max={2.5} step={0.1} onChange={setT} fmt={(v) => nf(v, 1)} />
            <Slider label="Bindirme y" unit="mm" value={y} min={0.4} max={1.4} step={0.1} onChange={setY} fmt={(v) => nf(v, 1)} />
            <div className="mono rounded-md border border-line bg-base p-3 text-[12px] leading-relaxed text-mute">
              ε = 1,5 · y · t / L² = <span className={epsOk ? 'text-ink' : 'text-alert'}>%{nf(tr.eps * 100, 2)}</span><br />
              P = b · t² · E · ε / (6L) = <span className="text-ink">{nf(tr.P, 2)} N</span><br />
              Takma (α 30°) <span className="text-accent">{nf(tr.W, 1)} N</span> · Sökme (45°) <span className="text-ink">{nf(tr.G, 1)} N</span>
            </div>
          </div>
        </Panel>
      </div>

      <Panel title="Karar kaydı">
        <Table
          head={['Konu', 'İlk tasarım', 'Son tasarım', 'Gerekçe']}
          align={['l', 'l', 'l', 'l']}
          rows={[
            ['Kart ayağı', 'Gövdeden döküm kule', 'Kılavuzlu ayak, ±0,05', 'Zincirin en uzun halkasını kısalttı'],
            ['Kapak bağlantısı', '4 vida', '4 geçme tırnağı + 2 vida', 'Montaj süresi yarıya indi'],
            ['Tırnak uzama oranı', '%2,4 (L 9 mm)', `%${nf(tirnak(12, 1.6, 0.8, 6).eps * 100, 2)} (L 12 mm)`, 'PC/ABS için sınır %1,8'],
            ['Boşluk kontrolü', 'En kötü durum', 'RSS + en kötü durum', 'İkisi birlikte raporlanır'],
          ]}
        />
      </Panel>
    </div>
  )
}
