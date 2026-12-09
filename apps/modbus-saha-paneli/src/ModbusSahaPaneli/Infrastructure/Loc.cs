using System.ComponentModel;
using System.Globalization;
using System.Windows.Data;
using System.Windows.Markup;

namespace ModbusSahaPaneli.Infrastructure;

/// <summary>Arayüz metinleri (Türkçe varsayılan, İngilizce seçenek). XAML'de {l:T Anahtar} ile bağlanır.</summary>
public sealed class Loc : INotifyPropertyChanged
{
    public static Loc Instance { get; } = new();
    public event PropertyChangedEventHandler? PropertyChanged;
    public event Action? LanguageChanged;

    public bool IsEnglish { get; private set; }
    public CultureInfo Culture { get; private set; } = CultureInfo.GetCultureInfo("tr-TR");

    public string this[string key] => Strings.TryGetValue(key, out var v) ? (IsEnglish ? v.En : v.Tr) : key;

    public string F(string key, params object?[] args) => string.Format(Culture, this[key], args);

    public void SetEnglish(bool english)
    {
        if (IsEnglish == english) return;
        IsEnglish = english;
        Culture = CultureInfo.GetCultureInfo(english ? "en-US" : "tr-TR");
        CultureInfo.CurrentCulture = Culture;
        CultureInfo.CurrentUICulture = Culture;
        PropertyChanged?.Invoke(this, new PropertyChangedEventArgs("Item[]"));
        LanguageChanged?.Invoke();
    }

    private static readonly Dictionary<string, (string Tr, string En)> Strings = new()
    {
        ["app_title"] = ("Modbus Saha Paneli", "Modbus Field Panel"),
        ["app_sub"] = ("ESP32-S3 sensör düğümü · 2 × 4–20 mA · RS-485", "ESP32-S3 sensor node · 2 × 4–20 mA · RS-485"),

        // Sekmeler
        ["tab_live"] = ("Canlı İzleme", "Live View"),
        ["tab_regs"] = ("Register Tablosu", "Register Table"),
        ["tab_alarms"] = ("Alarm Kaydı", "Alarm Log"),
        ["tab_scaling"] = ("Ölçekleme ve Kayıt", "Scaling and Recording"),

        // Bağlantı paneli
        ["conn"] = ("Bağlantı", "Connection"),
        ["host"] = ("Sunucu", "Host"),
        ["port"] = ("Port", "Port"),
        ["com_port"] = ("Seri port", "Serial port"),
        ["baud"] = ("Baud", "Baud"),
        ["frame_fmt"] = ("Çerçeve", "Framing"),
        ["unit_id"] = ("Birim no", "Unit ID"),
        ["word_order"] = ("Kelime sırası", "Word order"),
        ["word_order_tip"] = ("float32 için kelime sırası. ABCD: yüksek kelime ilk registerda (düğümün varsayılanı). CDAB: kelimeler yer değiştirmiş.",
                              "Word order for float32. ABCD: high word in the first register (node default). CDAB: words swapped."),
        ["poll"] = ("Okuma aralığı", "Poll interval"),
        ["timeout"] = ("Zaman aşımı (ms)", "Timeout (ms)"),
        ["connect"] = ("Bağlan", "Connect"),
        ["connecting"] = ("Bağlanıyor…", "Connecting…"),
        ["disconnect"] = ("Bağlantıyı kes", "Disconnect"),
        ["refresh_ports"] = ("Portları yenile", "Refresh ports"),
        ["no_ports"] = ("Seri port bulunamadı", "No serial ports found"),
        ["sim"] = ("Yerleşik benzetici", "Built-in simulator"),
        ["sim_desc"] = ("127.0.0.1:5020 üzerinde Modbus TCP uç birimi. Ölçümler yavaşça sapar; kanal 2 belli aralıklarla aşırı akıma ya da açık devreye düşer.",
                        "Modbus TCP slave on 127.0.0.1:5020. Readings drift slowly; channel 2 periodically goes overcurrent or open loop."),
        ["sim_on"] = ("Çalışıyor · {0} istemci", "Running · {0} client(s)"),
        ["sim_off"] = ("Kapalı", "Off"),
        ["sim_port_busy"] = ("Benzetici başlatılamadı: 5020 portu kullanımda.", "Simulator could not start: port 5020 is in use."),
        ["stats"] = ("İletişim", "Communication"),
        ["st_req"] = ("İstek", "Requests"),
        ["st_resp"] = ("Yanıt", "Responses"),
        ["st_timeout"] = ("Zaman aşımı", "Timeouts"),
        ["st_exc"] = ("İstisna yanıtı", "Exception replies"),
        ["st_proto"] = ("Çerçeve / CRC hatası", "Frame / CRC errors"),
        ["st_rtt"] = ("Gidiş-dönüş (son / ort.)", "Round trip (last / avg)"),
        ["st_success"] = ("Başarı oranı", "Success rate"),

        // Başlık çipleri
        ["pill_connected"] = ("Bağlı · {0}", "Connected · {0}"),
        ["pill_disconnected"] = ("Bağlı değil", "Not connected"),
        ["pill_commerr"] = ("İletişim hatası · {0}", "Comm error · {0}"),
        ["pill_alarms"] = ("{0} etkin alarm", "{0} active alarm(s)"),
        ["pill_noalarm"] = ("Alarm yok", "No alarms"),
        ["pill_rec"] = ("CSV kaydı · {0} satır", "CSV recording · {0} rows"),

        // Canlı izleme
        ["ch1"] = ("Kanal 1", "Channel 1"),
        ["ch2"] = ("Kanal 2", "Channel 2"),
        ["ch1_tag"] = ("Hat basıncı", "Line pressure"),
        ["ch2_tag"] = ("Proses sıcaklığı", "Process temperature"),
        ["board_temp"] = ("Kart sıcaklığı", "Board temperature"),
        ["board_temp_sub"] = ("Uyarı eşiği 70 °C", "Warning above 70 °C"),
        ["supply"] = ("Besleme gerilimi", "Supply voltage"),
        ["supply_sub"] = ("Nominal 24 V · izin 20–28 V", "Nominal 24 V · allowed 20–28 V"),
        ["state_normal"] = ("Normal", "Normal"),
        ["state_under"] = ("Aralık altı", "Under range"),
        ["state_over"] = ("Aralık üstü", "Over range"),
        ["state_open"] = ("Açık devre", "Open loop"),
        ["state_overcurrent"] = ("Aşırı akım", "Overcurrent"),
        ["state_nodata"] = ("Veri yok", "No data"),
        ["state_warn"] = ("Uyarı", "Warning"),
        ["status_bits"] = ("Durum bitleri · 30008", "Status bits · 30008"),
        ["bit0"] = ("K1 açık devre", "CH1 open loop"),
        ["bit1"] = ("K2 açık devre", "CH2 open loop"),
        ["bit2"] = ("Aşırı akım", "Overcurrent"),
        ["bit3"] = ("RS-485 hatası", "RS-485 fault"),
        ["trend"] = ("Akım trendi", "Current trend"),
        ["trend_sub"] = ("mA · kırmızı kesikli çizgiler 3,6 mA açık devre ve 21 mA aşırı akım eşikleri", "mA · red dashed lines are the 3.6 mA open-loop and 21 mA overcurrent thresholds"),
        ["win_1"] = ("1 dk", "1 min"),
        ["win_2"] = ("2 dk", "2 min"),
        ["win_10"] = ("10 dk", "10 min"),
        ["last_read"] = ("Son okuma", "Last read"),

        // Register tablosu
        ["col_addr"] = ("Adres", "Address"),
        ["col_name"] = ("Ad", "Name"),
        ["col_type"] = ("Tür", "Type"),
        ["col_access"] = ("Erişim", "Access"),
        ["col_raw"] = ("Ham (hex)", "Raw (hex)"),
        ["col_value"] = ("Değer", "Value"),
        ["col_unit"] = ("Birim", "Unit"),
        ["reg_ch1"] = ("K1 döngü akımı", "CH1 loop current"),
        ["reg_ch2"] = ("K2 döngü akımı", "CH2 loop current"),
        ["reg_temp"] = ("Kart sıcaklığı", "Board temperature"),
        ["reg_supply"] = ("Besleme gerilimi ×100", "Supply voltage ×100"),
        ["reg_status"] = ("Durum bitleri", "Status bits"),
        ["reg_addr"] = ("Uç birim adresi", "Slave address"),
        ["reg_baud"] = ("Baud indeksi", "Baud index"),
        ["reg_ch1min"] = ("K1 ölçek alt", "CH1 scale min"),
        ["reg_ch1max"] = ("K1 ölçek üst", "CH1 scale max"),
        ["reg_ch2min"] = ("K2 ölçek alt", "CH2 scale min"),
        ["reg_ch2max"] = ("K2 ölçek üst", "CH2 scale max"),
        ["reg_interval"] = ("Örnekleme aralığı", "Sample interval"),
        ["acc_r"] = ("Oku", "Read"),
        ["acc_rw"] = ("Oku/Yaz", "Read/Write"),
        ["write_title"] = ("Registera yaz", "Write register"),
        ["write_hint"] = ("Tablodan bir tutma registerı (4xxxx) seçin.", "Select a holding register (4xxxx) in the table."),
        ["write_readonly"] = ("Bu register salt okunur (giriş registerı).", "This register is read-only (input register)."),
        ["current_value"] = ("Mevcut değer", "Current value"),
        ["new_value"] = ("Yeni değer", "New value"),
        ["allowed"] = ("İzin verilen", "Allowed"),
        ["skip_validation"] = ("Yerel doğrulamayı atla (uç birimin istisna yanıtını görmek için)", "Skip local validation (to see the slave's exception reply)"),
        ["write_btn"] = ("Yaz · FC06", "Write · FC06"),
        ["write_ok"] = ("{0} ← {1} yazıldı ve uç birim onayladı.", "{0} ← {1} written and echoed by the slave."),
        ["write_exc"] = ("Uç birim istisnası 0x{0:X2} · {1}", "Slave exception 0x{0:X2} · {1}"),
        ["write_fail"] = ("Yazma başarısız: {0}", "Write failed: {0}"),
        ["not_connected"] = ("Önce bağlanın.", "Connect first."),
        ["bad_number"] = ("Geçerli bir tamsayı girin.", "Enter a valid integer."),
        ["val_range_1_247"] = ("Adres 1–247 aralığında olmalı.", "Address must be within 1–247."),
        ["val_range_baud"] = ("Baud indeksi 0–7 olmalı (1200…115200).", "Baud index must be 0–7 (1200…115200)."),
        ["val_min_lt_max"] = ("Ölçek alt değeri üst değerden küçük olmalı.", "Scale min must be less than scale max."),
        ["val_range_interval"] = ("Örnekleme aralığı 10–10000 ms olmalı.", "Sample interval must be 10–10000 ms."),
        ["val_not_writable"] = ("Bu adres yazılabilir değil.", "This address is not writable."),
        ["val_int16"] = ("int16 aralığı: −32768…32767.", "int16 range: −32768…32767."),
        ["val_uint16"] = ("uint16 aralığı: 0…65535.", "uint16 range: 0…65535."),
        ["allow_addr"] = ("1–247", "1–247"),
        ["allow_baud"] = ("0–7 · 0=1200 … 3=9600 … 7=115200", "0–7 · 0=1200 … 3=9600 … 7=115200"),
        ["allow_scale"] = ("int16 · alt < üst", "int16 · min < max"),
        ["allow_interval"] = ("10–10000 ms", "10–10000 ms"),
        ["manual_title"] = ("Elle okuma", "Manual read"),
        ["manual_hint"] = ("3xxxx adresleri FC04, 4xxxx adresleri FC03 ile okunur. Harita dışı bir adres uç birimden istisna 0x02 döndürür.",
                           "3xxxx addresses use FC04, 4xxxx use FC03. An address outside the map returns exception 0x02 from the slave."),
        ["start_addr"] = ("Başlangıç", "Start"),
        ["count"] = ("Adet", "Count"),
        ["read_btn"] = ("Oku", "Read"),
        ["manual_ok"] = ("{0} register okundu: {1}", "{0} register(s) read: {1}"),
        ["bad_address"] = ("Adres 30001–39999 ya da 40001–49999 olmalı; adet 1–125.", "Address must be 30001–39999 or 40001–49999; count 1–125."),
        ["frames"] = ("Çerçeve günlüğü · TX/RX", "Frame log · TX/RX"),
        ["pause"] = ("Duraklat", "Pause"),
        ["col_time"] = ("Zaman", "Time"),
        ["col_dir"] = ("Yön", "Dir"),
        ["col_bytes"] = ("Baytlar", "Bytes"),
        ["col_note"] = ("Çözüm", "Decoded"),

        // Alarm kaydı
        ["al_active"] = ("Etkin alarm", "Active alarms"),
        ["al_total"] = ("Kayıt sayısı", "Log entries"),
        ["al_warn"] = ("Uyarı", "Warnings"),
        ["al_err"] = ("Alarm", "Alarms"),
        ["al_clear"] = ("Kaydı temizle", "Clear log"),
        ["col_sev"] = ("Önem", "Severity"),
        ["col_source"] = ("Kaynak", "Source"),
        ["col_msg"] = ("İleti", "Message"),
        ["sev_info"] = ("Bilgi", "Info"),
        ["sev_ok"] = ("Normal", "Normal"),
        ["sev_warn"] = ("Uyarı", "Warning"),
        ["sev_err"] = ("Alarm", "Alarm"),
        ["src_node"] = ("Düğüm", "Node"),
        ["src_comm"] = ("İletişim", "Comm"),
        ["src_user"] = ("Kullanıcı", "User"),
        ["src_sim"] = ("Benzetici", "Simulator"),
        ["src_csv"] = ("CSV", "CSV"),
        ["m_open"] = ("Açık devre: döngü akımı {0:0.00} mA (< 3,6 mA)", "Open loop: loop current {0:0.00} mA (< 3.6 mA)"),
        ["m_open_clear"] = ("Açık devre durumu kalktı ({0:0.00} mA)", "Open-loop condition cleared ({0:0.00} mA)"),
        ["m_overcurrent"] = ("Aşırı akım: döngü akımı {0:0.00} mA (> 21 mA)", "Overcurrent: loop current {0:0.00} mA (> 21 mA)"),
        ["m_overcurrent_clear"] = ("Aşırı akım durumu kalktı", "Overcurrent condition cleared"),
        ["m_rs485"] = ("Düğüm RS-485 hatası bildirdi (bit 3)", "Node reported an RS-485 fault (bit 3)"),
        ["m_rs485_clear"] = ("RS-485 hatası kalktı", "RS-485 fault cleared"),
        ["m_under"] = ("Ölçüm aralığının altında: {0:0.00} mA (NAMUR NE43 < 3,8 mA)", "Below measuring range: {0:0.00} mA (NAMUR NE43 < 3.8 mA)"),
        ["m_over"] = ("Ölçüm aralığının üstünde: {0:0.00} mA (NAMUR NE43 > 20,5 mA)", "Above measuring range: {0:0.00} mA (NAMUR NE43 > 20.5 mA)"),
        ["m_normal"] = ("Ölçüm aralığına döndü: {0:0.00} mA", "Back in measuring range: {0:0.00} mA"),
        ["m_temp_hi"] = ("Kart sıcaklığı yüksek: {0:0.0} °C (> 70 °C)", "Board temperature high: {0:0.0} °C (> 70 °C)"),
        ["m_temp_ok"] = ("Kart sıcaklığı normale döndü: {0:0.0} °C", "Board temperature back to normal: {0:0.0} °C"),
        ["m_supply_bad"] = ("Besleme gerilimi aralık dışında: {0:0.00} V", "Supply voltage out of range: {0:0.00} V"),
        ["m_supply_ok"] = ("Besleme gerilimi normale döndü: {0:0.00} V", "Supply voltage back to normal: {0:0.00} V"),
        ["m_connected"] = ("Bağlantı kuruldu: {0}", "Connected: {0}"),
        ["m_disconnected"] = ("Bağlantı kapatıldı", "Disconnected"),
        ["m_connect_fail"] = ("Bağlanılamadı: {0}", "Could not connect: {0}"),
        ["m_comm_timeout"] = ("Yanıt yok: {0}", "No response: {0}"),
        ["m_comm_exc"] = ("Uç birim istisnası 0x{0:X2} ({1}) · FC{2:00}", "Slave exception 0x{0:X2} ({1}) · FC{2:00}"),
        ["m_comm_proto"] = ("Çerçeve hatası: {0}", "Frame error: {0}"),
        ["m_comm_io"] = ("Bağlantı hatası: {0}", "Link error: {0}"),
        ["m_comm_ok"] = ("İletişim yeniden kuruldu", "Communication restored"),
        ["m_write"] = ("{0} ← {1} yazıldı", "{0} ← {1} written"),
        ["m_write_exc"] = ("{0} yazması reddedildi: istisna 0x{1:X2} ({2})", "Write to {0} rejected: exception 0x{1:X2} ({2})"),
        ["m_scale_write"] = ("Ölçek yazıldı (FC16 40003–40006): K1 {0}…{1}, K2 {2}…{3}", "Scale written (FC16 40003–40006): CH1 {0}…{1}, CH2 {2}…{3}"),
        ["m_sim_start"] = ("Benzetici başlatıldı (127.0.0.1:{0})", "Simulator started (127.0.0.1:{0})"),
        ["m_sim_stop"] = ("Benzetici durduruldu", "Simulator stopped"),
        ["m_csv_start"] = ("CSV kaydı başladı: {0}", "CSV recording started: {0}"),
        ["m_csv_stop"] = ("CSV kaydı durdu · {0} satır", "CSV recording stopped · {0} rows"),
        ["m_csv_fail"] = ("CSV dosyası açılamadı: {0}", "Could not open CSV file: {0}"),

        ["src_ch1"] = ("Kanal 1", "Channel 1"),
        ["src_ch2"] = ("Kanal 2", "Channel 2"),
        ["src_board"] = ("Kart", "Board"),
        ["scale_tag"] = ("Etiket", "Tag"),
        ["scale_unit"] = ("Birim", "Unit"),
        ["csv_last"] = ("Son yazılan satır", "Last row written"),
        ["csv_header"] = ("Başlık satırı", "Header row"),
        ["m_write_local"] = ("{0} yazması yerel doğrulamada durduruldu: {1}", "Write to {0} blocked by local validation: {1}"),
        ["manual_exc"] = ("İstisna 0x{0:X2} · {1} (FC{2:00})", "Exception 0x{0:X2} · {1} (FC{2:00})"),
        ["frames_count"] = ("son {0} çerçeve", "last {0} frames"),
        ["holding_section"] = ("Tutma registerları · FC03 / FC06 / FC16", "Holding registers · FC03 / FC06 / FC16"),
        ["input_section"] = ("Giriş registerları · FC04", "Input registers · FC04"),
        ["selected"] = ("Seçili", "Selected"),
        ["word_tip_hint"] = ("float32 iki registerda", "float32 spans two registers"),
        // Ölçekleme ve kayıt
        ["scale_title"] = ("4–20 mA ölçekleme", "4–20 mA scaling"),
        ["scale_formula"] = ("Değer = alt + (I − 4 mA) / 16 mA × (üst − alt)", "Value = min + (I − 4 mA) / 16 mA × (max − min)"),
        ["scale_min"] = ("Alt (4 mA)", "Min (4 mA)"),
        ["scale_max"] = ("Üst (20 mA)", "Max (20 mA)"),
        ["scale_node"] = ("Düğümdeki değer", "Value on node"),
        ["scale_write"] = ("Ölçeği düğüme yaz · FC16", "Write scale to node · FC16"),
        ["scale_bad"] = ("Ölçek değerleri int16 tamsayı olmalı ve alt < üst.", "Scale values must be int16 integers with min < max."),
        ["scale_ok"] = ("Ölçek yazıldı.", "Scale written."),
        ["calc"] = ("Dönüştürücü", "Converter"),
        ["calc_ma"] = ("Akım (mA)", "Current (mA)"),
        ["calc_eng"] = ("Mühendislik değeri", "Engineering value"),
        ["live"] = ("Canlı", "Live"),
        ["namur"] = ("NAMUR NE43 bantları", "NAMUR NE43 bands"),
        ["namur_open"] = ("< 3,6 mA · açık devre (düğüm bit 0/1)", "< 3.6 mA · open loop (node bit 0/1)"),
        ["namur_under"] = ("3,6–3,8 mA · aralık altı", "3.6–3.8 mA · under range"),
        ["namur_ok"] = ("3,8–20,5 mA · ölçüm aralığı (4–20 mA nominal)", "3.8–20.5 mA · measuring range (4–20 mA nominal)"),
        ["namur_over"] = ("20,5–21 mA · aralık üstü", "20.5–21 mA · over range"),
        ["namur_oc"] = ("> 21 mA · aşırı akım (düğüm bit 2)", "> 21 mA · overcurrent (node bit 2)"),
        ["csv_title"] = ("CSV kaydı", "CSV recording"),
        ["csv_desc"] = ("Her okuma bir satır: ISO 8601 zaman, iki kanalın mA ve mühendislik değeri, kart sıcaklığı, besleme, durum bitleri. Ayraç virgül, ondalık nokta.",
                        "One row per poll: ISO 8601 time, mA and engineering value of both channels, board temperature, supply, status bits. Comma separated, decimal point."),
        ["csv_file"] = ("Dosya", "File"),
        ["browse"] = ("Gözat…", "Browse…"),
        ["rec_start"] = ("Kaydı başlat", "Start recording"),
        ["rec_stop"] = ("Kaydı durdur", "Stop recording"),
        ["rec_rows"] = ("{0} satır · {1}", "{0} rows · {1}"),
        ["rec_idle"] = ("Kayıt yok", "Not recording"),
        ["csv_columns"] = ("Sütunlar", "Columns"),

        // Durum çubuğu
        ["sb_ready"] = ("Hazır", "Ready"),
        ["sb_cycle"] = ("Döngü {0} ms", "Cycle {0} ms"),
        ["sb_lastread"] = ("Son okuma {0}", "Last read {0}"),
        ["sb_never"] = ("Henüz okuma yok", "No reads yet"),
        ["lang"] = ("Dil", "Language"),
        ["invalid_conn"] = ("Bağlantı ayarları geçersiz: {0}", "Invalid connection settings: {0}"),
        ["invalid_port"] = ("port 1–65535", "port 1–65535"),
        ["invalid_unit"] = ("birim no 0–255", "unit ID 0–255"),
        ["invalid_timeout"] = ("zaman aşımı 50–10000 ms", "timeout 50–10000 ms"),
        ["invalid_com"] = ("seri port seçin", "select a serial port"),
    };
}

/// <summary>XAML kısaltması: Text="{l:T conn}"</summary>
[MarkupExtensionReturnType(typeof(object))]
public sealed class T(string key) : MarkupExtension
{
    public string Key { get; set; } = key;
    public T() : this("") { }

    public override object ProvideValue(IServiceProvider serviceProvider)
        => new Binding($"[{Key}]") { Source = Loc.Instance, Mode = BindingMode.OneWay }.ProvideValue(serviceProvider);
}
