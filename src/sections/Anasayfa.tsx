import { Suspense, lazy, useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { ArrowRight, Cpu, Download, Code2, ExternalLink, FileText, Package, ShieldCheck } from 'lucide-react'
import veri from '../data/donanim.json'
import { DEPO, DOSYALAR, MODBUS, UYGULAMALAR, indirmeAdresi, tr } from '../data/site'
import { useLightbox } from '../components/Lightbox'
import { CASES } from '../data/cases'

const Viewer = lazy(() => import('../three/Viewer'))
const PatlatmaHikayesi = lazy(() => import('./PatlatmaHikayesi'))

const k = veri.kart
const t = veri.reduktorTek
const i2 = veri.reduktorIki
const mh = veri.muhafaza

function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { el.classList.add('is-in'); io.disconnect() } }, { threshold: 0.12 })
    io.observe(el)
    return () => io.disconnect()
  }, [])
  return ref
}

function Reveal({ children, className = '' }: { children: ReactNode; className?: string }) {
  const ref = useReveal<HTMLDivElement>()
  return <div ref={ref} className={`reveal ${className}`}>{children}</div>
}

function Yukleniyor({ yukseklik = 'h-[440px] md:h-[560px]' }: { yukseklik?: string }) {
  return <div className={`${yukseklik} animate-pulse rounded-2xl border border-line bg-surface`} aria-label="Model yükleniyor" />
}

function Dugme({ href, children, birincil, indir, dis }: { href: string; children: ReactNode; birincil?: boolean; indir?: boolean; dis?: boolean }) {
  return (
    <a
      href={href}
      {...(indir ? { download: '' } : {})}
      {...(dis ? { target: '_blank', rel: 'noreferrer' } : {})}
      className={`inline-flex items-center gap-2 rounded-full px-5 py-2.5 text-[15px] font-medium transition-colors ${birincil ? 'bg-accent text-on-accent hover:bg-accent-hi active:bg-accent-lo' : 'border border-line2 text-ink hover:border-mute'}`}
    >
      {children}
    </a>
  )
}

function Dosya({ href, ad, ek }: { href: string; ad: string; ek: string }) {
  return (
    <a href={href} download className="group flex items-center justify-between gap-3 rounded-xl border border-line bg-card px-4 py-3 transition-colors hover:border-line2">
      <span className="flex items-center gap-3"><FileText size={16} className="text-mute group-hover:text-accent" /><span className="text-[14px] text-ink">{ad}</span></span>
      <span className="mono text-[11px] text-dim">{ek}</span>
    </a>
  )
}

function Olcu({ etiket, deger, kaynak }: { etiket: string; deger: ReactNode; kaynak?: string }) {
  return (
    <div className="border-t border-line pt-4">
      <div className="t-label text-dim">{etiket}</div>
      <div className="mt-1.5 text-[22px] font-semibold tracking-tight text-ink md:text-[26px]">{deger}</div>
      {kaynak && <div className="mono mt-1 text-[11px] text-dim">{kaynak}</div>}
    </div>
  )
}

function Baslik({ ust, baslik, alt, id }: { ust: string; baslik: ReactNode; alt?: ReactNode; id?: string }) {
  return (
    <Reveal className="max-w-3xl">
      <div id={id} className="t-label scroll-mt-24 text-accent">{ust}</div>
      <h2 className="t-headline mt-3">{baslik}</h2>
      {alt && <p className="t-lead mt-4 text-mute">{alt}</p>}
    </Reveal>
  )
}

function Hero() {
  return (
    <section className="glow-accent relative overflow-hidden">
      <div className="container-wide grid items-center gap-10 pt-16 pb-10 md:pt-24 lg:grid-cols-[1.05fr_1fr] lg:pb-20">
        <div>
          <div className="t-label text-accent">Mekanik · Elektronik · Yazılım</div>
          <h1 className="t-hero mt-5 max-w-[11ch]">Çizimden üretime.</h1>
          <p className="t-lead mt-6 max-w-xl text-mute">
            KiCad’de çizilip yönlendirilmiş bir endüstriyel sensör kartı, FreeCAD’de betikle modellenmiş iki redüktör ve indirilebilir dört
            masaüstü uygulaması. Sayfadaki her sayı kendi tasarım dosyasından okunur.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Dugme href="#projeler" birincil>Projeleri incele <ArrowRight size={16} /></Dugme>
            <Dugme href="#uygulamalar">Uygulamaları indir <Download size={16} /></Dugme>
          </div>
          <dl className="mt-12 grid max-w-xl grid-cols-2 gap-x-8 gap-y-5 sm:grid-cols-4">
            {[
              ['ERC · DRC', `${k.erc?.hata ?? 0} · ${k.drc.ihlal}`],
              ['Bileşen', String(k.footprint)],
              ['Oranlar', `${tr(t.oran)} · ${tr(i2.oran)}`],
              ['Uygulama', String(UYGULAMALAR.length)],
            ].map(([a, b]) => (
              <div key={a}><dt className="t-label text-dim">{a}</dt><dd className="mono mt-1 text-[20px] text-ink">{b}</dd></div>
            ))}
          </dl>
        </div>
        <figure className="relative m-0">
          <img src="./render/reduktor-tek-urun.webp" srcSet="./render/reduktor-tek-urun-sm.webp 800w, ./render/reduktor-tek-urun.webp 1800w" sizes="(min-width:1024px) 50vw, 100vw"
            alt="Tek kademe planet redüktör, Blender Cycles ile modelden render" className="aspect-[3/2] w-full rounded-3xl object-cover" fetchPriority="high" />
          <figcaption className="mono mt-2 text-[11px] text-dim">FreeCAD modelinden Blender Cycles render · □90 flanş, Ø22 k6 çıkış</figcaption>
        </figure>
      </div>
    </section>
  )
}

function KiCad() {
  const { open } = useLightbox()
  const sekmeler = [
    { id: 'sema', ad: 'Şema', src: './kicad/sema.webp', alt: 'Sensör düğümü şeması, KiCad 10 (A3, 8 blok)' },
    { id: 'ust', ad: 'Kart üst', src: './kicad/pcb-ust.webp', alt: 'Kartın üst yüzü, KiCad 3B görüntüsü' },
    { id: 'iso', ad: '3B', src: './kicad/pcb-iso.webp', alt: 'Kartın perspektif 3B görüntüsü' },
    { id: 'alt', ad: 'Kart alt', src: './kicad/pcb-alt.webp', alt: 'Kartın alt yüzü' },
  ]
  const [s, setS] = useState(0)
  const aktif = sekmeler[s]
  return (
    <div className="mt-14 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
      <div className="overflow-hidden rounded-2xl border border-line bg-surface">
        <div className="flex gap-1 border-b border-line p-2" role="tablist" aria-label="KiCad görünümleri">
          {sekmeler.map((x, i) => (
            <button key={x.id} type="button" role="tab" aria-selected={i === s} onClick={() => setS(i)}
              className={`rounded-full px-3.5 py-1.5 text-[13px] transition-colors ${i === s ? 'bg-ink text-on-accent' : 'text-mute hover:text-ink'}`}>{x.ad}</button>
          ))}
          <a href="./kicad/sema.svg" target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-1.5 rounded-full px-3 py-1.5 text-[12px] text-mute hover:text-ink">SVG <ExternalLink size={12} /></a>
        </div>
        <button type="button" onClick={() => open(sekmeler.map((x) => ({ kind: 'img' as const, src: x.src, alt: x.alt, caption: x.alt })), s)}
          className={`block w-full ${aktif.id === 'sema' ? 'bg-[#f5f4f0]' : ''}`} aria-label={`${aktif.alt} · büyüt`}>
          <img src={aktif.src} alt={aktif.alt} className={`w-full object-contain ${aktif.id === 'sema' ? 'aspect-[1.414/1]' : 'aspect-[10/7] p-4'}`} loading="lazy" />
        </button>
      </div>
      <div className="flex flex-col gap-6">
        <div className="grid grid-cols-2 gap-x-6 gap-y-5">
          <Olcu etiket="Kart" deger={`${tr(k.kart_mm[0])} × ${tr(k.kart_mm[1])} mm`} kaynak={`${k.katman} katman · ${tr(k.kalinlik_mm)} mm · ENIG`} />
          <Olcu etiket="Bileşen" deger={k.footprint} kaynak={`${k.smd} SMD · ${k.tht} THT · ${k.ped} ped`} />
          <Olcu etiket="Ağ · iz · via" deger={`${k.ag} · ${k.iz} · ${k.via}`} kaynak={`${tr(k.iz_mm)} mm iz, Freerouting`} />
          <Olcu etiket="ERC · DRC" deger={<span className="flex items-center gap-2"><ShieldCheck size={20} className="text-ok" />{k.erc?.ihlal ?? 0} · {k.drc.ihlal + k.drc.baglanmamis}</span>} kaynak="kicad-cli, tüm önem dereceleri" />
        </div>
        <div className="rounded-2xl border border-line bg-card p-5">
          <div className="t-label text-mute">Modbus RTU haritası</div>
          <table className="mt-3 w-full text-[12.5px]">
            <tbody>
              {MODBUS.map(([a, b, c]) => (
                <tr key={a} className="border-t border-line/70"><td className="mono py-1.5 pr-3 text-accent">{a}</td><td className="py-1.5 text-ink">{b}</td><td className="mono py-1.5 text-right text-dim">{c}</td></tr>
              ))}
            </tbody>
          </table>
          <p className="mt-3 text-[12px] text-dim">Aynı harita Modbus Saha Paneli uygulamasında kodlanmıştır.</p>
        </div>
      </div>
    </div>
  )
}

function Indirmeler({ children }: { children: ReactNode }) {
  return <div className="mt-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{children}</div>
}

function Cizim({ src, pdf, alt }: { src: string; pdf: string; alt: string }) {
  const { open } = useLightbox()
  return (
    <figure className="m-0 mt-10">
      <button type="button" onClick={() => open([{ kind: 'img', src, alt, caption: alt }])} className="block w-full overflow-hidden rounded-2xl border border-line bg-white" aria-label={`${alt} · büyüt`}>
        <img src={src.replace('.webp', '-sm.webp')} srcSet={`${src.replace('.webp', '-sm.webp')} 640w, ${src} 2000w`} sizes="(min-width:1024px) 60vw, 100vw" alt={alt} loading="lazy" className="w-full" />
      </button>
      <figcaption className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[12px] text-dim">
        <span>{alt}</span>
        <a href={pdf} download className="flex items-center gap-1.5 text-mute hover:text-ink"><Download size={13} />PDF (A3, vektörel)</a>
      </figcaption>
    </figure>
  )
}

function Projeler() {
  return (
    <section id="projeler" className="scroll-mt-16">
      {/* 1. Sensör düğümü */}
      <div className="container-wide py-24 md:py-32">
        <Baslik id="proje-sensor" ust="Proje 01 · KiCad 10 + FreeCAD"
          baslik={<>Endüstriyel sensör düğümü.</>}
          alt={<>ESP32-S3, iki kanal 4-20 mA, RS-485 Modbus ve USB-C servis girişi. Şema betikle üretildi, kart Freerouting ile yönlendirildi; muhafaza kartın STEP dosyasına göre modellendi.</>} />
        <Reveal className="mt-12">
          <Suspense fallback={<Yukleniyor />}>
            <Viewer
              baslik="Muhafaza ve kart"
              modeller={[
                { url: './models/muhafaza.glb' },
                { url: './models/sensor-kart.glb', konum: mh.kart_glb_ofset_m as [number, number, number], grupPatlat: mh.kart_patlat_m as [number, number, number] },
              ]}
              bom={mh.bom}
              kamera={[0.16, 0.14, 0.2]}
            />
          </Suspense>
        </Reveal>
        <KiCad />
        <Indirmeler>
          <Dosya href="./kicad/gerber.zip" ad="Gerber + delik" ek="ZIP" />
          <Dosya href="./kicad/sema.pdf" ad="Şema" ek="PDF" />
          <Dosya href="./kicad/pcb.pdf" ad="Kart çizimi" ek="PDF" />
          <Dosya href="./kicad/malzeme-listesi.csv" ad={`Malzeme listesi · ${k.bom_kalem} kalem`} ek="CSV" />
          <Dosya href="./step/sensor-kart.step.zip" ad="Kart 3B" ek="STEP" />
          <Dosya href="./step/muhafaza.step.zip" ad="Muhafaza 3B" ek="STEP" />
          <Dosya href="./cizim/muhafaza.pdf" ad="Muhafaza teknik resmi" ek="PDF" />
          <a href={`${DEPO}/tree/main/hardware`} target="_blank" rel="noreferrer" className="flex items-center justify-between gap-3 rounded-xl border border-line bg-card px-4 py-3 text-[14px] text-ink hover:border-line2"><span className="flex items-center gap-3"><Code2 size={16} className="text-mute" />Üreten betikler</span><ExternalLink size={13} className="text-dim" /></a>
        </Indirmeler>
        <Cizim src="./cizim/muhafaza.webp" pdf="./cizim/muhafaza.pdf" alt={`Muhafaza montaj resmi · ${tr(mh.dis_olcu_mm[0])} × ${tr(mh.dis_olcu_mm[1])} × ${tr(mh.dis_olcu_mm[2])} mm`} />
      </div>

      {/* 2. Tek kademe planet: kaydırmalı patlatma + inceleyici */}
      <div className="border-t border-line">
        <div className="container-wide pt-24 md:pt-32">
          <Baslik id="proje-planet" ust="Proje 02 · FreeCAD betiği"
            baslik={<>Tek kademe planet redüktör, <span className="whitespace-nowrap">i = {tr(t.oran)}.</span></>}
            alt={<>Evolvent profiller koddan üretilir; gezegenlerin kavrama açısı hesaplanır ve dişliler arası girişim her derlemede hacim olarak ölçülür.</>} />
        </div>
        <Suspense fallback={<div className="h-[100svh]" />}><PatlatmaHikayesi /></Suspense>
        <div className="container-wide pb-24 md:pb-32">
          <div className="grid grid-cols-2 gap-x-8 gap-y-6 md:grid-cols-4">
            <Olcu etiket="Çevrim oranı" deger={`i = ${tr(t.oran)}`} kaynak="1 + 72/18" />
            <Olcu etiket="Flanş · pilot" deger="□90 · Ø70 h7" kaynak="4 × M8, Ø100 bölüm dairesi" />
            <Olcu etiket="Çıkış mili" deger="Ø22 k6 × 36" kaynak="DIN 6885 A 6×6×28 kama" />
            <Olcu etiket="Kütle (hesap)" deger={`${tr(t.kutle_kg)} kg`} kaynak={`hacim × yoğunluk · boy ${tr(t.uzunluk_mm)} mm`} />
          </div>
          <Reveal className="mt-14">
            <Suspense fallback={<Yukleniyor />}>
              <Viewer baslik="Planet redüktör" modeller={[{ url: './models/reduktor-tek.glb' }]} bom={t.bom} donus={[0, 0, -Math.PI / 2]} kamera={[0.3, 0.16, 0.4]} />
            </Suspense>
          </Reveal>
          <Cizim src="./cizim/reduktor-tek.webp" pdf="./cizim/reduktor-tek.pdf" alt="Montaj resmi PSA-RED-01 · yarım kesit, çıkış görünüşü, patlatılmış görünüş" />
          <Indirmeler>
            <Dosya href="./step/reduktor-tek.step.zip" ad="Montaj 3B" ek="STEP" />
            <Dosya href="./cizim/reduktor-tek.pdf" ad="Teknik resim" ek="PDF" />
            <Dosya href="./models/reduktor-tek.glb" ad="Web modeli" ek="GLB" />
            <a href={`${DEPO}/blob/main/hardware/freecad/reduktor_tek.py`} target="_blank" rel="noreferrer" className="flex items-center justify-between gap-3 rounded-xl border border-line bg-card px-4 py-3 text-[14px] text-ink hover:border-line2"><span className="flex items-center gap-3"><Code2 size={16} className="text-mute" />reduktor_tek.py</span><ExternalLink size={13} className="text-dim" /></a>
          </Indirmeler>
        </div>
      </div>

      {/* 3. İki kademe */}
      <div className="border-t border-line">
        <div className="container-wide py-24 md:py-32">
          <Baslik id="proje-iki" ust="Proje 03 · FreeCAD betiği"
            baslik={<>İki kademe redüktör, <span className="whitespace-nowrap">i = {tr(i2.oran)}.</span></>}
            alt={<>(68/17) · (50/16): birinci kademe m = 2, ikinci kademe m = 3. Bölünmüş döküm gövde, konik makaralı çıkış rulmanları ve {i2.bom.length} kalemlik parça listesi.</>} />
          <Reveal className="mt-12">
            <Suspense fallback={<Yukleniyor />}>
              <Viewer baslik="İki kademe redüktör" modeller={[{ url: './models/reduktor-iki.glb' }]} bom={i2.bom} donus={[Math.PI / 2, 0, 0]} kamera={[0.55, 0.42, 0.75]} ilkPatlat={0.35} kenar={1.75} />
            </Suspense>
          </Reveal>
          <div className="mt-10 grid grid-cols-2 gap-x-8 gap-y-6 md:grid-cols-4">
            <Olcu etiket="Çevrim oranı" deger={`i = ${tr(i2.oran)}`} kaynak="(68/17) · (50/16)" />
            <Olcu etiket="Eksen mesafeleri" deger="85 · 99 mm" kaynak="a = m · (z₁ + z₂) / 2" />
            <Olcu etiket="Dış ölçü" deger={`${i2.dis_olcu_mm.join(' × ')}`} kaynak="mm, mil uçları dahil" />
            <Olcu etiket="Kütle (hesap)" deger={`${tr(i2.kutle_kg)} kg`} kaynak="EN-GJL-250 gövde" />
          </div>
          <Cizim src="./cizim/reduktor-iki.webp" pdf="./cizim/reduktor-iki.pdf" alt="Montaj resmi PSA-RED-02 · ön görünüş, bölüm düzlemi kesiti, patlatılmış görünüş" />
          <Indirmeler>
            <Dosya href="./step/reduktor-iki.step.zip" ad="Montaj 3B" ek="STEP" />
            <Dosya href="./cizim/reduktor-iki.pdf" ad="Teknik resim" ek="PDF" />
            <Dosya href="./models/reduktor-iki.glb" ad="Web modeli" ek="GLB" />
            <a href={`${DEPO}/blob/main/hardware/freecad/reduktor_iki.py`} target="_blank" rel="noreferrer" className="flex items-center justify-between gap-3 rounded-xl border border-line bg-card px-4 py-3 text-[14px] text-ink hover:border-line2"><span className="flex items-center gap-3"><Code2 size={16} className="text-mute" />reduktor_iki.py</span><ExternalLink size={13} className="text-dim" /></a>
          </Indirmeler>
        </div>
      </div>
    </section>
  )
}

function Uygulamalar() {
  const { open } = useLightbox()
  return (
    <section id="uygulamalar" className="scroll-mt-16 border-t border-line bg-surface">
      <div className="container-wide py-24 md:py-32">
        <Baslik ust="İndirilebilir uygulamalar · Windows"
          baslik={<>Dört masaüstü aracı. Kurulum gerekmez.</>}
          alt={<>İkisi C# / WPF (.NET 10), ikisi Python / PySide6. Her biri tek exe; kaynak kodu ve testleri depoda.</>} />
        <div className="mt-14 grid gap-6 md:grid-cols-2">
          {UYGULAMALAR.map((u) => {
            const d = DOSYALAR[u.klasor]
            const resimler = u.ekranlar.map((e) => ({ kind: 'img' as const, src: `./apps/${u.klasor}/${e.ad}.webp`, alt: `${u.ad} · ${e.alt}`, caption: `${u.ad} · ${e.alt}` }))
            return (
              <Reveal key={u.klasor} className="flex flex-col overflow-hidden rounded-3xl border border-line bg-card">
                <button type="button" onClick={() => open(resimler, 0)} className="block bg-base" aria-label={`${u.ad} ekran görüntüleri`}>
                  <img src={`./apps/${u.klasor}/${u.ekranlar[0].ad}-sm.webp`} srcSet={`./apps/${u.klasor}/${u.ekranlar[0].ad}-sm.webp 640w, ./apps/${u.klasor}/${u.ekranlar[0].ad}.webp 1600w`} sizes="(min-width:768px) 45vw, 100vw" alt={resimler[0].alt} loading="lazy" className="aspect-[16/10] w-full object-cover object-top" />
                </button>
                <div className="flex gap-2 border-y border-line bg-base px-3 py-2">
                  {u.ekranlar.slice(1).map((e, i) => (
                    <button key={e.ad} type="button" onClick={() => open(resimler, i + 1)} className="overflow-hidden rounded-md border border-line hover:border-line2" aria-label={e.alt}>
                      <img src={`./apps/${u.klasor}/${e.ad}-sm.webp`} alt="" loading="lazy" className="h-12 w-20 object-cover object-top" />
                    </button>
                  ))}
                </div>
                <div className="flex flex-1 flex-col p-6">
                  <div className="mono text-[11px] text-accent">{u.dil}</div>
                  <h3 className="t-title mt-2">{u.ad}</h3>
                  <p className="mt-3 text-[15px] leading-relaxed text-mute">{u.ozet}</p>
                  <ul className="mt-4 space-y-1.5">
                    {u.maddeler.map((m) => <li key={m} className="flex gap-2.5 text-[14px] text-ink/90"><span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-accent" />{m}</li>)}
                  </ul>
                  <div className="mt-auto flex flex-wrap items-center gap-3 pt-6">
                    <Dugme href={indirmeAdresi(d.dosya)} birincil><Download size={16} />İndir · {tr(d.mb, 1)} MB</Dugme>
                    <Dugme href={`${DEPO}/tree/main/apps/${u.klasor}`} dis><Code2 size={15} />Kaynak</Dugme>
                  </div>
                  <div className="mono mt-3 truncate text-[10.5px] text-dim" title={d.sha256}>SHA-256 {d.sha256.slice(0, 24)}…</div>
                </div>
              </Reveal>
            )
          })}
        </div>
      </div>
    </section>
  )
}

function ArsivGiris() {
  return (
    <section className="border-t border-line">
      <div className="container-wide grid items-end gap-8 py-20 md:grid-cols-[1fr_auto]">
        <Baslik ust="Vaka arşivi" baslik={<>{CASES.length} referans vaka, tarayıcıda çalışan hesaplarla.</>}
          alt="Teklif motoru, katalog dönüşümü, sac açınım, kinematik ve kart katmanları: her vakada sorun, yöntem ve canlı demo." />
        <Dugme href="#arsiv">Arşivi aç <ArrowRight size={16} /></Dugme>
      </div>
    </section>
  )
}

export default function Anasayfa() {
  return (
    <main>
      <Hero />
      <section className="border-y border-line bg-surface">
        <div className="container-wide grid gap-6 py-6 text-[13px] text-mute md:grid-cols-3">
          <div className="flex items-center gap-3"><Cpu size={16} className="text-accent" />KiCad 10 · şema, kart, Gerber ve STEP betikle üretildi</div>
          <div className="flex items-center gap-3"><Package size={16} className="text-accent" />FreeCAD 26 · gerçek ölçülü katı modeller ve teknik resimler</div>
          <div className="flex items-center gap-3"><Download size={16} className="text-accent" />C# ve Python · imzasız, tek dosya Windows uygulamaları</div>
        </div>
      </section>
      <Projeler />
      <Uygulamalar />
      <ArsivGiris />
    </main>
  )
}
