import { useEffect, useMemo, useRef, useState } from 'react'
import { CheckCircle2, Pause, Play, Printer, XCircle } from 'lucide-react'
import { Label, NumField, Panel, Stat, nf, rng } from '../lib/ui'

// RS232 terazi köprüsü: 9600 8N1 akışından kararlı okuma yakalar, toleransa bakar,
// 100x60 mm / 203 dpi ZPL etiketi üretir. Burada seri port yerine tohumlu bir akış simüle edilir.

interface Reading { t: number; line: string; kg: number | null; stable: boolean }

const LINE_RE = /^(ST|US),(GS|NT),([+-])(\d{4}\.\d{2})kg$/

export function parseLine(line: string): { kg: number; stable: boolean } | null {
  const m = LINE_RE.exec(line.trim())
  if (!m) return null
  const v = Number(m[4]) * (m[3] === '-' ? -1 : 1)
  return { kg: v, stable: m[1] === 'ST' }
}

// Code128-B: başlangıç 104, veri, sağlama, bitiş 106
const C128 = [
  '212222', '222122', '222221', '121223', '121322', '131222', '122213', '122312', '132212', '221213', '221312', '231212', '112232', '122132', '122231', '113222', '123122', '123221', '223211', '221132', '221231', '213212', '223112', '312131', '311222', '321122', '321221', '312212', '322112', '322211', '212123', '212321', '232121', '111323', '131123', '131321', '112313', '132113', '132311', '211313', '231113', '231311', '112133', '112331', '132131', '113123', '113321', '133121', '313121', '211331', '231131', '213113', '213311', '213131', '311123', '311321', '331121', '312113', '312311', '332111', '314111', '221411', '431111', '111224', '111422', '121124', '121421', '141122', '141221', '112214', '112412', '122114', '122411', '142112', '142211', '241211', '221114', '413111', '241112', '134111', '111242', '121142', '121241', '114212', '124112', '124211', '411212', '421112', '421211', '212141', '214121', '412121', '111143', '111341', '131141', '114113', '114311', '411113', '411311', '113141', '114131', '311141', '411131', '211412', '211214', '211232', '2331112',
]

export function code128B(text: string): number[] {
  const codes = [104, ...[...text].map((ch) => ch.charCodeAt(0) - 32)]
  const sum = codes.reduce((a, c, i) => a + c * (i === 0 ? 1 : i), 0)
  codes.push(sum % 103, 106)
  return codes.flatMap((c) => [...C128[c]].map(Number))
}

function Barcode({ text, h = 46 }: { text: string; h?: number }) {
  const bars = code128B(text)
  const total = bars.reduce((a, b) => a + b, 0) + 20
  let x = 10
  return (
    <svg viewBox={`0 0 ${total} ${h}`} className="h-[46px] w-full" preserveAspectRatio="none" aria-label={`Code128 ${text}`}>
      {bars.map((w, i) => {
        const r = i % 2 === 0 ? <rect key={i} x={x} y={0} width={w} height={h} fill="#0A0A0A" /> : null
        x += w
        return r
      })}
    </svg>
  )
}

export function zpl(p: { urun: string; lot: string; net: number; dara: number; ok: boolean; seri: string }) {
  // 100 x 60 mm @ 203 dpi => 800 x 480 nokta
  return [
    '^XA',
    '^CI28',
    '^PW800',
    '^LL480',
    '^FO40,30^A0N,34,34^FD' + p.urun + '^FS',
    '^FO40,78^A0N,24,24^FDLOT ' + p.lot + '   SERI ' + p.seri + '^FS',
    '^FO40,130^A0N,90,90^FD' + p.net.toFixed(2) + ' kg^FS',
    '^FO40,232^A0N,24,24^FDDARA ' + p.dara.toFixed(2) + ' kg   BRUT ' + (p.net + p.dara).toFixed(2) + ' kg^FS',
    '^FO560,140^GB200,70,4^FS',
    '^FO580,160^A0N,36,36^FD' + (p.ok ? 'UYGUN' : 'RED') + '^FS',
    '^FO40,290^BY2,3,120^BCN,120,Y,N,N^FD' + p.seri + '^FS',
    '^XZ',
  ].join('\n')
}

export default function ScaleBridge() {
  const [hedef, setHedef] = useState(14.8)
  const [tol, setTol] = useState(0.1)
  const [dara, setDara] = useState(0.42)
  const [run, setRun] = useState(true)
  const [log, setLog] = useState<Reading[]>([])
  const [locked, setLocked] = useState<{ kg: number; seri: string } | null>(null)
  const seq = useRef(1)
  const r = useMemo(() => rng(9600), [])
  const phase = useRef(0)

  useEffect(() => {
    if (!run) return
    const id = window.setInterval(() => {
      // Döngü: boş kefe -> yükleme (dalgalı, US) -> oturma (ST) -> boşaltma
      phase.current = (phase.current + 1) % 26
      const ph = phase.current
      const parca = 14.62 + r() * 0.42
      let kg: number, st: boolean
      if (ph < 3) { kg = 0; st = true }
      else if (ph < 9) { kg = parca * (0.55 + (ph - 3) * 0.08) + (r() - 0.5) * 1.2; st = false }
      else if (ph < 21) { kg = parca + (r() - 0.5) * 0.02; st = ph > 10 }
      else { kg = parca * (1 - (ph - 20) * 0.2); st = false }
      const bruto = Math.max(0, kg + (ph < 3 ? 0 : dara))
      const line = `${st ? 'ST' : 'US'},GS,+${bruto.toFixed(2).padStart(7, '0')}kg`
      const p = parseLine(line)
      setLog((l) => [{ t: Date.now(), line, kg: p ? p.kg : null, stable: !!p?.stable }, ...l].slice(0, 40))
    }, 350)
    return () => window.clearInterval(id)
  }, [run, r, dara])

  // Kararlı okuma: art arda 3 ST okuması ±0,02 kg içinde ve sıfırdan büyük
  const last3 = log.slice(0, 3)
  const stableNow = last3.length === 3 && last3.every((x) => x.stable && x.kg !== null && x.kg > 1) && Math.max(...last3.map((x) => x.kg!)) - Math.min(...last3.map((x) => x.kg!)) <= 0.02
  const brut = stableNow ? last3[0].kg! : null
  const net = brut !== null ? brut - dara : null

  useEffect(() => {
    if (net === null) { if (log[0] && log[0].kg !== null && log[0].kg < 0.5) setLocked(null); return }
    if (!locked) {
      setLocked({ kg: Math.round(net * 100) / 100, seri: `L24${String(seq.current++).padStart(6, '0')}` })
    }
  }, [net, locked, log])

  const shown = locked ?? (net !== null ? { kg: net, seri: '—' } : null)
  const ok = shown ? Math.abs(shown.kg - hedef) <= tol : false
  const code = shown && locked ? zpl({ urun: 'FLANS GOVDE DN80 PN16', lot: '24-118', net: locked.kg, dara, ok, seri: locked.seri }) : ''

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Port" value="COM3" sub="9600 baud · 8N1" />
        <Stat label="Anlık brüt" value={log[0]?.kg != null ? `${nf(log[0].kg, 2)} kg` : '—'} tone={log[0]?.stable ? 'ink' : 'accent'} sub={log[0]?.stable ? 'ST — durgun' : 'US — salınımda'} />
        <Stat label="Kararlı net" value={net !== null ? `${nf(net, 2)} kg` : 'bekleniyor'} tone={net !== null ? 'ok' : 'ink'} sub="3 okuma, ±0,02 kg" />
        <Stat label="Tolerans" value={shown ? (ok ? 'UYGUN' : 'RED') : '—'} tone={shown ? (ok ? 'ok' : 'alert') : 'ink'} sub={`${nf(hedef, 2)} ± ${nf(tol, 2)} kg`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr_1.15fr]">
        <Panel
          title="Seri hat akışı"
          right={
            <button type="button" onClick={() => setRun((v) => !v)} className="flex items-center gap-1.5 rounded-md border border-line bg-base px-2.5 py-1 text-xs text-ink hover:border-accent">
              {run ? <Pause size={13} /> : <Play size={13} />}{run ? 'Duraklat' : 'Sürdür'}
            </button>
          }
        >
          <div className="grid grid-cols-3 gap-3 border-b border-line p-4">
            <NumField label="Hedef" unit="kg" step={0.05} value={hedef} onChange={setHedef} min={0.1} max={500} />
            <NumField label="Tolerans" unit="± kg" step={0.01} value={tol} onChange={setTol} min={0.01} max={5} />
            <NumField label="Dara" unit="kg" step={0.01} value={dara} onChange={setDara} min={0} max={50} />
          </div>
          <div className="mono h-[264px] overflow-hidden bg-base/70 px-4 py-3 text-[12px] leading-[1.6]">
            {log.map((x, i) => (
              <div key={x.t + '-' + i} className={`flex gap-4 ${i === 0 ? 'text-ink' : 'text-dim'}`}>
                <span className="tabular w-[70px] text-dim">{new Date(x.t).toLocaleTimeString('tr-TR')}</span>
                <span className={x.stable ? '' : 'text-accent/80'}>{x.line}</span>
                <span className="ml-auto">{x.kg === null ? 'ayrıştırılamadı' : x.stable ? 'ST' : 'US'}</span>
              </div>
            ))}
            {!log.length && <div className="text-dim">Akış duraklatıldı.</div>}
          </div>
        </Panel>

        <Panel title="Etiket önizleme · 100 × 60 mm · 203 dpi">
          <div className="p-4">
            <div className="mx-auto aspect-[100/60] w-full max-w-[460px] rounded-sm bg-white p-[4%] text-[#0A0A0A] shadow-lg">
              {shown && locked ? (
                <div className="flex h-full flex-col">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="text-[15px] font-semibold leading-tight">FLANŞ GÖVDE DN80 PN16</div>
                      <div className="mono mt-0.5 text-[10px] text-[#6B6B6B]">LOT 24-118 · SERİ {locked.seri}</div>
                    </div>
                    <div className={`flex items-center gap-1 rounded-sm border-2 px-2 py-0.5 text-[12px] font-bold ${ok ? 'border-[#0A0A0A]' : 'border-[#F85149] text-[#F85149]'}`}>
                      {ok ? <CheckCircle2 size={13} /> : <XCircle size={13} />}{ok ? 'UYGUN' : 'RED'}
                    </div>
                  </div>
                  <div className="mono tabular mt-1 text-[38px] font-semibold leading-none">{nf(locked.kg, 2)}<span className="ml-1 text-[18px]">kg</span></div>
                  <div className="mono text-[10px] text-[#6B6B6B]">DARA {nf(dara, 2)} kg · BRÜT {nf(locked.kg + dara, 2)} kg</div>
                  <div className="mt-auto">
                    <Barcode text={locked.seri} />
                    <div className="mono text-center text-[10px] tracking-[0.2em]">{locked.seri}</div>
                  </div>
                </div>
              ) : (
                <div className="flex h-full items-center justify-center text-sm text-[#6B6B6B]">Kararlı okuma bekleniyor…</div>
              )}
            </div>
            <div className="mt-4">
              <Label>Yazıcıya giden ZPL</Label>
              <pre className="mono max-h-[150px] overflow-auto rounded-md border border-line bg-base p-3 text-[11px] leading-relaxed text-mute">{code || '; etiket kilitlenince ZPL burada oluşur'}</pre>
              <div className="mono mt-2 flex items-center gap-2 text-[11px] text-dim"><Printer size={13} />Kefe boşalınca kilit çözülür, sonraki parça yeni seri numarası alır.</div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  )
}
