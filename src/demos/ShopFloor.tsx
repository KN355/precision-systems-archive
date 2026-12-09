import { useMemo, useState } from 'react'
import { AlertTriangle } from 'lucide-react'
import { Panel, Seg, Stat, Table, nf } from '../lib/ui'

// Atölye planlayıcı: iş emirlerini CNC / lazer / abkant hatlarına sonlu kapasiteyle yerleştirir,
// darboğazı ve teslim riskini gösterir. Yerleştirme: teslim tarihine göre sıralı, en erken boş makine.

type Mak = 'LAZER-1' | 'LAZER-2' | 'ABKANT-1' | 'ABKANT-2' | 'CNC-1' | 'KAYNAK-1'
interface Op { mak: Mak[]; sure: number }
interface Job { id: string; teslim: number; ops: Op[] }
interface Slot { job: string; mak: Mak; bas: number; bit: number; op: number }

const MAKS: Mak[] = ['LAZER-1', 'LAZER-2', 'ABKANT-1', 'ABKANT-2', 'CNC-1', 'KAYNAK-1']

// süre ve teslim: çalışma saati cinsinden (vardiya = 8 sa)
const JOBS: Job[] = [
  { id: 'İE-2411', teslim: 30, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 5 }, { mak: ['ABKANT-1', 'ABKANT-2'], sure: 6 }, { mak: ['KAYNAK-1'], sure: 7 }] },
  { id: 'İE-2412', teslim: 22, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 3 }, { mak: ['ABKANT-1', 'ABKANT-2'], sure: 4 }] },
  { id: 'İE-2413', teslim: 44, ops: [{ mak: ['CNC-1'], sure: 9 }, { mak: ['KAYNAK-1'], sure: 5 }] },
  { id: 'İE-2414', teslim: 26, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 6 }, { mak: ['CNC-1'], sure: 7 }, { mak: ['KAYNAK-1'], sure: 4 }] },
  { id: 'İE-2415', teslim: 18, ops: [{ mak: ['LAZER-2'], sure: 4 }, { mak: ['ABKANT-2'], sure: 3 }] },
  { id: 'İE-2416', teslim: 40, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 7 }, { mak: ['ABKANT-1'], sure: 8 }, { mak: ['KAYNAK-1'], sure: 6 }] },
  { id: 'İE-2417', teslim: 34, ops: [{ mak: ['CNC-1'], sure: 11 }] },
  { id: 'İE-2418', teslim: 28, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 2 }, { mak: ['ABKANT-1', 'ABKANT-2'], sure: 5 }, { mak: ['KAYNAK-1'], sure: 8 }] },
  { id: 'İE-2419', teslim: 48, ops: [{ mak: ['LAZER-1', 'LAZER-2'], sure: 4 }, { mak: ['CNC-1'], sure: 6 }] },
  { id: 'İE-2420', teslim: 36, ops: [{ mak: ['ABKANT-1', 'ABKANT-2'], sure: 6 }, { mak: ['KAYNAK-1'], sure: 5 }] },
]

// Takvim saati <-> çalışma saati: vardiya sayısına göre günde 8 ya da 16 çalışma saati.
export function schedule(jobs: Job[], perDay: number) {
  const free = new Map<Mak, number>(MAKS.map((m) => [m, 0]))
  const slots: Slot[] = []
  const order = [...jobs].sort((a, b) => a.teslim - b.teslim)
  const bitis = new Map<string, number>()
  for (const j of order) {
    let t = 0
    j.ops.forEach((op, oi) => {
      // en erken başlayabilen uygun makine
      let best: Mak = op.mak[0]
      let bs = Infinity
      for (const m of op.mak) { const s = Math.max(t, free.get(m)!); if (s < bs) { bs = s; best = m } }
      const bit = bs + op.sure
      slots.push({ job: j.id, mak: best, bas: bs, bit, op: oi })
      free.set(best, bit)
      t = bit
    })
    bitis.set(j.id, t)
  }
  // teslim saatleri takvim günü olarak tanımlı: teslim(gün*8 sa referans) -> perDay'e göre çalışma saati
  const res = jobs.map((j) => {
    const teslimCal = (j.teslim / 8) * perDay
    const bit = bitis.get(j.id)!
    return { id: j.id, teslimGun: j.teslim / 8, bit, bitGun: bit / perDay, slack: teslimCal - bit }
  })
  const yuk = MAKS.map((m) => ({ m, h: slots.filter((s) => s.mak === m).reduce((a, s) => a + s.bit - s.bas, 0) }))
  const span = Math.max(...slots.map((s) => s.bit))
  return { slots, res, yuk, span }
}

const COLORS = ['#C6F135', '#58A6FF', '#0EA5E9', '#6366F1', '#14B8A6', '#2563EB', '#0891B2', '#4F46E5', '#0284C7', '#1D4ED8']

export default function ShopFloor() {
  const [vardiya, setVardiya] = useState<'1' | '2'>('1')
  const perDay = vardiya === '1' ? 8 : 16
  const { slots, res, yuk, span } = useMemo(() => schedule(JOBS, perDay), [perDay])
  const [hover, setHover] = useState<string | null>(null)

  const darbogaz = [...yuk].sort((a, b) => b.h - a.h)[0]
  const gec = res.filter((r) => r.slack < 0)
  const riskli = res.filter((r) => r.slack >= 0 && r.slack < 8)
  const days = Math.ceil(span / perDay)
  const W = 100 / Math.max(days * perDay, 1)

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Stat label="Toplam süre" value={`${nf(span / perDay, 1)} gün`} sub={`${nf(span)} çalışma saati`} />
        <Stat label="Darboğaz" value={darbogaz.m} tone="alert" sub={`${darbogaz.h} sa yük · %${nf((darbogaz.h / span) * 100, 0)} doluluk`} />
        <Stat label="Geciken iş" value={String(gec.length)} tone={gec.length ? 'alert' : 'ok'} sub={gec.length ? gec.map((g) => g.id).join(', ') : 'yok'} />
        <Stat label="Risk (pay < 8 sa)" value={String(riskli.length)} tone={riskli.length ? 'accent' : 'ok'} sub={riskli.length ? riskli.map((g) => g.id).join(', ') : 'yok'} />
      </div>

      <Panel title="Makine planı" right={<Seg size="sm" value={vardiya} onChange={setVardiya} options={[{ v: '1', l: 'Tek vardiya' }, { v: '2', l: 'Çift vardiya' }]} />}>
        <div className="overflow-x-auto p-4">
          <div className="min-w-[760px]">
            <div className="mono ml-[92px] flex text-[10px] text-dim">
              {Array.from({ length: days }, (_, d) => (
                <div key={d} style={{ width: `${W * perDay}%` }} className="border-l border-line pl-1">G{d + 1}</div>
              ))}
            </div>
            {MAKS.map((m) => (
              <div key={m} className="mt-1.5 flex items-center">
                <div className={`mono w-[92px] shrink-0 text-[11px] ${m === darbogaz.m ? 'text-alert' : 'text-mute'}`}>{m}</div>
                <div className="relative h-8 flex-1 rounded-sm bg-base">
                  {Array.from({ length: days }, (_, d) => (
                    <div key={d} className="absolute top-0 h-full border-l border-line/60" style={{ left: `${d * perDay * W}%` }} />
                  ))}
                  {slots.filter((s) => s.mak === m).map((s) => {
                    const ji = JOBS.findIndex((j) => j.id === s.job)
                    const r = res.find((x) => x.id === s.job)!
                    const late = r.slack < 0
                    return (
                      <div
                        key={s.job + s.op}
                        onMouseEnter={() => setHover(s.job)}
                        onMouseLeave={() => setHover(null)}
                        title={`${s.job} · işlem ${s.op + 1} · ${s.bas}–${s.bit} sa`}
                        className="mono absolute top-1 flex h-6 items-center overflow-hidden rounded-[3px] px-1.5 text-[10px] text-white transition-opacity"
                        style={{
                          left: `${s.bas * W}%`, width: `${(s.bit - s.bas) * W}%`,
                          background: late ? '#F85149' : COLORS[ji % COLORS.length],
                          opacity: hover && hover !== s.job ? 0.25 : 1,
                          outline: hover === s.job ? '1px solid #F5F5F5' : 'none',
                        }}
                      >
                        {s.job.slice(3)}
                      </div>
                    )
                  })}
                </div>
              </div>
            ))}
          </div>
        </div>
      </Panel>

      <div className="grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Panel title="Teslim durumu">
          <Table
            head={['İş emri', 'Teslim', 'Biter', 'Pay', 'Durum']}
            align={['l', 'r', 'r', 'r', 'l']}
            rows={[...res].sort((a, b) => a.slack - b.slack).map((r) => [
              <span className="mono">{r.id}</span>,
              `${nf(r.teslimGun, 1)}. gün`,
              `${nf(r.bitGun, 1)}. gün`,
              <span className={r.slack < 0 ? 'text-alert' : r.slack < 8 ? 'text-accent' : 'text-ok'}>{r.slack > 0 ? '+' : ''}{nf(r.slack)} sa</span>,
              r.slack < 0 ? <span className="flex items-center gap-1 text-alert"><AlertTriangle size={13} />Gecikir</span> : r.slack < 8 ? <span className="text-accent">Riskli</span> : <span className="text-dim">Zamanında</span>,
            ])}
          />
        </Panel>
        <Panel title="Makine yükü">
          <div className="space-y-2.5 p-4">
            {yuk.map((y) => (
              <div key={y.m} className="grid grid-cols-[80px_1fr_56px] items-center gap-3">
                <span className="mono text-[11px] text-mute">{y.m}</span>
                <div className="h-3 overflow-hidden rounded-sm bg-base">
                  <div className="h-full rounded-sm" style={{ width: `${(y.h / span) * 100}%`, background: y.m === darbogaz.m ? '#F85149' : '#C6F135' }} />
                </div>
                <span className="mono tabular text-right text-xs text-ink">{y.h} sa</span>
              </div>
            ))}
            <p className="pt-2 text-xs leading-relaxed text-mute">
              Kural: teslimi en yakın iş önce yerleşir, her işlem uygun makineler arasında en erken boşalana gider. Vardiya değişince takvim günleri yeniden hesaplanır.
            </p>
          </div>
        </Panel>
      </div>
    </div>
  )
}
