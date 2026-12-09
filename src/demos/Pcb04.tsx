import { useEffect, useMemo, useState } from 'react'
import { Panel, Seg, Stat, Table, nf, rng } from '../lib/ui'

// Analog giriş kartı: 4–20 mA kanallar 250 Ω şöntle 1–5 V'a, 0–10 V kanallar ÷2 bölücüyle 0–5 V'a iner.
// 24 bit ADC, Vref = 5 V → LSB = 5 / 2^24 = 0,298 µV. Akım arızası NAMUR NE43'e göre sınıflanır:
// 3,8–20,5 mA ölçüm aralığı, ≤ 3,6 mA ya da ≥ 21,0 mA arıza. Değerler Modbus RTU (fonksiyon 03)
// tutucu kayıtlarına float32 (ABCD) olarak yazılır; çerçeve sonuna CRC-16/MODBUS eklenir.

export const VREF = 5
export const BITS = 24
export const LSB = VREF / 2 ** BITS

export type Namur = 'ok' | 'alt' | 'ust' | 'kopuk' | 'kisa'
export function namur(mA: number): Namur {
  if (mA <= 3.6) return 'kopuk'
  if (mA >= 21.0) return 'kisa'
  if (mA < 3.8) return 'alt'
  if (mA > 20.5) return 'ust'
  return 'ok'
}

export function crc16(bytes: number[]) {
  let crc = 0xffff
  for (const b of bytes) {
    crc ^= b & 0xff
    for (let i = 0; i < 8; i++) crc = crc & 1 ? (crc >>> 1) ^ 0xa001 : crc >>> 1
  }
  return crc // düşük bayt önce gönderilir
}

export function f32abcd(v: number) {
  const dv = new DataView(new ArrayBuffer(4))
  dv.setFloat32(0, v, false)
  return [dv.getUint8(0), dv.getUint8(1), dv.getUint8(2), dv.getUint8(3)]
}

// Fonksiyon 03 yanıtı: [adres, 0x03, bayt sayısı, veri..., CRC düşük, CRC yüksek]
export function frame(addr: number, regs: number[]) {
  const data = regs.flatMap((r) => [(r >> 8) & 0xff, r & 0xff])
  const body = [addr, 0x03, data.length, ...data]
  const c = crc16(body)
  return [...body, c & 0xff, (c >> 8) & 0xff]
}

const NAMUR_TXT: Record<Namur, string> = { ok: 'Normal', alt: 'Alt doyum', ust: 'Üst doyum', kopuk: 'Hat kopuk', kisa: 'Kısa devre' }

interface Ch { ad: string; tip: 'mA' | 'V'; aralik: [number, number]; birim: string; nominal: number }
const KANALLAR: Ch[] = [
  { ad: 'AI1 Basınç', tip: 'mA', aralik: [0, 16], birim: 'bar', nominal: 12.4 },
  { ad: 'AI2 Sıcaklık', tip: 'mA', aralik: [-50, 150], birim: '°C', nominal: 9.1 },
  { ad: 'AI3 Debi', tip: 'mA', aralik: [0, 40], birim: 'm³/h', nominal: 15.7 },
  { ad: 'AI4 Seviye', tip: 'V', aralik: [0, 5000], birim: 'mm', nominal: 6.35 },
]

const hex = (b: number) => b.toString(16).toUpperCase().padStart(2, '0')

export default function Pcb04() {
  const [ari, setAri] = useState<'yok' | 'kopuk' | 'kisa'>('yok')
  const [kanal, setKanal] = useState(0)
  const [tick, setTick] = useState(0)
  useEffect(() => {
    const id = window.setInterval(() => setTick((t) => t + 1), 500)
    return () => window.clearInterval(id)
  }, [])

  const okumalar = useMemo(() => {
    const r = rng(4020 + tick)
    return KANALLAR.map((c, i) => {
      // Kaynak: mA ya da V; ±3 µA / ±1,5 mV gürültü, yavaş sürüklenme
      const drift = Math.sin((tick + i * 7) / 9) * (c.tip === 'mA' ? 0.08 : 0.04)
      let src = c.nominal + drift + (r() - 0.5) * (c.tip === 'mA' ? 0.006 : 0.003)
      if (i === kanal && c.tip === 'mA') { if (ari === 'kopuk') src = 0; if (ari === 'kisa') src = 23 }
      const vAdc = c.tip === 'mA' ? (src / 1000) * 250 : src / 2
      const kod = Math.max(0, Math.min(2 ** BITS - 1, Math.round(vAdc / LSB)))
      const durum: Namur = c.tip === 'mA' ? namur(src) : 'ok'
      const oran = c.tip === 'mA' ? (src - 4) / 16 : src / 10
      const deger = c.aralik[0] + Math.max(0, Math.min(1, oran)) * (c.aralik[1] - c.aralik[0])
      return { c, src, vAdc, kod, durum, deger }
    })
  }, [tick, ari, kanal])

  const sec = okumalar[kanal]
  // Kayıt haritası: kanal başına 2 kayıt float32 + 1 durum kaydı (bit0 arıza, bit1 doyum)
  const regs = useMemo(() => {
    const w = f32abcd(sec.durum === 'kopuk' || sec.durum === 'kisa' ? NaN : sec.deger)
    const st = (sec.durum === 'kopuk' || sec.durum === 'kisa' ? 1 : 0) | (sec.durum === 'alt' || sec.durum === 'ust' ? 2 : 0)
    return [(w[0] << 8) | w[1], (w[2] << 8) | w[3], st]
  }, [sec])
  const fr = frame(1, regs)
  const crcOk = crc16(fr) === 0

  const hata = sec.durum === 'kopuk' || sec.durum === 'kisa'
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="ADC çözünürlüğü" value={`${BITS} bit`} sub={`LSB ${nf(LSB * 1e6, 3)} µV`} />
        <Stat label={sec.c.ad} value={hata ? '—' : `${nf(sec.deger, 2)} ${sec.c.birim}`} tone={hata ? 'alert' : 'accent'} sub={sec.c.tip === 'mA' ? `${nf(sec.src, 3)} mA` : `${nf(sec.src, 3)} V`} />
        <Stat label="NAMUR NE43" value={NAMUR_TXT[sec.durum]} tone={hata ? 'alert' : sec.durum === 'ok' ? 'ok' : 'accent'} sub="≤ 3,6 / ≥ 21,0 mA arıza" />
        <Stat label="Modbus CRC" value={crcOk ? 'Geçerli' : 'Hatalı'} tone={crcOk ? 'ok' : 'alert'} sub={`${hex(fr[fr.length - 2])} ${hex(fr[fr.length - 1])}`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1.2fr_1fr]">
        <Panel title="Kanal okumaları · 2 Hz" right={<Seg size="sm" value={ari} onChange={setAri} options={[{ v: 'yok', l: 'Normal' }, { v: 'kopuk', l: 'Hat kopuk' }, { v: 'kisa', l: 'Kısa devre' }]} />}>
          <Table
            head={['Kanal', 'Kaynak', 'ADC girişi', 'Kod', 'Değer', 'Durum']}
            align={['l', 'r', 'r', 'r', 'r', 'l']}
            rows={okumalar.map((o, i) => [
              <button type="button" onClick={() => setKanal(i)} className={`mono text-left text-xs ${i === kanal ? 'text-accent' : 'text-mute hover:text-ink'}`}>{o.c.ad}</button>,
              o.c.tip === 'mA' ? `${nf(o.src, 3)} mA` : `${nf(o.src, 3)} V`,
              `${nf(o.vAdc, 4)} V`,
              `0x${o.kod.toString(16).toUpperCase().padStart(6, '0')}`,
              o.durum === 'kopuk' || o.durum === 'kisa' ? '—' : `${nf(o.deger, 2)} ${o.c.birim}`,
              <span className={o.durum === 'ok' ? 'text-ok' : o.durum === 'kopuk' || o.durum === 'kisa' ? 'text-alert' : 'text-accent'}>{NAMUR_TXT[o.durum]}</span>,
            ])}
          />
          <p className="border-t border-line px-4 py-3 text-xs leading-relaxed text-dim">Arıza düğmeleri seçili akım kanalına uygulanır. Satırdaki kanal adına tıklayınca o kanalın Modbus çerçevesi sağda oluşur.</p>
        </Panel>

        <Panel title="Sinyal zinciri ve Modbus çerçevesi">
          <div className="space-y-4 p-4">
            <svg viewBox="0 0 400 96" className="w-full" role="img" aria-label="4-20 mA sinyal zinciri">
              {[
                { x: 4, t: 'Verici', s: sec.c.tip === 'mA' ? `${nf(sec.src, 2)} mA` : `${nf(sec.src, 2)} V` },
                { x: 104, t: sec.c.tip === 'mA' ? '250 Ω şönt' : '÷2 bölücü', s: `${nf(sec.vAdc, 3)} V` },
                { x: 204, t: 'Ön kuvvetlendirici', s: 'G = 1, RC 1 kHz' },
                { x: 304, t: '24 bit ADC', s: `0x${sec.kod.toString(16).toUpperCase().padStart(6, '0')}` },
              ].map((b, i) => (
                <g key={i}>
                  <rect x={b.x} y={22} width={88} height={44} rx={4} fill="#0A0A0A" stroke={i === 0 && hata ? '#F85149' : '#3A3A3A'} />
                  <text x={b.x + 44} y={40} textAnchor="middle" fill="#F5F5F5" fontSize={10} fontFamily="JetBrains Mono">{b.t}</text>
                  <text x={b.x + 44} y={56} textAnchor="middle" fill={i === 3 ? '#C6F135' : '#9A9A9A'} fontSize={10} fontFamily="JetBrains Mono">{b.s}</text>
                  {i < 3 && <path d={`M${b.x + 88} 44 L${b.x + 100} 44`} stroke="#C6F135" markerEnd="url(#ok4)" />}
                </g>
              ))}
              <defs><marker id="ok4" markerWidth={6} markerHeight={6} refX={5} refY={3} orient="auto"><path d="M0 0 L6 3 L0 6z" fill="#C6F135" /></marker></defs>
              <text x={200} y={88} textAnchor="middle" fill="#6B6B6B" fontSize={9} fontFamily="JetBrains Mono">Vref 5,000 V · LSB 0,298 µV · galvanik yalıtımlı SPI</text>
            </svg>

            <div>
              <div className="mono mb-1.5 text-[11px] uppercase tracking-[0.1em] text-dim">Yanıt · adres 01, fonksiyon 03, 3 kayıt</div>
              <div className="mono flex flex-wrap gap-1 rounded-md border border-line bg-base p-3 text-[12px]">
                {fr.map((b, i) => {
                  const cls = i === 0 ? 'text-mute' : i === 1 ? 'text-mute' : i === 2 ? 'text-dim' : i >= fr.length - 2 ? 'text-ok' : i >= 7 ? 'text-accent/70' : 'text-accent'
                  return <span key={i} className={`rounded-sm border border-line/60 px-1 ${cls}`}>{hex(b)}</span>
                })}
              </div>
              <div className="mono mt-2 grid grid-cols-2 gap-x-4 gap-y-1 text-[11px] text-dim">
                <span>40001–40002</span><span className="text-ink">float32 ABCD · {hata ? 'NaN' : nf(sec.deger, 3)}</span>
                <span>40003</span><span className="text-ink">durum 0b{regs[2].toString(2).padStart(2, '0')} (bit0 arıza, bit1 doyum)</span>
                <span>CRC-16</span><span className="text-ink">poly 0xA001, başlangıç 0xFFFF, düşük bayt önce</span>
              </div>
            </div>
          </div>
        </Panel>
      </div>
    </div>
  )
}
