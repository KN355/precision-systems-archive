import { useMemo, useState } from 'react'
import { Panel, Seg, Stat, Table } from '../lib/ui'

// Eski kontrol kartı tersine mühendislik: Eurocard 160 × 100 mm, DIN 41612 (a/c sıraları, 2 × 32 pin).
// Bir pine tıklanınca o hat ve bağlı parçalar vurgulanır; parça tablosu ömür durumuna ve yedek
// öneri riskine göre süzülür. Hat listesi kartın ölçülerek çıkarılmış netlistinden gelir.

export type Risk = 'Yüksek' | 'Orta' | 'Düşük' | '—'

export function pinNet(row: 'a' | 'c', i: number): string {
  if (i === 1 || i === 32) return 'GND'
  if (i === 2) return '+5V'
  if (i === 31) return '+24V'
  if (row === 'a') {
    if (i >= 3 && i <= 10) return `D${i - 3}`
    if (i >= 11 && i <= 18) return `A${i - 3}`
    if (i >= 19 && i <= 26) return `DI${i - 19}`
    return 'NC'
  }
  if (i >= 3 && i <= 10) return `A${i - 3}`
  const c: Record<number, string> = { 11: '/RD', 12: '/WR', 13: '/CS_IO', 14: '/RESET', 15: 'CLK', 16: '/INT', 25: 'RS232_TX', 26: 'RS232_RX' }
  if (c[i]) return c[i]
  if (i >= 17 && i <= 24) return `DO${i - 17}`
  return 'NC'
}

// Hat → bağlı parçalar
export function netParts(net: string): string[] {
  if (net === 'GND' || net === '+5V') return ['U1', 'U2', 'U3', 'U4', 'U5', 'U6', 'U7', 'U8', 'U10']
  if (net === '+24V') return ['U8', 'U9', 'U11', 'K1', 'K2', 'K3', 'K4']
  if (/^D\d$/.test(net)) return ['U1', 'U2', 'U3', 'U4']
  if (/^A\d+$/.test(net)) { const n = Number(net.slice(1)); return n < 8 ? ['U1', 'U6', 'U2', 'U3'] : ['U1', 'U2', 'U3'] }
  if (net === '/RD' || net === '/WR') return ['U1', 'U2', 'U3', 'U4', 'U5']
  if (net === '/CS_IO') return ['U1', 'U5']
  if (net === '/RESET') return ['U1', 'U10']
  if (net === 'CLK') return ['U1', 'Y1']
  if (net === '/INT') return ['U1', 'U9']
  if (/^DI\d$/.test(net)) return ['U9', 'U5']
  if (/^DO\d$/.test(net)) return ['U5', 'U11', Number(net.slice(2)) < 4 ? `K${Number(net.slice(2)) + 1}` : 'U11']
  if (net.startsWith('RS232')) return ['U7', 'U1']
  return []
}

interface Part { ref: string; parca: string; durum: string; yedek: string; uyum: string; risk: Risk; x: number; y: number; w: number; h: number }
const PARTS: Part[] = [
  { ref: 'U1', parca: '8 bit MCU, DIP-40', durum: 'Ömür sonu', yedek: 'Güncel MCU + DIP-40 adaptör', uyum: 'Adaptör kartı', risk: 'Yüksek', x: 20, y: 15, w: 52, h: 15 },
  { ref: 'U2', parca: '27C256 EPROM', durum: 'Ömür sonu', yedek: 'Paralel Flash, aynı yerleşim', uyum: 'Pin uyumlu', risk: 'Orta', x: 20, y: 38, w: 36, h: 13 },
  { ref: 'U3', parca: '62256 SRAM 32K×8', durum: 'Son alım', yedek: 'Güncel 32K×8 SRAM', uyum: 'Pin uyumlu', risk: 'Düşük', x: 20, y: 58, w: 36, h: 13 },
  { ref: 'U4', parca: '74LS245 tampon', durum: 'Son alım', yedek: '74HCT245', uyum: 'Pin uyumlu', risk: 'Düşük', x: 65, y: 38, w: 22, h: 8 },
  { ref: 'U5', parca: '74LS245 tampon', durum: 'Son alım', yedek: '74HCT245', uyum: 'Pin uyumlu', risk: 'Düşük', x: 65, y: 50, w: 22, h: 8 },
  { ref: 'U6', parca: '74LS373 mandal', durum: 'Son alım', yedek: '74HCT373', uyum: 'Pin uyumlu', risk: 'Düşük', x: 65, y: 62, w: 22, h: 8 },
  { ref: 'U7', parca: 'RS232 sürücü', durum: 'Son alım', yedek: '3,3/5 V uyumlu sürücü', uyum: 'Pin uyumlu', risk: 'Orta', x: 96, y: 15, w: 18, h: 8 },
  { ref: 'U8', parca: '7805 regülatör', durum: 'Aktif', yedek: 'Anahtarlamalı modül', uyum: 'Ayak uyumlu', risk: 'Düşük', x: 120, y: 12, w: 10, h: 12 },
  { ref: 'U9', parca: '4N35 optokuplör ×8', durum: 'Aktif', yedek: '—', uyum: '—', risk: '—', x: 96, y: 38, w: 36, h: 8 },
  { ref: 'U10', parca: 'Reset devresi, TO-92', durum: 'Ömür sonu', yedek: 'SOT-23 + adaptör', uyum: 'Adaptör', risk: 'Orta', x: 96, y: 26, w: 6, h: 6 },
  { ref: 'U11', parca: 'Darlington dizisi, DIP-16', durum: 'Aktif', yedek: '—', uyum: '—', risk: '—', x: 96, y: 54, w: 22, h: 8 },
  { ref: 'K1', parca: 'Reed röle, DIP-14', durum: 'Ömür sonu', yedek: 'SIL reed röle', uyum: 'Yerleşim değişir', risk: 'Orta', x: 20, y: 82, w: 18, h: 9 },
  { ref: 'K2', parca: 'Reed röle, DIP-14', durum: 'Ömür sonu', yedek: 'SIL reed röle', uyum: 'Yerleşim değişir', risk: 'Orta', x: 44, y: 82, w: 18, h: 9 },
  { ref: 'K3', parca: 'Reed röle, DIP-14', durum: 'Ömür sonu', yedek: 'SIL reed röle', uyum: 'Yerleşim değişir', risk: 'Orta', x: 68, y: 82, w: 18, h: 9 },
  { ref: 'K4', parca: 'Reed röle, DIP-14', durum: 'Ömür sonu', yedek: 'SIL reed röle', uyum: 'Yerleşim değişir', risk: 'Orta', x: 92, y: 82, w: 18, h: 9 },
  { ref: 'Y1', parca: '4 MHz kristal, HC-49', durum: 'Aktif', yedek: '—', uyum: '—', risk: '—', x: 78, y: 18, w: 10, h: 5 },
  { ref: 'C1–C4', parca: 'Tantal kondansatör', durum: 'Aktif', yedek: 'MLCC / polimer', uyum: 'Ayak uyumlu', risk: 'Düşük', x: 120, y: 30, w: 8, h: 5 },
]

const RISK_C: Record<Risk, string> = { 'Yüksek': 'text-alert', 'Orta': 'text-[#D29922]', 'Düşük': 'text-ok', '—': 'text-dim' }
const pinY = (i: number) => 10 + (i - 1) * 2.54

export default function Pcb02() {
  const [pin, setPin] = useState<{ row: 'a' | 'c'; i: number } | null>({ row: 'a', i: 3 })
  const [filtre, setFiltre] = useState<'hepsi' | 'Yüksek' | 'Orta' | 'Düşük'>('hepsi')

  const net = pin ? pinNet(pin.row, pin.i) : null
  const parts = useMemo(() => (net ? netParts(net) : []), [net])
  const sameNet = useMemo(() => {
    if (!net || net === 'NC') return [] as { row: 'a' | 'c'; i: number }[]
    const out: { row: 'a' | 'c'; i: number }[] = []
    for (const row of ['a', 'c'] as const) for (let i = 1; i <= 32; i++) if (pinNet(row, i) === net) out.push({ row, i })
    return out
  }, [net])

  const rows = PARTS.filter((p) => filtre === 'hepsi' || p.risk === filtre)
  const eol = PARTS.filter((p) => p.durum === 'Ömür sonu').length
  const kullanilan = (['a', 'c'] as const).reduce((n, row) => n + Array.from({ length: 32 }, (_, k) => pinNet(row, k + 1)).filter((x) => x !== 'NC').length, 0)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Konnektör" value="DIN 41612" sub={`${kullanilan} / 64 pin kullanılıyor`} />
        <Stat label="Seçili hat" value={net ?? '—'} tone="accent" sub={pin ? `pin ${pin.row}${pin.i}` : 'bir pine tıklayın'} />
        <Stat label="Ömür sonu parça" value={String(eol)} tone="alert" sub={`${PARTS.length} kalem içinde`} />
        <Stat label="Yüksek risk" value={String(PARTS.filter((p) => p.risk === 'Yüksek').length)} tone="alert" sub="adaptör kartı gerekir" />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.25fr_1fr]">
        <Panel title="Eurocard 160 × 100 mm · pin haritası">
          <div className="space-y-3 p-4">
            <svg viewBox="-2 -2 166 104" className="w-full rounded-md bg-base" role="img" aria-label="Kart yerleşimi ve konnektör pinleri">
              <rect x={0} y={0} width={160} height={100} rx={1.5} fill="#1B2A1F" stroke="#3A3A3A" strokeWidth={0.4} />
              {/* ratsnest: seçili pinden bağlı parçalara */}
              {pin && parts.map((r) => {
                const p = PARTS.find((x) => x.ref === r)
                if (!p) return null
                const px = pin.row === 'a' ? 150 : 155
                return <line key={r} x1={px} y1={pinY(pin.i)} x2={p.x + p.w / 2} y2={p.y + p.h / 2} stroke="#C6F135" strokeWidth={0.35} strokeDasharray="1.2 1" opacity={0.9} />
              })}
              {PARTS.map((p) => {
                const on = parts.includes(p.ref)
                return (
                  <g key={p.ref}>
                    <rect x={p.x} y={p.y} width={p.w} height={p.h} rx={0.6} fill={on ? '#0B2540' : '#0F0F0F'} stroke={on ? '#C6F135' : p.durum === 'Ömür sonu' ? '#F85149' : '#6B6B6B'} strokeWidth={on ? 0.6 : 0.35} />
                    <text x={p.x + p.w / 2} y={p.y + p.h / 2 + 1.2} textAnchor="middle" fill={on ? '#F5F5F5' : '#9A9A9A'} fontSize={3.2} fontFamily="JetBrains Mono">{p.ref}</text>
                  </g>
                )
              })}
              <rect x={147} y={6} width={11} height={88} rx={0.8} fill="#0A0A0A" stroke="#3A3A3A" strokeWidth={0.3} />
              {(['a', 'c'] as const).map((row) =>
                Array.from({ length: 32 }, (_, k) => {
                  const i = k + 1
                  const n = pinNet(row, i)
                  const sel = pin?.row === row && pin.i === i
                  const same = sameNet.some((s) => s.row === row && s.i === i)
                  return (
                    <circle
                      key={row + i}
                      cx={row === 'a' ? 150 : 155}
                      cy={pinY(i)}
                      r={sel ? 1.1 : 0.85}
                      fill={sel ? '#C6F135' : same ? '#58A6FF' : n === 'NC' ? '#3A3A3A' : '#C08040'}
                      className="cursor-pointer"
                      onClick={() => setPin({ row, i })}
                    >
                      <title>{`${row}${i} · ${n}`}</title>
                    </circle>
                  )
                }),
              )}
              <text x={150} y={4.5} textAnchor="middle" fill="#9A9A9A" fontSize={2.8} fontFamily="JetBrains Mono">a</text>
              <text x={155} y={4.5} textAnchor="middle" fill="#9A9A9A" fontSize={2.8} fontFamily="JetBrains Mono">c</text>
            </svg>
            <div className="mono flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-dim">
              <span>Bağlı parçalar: <span className="text-ink">{parts.length ? parts.join(', ') : '—'}</span></span>
              <span>Aynı hattaki pinler: <span className="text-ink">{sameNet.length ? sameNet.map((s) => s.row + s.i).join(', ') : '—'}</span></span>
            </div>
            <p className="text-xs leading-relaxed text-dim">Kırmızı çerçeveli parçalar ömür sonu. Pinler ölçülerek çıkarılmış hat listesine göre renklenir; gri pinler boş.</p>
          </div>
        </Panel>

        <Panel title="Parça durumu ve yedek önerisi" right={<Seg size="sm" value={filtre} onChange={setFiltre} options={[{ v: 'hepsi', l: 'Tümü' }, { v: 'Yüksek', l: 'Yüksek' }, { v: 'Orta', l: 'Orta' }, { v: 'Düşük', l: 'Düşük' }]} />}>
          <Table
            head={['Ref', 'Parça', 'Durum', 'Yedek', 'Risk']}
            rows={rows.map((p) => [
              <span className={`mono ${parts.includes(p.ref) ? 'text-accent' : ''}`}>{p.ref}</span>,
              <span className="text-xs">{p.parca}</span>,
              <span className={`text-xs ${p.durum === 'Ömür sonu' ? 'text-alert' : p.durum === 'Son alım' ? 'text-[#D29922]' : 'text-mute'}`}>{p.durum}</span>,
              <span className="text-xs text-mute">{p.yedek}{p.uyum !== '—' && <span className="block text-dim">{p.uyum}</span>}</span>,
              <span className={`mono text-xs ${RISK_C[p.risk]}`}>{p.risk}</span>,
            ])}
          />
        </Panel>
      </div>
    </div>
  )
}
