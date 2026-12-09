"""Arayüz metinleri (Türkçe varsayılan, İngilizce seçenekli)."""
from __future__ import annotations

_TR = {
    "app_title": "Tolerans Zinciri Analizi",
    "app_sub": "Tek boyutlu ölçü zinciri · en kötü durum · RSS · Monte Carlo",
    "new": "Yeni",
    "open": "Aç",
    "save": "Kaydet",
    "export": "Dışa aktar",
    "export_csv": "CSV tablosu…",
    "export_pdf": "PDF raporu…",
    "export_png": "PNG raporu…",
    "example": "Örnek",
    "ex_gearbox": "Dişli kutusu mil boşluğu",
    "ex_pcb": "Muhafaza içinde kart yüksekliği",
    "untitled": "Adsız zincir",
    "links": "HALKALAR",
    "add_link": "Halka ekle",
    "remove_link": "Sil",
    "move_up": "Yukarı",
    "move_down": "Aşağı",
    "col_name": "Ad",
    "col_nominal": "Nominal",
    "col_upper": "+Tol",
    "col_lower": "−Tol",
    "col_dir": "Yön",
    "col_dist": "Dağılım",
    "col_sigma": "σ",
    "col_contrib": "Katkı %",
    "dist_normal": "Normal",
    "dist_uniform": "Düzgün",
    "dist_triangular": "Üçgen",
    "requirement": "GEREKSİNİM",
    "req_min": "En az boşluk",
    "req_max": "En çok boşluk",
    "mc_settings": "MONTE CARLO",
    "samples": "Örnek sayısı",
    "seed": "Tohum",
    "calculate": "Yeniden hesapla",
    "results": "SONUÇLAR",
    "nominal_gap": "Nominal boşluk",
    "mid_gap": "Orta değer",
    "mean_gap": "Beklenen ortalama",
    "sigma_gap": "Boşluk σ",
    "m_wc": "En kötü durum",
    "m_rss": "RSS",
    "m_mrss": "Değiştirilmiş RSS",
    "m_mc": "Monte Carlo",
    "m_wc_sub": "Σ h",
    "m_rss_sub": "√Σh²",
    "m_mrss_sub": "1,5 × RSS (Bender)",
    "m_mc_sub": "{n} örnek · ±3σ yüzdelik",
    "range": "Aralık",
    "out_spec": "Sınır dışı",
    "ppm": "PPM",
    "cpk": "Cpk",
    "pass": "UYGUN",
    "fail": "SINIR DIŞI",
    "no_req": "GEREKSİNİM YOK",
    "na": "—",
    "tab_chain": "Ölçü zinciri",
    "tab_pareto": "Katkılar",
    "tab_hist": "Dağılım",
    "tab_compare": "Yöntem karşılaştırması",
    "chart_chain": "Vektör döngüsü",
    "chart_chain_sub": "+ halkalar boşluğu büyütür, − halkalar küçültür. Boşluk döngüyü kapatır.",
    "chart_pareto": "Varyans katkısı (Pareto)",
    "chart_pareto_sub": "Her halkanın σ² payı. Çizgi birikimli toplamdır.",
    "chart_hist": "Monte Carlo boşluk dağılımı",
    "chart_hist_sub": "{n} örnek, tohum {seed}. Kırmızı çubuklar sınır dışıdır.",
    "chart_compare": "Yöntemlere göre boşluk aralığı",
    "chart_compare_sub": "Gölgeli bant gereksinimdir. Nokta aralığın merkezidir.",
    "gap": "Boşluk",
    "cumulative": "birikimli",
    "mean": "ort.",
    "lsl": "Alt sınır",
    "usl": "Üst sınır",
    "datum": "Başlangıç",
    "yes": "evet",
    "no": "hayır",
    "col_method": "Yöntem",
    "col_min": "Alt",
    "col_max": "Üst",
    "col_out": "Sınır dışı %",
    "col_pass": "Uygun",
    "mc_info": "Monte Carlo örnek",
    "title": "Başlık",
    "report_title": "Tolerans zinciri raporu",
    "report_date": "Tarih",
    "report_req": "Gereksinim",
    "report_links": "Halkalar",
    "report_results": "Sonuçlar",
    "report_footer": "Tolerans Zinciri Analizi · sayfa 1",
    "open_title": "Zincir dosyası aç",
    "save_title": "Zincir dosyasını kaydet",
    "json_filter": "Tolerans zinciri (*.json)",
    "csv_filter": "CSV (*.csv)",
    "pdf_filter": "PDF (*.pdf)",
    "png_filter": "PNG (*.png)",
    "err_open": "Dosya açılamadı: {e}",
    "err_save": "Dosya yazılamadı: {e}",
    "err_format": "Bu bir tolerans zinciri dosyası değil.",
    "saved": "Kaydedildi: {p}",
    "loaded": "Açıldı: {p}",
    "invalid": "Geçersiz değer: {row}. satır, {col}",
    "status_ready": "{n} halka · {ms} ms",
    "unit_mm": "mm",
    "none": "yok",
    "tip_dir": "+ boşluğu büyütür, − küçültür",
    "tip_cp": "Normal dağılımda süreç yeterliliği. σ = h / 3Cp",
    "tip_cpk": "Cpk < Cp ise ortalama üst sınıra doğru kayar",
    "tip_sigma": "Halkanın standart sapması (hesaplanır)",
    "tip_lang": "Arayüz dili",
    "tip_seed": "Aynı tohum aynı sonucu verir",
    "new_link": "Yeni halka",
}

_EN = {
    "app_title": "Tolerance Stack-up Analysis",
    "app_sub": "1D dimension chain · worst case · RSS · Monte Carlo",
    "new": "New",
    "open": "Open",
    "save": "Save",
    "export": "Export",
    "export_csv": "CSV table…",
    "export_pdf": "PDF report…",
    "export_png": "PNG report…",
    "example": "Example",
    "ex_gearbox": "Gearbox shaft end play",
    "ex_pcb": "PCB stack height in enclosure",
    "untitled": "Untitled stack",
    "links": "LINKS",
    "add_link": "Add link",
    "remove_link": "Delete",
    "move_up": "Up",
    "move_down": "Down",
    "col_name": "Name",
    "col_nominal": "Nominal",
    "col_upper": "+Tol",
    "col_lower": "−Tol",
    "col_dir": "Dir",
    "col_dist": "Distribution",
    "col_sigma": "σ",
    "col_contrib": "Contrib. %",
    "dist_normal": "Normal",
    "dist_uniform": "Uniform",
    "dist_triangular": "Triangular",
    "requirement": "REQUIREMENT",
    "req_min": "Minimum gap",
    "req_max": "Maximum gap",
    "mc_settings": "MONTE CARLO",
    "samples": "Samples",
    "seed": "Seed",
    "calculate": "Recalculate",
    "results": "RESULTS",
    "nominal_gap": "Nominal gap",
    "mid_gap": "Mid value",
    "mean_gap": "Expected mean",
    "sigma_gap": "Gap σ",
    "m_wc": "Worst case",
    "m_rss": "RSS",
    "m_mrss": "Modified RSS",
    "m_mc": "Monte Carlo",
    "m_wc_sub": "Σ h",
    "m_rss_sub": "√Σh²",
    "m_mrss_sub": "1.5 × RSS (Bender)",
    "m_mc_sub": "{n} samples · ±3σ percentiles",
    "range": "Range",
    "out_spec": "Out of spec",
    "ppm": "PPM",
    "cpk": "Cpk",
    "pass": "PASS",
    "fail": "OUT OF SPEC",
    "no_req": "NO REQUIREMENT",
    "na": "—",
    "tab_chain": "Dimension chain",
    "tab_pareto": "Contributions",
    "tab_hist": "Distribution",
    "tab_compare": "Method comparison",
    "chart_chain": "Vector loop",
    "chart_chain_sub": "+ links open the gap, − links close it. The gap closes the loop.",
    "chart_pareto": "Variance contribution (Pareto)",
    "chart_pareto_sub": "Share of σ² per link. The line is the cumulative total.",
    "chart_hist": "Monte Carlo gap distribution",
    "chart_hist_sub": "{n} samples, seed {seed}. Red bars are out of spec.",
    "chart_compare": "Gap range by method",
    "chart_compare_sub": "Shaded band is the requirement. Dot is the range centre.",
    "gap": "Gap",
    "cumulative": "cumulative",
    "mean": "mean",
    "lsl": "Lower limit",
    "usl": "Upper limit",
    "datum": "Datum",
    "yes": "yes",
    "no": "no",
    "col_method": "Method",
    "col_min": "Min",
    "col_max": "Max",
    "col_out": "Out of spec %",
    "col_pass": "Pass",
    "mc_info": "Monte Carlo samples",
    "title": "Title",
    "report_title": "Tolerance stack-up report",
    "report_date": "Date",
    "report_req": "Requirement",
    "report_links": "Links",
    "report_results": "Results",
    "report_footer": "Tolerance Stack-up Analysis · page 1",
    "open_title": "Open stack file",
    "save_title": "Save stack file",
    "json_filter": "Tolerance stack (*.json)",
    "csv_filter": "CSV (*.csv)",
    "pdf_filter": "PDF (*.pdf)",
    "png_filter": "PNG (*.png)",
    "err_open": "Could not open file: {e}",
    "err_save": "Could not write file: {e}",
    "err_format": "This is not a tolerance stack file.",
    "saved": "Saved: {p}",
    "loaded": "Opened: {p}",
    "invalid": "Invalid value: row {row}, {col}",
    "status_ready": "{n} links · {ms} ms",
    "unit_mm": "mm",
    "none": "none",
    "tip_dir": "+ opens the gap, − closes it",
    "tip_cp": "Process capability for normal links. σ = h / 3Cp",
    "tip_cpk": "If Cpk < Cp the mean shifts toward the upper limit",
    "tip_sigma": "Standard deviation of the link (computed)",
    "tip_lang": "Interface language",
    "tip_seed": "The same seed gives the same result",
    "new_link": "New link",
}

# Örnek halka adlarının İngilizce karşılıkları (örnek İngilizce açıldığında kullanılır)
LINK_NAMES_EN = {
    "Gövde yuva derinliği": "Housing bore depth",
    "Rulman A genişliği": "Bearing A width",
    "Ara burç": "Spacer",
    "Rulman B genişliği": "Bearing B width",
    "Segman kalınlığı": "Circlip thickness",
    "Muhafaza iç yüksekliği": "Enclosure inner height",
    "Kapak kalınlığı": "Lid thickness",
    "Ara direk": "Standoff",
    "Baskılı devre kartı": "PCB thickness",
    "En uzun bileşen": "Tallest component",
    "Lehim yüksekliği": "Solder height",
}

_TABLES = {"tr": _TR, "en": _EN}
_current = "tr"


def set_language(code: str) -> None:
    global _current
    _current = code if code in _TABLES else "tr"


def language() -> str:
    return _current


def t(key: str, **kw) -> str:
    s = _TABLES[_current].get(key) or _TR.get(key, key)
    return s.format(**kw) if kw else s


def num(v: float | None, digits: int = 3) -> str:
    """Dile göre ondalık ayırıcı. None için uzun çizgi."""
    if v is None:
        return "—"
    s = f"{v:.{digits}f}"
    if s.startswith("-") and float(s) == 0:
        s = s[1:]
    s = s.replace("-", "−")
    return s.replace(".", ",") if _current == "tr" else s


def count(n: int) -> str:
    """Binlik ayırıcılı tam sayı (TR: 200.000, EN: 200,000)."""
    s = f"{n:,}"
    return s.replace(",", ".") if _current == "tr" else s


def parse(text: str) -> float:
    """Hem virgül hem nokta ondalığı kabul eder."""
    s = text.strip().replace("−", "-").replace(" ", "")
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    else:
        s = s.replace(",", ".")
    return float(s)


def link_name(name: str) -> str:
    return LINK_NAMES_EN.get(name, name) if _current == "en" else name
