using System.ComponentModel;
using System.Globalization;
using System.Windows.Data;
using System.Windows.Markup;

namespace ReduktorHesap.Infrastructure;

/// <summary>Arayüz metinleri (Türkçe varsayılan, İngilizce seçenek). XAML'de {l:T anahtar} ile bağlanır.</summary>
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
        ["app_title"] = ("Planet Redüktör Hesap Atölyesi", "Planetary Gearbox Workshop"),
        ["app_sub"] = ("Tek kademe · güneş giriş · halka sabit · taşıyıcı çıkış", "Single stage · sun input · fixed ring · carrier output"),
        ["lang"] = ("Dil", "Language"),
        ["dxf_btn"] = ("DXF kaydet", "Save DXF"),
        ["pdf_btn"] = ("PDF rapor", "PDF report"),

        // Sekmeler
        ["tab_drawing"] = ("Dişli Çizimi", "Gear Drawing"),
        ["tab_candidates"] = ("Aday Diş Sayıları", "Tooth Count Candidates"),
        ["tab_results"] = ("Sonuçlar", "Results"),
        ["tab_report"] = ("Rapor", "Report"),

        // Girdi paneli
        ["duty"] = ("Görev", "Duty"),
        ["power"] = ("Güç (kW)", "Power (kW)"),
        ["rpm"] = ("Giriş devri (dev/dk)", "Input speed (rpm)"),
        ["target_ratio"] = ("Hedef oran i", "Target ratio i"),
        ["planets"] = ("Planet sayısı N", "Number of planets N"),
        ["gearing"] = ("Dişli", "Gearing"),
        ["zs"] = ("Güneş Zs", "Sun Zs"),
        ["zp"] = ("Planet Zp", "Planet Zp"),
        ["zr"] = ("Halka Zr", "Ring Zr"),
        ["module"] = ("Modül m (mm)", "Module m (mm)"),
        ["face"] = ("Diş genişliği b (mm)", "Face width b (mm)"),
        ["actual_ratio"] = ("Gerçek oran", "Actual ratio"),
        ["show_candidates"] = ("Adayları göster", "Show candidates"),
        ["material"] = ("Malzeme", "Material"),
        ["mat_sun"] = ("Güneş ve planet", "Sun and planet"),
        ["mat_ring"] = ("Halka", "Ring"),
        ["mat_limits"] = ("σHlim {0} · σFlim {1} MPa · {2}", "σHlim {0} · σFlim {1} MPa · {2}"),
        ["factors"] = ("Katsayılar", "Factors"),
        ["ka"] = ("Uygulama KA", "Application KA"),
        ["kg"] = ("Yük paylaşımı Kγ", "Load sharing Kγ"),
        ["eta"] = ("Verim η", "Efficiency η"),
        ["bearing"] = ("Planet rulmanı", "Planet bearing"),
        ["bearing_auto"] = ("Göbeğe sığan en büyüğü otomatik seç", "Pick the largest that fits automatically"),
        ["bearing_code"] = ("Rulman", "Bearing"),
        ["bearing_count"] = ("Planet başına", "Per planet"),
        ["life"] = ("Hedef ömür (saat)", "Target life (hours)"),
        ["err_number"] = ("{0}: sayı girin", "{0}: enter a number"),
        ["err_int"] = ("{0}: tam sayı girin", "{0}: enter a whole number"),
        ["err_range"] = ("{0}: {1} ile {2} arasında olmalı", "{0}: must be between {1} and {2}"),
        ["err_calc"] = ("Hesap yapılamadı: {0}", "Calculation failed: {0}"),
        ["input_hint"] = ("Son geçerli sonuç gösteriliyor.", "Showing the last valid result."),

        // Başlık çipleri
        ["chip_ratio"] = ("i = {0}", "i = {0}"),
        ["chip_sf"] = ("SF min {0}", "SF min {0}"),
        ["chip_sh"] = ("SH min {0}", "SH min {0}"),
        ["chip_l10"] = ("L10 {0} sa", "L10 {0} h"),
        ["state_ok"] = ("UYGUN", "PASS"),
        ["state_warn"] = ("SINIRDA", "MARGINAL"),
        ["state_fail"] = ("YETERSİZ", "FAIL"),
        ["overall"] = ("Genel sonuç", "Overall"),

        // Çizim sekmesi
        ["animate"] = ("Döndür", "Rotate"),
        ["speed"] = ("Hız", "Speed"),
        ["inset"] = ("Güneş – planet kavraması", "Sun – planet mesh"),
        ["lg_sun"] = ("Güneş (giriş)", "Sun (input)"),
        ["lg_planet"] = ("Planet", "Planet"),
        ["lg_ring"] = ("Halka (sabit)", "Ring (fixed)"),
        ["lg_carrier"] = ("Taşıyıcı (çıkış)", "Carrier (output)"),
        ["lg_pitch"] = ("Bölüm dairesi", "Pitch circle"),
        ["dims"] = ("Ölçüler (mm)", "Dimensions (mm)"),
        ["col_gear"] = ("Dişli", "Gear"),
        ["stage_facts"] = ("Kademe", "Stage"),
        ["center_distance"] = ("Eksen aralığı a", "Centre distance a"),
        ["ring_outer"] = ("Halka dış çapı", "Ring outside diameter"),
        ["eps_sp"] = ("Kavrama oranı güneş–planet", "Contact ratio sun–planet"),
        ["eps_pr"] = ("Kavrama oranı planet–halka", "Contact ratio planet–ring"),
        ["neighbor_gap"] = ("Komşu planet boşluğu", "Adjacent planet clearance"),
        ["carrier_turn"] = ("Güneş 1 tur → taşıyıcı", "Sun 1 rev → carrier"),
        ["drawing_note"] = ("Profiller gerçek evolventtir (α = 20°, standart diş, profil kaydırmasız). DXF aynı noktaları yazar; katmanlar GUNES, PLANET, HALKA, TASIYICI, BOLUM_DAIRESI.",
                            "Profiles are true involutes (α = 20°, standard teeth, no profile shift). The DXF writes the same points; layers GUNES, PLANET, HALKA, TASIYICI, BOLUM_DAIRESI."),

        // Aday sekmesi
        ["cand_title"] = ("Aday diş sayıları", "Tooth count candidates"),
        ["cand_desc"] = ("Hedef oran {0} ve N = {1} için montaj koşulunu (Zs + Zr) / N, komşu planet boşluğunu ve z ≥ 17 sınırını sağlayan kombinasyonlar. Önce en küçük oran hatası, eşitlikte en küçük halka.",
                         "Combinations for target ratio {0} and N = {1} that satisfy the assembly condition (Zs + Zr) / N, adjacent planet clearance and z ≥ 17. Smallest ratio error first, then the smallest ring."),
        ["cand_count"] = ("{0} aday", "{0} candidates"),
        ["cand_none"] = ("Bu oran ve planet sayısı için aday yok. Hedef oranı ya da N'yi değiştirin.", "No candidates for this ratio and number of planets. Change the target ratio or N."),
        ["col_ratio"] = ("Oran i", "Ratio i"),
        ["col_err"] = ("Hata", "Error"),
        ["col_hunt"] = ("Ortak bölen", "Common factor"),
        ["col_gap"] = ("Komşu boşluğu", "Planet clearance"),
        ["col_od"] = ("Halka dış çapı", "Ring OD"),
        ["hunt_yes"] = ("yok · eşit aşınma", "none · even wear"),
        ["hunt_no"] = ("OBEB {0}", "GCD {0}"),
        ["apply"] = ("Uygula", "Apply"),
        ["applied"] = ("Seçili", "Selected"),
        ["cand_foot"] = ("Dış çap ve boşluk seçili modüle göre ({0} mm). Bir satıra çift tıklamak da tasarıma uygular.",
                         "Outside diameter and clearance use the selected module ({0} mm). Double-clicking a row also applies it."),

        // Sonuç sekmesi
        ["kin"] = ("Hareket ve kuvvet", "Kinematics and forces"),
        ["k_ratio"] = ("Oran i", "Ratio i"),
        ["k_err"] = ("Hedeften sapma", "Deviation from target"),
        ["k_tin"] = ("Giriş torku", "Input torque"),
        ["k_tout"] = ("Çıkış torku", "Output torque"),
        ["k_nout"] = ("Çıkış devri", "Output speed"),
        ["k_pout"] = ("Çıkış gücü", "Output power"),
        ["k_ft"] = ("Ft planet başına (KA·Kγ ile)", "Ft per planet (with KA·Kγ)"),
        ["k_v"] = ("Kavrama hızı (taşıyıcıya göre)", "Pitch line speed (relative)"),
        ["k_kv"] = ("Dinamik faktör Kv", "Dynamic factor Kv"),
        ["bend_title"] = ("Diş dibi eğilmesi (Lewis)", "Tooth root bending (Lewis)"),
        ["bend_desc"] = ("σF = Ft·Kv / (b·m·Y) · gereken SF ≥ 1,5 · planet dişi iki yönlü yüklendiği için σFP = 0,7·σFlim",
                         "σF = Ft·Kv / (b·m·Y) · required SF ≥ 1.5 · planet teeth are loaded both ways, so σFP = 0.7·σFlim"),
        ["bend_row"] = ("σF {0} / σFP {1} MPa · z {2} · Y {3}", "σF {0} / σFP {1} MPa · z {2} · Y {3}"),
        ["contact_title"] = ("Yüzey basıncı (Hertz)", "Surface contact (Hertz)"),
        ["contact_desc"] = ("σH = ZH·ZE·√(Ft·Kv / (b·d1) · (u ± 1) / u) · gereken SH ≥ 1,1 · iç dişlide (u − 1)",
                            "σH = ZH·ZE·√(Ft·Kv / (b·d1) · (u ± 1) / u) · required SH ≥ 1.1 · (u − 1) for the internal mesh"),
        ["contact_row"] = ("σH {0} / σHlim {1} MPa · u {2}", "σH {0} / σHlim {1} MPa · u {2}"),
        ["bearing_title"] = ("Planet rulmanı ömrü (L10)", "Planet bearing life (L10)"),
        ["bearing_desc"] = ("L10h = (C / P)³ · 10⁶ / (60 · n) · P = Ft / rulman sayısı · n = planetin taşıyıcıya göre devri",
                            "L10h = (C / P)³ · 10⁶ / (60 · n) · P = Ft / number of bearings · n = planet speed relative to the carrier"),
        ["b_code"] = ("Rulman", "Bearing"),
        ["b_auto"] = ("otomatik", "automatic"),
        ["b_manual"] = ("elle seçildi", "chosen manually"),
        ["b_load"] = ("Rulman başına yük", "Load per bearing"),
        ["b_rpm"] = ("Planet bağıl devri", "Planet relative speed"),
        ["b_c"] = ("Dinamik yük sayısı C", "Dynamic load rating C"),
        ["b_life"] = ("L10 / hedef", "L10 / target"),
        ["b_life_row"] = ("L10 {0} sa · hedef {1} sa", "L10 {0} h · target {1} h"),
        ["b_fit"] = ("Göbeğe sığar: D ≤ {0} mm", "Fits the hub: D ≤ {0} mm"),
        ["b_nofit"] = ("Göbeğe sığmaz: D ≤ {0} mm gerekir", "Does not fit the hub: needs D ≤ {0} mm"),
        ["b_none"] = ("Planet göbeğine sığan rulman yok (D ≤ {0} mm)", "No bearing fits the planet hub (D ≤ {0} mm)"),
        ["geom_title"] = ("Geometri koşulları", "Geometry conditions"),
        ["chk_assembly"] = ("Montaj koşulu (Zs + Zr) / N tam sayı", "Assembly condition (Zs + Zr) / N integer"),
        ["chk_neighbor"] = ("Komşu planetler çakışmıyor", "Adjacent planets clear"),
        ["chk_undercut"] = ("Kesilme yok (z ≥ 17)", "No undercut (z ≥ 17)"),
        ["chk_contact_ratio"] = ("Kavrama oranı ≥ 1,2", "Contact ratio ≥ 1.2"),
        ["chk_ring_tip"] = ("Halka diş başı temel dairenin dışında", "Ring tip outside base circle"),
        ["gear_sun"] = ("Güneş", "Sun"),
        ["gear_planet"] = ("Planet", "Planet"),
        ["gear_ring"] = ("Halka", "Ring"),
        ["mesh_sun_planet"] = ("Güneş – planet", "Sun – planet"),
        ["mesh_planet_ring"] = ("Planet – halka", "Planet – ring"),

        // Rapor sekmesi
        ["report_title"] = ("Rapor önizlemesi", "Report preview"),
        ["report_desc"] = ("A4 PDF; QuestPDF ile üretilir. Sayfalar aşağıdaki başlıkları içerir; önizleme kaydedilecek dosyanın aynısıdır.",
                           "A4 PDF generated with QuestPDF. The pages cover the sections below; the preview is the same file that is saved."),
        ["report_items"] = ("Girdiler ve malzemeler\nKademe ölçüleri ve kavrama oranları\nDiş dibi eğilmesi ve yüzey basıncı\nPlanet rulmanı ömrü\nGeometri koşulları\nKademe çizimi",
                            "Inputs and materials\nStage dimensions and contact ratios\nTooth root bending and surface contact\nPlanet bearing life\nGeometry conditions\nStage drawing"),
        ["report_refresh"] = ("Önizlemeyi yenile", "Refresh preview"),
        ["report_save"] = ("PDF olarak kaydet", "Save as PDF"),
        ["report_pages"] = ("{0} sayfa · {1}", "{0} pages · {1}"),
        ["report_building"] = ("Hazırlanıyor…", "Preparing…"),
        ["report_stale"] = ("Girdiler değişti, önizleme yenileniyor.", "Inputs changed, refreshing the preview."),
        ["dxf_title"] = ("DXF çizimi", "DXF drawing"),
        ["dxf_desc"] = ("AutoCAD R12 (AC1009) metin DXF, birim mm. Güneş, planetler ve halka kapalı çoklu çizgi; taşıyıcı kolları ve bölüm daireleri ayrı katmanlarda.",
                        "AutoCAD R12 (AC1009) text DXF in mm. Sun, planets and ring as closed polylines; carrier arms and pitch circles on their own layers."),

        // Durum çubuğu ve dosya
        ["sb_ready"] = ("Hazır", "Ready"),
        ["sb_method"] = ("Lewis + Hertz sadeleştirilmiş yöntem · ön boyutlandırma içindir, ISO 6336 yerine geçmez",
                         "Simplified Lewis + Hertz · for preliminary sizing, not a replacement for ISO 6336"),
        ["saved"] = ("Kaydedildi: {0}", "Saved: {0}"),
        ["save_err"] = ("Kaydedilemedi: {0}", "Could not save: {0}"),
        ["applied_msg"] = ("Uygulandı: Zs {0} · Zp {1} · Zr {2}", "Applied: Zs {0} · Zp {1} · Zr {2}"),
        ["dlg_dxf"] = ("DXF çizimi (*.dxf)|*.dxf", "DXF drawing (*.dxf)|*.dxf"),
        ["dlg_pdf"] = ("PDF raporu (*.pdf)|*.pdf", "PDF report (*.pdf)|*.pdf"),
        ["file_stem"] = ("planet-kademe", "planetary-stage"),

        // Birimler
        ["u_nm"] = ("N·m", "N·m"),
        ["u_rpm"] = ("dev/dk", "rpm"),
        ["u_n"] = ("N", "N"),
        ["u_ms"] = ("m/s", "m/s"),
        ["u_kw"] = ("kW", "kW"),
        ["u_mm"] = ("mm", "mm"),
        ["u_h"] = ("sa", "h"),
        ["u_deg"] = ("°", "°"),
    };
}

/// <summary>XAML kısaltması: Text="{l:T duty}"</summary>
[MarkupExtensionReturnType(typeof(object))]
public sealed class T(string key) : MarkupExtension
{
    public string Key { get; set; } = key;
    public T() : this("") { }

    public override object ProvideValue(IServiceProvider serviceProvider)
        => new Binding($"[{Key}]") { Source = Loc.Instance, Mode = BindingMode.OneWay }.ProvideValue(serviceProvider);
}
