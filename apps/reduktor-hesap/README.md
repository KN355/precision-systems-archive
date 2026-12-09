# Planet Redüktör Hesap Atölyesi

Tek kademeli planet dişli kutusunun ön boyutlandırma aracı (güneş giriş, halka sabit, taşıyıcı çıkış). C# / WPF, .NET 10. Hesap çekirdeği arayüzden ayrı bir kitaplıktır ve testlidir.

![Dişli çizimi](ekran/01-disli-cizimi.png)

## Neler var

- **Diş sayısı arama:** hedef orana ve planet sayısına göre (Zs, Zp, Zr) kombinasyonlarını tarar. Arama şu koşulları denetler: montaj koşulu (Zs + Zr) / N tam sayı olmalı, komşu planetler çakışmamalı, z ≥ 17 olmalı. Sonuçlar önce oran hatasına, eşitlikte halka çapına göre sıralanır. Bir aday tek tıkla tasarıma uygulanır.
- **Diş dibi eğilmesi (Lewis):** σF = Ft·Kv / (b·m·Y). İki yönlü yüklenen planet dişinde σFP = 0,7·σFlim alınır.
- **Yüzey basıncı (Hertz):** güneş–planet ve planet–halka (iç dişli) kavramaları için hesaplanır. Emniyet katsayıları çubuk ve durum etiketiyle gösterilir.
- **Planet rulmanı ömrü:** L10h = (C/P)³·10⁶ / (60·n). Hız, planetin taşıyıcıya göre bağıl devridir. Rulman katalogdan otomatik seçilebilir; göbeğe sığma denetimi yapılır.
- **Canlı evolvent çizim:** gerçek evolvent profiller çizilir, döndürme hızı ayarlanabilir. Güneş–planet kavraması büyütülmüş bir ek pencerede, etki doğrusuyla gösterilir.
- **PDF rapor:** A4 boyutunda, QuestPDF ile üretilir. Uygulama içinde önizlenir.
- **DXF dışa aktarma:** AutoCAD R12 biçimindedir ve dış kitaplık kullanmadan yazıldı. Güneş, planet, halka, taşıyıcı ve bölüm daireleri ayrı katmanlardadır.
- Türkçe arayüz, tek tuşla İngilizce.

## Çalıştırma

- Hazır exe: `dist/ReduktorHesap.exe`. Tek dosyadır, .NET kurulumu gerektirmez.
- Kaynaktan çalıştırmak için: `dotnet run --project src/ReduktorHesap`
- Testler için: `dotnet test ReduktorHesap.slnx`. Sınanan konular:
  - oran ve montaj koşulu;
  - diş sayısı arama;
  - evolvent geometri;
  - Lewis, Hertz ve L10 sayıları;
  - DXF yapısı;
  - PDF üretimi.
- Ekran görüntüsü almak için: `ReduktorHesap.exe --screenshot cikti.png --tab cizim|aday|sonuc|rapor [--lang en]`

## Ekranlar

| | |
|---|---|
| ![Aday diş sayıları](ekran/02-aday-dis-sayilari.png) | ![Sonuçlar](ekran/03-sonuclar.png) |
| ![Rapor](ekran/04-rapor.png) | ![English](ekran/05-sonuclar-en.png) |

## Sınırlar

- Lewis ve Hertz sadeleştirilmiş biçimdedir. Bu araç ön boyutlandırma içindir, ISO 6336 hesabının yerine geçmez.
- Yalnız düz dişli, standart diş (α = 20°) desteklenir. Profil kaydırma ve helis açısı yok.
- Tek kademe ve tek kinematik düzen vardır (halka sabit).
- DXF çıktısı yalnız R12 biçimindedir.
