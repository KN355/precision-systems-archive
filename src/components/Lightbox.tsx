import { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ChevronLeft, ChevronRight, X, ZoomIn, ZoomOut } from 'lucide-react'

export type LbItem =
  | { kind: 'img'; src: string; alt: string; caption?: string }
  | { kind: 'node'; node: ReactNode; alt: string; caption?: string }

interface Ctx { open: (items: LbItem[], index?: number) => void; isOpen: boolean }
const LbCtx = createContext<Ctx>({ open: () => {}, isOpen: false })
export const useLightbox = () => useContext(LbCtx)

export function LightboxProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<LbItem[] | null>(null)
  const [i, setI] = useState(0)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState({ x: 0, y: 0 })
  const drag = useRef<{ x: number; y: number; px: number; py: number } | null>(null)
  const closeBtn = useRef<HTMLButtonElement>(null)
  const lastFocus = useRef<HTMLElement | null>(null)

  const open = useCallback((list: LbItem[], index = 0) => {
    lastFocus.current = document.activeElement as HTMLElement
    setItems(list); setI(index); setZoom(1); setPan({ x: 0, y: 0 })
  }, [])
  const close = useCallback(() => { setItems(null); lastFocus.current?.focus?.() }, [])
  const go = useCallback((d: number) => {
    setItems((l) => { if (l) setI((v) => (v + d + l.length) % l.length); return l })
    setZoom(1); setPan({ x: 0, y: 0 })
  }, [])

  useEffect(() => {
    if (!items) return
    closeBtn.current?.focus()
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') { e.stopPropagation(); close() }
      else if (e.key === 'ArrowRight') { e.stopPropagation(); go(1) }
      else if (e.key === 'ArrowLeft') { e.stopPropagation(); go(-1) }
      else if (e.key === '+' || e.key === '=') setZoom((z) => Math.min(4, z + 0.5))
      else if (e.key === '-') setZoom((z) => Math.max(1, z - 0.5))
    }
    window.addEventListener('keydown', onKey, true)
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => { window.removeEventListener('keydown', onKey, true); document.body.style.overflow = prev }
  }, [items, close, go])

  const cur = items?.[i]

  return (
    <LbCtx.Provider value={{ open, isOpen: !!items }}>
      {children}
      {items && cur && (
        <div role="dialog" aria-modal="true" aria-label={cur.alt} className="fade-in fixed inset-0 z-[100] flex flex-col bg-[#05070BF2]">
          <div className="flex h-14 shrink-0 items-center justify-between gap-4 border-b border-line px-4">
            <div className="mono min-w-0 truncate text-xs text-mute">
              <span className="text-dim">{String(i + 1).padStart(2, '0')} / {String(items.length).padStart(2, '0')}</span>
              <span className="ml-3 text-ink">{cur.caption ?? cur.alt}</span>
            </div>
            <div className="flex items-center gap-1">
              {cur.kind === 'img' && (
                <>
                  <button type="button" aria-label="Uzaklaştır" onClick={() => { setZoom((z) => Math.max(1, z - 0.5)); setPan({ x: 0, y: 0 }) }} className="rounded-md p-2 text-mute hover:bg-card hover:text-ink"><ZoomOut size={18} /></button>
                  <span className="mono tabular w-12 text-center text-xs text-dim">{Math.round(zoom * 100)}%</span>
                  <button type="button" aria-label="Yakınlaştır" onClick={() => setZoom((z) => Math.min(4, z + 0.5))} className="rounded-md p-2 text-mute hover:bg-card hover:text-ink"><ZoomIn size={18} /></button>
                </>
              )}
              <button ref={closeBtn} type="button" aria-label="Kapat (ESC)" onClick={close} className="ml-2 rounded-md p-2 text-mute hover:bg-card hover:text-ink"><X size={20} /></button>
            </div>
          </div>
          <div
            className="relative flex min-h-0 flex-1 items-center justify-center overflow-hidden p-4 md:p-8"
            onClick={(e) => { if (e.target === e.currentTarget) close() }}
          >
            {cur.kind === 'img' ? (
              <img
                key={cur.src}
                src={cur.src}
                alt={cur.alt}
                draggable={false}
                onDoubleClick={() => { setZoom((z) => (z > 1 ? 1 : 2)); setPan({ x: 0, y: 0 }) }}
                onPointerDown={(e) => { if (zoom > 1) { drag.current = { x: e.clientX, y: e.clientY, px: pan.x, py: pan.y }; (e.target as HTMLElement).setPointerCapture(e.pointerId) } }}
                onPointerMove={(e) => { const d = drag.current; if (d) setPan({ x: d.px + e.clientX - d.x, y: d.py + e.clientY - d.y }) }}
                onPointerUp={() => { drag.current = null }}
                style={{ transform: `translate3d(${pan.x}px, ${pan.y}px, 0) scale(${zoom})`, cursor: zoom > 1 ? 'grab' : 'zoom-in' }}
                className="max-h-full max-w-full select-none rounded-md object-contain shadow-2xl transition-transform duration-150 will-change-transform"
              />
            ) : (
              <div className="max-h-full w-full max-w-6xl overflow-auto rounded-md">{cur.node}</div>
            )}
            {items.length > 1 && (
              <>
                <button type="button" aria-label="Önceki" onClick={() => go(-1)} className="absolute left-3 top-1/2 -translate-y-1/2 rounded-full border border-line bg-card/90 p-2.5 text-ink hover:border-accent"><ChevronLeft size={20} /></button>
                <button type="button" aria-label="Sonraki" onClick={() => go(1)} className="absolute right-3 top-1/2 -translate-y-1/2 rounded-full border border-line bg-card/90 p-2.5 text-ink hover:border-accent"><ChevronRight size={20} /></button>
              </>
            )}
          </div>
          <div className="mono flex h-9 shrink-0 items-center justify-center gap-6 border-t border-line text-[11px] text-dim">
            <span>← → gezin</span><span>ESC kapat</span>{cur.kind === 'img' && <span>Çift tık yakınlaştır</span>}
          </div>
        </div>
      )}
    </LbCtx.Provider>
  )
}
