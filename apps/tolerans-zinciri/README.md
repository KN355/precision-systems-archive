# Tolerans Zinciri Analizi

Tek boyutlu ölçü zincirlerinde (1D tolerance stack-up) montaj boşluğunu dört yöntemle hesaplayan Windows masaüstü uygulaması. Bu yöntemler en kötü durum, RSS, değiştirilmiş RSS ve tohumlu Monte Carlo'dur. Sonuçlar gereksinimle karşılaştırılır, hangi halkanın ne kadar etkilediği grafiklerle gösterilir ve tek sayfalık bir rapor alınır.

![Ölçü zinciri](ekran/zincir.png)

## Neler yapar

- **Halka tablosu:** Her halkanın ad, nominal, +/− tolerans, yön (+ boşluğu büyütür, − küçültür), dağılım (normal, düzgün, üçgen), Cp ve Cpk değerleri doğrudan tabloda düzenlenir. Halka eklenir, silinir, yukarı ya da aşağı taşınır. Virgül ve nokta ondalık olarak kabul edilir.
- **Gereksinim:** En az ve en çok boşluk ayrı ayrı açılıp kapatılabilir.
- **Yöntemler:**
  - En kötü durum: Σh.
  - RSS: √Σh².
  - Değiştirilmiş RSS: 1,5 × RSS, en kötü durumla sınırlı.
  - Monte Carlo: 100.000 ile 1.000.000 örnek, sabit tohumla tekrarlanabilir. Aralık ±3σ yüzdelikleriyle (0,135 / 99,865) verilir.
- **Sonuçlar:** Her yöntem için boşluk aralığı, sınır dışı yüzde, PPM, Cpk ve UYGUN / SINIR DIŞI kararı. Ayrıca nominal, orta ve beklenen ortalama boşluk ile boşluk σ.
- **Grafikler (QPainter):**
  - vektör döngüsü çizimi
  - varyans katkısı Pareto'su (σ² payı ve birikimli çizgi)
  - normal eğrili Monte Carlo histogramı
  - yöntem karşılaştırması
- **Örnekler:**
  - Dişli kutusu mil boşluğu: 5 halka, gereksinim 0,05–0,45 mm.
  - Muhafaza içinde kart yüksekliği: 6 halka, en az 2,40 mm.
- **Dosya:** Zincir JSON olarak kaydedilip açılır. Tablo ve sonuçlar CSV'ye aktarılır (`;` ayırıcılı, UTF-8). A4 rapor PDF (QPrinter) ya da PNG olarak alınır.
- **Dil:** Türkçe ve İngilizce arayüz; sağ üstteki düğmeyle anında değişir. Örnek halka adları da çevrilir.

## Çalıştırma

Hazır exe: `dist/ToleransZinciri.exe`. Kurulum gerekmez.

Kaynaktan çalıştırmak için:

```
cd apps/tolerans-zinciri
../.venv-py/Scripts/python.exe main.py                  # dişli kutusu örneğiyle açılır
../.venv-py/Scripts/python.exe main.py zincir.json      # kayıtlı zincir
../.venv-py/Scripts/python.exe main.py --ornek pcb --lang en
```

`F5` yeniden hesaplar. Tablodaki her değişiklik de sonuçları kendiliğinden günceller.

Ekran görüntüsü almak için (1600×1000 PNG kaydeder ve kapanır):

```
main.py --screenshot ekran/zincir.png --tab zincir      # zincir | katki | dagilim | karsilastirma
```

## Test ve paketleme

```
../.venv-py/Scripts/python.exe -m pytest -q
../.venv-py/Scripts/python.exe paketle.py                # dist/ToleransZinciri.exe
```

Testler şunları denetler:

- En kötü durum ve RSS sonuçları elle yapılan hesapla tutar.
- Monte Carlo aynı tohumla aynı sonucu verir ve örnek arttıkça kapalı biçimli değere yaklaşır.
- Katkıların toplamı %100'dür.
- JSON ve CSV gidiş-dönüşleri doğru çalışır.
- Arayüz kurulur, dil değişir ve rapor PDF/PNG olarak üretilir.

`paketle.py` PyInstaller ile tek dosyalık, konsolsuz bir exe üretir. PDF raporu için QtPrintSupport pakette kalır. Kullanılmayan Qt modülleri ve eklentileri pakete alınmaz.

## Ekran görüntüleri

| Dosya | İçerik |
|---|---|
| `ekran/zincir.png` | Halka tablosu, sonuç kartları ve vektör döngüsü |
| `ekran/katki.png` | Varyans katkısı Pareto grafiği |
| `ekran/dagilim.png` | Monte Carlo boşluk histogramı |
| `ekran/karsilastirma.png` | Yöntemlere göre boşluk aralığı |
| `ekran/pcb-en.png` | Kart yüksekliği örneği, İngilizce arayüz |
| `ekran/rapor.png` | Tek sayfalık A4 rapor (PDF ile aynı düzen) |
| `ekran/exe-karsilastirma.png` | Paketlenmiş exe'nin kendi aldığı görüntü |

## Bilinen sınırlar

- Yalnız tek boyutlu, doğrusal zincir hesaplanır. Geometrik toleranslar (GD&T), açısal etkiler ve 2B/3B vektör döngüleri yoktur.
- Halkalar birbirinden bağımsız sayılır; halkalar arası korelasyon girilemez.
- Histogramın üzerindeki eğri yalnız normal dağılım uydurmasıdır.
- Cpk yalnız normal dağılımlı halkalarda kullanılır. Ortalama kayması üst sınıra doğru varsayılır.
- Rapor tek sayfadır. Çok uzun zincirlerde tablo sayfaya sığmayabilir.
