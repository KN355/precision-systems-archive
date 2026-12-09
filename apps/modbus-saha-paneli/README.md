# Modbus Saha Paneli

ESP32-S3 tabanlı, iki kanallı 4–20 mA ölçüm düğümü (RS-485) için Windows masaüstü Modbus ana birimi ve izleme paneli. C# / WPF, .NET 10. Modbus katmanı dış kitaplık kullanmadan yazıldı.

![Canlı izleme](ekran/01-canli-izleme.png)

## Neler var

- **Kendi Modbus ana birimi:** TCP (MBAP) ve RTU (CRC-16, 3,5 karakter sessizlik). FC03 / FC04 / FC06 / FC16. Zaman aşımı ve istisna yanıtları (0x01–0x0B) kullanıcıya açık Türkçe iletiyle gösterilir.
- **Yerleşik benzetici:** 127.0.0.1:5020 üzerinde Modbus TCP uç birimi. Ölçümler yavaşça kayar; kanal 2 belli aralıklarla aşırı akıma ya da açık devreye düşer.
- **Canlı izleme:** kanal kutuları (mühendislik değeri, mA, yüzde, NAMUR NE43 durumu), kart sıcaklığı, besleme gerilimi, durum bitleri. Ayrıca 1 / 2 / 10 dakikalık iki kanallı trend.
- **Register tablosu:** bütün harita, ham hex ve çözülmüş değer. Yazma öncesi yerel doğrulama yapılır (aralık, alt < üst). Elle okuma ve TX/RX çerçeve günlüğü de bu ekranda.
- **Alarm kaydı:** açık devre, aralık altı/üstü, aşırı akım, iletişim hataları.
- **4–20 mA ölçekleme:** kanal başına alt/üst değer, düğüme FC16 ile yazma ve iki yönlü dönüştürücü.
- **CSV kaydı:** her okuma bir satır. Zaman ISO 8601, ayraç virgül, ondalık nokta.
- Türkçe arayüz, tek tuşla İngilizce.

## Register haritası

| Adres | İçerik | Tür |
|---|---|---|
| 30001–30002 | Kanal 1 akımı (mA) | float32, büyük uçlu kelime sırası (ABCD) |
| 30003–30004 | Kanal 2 akımı (mA) | float32 |
| 30005–30006 | Kart sıcaklığı (°C) | float32 |
| 30007 | Besleme × 100 (V) | uint16 |
| 30008 | Durum bitleri (0: K1 açık devre, 1: K2 açık devre, 2: aşırı akım, 3: RS-485 hatası) | bits |
| 40001 | Uç birim adresi (1–247) | uint16 |
| 40002 | Baud indeksi (0–7) | uint16 |
| 40003–40006 | K1 alt/üst, K2 alt/üst ölçek | int16 |
| 40010 | Örnekleme aralığı (ms) | uint16 |

Kelime sırası arayüzden ABCD / CDAB olarak değiştirilebilir.

## Çalıştırma

- Hazır exe: `dist/ModbusSahaPaneli.exe`. Tek dosyadır, .NET kurulumu gerektirmez.
- Kaynaktan çalıştırmak için: `dotnet run --project src/ModbusSahaPaneli`
- Testler için: `dotnet test ModbusSahaPaneli.slnx`. CRC, PDU, float sırası, TCP/RTU ana-uç birim gidiş-dönüşü, istisnalar, zaman aşımı ve ölçekleme sınanır.
- Ekran görüntüsü almak için: `ModbusSahaPaneli.exe --screenshot cikti.png --tab canli|register|alarm|olcek [--lang en]`

## Ekranlar

| | |
|---|---|
| ![Register tablosu](ekran/02-register-tablosu.png) | ![Alarm kaydı](ekran/03-alarm-kaydi.png) |
| ![Ölçekleme ve kayıt](ekran/04-olcekleme-kayit.png) | ![English](ekran/05-live-dashboard-en.png) |

## Sınırlar

- RTU yolu, yazılımsal sanal seri port çiftiyle değil, birim testlerinde bellek içi akışla sınandı. Gerçek RS-485 donanımında denenmedi.
- Yalnız tek uç birim izlenir. Çoklu düğüm taraması yok.
