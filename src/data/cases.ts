// 17 referans vaka. Metin içinde kişi, şirket ya da marka adı geçmez.
// "basis" alanı her rakamın kaynağını söyler: demo kodunun kendi hesabı ya da tasarım hedefi.

export type Category = 'sw' | 'cad' | 'vis' | 'pcb'

export const CATEGORIES: { key: Category | 'all'; label: string }[] = [
  { key: 'all', label: 'Tümü' },
  { key: 'sw', label: 'Endüstriyel Yazılım' },
  { key: 'cad', label: 'FreeCAD & Mekanik' },
  { key: 'vis', label: 'Blender Görselleştirme' },
  { key: 'pcb', label: 'KiCad Kompleks PCB' },
]

export interface Metric {
  label: string
  value: string
  basis: 'Demo hesabı' | 'Tasarım hedefi' | 'Model ölçüsü'
}

export interface Img {
  src: string
  alt: string
  ai?: boolean // üretken modelle hazırlanmış konsept görsel
}

export type DemoKey =
  | 'quote' | 'catalog' | 'finance' | 'scale' | 'shop'
  | 'cad01' | 'cad02' | 'cad03' | 'cad04'
  | 'vis01' | 'vis02' | 'vis03' | 'vis04'
  | 'pcb01' | 'pcb02' | 'pcb03' | 'pcb04'

export interface CaseStudy {
  id: string
  cat: Category
  title: string
  short: string
  badge?: string
  tags: string[]
  problem: string
  architecture: string[]
  toolchain: string[]
  deliverables: string[]
  metrics: Metric[]
  specs: [string, string][]
  demo: DemoKey
  images: Img[]
}

const m = (label: string, value: string, basis: Metric['basis']): Metric => ({ label, value, basis })

export const CASES: CaseStudy[] = [
  // ───────────── A · ENDÜSTRİYEL YAZILIM ─────────────
  {
    id: 'SW-01', cat: 'sw', demo: 'quote', badge: 'Canlı demo',
    title: 'Lazer Kesim & Sac Büküm Hızlı Teklif Motoru',
    short: 'Malzeme, kalınlık, ölçü ve büküm sayısından ağırlık, fire, kesim/büküm süresi ve toplam fiyatı anında çıkaran teklif hesaplayıcısı.',
    tags: ['Fiber lazer', 'Abkant', 'Nesting', 'PDF teklif'],
    problem: 'Fason sac atölyelerinde teklif, satış sorumlusunun tecrübesine ve Excel tablolarına dayanır. Aynı parça için iki kişi farklı fiyat verir; kalın sacda delme (piercing) süresi ve levha firesi çoğu zaman hesaba girmez, kâr marjı sessizce erir.',
    architecture: [
      'Malzeme kütüphanesi: yoğunluk, €/kg alış fiyatı ve kalınlığa bağlı kesim hızı eğrisi (m/dk) tek tabloda.',
      'Kesim süresi = çevre / kesim hızı + delik başına delme süresi; makine saat ücretiyle maliyete çevrilir.',
      'Levha yerleşimi: 1500 × 3000 mm levhada parça arası 8 mm köprü ile ızgara yerleşim, iki yön denenir, fire oranı hesaplanır.',
      'Büküm: kurulum (takım değişimi) + adet × büküm sayısı × vuruş süresi; abkant saat ücreti ayrı.',
      'Döviz kuru ve kâr marjı girdi; teklif önizlemesi yazdırılabilir A4 düzeninde.',
    ],
    toolchain: ['TypeScript', 'React', 'Kural tablosu (JSON)', 'Yazdırma CSS (A4)', 'İsteğe bağlı: DXF çevre okuyucu'],
    deliverables: ['Web uygulaması ya da masaüstü EXE', 'Malzeme/makine parametre dosyası', 'A4 teklif şablonu (PDF)', 'Kurulum ve kullanım kılavuzu'],
    metrics: [
      m('Teklif hazırlama süresi', '< 1 sn hesap', 'Demo hesabı'),
      m('Fire oranı görünürlüğü', 'Her teklifte', 'Demo hesabı'),
      m('Hedef: elle teklif süresi', '15 dk → 2 dk', 'Tasarım hedefi'),
    ],
    specs: [
      ['Malzemeler', 'St37 (S235JR) · AISI 304 · Al 5754'],
      ['Kalınlık aralığı', '1 – 20 mm'],
      ['Levha', '1500 × 3000 mm, köprü 8 mm'],
      ['Kesim modeli', 'Çevre / v(t) + delme × n'],
      ['Çıktı', 'A4 teklif önizlemesi, ₺'],
    ],
    images: [],
  },
  {
    id: 'SW-02', cat: 'sw', demo: 'catalog', badge: 'Öncesi / sonrası',
    title: '10.000+ Kalem Yedek Parça Katalog & Veri Dönüşüm Motoru',
    short: 'Bozuk karakterli, birimleri karışık tedarikçi listesini temizleyip OEM eşleştirmesiyle pazar yeri ve B2B formatlarına dönüştüren motor.',
    tags: ['Veri temizleme', 'OEM eşleştirme', 'XML', 'CSV'],
    problem: 'Tedarikçiden gelen fiyat listeleri PDF ve Excel karışımıdır: Türkçe karakterler bozulmuş (ş → Å, ğ → Ä), ölçü birimleri tutarsız, aynı parça farklı yazımlarla tekrar eder, OEM numaraları boşluk ve tirelerle farklılaşır. Elle temizlemek günler sürer ve hata bırakır.',
    architecture: [
      'Karakter onarımı: UTF-8 / Windows-1254 çift kodlama kalıplarının tablo ile geri çevrilmesi.',
      'Normalizasyon: OEM numarasında boşluk/tire/nokta temizliği, büyük harf, birim (mm, Ø, adet/AD) tek biçim.',
      'Eşleştirme: normalize OEM anahtarı ile ana katalog karşılaştırması; tekrar eden kayıtlar birleştirilir, en düşük fiyat tutulur.',
      'Doğrulama: fiyat boş/negatif, stok kodu çakışması ve kategori eksikliği ayrı ayrı sayılır ve raporlanır.',
      'Dışa aktarım: pazar yeri XML ürün beslemesi ve B2B CSV, tarayıcıda üretilip indirilebilir.',
    ],
    toolchain: ['TypeScript', 'Python (pandas, pdfplumber) — sunucu tarafı sürüm', 'XML / CSV', 'Kural tabanlı eşleştirme'],
    deliverables: ['Dönüştürme motoru (CLI + web arayüzü)', 'Eşleştirme kural dosyası', 'XML ürün beslemesi', 'Doğrulama raporu (CSV)'],
    metrics: [
      m('İşlenen satır', '10.240', 'Demo hesabı'),
      m('Dönüşüm süresi (tarayıcıda)', 'Ölçülüyor — demo içinde', 'Demo hesabı'),
      m('Hedef: elle temizlik', '3 gün → 10 dk', 'Tasarım hedefi'),
    ],
    specs: [
      ['Girdi', 'PDF tablo, XLSX, bozuk CSV'],
      ['Kodlama', 'UTF-8 / CP1254 karışık'],
      ['Anahtar', 'Normalize OEM no'],
      ['Çıktı', 'XML besleme · B2B CSV'],
      ['Doğrulama', '4 kural, satır bazlı'],
    ],
    images: [],
  },
  {
    id: 'SW-03', cat: 'sw', demo: 'finance',
    title: 'Muhasebe / ERP Üstü Yönetici Kârlılık & Vade Özeti Köprüsü',
    short: 'Muhasebe programının dışa aktarımından beslenen; vadesi yaklaşan alacakları, ürün grubu net kârını ve günlük nakit akışını tek ekranda gösteren panel.',
    tags: ['SQL', 'Vade yaşlandırma', 'Nakit akışı', 'Kârlılık'],
    problem: 'Yönetici, muhasebe programında beş farklı rapor açmadan "bu ay hangi alacak gecikecek, hangi ürün grubu gerçekten kâr ediyor" sorusuna cevap alamaz. Brüt kâr görünür; navlun, iskonto ve vade maliyeti düşülmüş net kâr görünmez.',
    architecture: [
      'Okuma katmanı: muhasebe veritabanına salt okunur SQL görünümleri ya da gece alınan Excel/CSV dışa aktarımı.',
      'Vade yaşlandırma: 0–30, 31–60, 61–90, 90+ gün kovaları; yaklaşan 14 gün ayrıca listelenir.',
      'Net kâr: satış − maliyet − iskonto − navlun − vade farkı (aylık faiz oranıyla).',
      'Günlük nakit akışı: tahsilat ve ödeme vadelerinden 30 günlük kümülatif projeksiyon.',
      'Yazma yetkisi yok: köprü muhasebe verisini değiştirmez.',
    ],
    toolchain: ['SQL Server / Firebird görünümleri', 'Python ETL', 'TypeScript panel', 'SVG grafik'],
    deliverables: ['Salt okunur SQL görünüm paketi', 'Zamanlanmış veri çekme servisi', 'Yönetici paneli', 'Veri sözlüğü'],
    metrics: [
      m('Tek ekranda rapor', '4 rapor → 1 panel', 'Demo hesabı'),
      m('Muhasebe verisine yazma', 'Yok (salt okunur)', 'Tasarım hedefi'),
      m('Veri tazeliği', 'Günlük / saatlik', 'Tasarım hedefi'),
    ],
    specs: [
      ['Kaynak', 'SQL görünüm · Excel · CSV'],
      ['Kovalar', '0–30 / 31–60 / 61–90 / 90+'],
      ['Net kâr', 'Satış − maliyet − isk. − navlun − vade'],
      ['Projeksiyon', '30 gün kümülatif'],
      ['Erişim', 'Salt okunur kullanıcı'],
    ],
    images: [],
  },
  {
    id: 'SW-04', cat: 'sw', demo: 'scale', badge: 'Canlı simülasyon',
    title: 'RS232 / USB Endüstriyel Terazi & Barkod Yazıcı Köprüsü',
    short: 'Seri porttan gelen ham tartım satırını ayrıştırıp tolerans kontrolü yapan ve tek tuşla ZPL etiketi üreten köprü yazılımı.',
    tags: ['RS232', 'ZPL II', 'Code 128', 'Tolerans'],
    problem: 'Paketleme hattında operatör teraziden okuduğu değeri elle yazar, etiketi ayrı programdan basar. Yanlış okuma, kararsız tartımda etiket basma ve tolerans dışı ürünün sevkiyata karışması sık görülür.',
    architecture: [
      'Seri port dinleyici: 9600 8N1, satır sonu CR LF; ST (kararlı) / US (kararsız), GS (brüt) / NT (net) alanları ayrıştırılır.',
      'Kararlılık filtresi: art arda 3 kararlı ve ±0,02 kg içinde okuma şartı.',
      'Tolerans kapısı: hedef ağırlık ± tolerans; dışındaysa etiket kilitlenir, uyarı verilir.',
      'Etiket: ZPL II şablonu, Code 128 barkod, lot ve tarih alanları; yazıcıya ham TCP 9100 ya da USB ile gönderilir.',
      'Her tartım satırı zaman damgalı günlüğe yazılır (izlenebilirlik).',
    ],
    toolchain: ['C# .NET (masaüstü sürüm)', 'System.IO.Ports', 'ZPL II', 'TypeScript (bu tarayıcı simülasyonu)'],
    deliverables: ['Kurulum dosyası (EXE)', 'ZPL etiket şablonları', 'Terazi protokol eşleme dosyası', 'Tartım günlüğü (CSV)'],
    metrics: [
      m('Elle veri girişi', 'Sıfır', 'Tasarım hedefi'),
      m('Kararsız tartımda etiket', 'Engelli', 'Demo hesabı'),
      m('Tolerans dışı sevkiyat', 'Kilitli', 'Demo hesabı'),
    ],
    specs: [
      ['Port', 'RS232 / USB-CDC, 9600 8N1'],
      ['Örnek satır', 'ST,GS,+0014.85kg'],
      ['Kararlılık', '3 okuma, ±0,02 kg'],
      ['Etiket', 'ZPL II, 100 × 60 mm, 203 dpi'],
      ['Barkod', 'Code 128 (B)'],
    ],
    images: [],
  },
  {
    id: 'SW-05', cat: 'sw', demo: 'shop',
    title: 'Atölye Fason İş Emri & Tezgah Kapasite Takip Konsolu',
    short: 'CNC, lazer ve büküm istasyonlarındaki iş emirlerini çizelgeleyen, darboğazı ve termin riskini gösteren üretim konsolu.',
    tags: ['Çizelgeleme', 'Darboğaz', 'Termin', 'OEE'],
    problem: 'Fason atölyede "bu iş ne zaman çıkar" sorusunun cevabı ustabaşının aklındadır. Lazer boşta beklerken abkantta kuyruk birikir; termin kaçtığı, iş kapıdan çıkacağı gün fark edilir.',
    architecture: [
      'İş emri rotası: her iş için sıralı operasyonlar (lazer → büküm → kaynak → işleme) ve operasyon süreleri.',
      'Sonlu kapasiteli ileri çizelgeleme: istasyon müsaitliği ve operasyon sırası korunarak başlangıç/bitiş hesaplanır.',
      'Darboğaz: istasyon doluluk oranı = yüklenen süre / vardiya kapasitesi; en yüksek oran işaretlenir.',
      'Termin riski: planlanan bitiş > termin ise kırmızı, 8 saatten az pay varsa turuncu.',
      'Vardiya senaryosu: tek ya da çift vardiya seçilerek çizelge yeniden hesaplanır.',
    ],
    toolchain: ['TypeScript', 'PostgreSQL (sunucu sürümü)', 'Tablet arayüzü', 'SVG Gantt'],
    deliverables: ['Web konsolu', 'Tablet operatör ekranı', 'İş emri içe aktarma (Excel)', 'Haftalık kapasite raporu'],
    metrics: [
      m('Çizelge hesabı', 'Anlık, her değişiklikte', 'Demo hesabı'),
      m('Darboğaz istasyonu', 'Otomatik işaretlenir', 'Demo hesabı'),
      m('Termin riski', 'Gecikmeden önce görünür', 'Demo hesabı'),
    ],
    specs: [
      ['İstasyonlar', 'Lazer ×2, Abkant ×2, Kaynak, CNC'],
      ['Algoritma', 'Sonlu kapasiteli ileri çizelgeleme'],
      ['Vardiya', '8 sa / 16 sa'],
      ['Uyarı', 'Termin aşımı, < 8 sa pay'],
      ['Ufuk', '5 iş günü'],
    ],
    images: [],
  },

  // ───────────── B · MEKANİK ─────────────
  {
    id: 'CAD-01', cat: 'cad', demo: 'cad01', badge: '3B inceleyici',
    title: '4 İstasyonlu CNC İşlenmiş Hidrolik Valf Bloğu (Manifold)',
    short: 'Al 6061-T6 bloktan işlenen, çapraz delik galerili, O-ring yataklı ve ±0,02 mm toleranslı dört istasyonlu valf bloğu.',
    tags: ['Al 6061-T6', 'Çapraz delik', 'O-ring yatağı', '±0,02 mm'],
    problem: 'Dört ayrı valf ve hortum bağlantısıyla kurulan hidrolik devre yer kaplar, sızdırır ve montajı uzun sürer. Hedef, tüm kanalları tek bir işlenmiş blok içinde toplamak.',
    architecture: [
      'P, T, A ve B galerileri: Ø10 mm ana kanallar, istasyonlara Ø6 mm çapraz delikler; işleme sonrası tapalarla kapatılır.',
      'Kartuş valf yuvaları: kademeli boşaltma, oturma yüzeyinde Ra 0,8 µm.',
      'O-ring yatakları: ISO 3601 kesitine göre %25 sıkıştırma payıyla oluk derinliği.',
      'Kritik ölçüler: valf yuvası konumları ±0,02 mm, flanş yüzeyi düzlemsellik 0,01 mm.',
      'Delik çakışma denetimi: kanallar arası en az 3 mm et kalınlığı.',
    ],
    toolchain: ['FreeCAD Part Design', 'FreeCAD TechDraw', 'Python makro (delik tablosu)', 'STEP AP214'],
    deliverables: ['STEP ve FCStd model', 'TechDraw teknik resim (PDF)', 'Delik tablosu', 'İşleme sırası notu'],
    metrics: [
      m('Hortum bağlantısı', '8 → 2', 'Tasarım hedefi'),
      m('Kritik tolerans', '±0,02 mm', 'Model ölçüsü'),
      m('En ince et kalınlığı', '≥ 3 mm', 'Model ölçüsü'),
    ],
    specs: [
      ['Malzeme', 'Al 6061-T6'],
      ['Zarf ölçü', '160 × 120 × 80 mm'],
      ['Ana galeri', 'Ø10 mm, P / T / A / B'],
      ['Çapraz delik', 'Ø6 mm, 8 adet'],
      ['Yüzey', 'Ra 0,8 µm (yuva), Ra 3,2 µm (genel)'],
      ['Basınç sınıfı', '210 bar'],
    ],
    images: [{ src: '/media/cad-01.webp', alt: 'İşlenmiş alüminyum hidrolik valf bloğu', ai: true }],
  },
  {
    id: 'CAD-02', cat: 'cad', demo: 'cad02', badge: 'Açınım hesabı',
    title: 'IP65 Endüstriyel Sac Metal Kontrol Panosu & Büküm Açınım Paketi',
    short: '2,0 mm DKP sactan, K-faktörü 0,42 ile hesaplanmış açınımları ve büküm çizgileriyle lazer kesime hazır kontrol panosu.',
    tags: ['DKP 2,0 mm', 'K = 0,42', 'DXF açınım', 'IP65'],
    problem: 'Pano gövdesi bükümden sonra 1–2 mm büyük ya da küçük çıkıyor, kapak contası oturmuyor. Sebep: açınımın sabit büküm payıyla, malzemeye ve kalıba göre hesaplanmaması.',
    architecture: [
      'Büküm payı: BA = π/180 · θ · (R + K · T); K = 0,42, iç yarıçap R = 2 mm, T = 2 mm.',
      'Açınım boyu = flanş uzunlukları toplamı + büküm payları (dış ölçüden geri hesap).',
      'Köşe rahatlatma delikleri ve kaynak dikişi için 0,5 mm aralık.',
      'IP65: kapakta 3 mm çevresel conta kanalı, menteşe ve kilit için takviye braketleri.',
      'Lazer DXF katmanları: KESIM, BUKUM_YUKARI, BUKUM_ASAGI, GRAVUR ayrı.',
    ],
    toolchain: ['FreeCAD SheetMetal', 'FreeCAD TechDraw', 'Python (açınım doğrulama)', 'DXF R12'],
    deliverables: ['Açınım DXF dosyaları', 'Büküm sırası ve açı tablosu', 'Montaj STEP', 'Teknik resim (PDF)'],
    metrics: [
      m('Büküm payı (90°)', 'Demo içinde hesaplanır', 'Demo hesabı'),
      m('Hedef ölçü sapması', '≤ ±0,3 mm', 'Tasarım hedefi'),
      m('Koruma sınıfı', 'IP65', 'Tasarım hedefi'),
    ],
    specs: [
      ['Malzeme', 'DKP (DC01), 2,0 mm'],
      ['K-faktörü', '0,42'],
      ['İç yarıçap', '2,0 mm'],
      ['Dış ölçü', '600 × 400 × 210 mm'],
      ['Conta', '3 mm PU köpük, kanal içi'],
      ['Yüzey', 'Elektrostatik toz boya, RAL 7035'],
    ],
    images: [{ src: '/media/cad-02.webp', alt: 'Açık kapaklı IP65 sac kontrol panosu', ai: true }],
  },
  {
    id: 'CAD-03', cat: 'cad', demo: 'cad03',
    title: 'Ağır Hizmet Kırık Döküm Yatak Gövdesi Tersine Mühendislik',
    short: 'Kırık numuneden ölçü alınarak GG25 döküm ve CNC işleme paylarıyla yeniden tasarlanan rulman yatak gövdesi.',
    tags: ['GG25', 'Tersine mühendislik', 'İşleme payı', 'Kesit'],
    problem: 'Yurt dışından alınmış makinenin yatak gövdesi kırıldı; parça artık üretilmiyor, teknik resmi de yok. Makine aylarca durmasın diye numuneden yeniden üretilecek.',
    architecture: [
      'Ölçü alma: kumpas, mikrometre ve yükseklik mastarıyla kritik yüzeyler; kırık bölge simetriden tamamlanır.',
      'Rulman yuvası: Ø120 H7, mevcut rulman katalog ölçüsüyle doğrulanır.',
      'Döküm modeli: 3 mm işleme payı, 2° koniklik, iç köşelerde R5 döküm radyüsü.',
      'Zayıf kesit güçlendirmesi: kırılma çizgisinde et kalınlığı 12 → 16 mm, nervür eklendi.',
      'İki ayrı resim: döküm (ham) resmi ve işleme resmi.',
    ],
    toolchain: ['FreeCAD Part Design', 'FreeCAD TechDraw (kesit, tarama)', 'FEM ön kontrol (CalculiX)'],
    deliverables: ['Döküm modeli ve işleme modeli (STEP)', 'Döküm teknik resmi', 'İşleme teknik resmi (kesitli)', 'Ölçü alma raporu'],
    metrics: [
      m('Kırılma kesitinde et kalınlığı', '12 → 16 mm', 'Model ölçüsü'),
      m('İşleme payı', '3 mm', 'Model ölçüsü'),
      m('Rulman yuvası', 'Ø120 H7', 'Model ölçüsü'),
    ],
    specs: [
      ['Malzeme', 'EN-GJL-250 (GG25)'],
      ['Rulman yuvası', 'Ø120 H7, Ra 1,6 µm'],
      ['Bağlantı', '4 × M20, delik Ø22'],
      ['Döküm koniklik', '2°'],
      ['İşleme payı', '3 mm'],
      ['Ağırlık (tahmini)', '≈ 14,6 kg'],
    ],
    images: [{ src: '/media/cad-03.webp', alt: 'Dökme demir rulman yatak gövdesi', ai: true }],
  },
  {
    id: 'CAD-04', cat: 'cad', demo: 'cad04',
    title: 'DIN Ray Montajlı Endüstriyel Sensör & Kontrol Kutusu',
    short: 'Geçmeli tırnak mekanizmalı, soğutma kanallı, kablo rakorlu ve tolerans zinciri hesaplanmış DIN ray kutusu.',
    tags: ['TS35 DIN ray', 'Geçmeli tırnak', 'Tolerans zinciri', 'PC/ABS'],
    problem: 'Enjeksiyon kalıbı açılmadan önce kapak tırnaklarının kırılmadan geçeceği ve kartın kutuya boşluksuz oturacağı kanıtlanmalı. Kalıp revizyonu maliyetlidir.',
    architecture: [
      'Geçmeli tırnak: ankastre kiriş, izin verilen birim uzama PC/ABS için %2,5; tırnak boyu ve kalınlığı buna göre.',
      'Soğutma: alt ve üst yüzde baca etkisi için kanatlı yarıklar, toplam açıklık 420 mm².',
      'Kablo girişi: M16 × 1,5 rakor yuvaları, IP54 için conta yüzeyi.',
      'Tolerans zinciri: kart → kızak → gövde → kapak, en kötü durum ve RSS yöntemiyle hesaplanır.',
      'Kalıp: 1° çıkış açısı, et kalınlığı 2,2 mm sabit, çökme izi kontrolü.',
    ],
    toolchain: ['FreeCAD Part Design', 'Python (tolerans zinciri)', 'STEP', 'TechDraw'],
    deliverables: ['Gövde ve kapak modeli (STEP)', 'Tolerans analizi raporu', 'Kalıpçı için teknik resim', 'Tırnak hesap föyü'],
    metrics: [
      m('Tolerans zinciri', 'En kötü durum + RSS', 'Demo hesabı'),
      m('Tırnak birim uzaması', '≤ %2,5', 'Demo hesabı'),
      m('Et kalınlığı', '2,2 mm sabit', 'Model ölçüsü'),
    ],
    specs: [
      ['Malzeme', 'PC/ABS, UL94 V-0'],
      ['Montaj', 'TS35 × 7,5 DIN ray'],
      ['Genişlik', '4 modül (70 mm)'],
      ['Rakor', '2 × M16 × 1,5'],
      ['Koruma', 'IP54'],
      ['Çıkış açısı', '1°'],
    ],
    images: [{ src: '/media/cad-04.webp', alt: 'DIN ray üzerinde endüstriyel sensör kutusu', ai: true }],
  },

  // ───────────── C · GÖRSELLEŞTİRME ─────────────
  {
    id: 'VIS-01', cat: 'vis', demo: 'vis01', badge: 'Öncesi / sonrası sürgüsü',
    title: 'Endüstriyel Otomasyon Makinesi Stüdyo Render',
    short: 'Ham CAD görünümünden fotogerçekçi, stüdyo ışıklı ve alan derinlikli son görsele geçiş — sürgüyle karşılaştırma.',
    tags: ['Stüdyo ışığı', 'PBR malzeme', 'Alan derinliği', 'Cycles'],
    problem: 'Makine üreticisinin elinde yalnız gri CAD ekran görüntüleri var; fuar standı, katalog ve web sitesi için ürünü gerçek gibi gösteren görsele ihtiyaç var, ama makine henüz üretilmedi.',
    architecture: [
      'STEP → mesh dönüşümü, yüzey normalleri ve pah yumuşatma (bevel) düzeltmesi.',
      'Malzeme: eloksal alüminyum profil, paslanmaz çelik mil, mat siyah plastik, boyalı sac — fiziksel pürüzlülük değerleri.',
      'Işık: ana ışık, dolgu, iki arka kenar ışığı, şerit yansıma panelleri.',
      'Kamera: 85 mm, f/4 alan derinliği, temas gölgesi yakalayıcı zemin.',
      'Renk: AgX görünüm dönüşümü, patlak beyaz ve ezik siyah kodla ölçülür.',
    ],
    toolchain: ['Blender Cycles', 'AgX renk yönetimi', 'OpenImageDenoise', 'Python (sahne kurulumu)'],
    deliverables: ['4K stüdyo görselleri (3 açı)', 'Saydam arka planlı PNG', 'Web için WebP seti', 'Sahne dosyası'],
    metrics: [
      m('Çözünürlük', '3840 × 2160', 'Tasarım hedefi'),
      m('Açı sayısı', '≥ 3', 'Tasarım hedefi'),
      m('Patlak beyaz oranı', '< %0,5 piksel', 'Tasarım hedefi'),
    ],
    specs: [
      ['Motor', 'Cycles, 1024 örnek + gürültü giderme'],
      ['Kamera', '85 mm, f/4'],
      ['Işık', '3 nokta + 2 şerit panel'],
      ['Renk', 'AgX, sRGB çıktı'],
      ['Çıktı', 'PNG 16 bit, WebP'],
    ],
    images: [
      { src: '/media/vis-01-final.webp', alt: 'Otomasyon makinesi, stüdyo ışıklı son görsel', ai: true },
      { src: '/media/vis-01-clay.webp', alt: 'Otomasyon makinesi, ham gri model görünümü', ai: true },
      { src: '/media/vis-06-clay.webp', alt: 'Otomasyon hücresi gövdesi, kil ışık denemesi', ai: true },
    ],
  },
  {
    id: 'VIS-02', cat: 'vis', demo: 'vis02', badge: 'Etkileşimli BOM',
    title: 'Helisel Dişli Redüktör Patlatılmış Montaj',
    short: 'Eksenel patlatılmış redüktör görseli üzerinde parça işaretçileri ve tıklanınca açılan malzeme listesi.',
    tags: ['Patlatılmış görünüm', 'BOM', 'Helisel dişli', 'Servis kılavuzu'],
    problem: 'Servis ekipleri ve bayiler redüktörün iç yapısını 2B montaj resminden anlamakta zorlanıyor; yedek parça siparişlerinde yanlış kalem sık geliyor.',
    architecture: [
      'Montaj ekseni boyunca kademeli patlatma; her parça kendi montaj yönünde ötelenir.',
      'Parça numaraları BOM ile birebir; işaretçiler görsel üzerinde yüzde koordinatla konumlanır.',
      'Tıklanan parça için malzeme, adet, standart (DIN/ISO) ve yedek parça önceliği gösterilir.',
    ],
    toolchain: ['Blender', 'FreeCAD montaj', 'TypeScript (etkileşimli BOM)', 'SVG katman'],
    deliverables: ['Patlatılmış görsel (4K)', 'Etkileşimli web BOM', 'Yedek parça listesi (CSV)', 'Servis kılavuzu sayfaları'],
    metrics: [
      m('BOM kalemi', '10', 'Model ölçüsü'),
      m('Hedef: yanlış yedek parça siparişi', 'Azaltma', 'Tasarım hedefi'),
      m('Görsel–BOM eşleşmesi', 'Birebir', 'Demo hesabı'),
    ],
    specs: [
      ['Tip', 'İki kademeli helisel redüktör'],
      ['Çevrim oranı', 'i = 12,5'],
      ['Gövde', 'GG25 döküm'],
      ['Dişli', '16MnCr5, sementasyon, taşlanmış'],
      ['Rulman', '6206 / 6208 / 30208'],
    ],
    images: [
      { src: '/media/vis-02.webp', alt: 'Helisel dişli redüktörün patlatılmış montaj görseli', ai: true },
      { src: '/media/vis-05-macro.webp', alt: 'Helisel dişli kavraması, makro görsel', ai: true },
    ],
  },
  {
    id: 'VIS-03', cat: 'vis', demo: 'vis03',
    title: 'İhracat Makine Katalog & Teknik Datasheet Vitrin Seti',
    short: 'Çoklu stüdyo açısı, detay makro çekimleri ve temiz teknik broşür sayfalarından oluşan ihracat vitrin seti.',
    tags: ['Katalog', 'Datasheet', 'Makro', 'Çok dilli'],
    problem: 'İhracat fuarında makine üreticisinin broşürü cep telefonu fotoğraflarıyla hazırlanmış; teknik değerler dağınık, rakip katalogların yanında güven vermiyor.',
    architecture: [
      'Aynı sahne düzeniyle tutarlı açı seti: kahraman açı, yan profil, detay makro.',
      'Datasheet sayfası: tek bakışta teknik tablo, ölçü çizimi, seçenekler; A4 baskı ve web için iki çıktı.',
      'Metin ve birimler ihracat pazarının diline göre ayrı katmanda; görseller dile bağlı değil.',
    ],
    toolchain: ['Blender Cycles', 'HTML/CSS baskı şablonu', 'SVG ölçü çizimi', 'PDF/X çıktı'],
    deliverables: ['Katalog görsel seti', 'A4 datasheet (PDF)', 'Web ürün sayfası görselleri', 'Kaynak dosyalar'],
    metrics: [
      m('Sayfa düzeni', 'A4, 3 mm taşma payı', 'Tasarım hedefi'),
      m('Görsel seti', '3 açı + makro', 'Tasarım hedefi'),
      m('Dil katmanı', 'Görselden bağımsız', 'Tasarım hedefi'),
    ],
    specs: [
      ['Ürün', 'Hassas planet servo redüktör'],
      ['Sayfa', 'A4 dikey, 2 sayfa'],
      ['Renk', 'CMYK baskı / sRGB web'],
      ['Görsel', '4K, WebP + TIFF'],
    ],
    images: [
      { src: '/media/vis-03-hero.webp', alt: 'Planet servo redüktör stüdyo görseli', ai: true },
      { src: '/media/vis-03-macro.webp', alt: 'İşlenmiş dişli yüzeyi makro görseli', ai: true },
    ],
  },
  {
    id: 'VIS-04', cat: 'vis', demo: 'vis04', badge: 'Canlı kinematik',
    title: 'Mekanik Çalışma Prensibi & Hareket Sekansı Vitrini',
    short: 'Geneva (Malta haçı) indeksleme ve krank-biyel mekanizmasının gerçek kinematik denklemlerle hesaplanan döngüsel hareket sekansı.',
    tags: ['Kinematik', 'Geneva mekanizması', 'Krank-biyel', 'Sekans'],
    problem: 'Satış ekibi makinenin indeksleme mantığını müşteriye sözle anlatamıyor; video çekimi için makine hazır değil.',
    architecture: [
      'Geneva: 4 yuvalı tekerlek, merkezler arası mesafe ve pim yarıçapı a = c · sin(π/n) bağıntısıyla.',
      'Tekerlek açısı pim temasındayken atan(…) bağıntısıyla anlık hesaplanır; bekleme ve hareket fazları ayrışır.',
      'Krank-biyel: piston konumu x(θ) = r cos θ + √(l² − r² sin² θ); hız ve konum grafiği canlı çizilir.',
      'Kare sekansı: döngüden eşit aralıklı 8 kare, katalog için şerit olarak dışa aktarılabilir.',
    ],
    toolchain: ['TypeScript', 'Canvas / SVG', 'Blender (render sürümü)', 'Kinematik çözücü'],
    deliverables: ['Döngüsel animasyon (web)', 'Kare sekansı', 'Video çıktısı (MP4)', 'Hesap föyü'],
    metrics: [
      m('Geneva indeks açısı', '90° / adım', 'Demo hesabı'),
      m('Hareket / bekleme oranı', '1 : 3', 'Demo hesabı'),
      m('Çizim hızı', '60 FPS hedefi', 'Tasarım hedefi'),
    ],
    specs: [
      ['Geneva', 'n = 4, c = 100 mm'],
      ['Pim yarıçapı', 'a = c · sin(π/4) ≈ 70,7 mm'],
      ['Krank', 'r = 40 mm, l = 140 mm'],
      ['Sekans', '8 kare / döngü'],
    ],
    images: [],
  },

  // ───────────── D · PCB ─────────────
  {
    id: 'PCB-01', cat: 'pcb', demo: 'pcb01', badge: 'Katman görüntüleyici',
    title: '6 Katmanlı Endüstriyel PLC / CNC Kontrol Ana Kartı',
    short: 'STM32H7 tabanlı; 16 opto-izoleli 24 V giriş, 16 röle/MOSFET çıkış, izoleli RS485 + CAN, Ethernet PHY ve empedans kontrollü hatlarla 6 katmanlı ana kart.',
    tags: ['STM32H7', '6 katman', '100 Ω diferansiyel', 'EMC/TVS'],
    problem: 'Makine üreticisi hazır PLC ile kartı arasında kablo demetiyle uğraşıyor; I/O sayısı ve haberleşme ihtiyacına tam uyan, EMC testlerinden geçecek tek bir kontrol kartı gerekiyor.',
    architecture: [
      'Katman dizilimi: L1 sinyal / L2 GND / L3 sinyal / L4 güç / L5 GND / L6 sinyal; 1,6 mm FR-4 TG170.',
      '24 V dijital girişler: optokuplör + akım sınırlama + TVS; IEC 61131-2 Tip 1 eşikleri.',
      'Çıkışlar: 8 röle (bobin sürücülü), 8 düşük taraf MOSFET; endüktif yük için serbest geçiş diyotu.',
      'Haberleşme: izoleli RS485 ve CAN (izole DC-DC + dijital izolatör), 10/100 Ethernet PHY, RMII.',
      'Empedans: USB/Ethernet 90/100 Ω diferansiyel çift, uzunluk eşleme ±0,1 mm.',
    ],
    toolchain: ['KiCad 8', 'Empedans hesabı (katman yapısı)', 'KiCad DRC/ERC', 'Gerber X2, IPC-2581'],
    deliverables: ['Şema (PDF)', 'Gerber + matkap dosyası', 'BOM ve dizgi (Pick&Place) dosyası', 'Katman dizilimi ve empedans tablosu'],
    metrics: [
      m('I/O', '16 DI + 16 DO', 'Model ölçüsü'),
      m('Diferansiyel empedans', '100 Ω ±10 %', 'Tasarım hedefi'),
      m('Katman', '6', 'Model ölçüsü'),
    ],
    specs: [
      ['MCU', 'STM32H743, LQFP-144'],
      ['Kart', '220 × 140 mm, 1,6 mm, 6 katman'],
      ['Min. iz / boşluk', '0,125 / 0,125 mm'],
      ['Min. via', '0,3 mm matkap / 0,6 mm ped'],
      ['Yüzey', 'ENIG, mat siyah lehim maskesi'],
      ['Koruma', 'TVS, ortak mod bobini, izolasyon 2,5 kV'],
    ],
    images: [{ src: '/media/pcb-01.webp', alt: 'Siyah lehim maskeli 6 katmanlı PLC kontrol kartı', ai: true }],
  },
  {
    id: 'PCB-02', cat: 'pcb', demo: 'pcb02',
    title: 'Üretimi Durmuş İthal Makine Kontrol Kartı Tersine Mühendislik & Yenileme',
    short: 'Hasarlı eski çok katmanlı karttan şema çıkarma, güncel muadil seçimi ve üretime hazır Gerber + BOM + dizgi paketi.',
    tags: ['Tersine mühendislik', 'Muadil seçimi', 'Ömür sonu parça', 'Gerber'],
    problem: 'Makine sağlam ama kontrol kartı yandı; üretici artık kart satmıyor, kartın üzerindeki bazı entegreler de üretimden kalkmış.',
    architecture: [
      'Belgeleme: iki yüzün yüksek çözünürlüklü taraması, katman katman iz takibi, süreklilik ölçümü.',
      'Şema yeniden çizimi: fonksiyon bloklarına ayrılmış, net adları korunmuş.',
      'Muadil seçimi: üretimden kalkan entegrelere pin uyumlu ya da adaptör kartlı güncel karşılık; tedarik riski tablosu.',
      'Yerleşim: eski kartın vida delikleri, konnektör konumları ve kart kenar ölçüleri birebir korunur.',
    ],
    toolchain: ['KiCad 8', 'Görüntü hizalama (katman bindirme)', 'Ölçü aleti ve süreklilik testi', 'Tedarik veritabanı'],
    deliverables: ['Yeniden çizilmiş şema', 'Gerber + matkap', 'BOM (muadil eşlemeli)', 'Pick&Place', 'Test prosedürü'],
    metrics: [
      m('Mekanik uyum', 'Birebir (delik ve konnektör)', 'Tasarım hedefi'),
      m('Ömür sonu parça', 'Muadille değişti', 'Tasarım hedefi'),
      m('Katman', '4', 'Model ölçüsü'),
    ],
    specs: [
      ['Orijinal kart', '4 katman, yeşil maske, HASL'],
      ['Yeni kart', '4 katman, ENIG'],
      ['Ölçü', '160 × 100 mm (Eurocard)'],
      ['Konnektör', 'DIN 41612, 64 pin'],
      ['Çıktı', 'Gerber X2, BOM, CPL'],
    ],
    images: [{ src: '/media/pcb-02.webp', alt: 'Eski yeşil maskeli endüstriyel kontrol kartı', ai: true }],
  },
  {
    id: 'PCB-03', cat: 'pcb', demo: 'pcb03',
    title: 'Yüksek Akımlı 3 Fazlı BLDC / Asenkron Motor Sürücü Güç Katı',
    short: '2 oz bakır, IGBT / SiC MOSFET köprü, termal via dizileri, IPC-2221 yalıtım yarıkları ve şönt akım ölçümüyle güç katı.',
    tags: ['2 oz bakır', 'SiC MOSFET', 'IPC-2221', 'Termal via'],
    problem: 'Motor sürücü güç katı yük altında ısınıyor ve yüksek gerilim tarafıyla kontrol tarafı arasında yalıtım mesafesi yetersiz kalıyor.',
    architecture: [
      'Altı anahtarlı üç faz köprü; DC bara 560 V, kapı sürücüleri izoleli, negatif kapama gerilimi.',
      'Akım taşıma: 2 oz (70 µm) bakır, IPC-2221 iz genişliği hesabı, iç ve dış katmanda paralel bakır alanları.',
      'Termal: anahtar pedlerinin altında 0,3 mm termal via dizileri, alt yüzde soğutucu temas alanı.',
      'Yalıtım: yüksek gerilim ve düşük gerilim arasında frezelenmiş yarık; creepage ve clearance hesabı.',
      'Akım ölçümü: alt kollarda düşük değerli şönt + diferansiyel yükselteç; Kelvin bağlantı.',
    ],
    toolchain: ['KiCad 8', 'IPC-2221 hesap tablosu', 'Termal ön hesap', 'Gerber X2'],
    deliverables: ['Güç katı şeması', 'Gerber + freze katmanı', 'Termal ve yalıtım hesap föyü', 'BOM'],
    metrics: [
      m('Bakır kalınlığı', '70 µm (2 oz)', 'Model ölçüsü'),
      m('İz genişliği hesabı', 'Demo içinde', 'Demo hesabı'),
      m('DC bara', '560 V', 'Tasarım hedefi'),
    ],
    specs: [
      ['Topoloji', '3 faz, 6 anahtar'],
      ['Anahtar', 'SiC MOSFET 1200 V / TO-247'],
      ['Faz akımı', '30 A sürekli'],
      ['Bakır', '2 oz dış, 2 oz iç'],
      ['Yalıtım yarığı', '2 mm freze'],
      ['Ölçüm', '3 × 1 mΩ şönt, Kelvin'],
    ],
    images: [{ src: '/media/pcb-03.webp', alt: 'Üç fazlı motor sürücü güç kartı', ai: true }],
  },
  {
    id: 'PCB-04', cat: 'pcb', demo: 'pcb04',
    title: 'Endüstriyel IIoT Veri Toplama & 4-20 mA / 0-10 V Sensör Modülü',
    short: '24 bit ADC, galvanik izolasyon bariyeri, izoleli DC-DC güç ve DIN ray form faktörüyle sensör veri toplama modülü.',
    tags: ['24 bit ADC', '4-20 mA', 'Galvanik izolasyon', 'Modbus'],
    problem: 'Sahadaki basınç ve sıcaklık vericileri PLC\'ye bağlı değil; değerleri merkeze almak için ucuz ama hassas, izoleli bir veri toplama modülü gerekiyor.',
    architecture: [
      '4 kanal 4-20 mA (250 Ω hassas şönt, %0,1) ve 4 kanal 0-10 V (gerilim bölücü + tampon).',
      '24 bit sigma-delta ADC, 50/60 Hz bastırma, kanal başına ayrı ön filtre.',
      'Galvanik izolasyon: dijital izolatör + izoleli DC-DC; analog ve dijital toprak arasında 4 mm yarık.',
      'Haberleşme: Modbus RTU (RS485) ve isteğe bağlı kablosuz modül yuvası.',
      'Giriş koruma: TVS, PTC sigorta, ters bağlama koruması.',
    ],
    toolchain: ['KiCad 8', 'Gürültü bütçesi hesabı', 'Firmware (C, STM32)', 'Modbus haritası'],
    deliverables: ['Şema ve yerleşim', 'Gerber + BOM', 'Modbus register haritası', 'Kalibrasyon prosedürü'],
    metrics: [
      m('ADC çözünürlüğü', '24 bit', 'Model ölçüsü'),
      m('İzolasyon', '2,5 kV rms', 'Tasarım hedefi'),
      m('Kanal', '4 × 4-20 mA + 4 × 0-10 V', 'Model ölçüsü'),
    ],
    specs: [
      ['ADC', '24 bit Σ-Δ, 8 kanal'],
      ['Doğruluk', '±%0,1 tam skala (hedef)'],
      ['Besleme', '24 V DC, izoleli 5 V'],
      ['Haberleşme', 'Modbus RTU / RS485'],
      ['Kart', '90 × 62 mm, 4 katman'],
      ['Montaj', 'TS35 DIN ray kutusu'],
    ],
    images: [{ src: '/media/pcb-04.webp', alt: 'DIN ray tipi sensör veri toplama kartı', ai: true }],
  },
]

export const byId = (id: string) => CASES.find((c) => c.id === id)!
