import dosyalar from './uygulama-dosyalari.json'

export const DEPO = 'https://github.com/KN355/precision-systems-archive'
export const SURUM = 'v1.0.0'
export const indirmeAdresi = (dosya: string) => `${DEPO}/releases/download/${SURUM}/${dosya}`

export const tr = (v: number, d?: number) =>
  new Intl.NumberFormat('tr-TR', d == null ? { maximumFractionDigits: 2 } : { minimumFractionDigits: d, maximumFractionDigits: d }).format(v)

export interface Uygulama {
  klasor: keyof typeof dosyalar
  ad: string
  dil: string
  ozet: string
  maddeler: string[]
  ekranlar: { ad: string; alt: string }[]
}

export const UYGULAMALAR: Uygulama[] = [
  {
    klasor: 'reduktor-hesap',
    ad: 'Planet Redüktör Hesap Atölyesi',
    dil: 'C# · WPF · .NET 10',
    ozet: 'Tek kademe planet dişli kutusunun ön boyutlandırması: diş sayısı arama, Lewis ve Hertz dayanımı, rulman ömrü, canlı evolvent çizim.',
    maddeler: ['Montaj koşulu ve komşu gezegen denetimiyle diş sayısı arama', 'PDF rapor (QuestPDF) ve AutoCAD R12 DXF dışa aktarma', 'Hesap çekirdeği ayrı ve testli kitaplık'],
    ekranlar: [
      { ad: '01-disli-cizimi', alt: 'Canlı evolvent dişli çizimi' },
      { ad: '02-aday-dis-sayilari', alt: 'Aday diş sayıları tablosu' },
      { ad: '03-sonuclar', alt: 'Dayanım ve ömür sonuçları' },
      { ad: '04-rapor', alt: 'PDF rapor önizlemesi' },
    ],
  },
  {
    klasor: 'modbus-saha-paneli',
    ad: 'Modbus Saha Paneli',
    dil: 'C# · WPF · .NET 10',
    ozet: 'Bu sayfadaki sensör düğümünün masaüstü ana birimi: kendi Modbus TCP/RTU katmanı, canlı izleme, register tablosu, alarm ve CSV kaydı.',
    maddeler: ['FC03 / FC04 / FC06 / FC16, CRC-16 ve istisna yanıtları', 'Yerleşik benzetici 127.0.0.1:5020 ile kartsız deneme', '4-20 mA ölçekleme ve NAMUR NE43 sınıflandırma'],
    ekranlar: [
      { ad: '01-canli-izleme', alt: 'İki kanallı canlı izleme' },
      { ad: '02-register-tablosu', alt: 'Register tablosu ve çerçeve günlüğü' },
      { ad: '03-alarm-kaydi', alt: 'Alarm kaydı' },
      { ad: '04-olcekleme-kayit', alt: '4-20 mA ölçekleme' },
    ],
  },
  {
    klasor: 'gerber-goruntuleyici',
    ad: 'Gerber ve Delik Görüntüleyici',
    dil: 'Python · PySide6',
    ozet: 'RS-274X Gerber ve Excellon dosyalarını katman katman ya da gerçekçi kart görünümünde açar. Ayrıştırıcılar sıfırdan yazıldı.',
    maddeler: ['Makro açıklıklar, bölgeler, adım-tekrar, X2 öznitelikleri', 'Pede yapışan ölçüm, delik tablosu, kart istatistiği', 'KiCad çıktı klasörünü tek seferde açar'],
    ekranlar: [
      { ad: 'kart', alt: 'Gerçekçi kart görünümü' },
      { ad: 'katman', alt: 'Katman görünümü' },
      { ad: 'olcum', alt: 'Ped merkezine yapışan ölçüm' },
      { ad: 'alt', alt: 'Kartın alt yüzü' },
    ],
  },
  {
    klasor: 'tolerans-zinciri',
    ad: 'Tolerans Zinciri Analizi',
    dil: 'Python · PySide6',
    ozet: 'Tek boyutlu ölçü zincirinde montaj boşluğunu dört yöntemle hesaplar: en kötü durum, RSS, değiştirilmiş RSS ve tohumlu Monte Carlo.',
    maddeler: ['Halka başına dağılım, Cp ve Cpk', 'Varyans katkısı Pareto’su ve Monte Carlo histogramı', 'Tek sayfalık rapor'],
    ekranlar: [
      { ad: 'zincir', alt: 'Ölçü zinciri vektör döngüsü' },
      { ad: 'dagilim', alt: 'Monte Carlo dağılımı' },
      { ad: 'katki', alt: 'Varyans katkısı' },
      { ad: 'karsilastirma', alt: 'Yöntem karşılaştırması' },
    ],
  },
]

export const DOSYALAR = dosyalar

// Sensör düğümünün Modbus haritası: apps/modbus-saha-paneli/src/ModbusSahaPaneli.Core/NodeModel.cs ile aynı.
export const MODBUS: [string, string, string][] = [
  ['30001-30002', 'Kanal 1 akımı', 'float32 mA'],
  ['30003-30004', 'Kanal 2 akımı', 'float32 mA'],
  ['30005-30006', 'Kart sıcaklığı (TMP102)', 'float32 °C'],
  ['30007', 'Besleme gerilimi × 100', 'uint16'],
  ['30008', 'Durum bitleri (açık devre, aşırı akım, RS-485)', 'bit'],
  ['40001', 'Düğüm adresi', '1-247'],
  ['40002', 'Baud sırası (1200 … 115200)', '0-7'],
  ['40003-40006', 'Kanal ölçek alt / üst', 'int16'],
  ['40010', 'Örnekleme aralığı', '10-10000 ms'],
]
