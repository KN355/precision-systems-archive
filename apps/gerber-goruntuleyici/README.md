# Gerber ve Delik Dosyası Görüntüleyici

Baskılı devre kartı üretim dosyalarını (RS-274X Gerber ve Excellon delik) açan, katman katman ya da gerçekçi kart görünümünde gösteren Windows masaüstü uygulaması. Ayrıştırıcılar bu projede sıfırdan yazıldı; dış Gerber kitaplığı kullanılmaz.

![Kart görünümü](ekran/kart.png)

## Neler yapar

- **Ayrıştırma:** RS-274X (`%FS`, `%MO`, `%AD` C/R/O/P ve makro, `%AM` ilkelleri, G01/G02/G03, G74/G75, G36/G37 bölgeleri, `%LPD/%LPC`, `%SR`, X2 dosya öznitelikleri) ve Excellon (METRIC/INCH, LZ/TZ, takım tablosu, G85 ve yönlendirmeli oluklar).
- **Katman yığını:** Her katmanın rengi ve görünürlüğü ayrı ayrı değiştirilir. Katman türü dosya adından ya da X2 özniteliğinden bulunur (KiCad adları ve Protel/Altium uzantıları).
- **İki görünüm:** Kart modu lehim maskesi, bakır, serigrafi ve delikleri gerçekçi renklerle birleştirir. Katmanlar modu her katmanı kendi rengiyle üst üste çizer. Kartı üstten ya da alttan (aynalı) görebilirsiniz.
- **Gezinme:** Tekerlek imlecin olduğu noktaya yakınlaştırır. Sol tuşla sürüklemek (ölçüm açıkken orta tuşla) kartı kaydırır. `F` ya da çift tık kartı ekrana sığdırır.
- **Ölçüm:** `M` ile açılır. Ped ve delik merkezlerine yapışır; sonucu mm ve mil olarak, ΔX, ΔY ve açıyla birlikte verir. `Esc` ya da sağ tık ölçümü temizler.
- **İstatistik:** Kart boyutu ve alanı (kenar döngüsünden), ped ve hat sayısı, en ince hat genişliği, bakır katman sayısı. Delik tablosu çapa göre sıralanır ve kaplamalı/kaplamasız deliklerle olukları ayrı gösterir.
- **Dosya açma:** Bir KiCad çıktı klasörü seçildiğinde içindeki Gerber ve delik dosyaları bulunur. Dosya ya da klasör pencereye sürüklenip bırakılabilir.
- **Dil:** Türkçe ve İngilizce arayüz; sağ üstteki düğmeyle anında değişir.

## Çalıştırma

Hazır exe: `dist/GerberGoruntuleyici.exe`. Kurulum gerekmez.

Kaynaktan çalıştırmak için:

```
cd apps/gerber-goruntuleyici
../.venv-py/Scripts/python.exe main.py                 # örnek kartla açılır
../.venv-py/Scripts/python.exe main.py C:/proje/gerber  # klasör ya da dosyalar
../.venv-py/Scripts/python.exe main.py --lang en
```

Uygulama açılışta exe'nin yanındaki `ornek/` klasörüne bakar. Klasör yoksa 60×40 mm'lik iki katmanlı örnek kartı kodla üretir.

Ekran görüntüsü almak için (1600×1000 PNG kaydeder ve kapanır):

```
main.py --screenshot ekran/kart.png --tab kart      # kart | katman | olcum | alt
```

## Test ve paketleme

```
../.venv-py/Scripts/python.exe -m pytest -q
../.venv-py/Scripts/python.exe paketle.py           # dist/GerberGoruntuleyici.exe
```

`paketle.py` PyInstaller ile tek dosyalık, konsolsuz bir exe üretir. Kullanılmayan Qt modülleri ve eklentileri pakete alınmaz.

## Ekran görüntüleri

| Dosya | İçerik |
|---|---|
| `ekran/kart.png` | Gerçekçi kart görünümü, üstten |
| `ekran/alt.png` | Kartın alt yüzü |
| `ekran/katman.png` | Katmanlar modu |
| `ekran/olcum.png` | Ped merkezleri arasında ölçüm |
| `ekran/kart-en.png` | İngilizce arayüz |
| `ekran/exe-olcum.png` | Paketlenmiş exe'nin kendi aldığı görüntü |

## Bilinen sınırlar

- `%AB` açıklık blokları, `%LM/%LR/%LS` açıklık dönüşümleri ve `%IPNEG` desteklenmez. Bunlarla karşılaşıldığında katman bir uyarı kaydı tutar ve çizime devam eder.
- İç bakır katmanlar katmanlar modunda çizilir; kart modu yalnız dış yüzleri gösterir.
- ODB++ ve IPC-2581 biçimleri okunmaz.
- DRC (tasarım kuralı denetimi) yoktur; "en ince hat" yalnız çizgi genişliklerine bakar.
