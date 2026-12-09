using System.Globalization;
using QuestPDF.Fluent;
using QuestPDF.Helpers;
using QuestPDF.Infrastructure;

namespace ReduktorHesap.Core;

/// <summary>QuestPDF ile A4 hesap raporu (Community lisansı). Türkçe ya da İngilizce.</summary>
public sealed class ReportBuilder
{
    private readonly AnalysisResult _r;
    private readonly bool _en;
    private readonly CultureInfo _c;
    private readonly DateTime _stamp;

    private const string Ink = "#16181C";
    private const string Muted = "#5E6670";
    private const string Line = "#D5D9DE";
    private const string Band = "#F3F5F7";
    private const string Accent = "#7FA314";
    private const string OkC = "#1E8E3E";
    private const string WarnC = "#B7791F";
    private const string ErrC = "#C5221F";

    static ReportBuilder() => QuestPDF.Settings.License = LicenseType.Community;

    public ReportBuilder(AnalysisResult result, bool english, DateTime? stamp = null)
    {
        _r = result;
        _en = english;
        _c = CultureInfo.GetCultureInfo(english ? "en-US" : "tr-TR");
        _stamp = stamp ?? DateTime.Now;
    }

    public byte[] Pdf() => Build().GeneratePdf();

    public void SavePdf(string path) => Build().GeneratePdf(path);

    /// <summary>Sayfa önizlemeleri (PNG).</summary>
    public IReadOnlyList<byte[]> Images(int dpi = 96) =>
        Build().GenerateImages(new ImageGenerationSettings { ImageFormat = ImageFormat.Png, RasterDpi = dpi }).ToList();

    private string T(string tr, string en) => _en ? en : tr;
    private string N(double v, string f = "0.0") => v.ToString(f, _c);

    private string StateText(CheckState s) => s switch
    {
        CheckState.Ok => T("UYGUN", "PASS"),
        CheckState.Warn => T("SINIRDA", "MARGINAL"),
        _ => T("YETERSİZ", "FAIL"),
    };

    private static string StateColor(CheckState s) => s switch { CheckState.Ok => OkC, CheckState.Warn => WarnC, _ => ErrC };

    public string GearName(string key) => key switch
    {
        "sun" => T("Güneş", "Sun"),
        "planet" => T("Planet", "Planet"),
        "ring" => T("Halka", "Ring"),
        "sun_planet" => T("Güneş – planet", "Sun – planet"),
        "planet_ring" => T("Planet – halka", "Planet – ring"),
        _ => key,
    };

    private string CheckName(string key) => key switch
    {
        "assembly" => T("Montaj koşulu (Zs + Zr) / N tam sayı", "Assembly condition (Zs + Zr) / N integer"),
        "neighbor" => T("Komşu planetler çakışmıyor", "Adjacent planets clear"),
        "undercut" => T("Kesilme yok (z ≥ 17)", "No undercut (z ≥ 17)"),
        "contact_ratio" => T("Kavrama oranı ≥ 1,2", "Contact ratio ≥ 1.2"),
        "ring_tip" => T("Halka diş başı temel dairenin dışında", "Ring tip outside base circle"),
        _ => key,
    };

    private IDocument Build()
    {
        var r = _r;
        var s = r.Stage;
        var inp = r.Input;
        var svg = SvgWriter.Write(s, 0.0, 520);

        return Document.Create(doc =>
        {
            doc.Page(page =>
            {
                page.Size(PageSizes.A4);
                page.Margin(34);
                page.PageColor(Colors.White);
                page.DefaultTextStyle(x => x.FontSize(8.6f).FontColor(Ink).LineHeight(1.25f));

                page.Header().PaddingBottom(10).Column(h =>
                {
                    h.Item().Row(row =>
                    {
                        row.RelativeItem().Column(c =>
                        {
                            c.Item().Text(T("Planet Redüktör Hesap Raporu", "Planetary Gearbox Design Report")).FontSize(16).SemiBold();
                            c.Item().Text(T("Tek kademe · güneş giriş · halka sabit · taşıyıcı çıkış",
                                            "Single stage · sun input · fixed ring · carrier output")).FontColor(Muted);
                        });
                        row.ConstantItem(150).AlignRight().Column(c =>
                        {
                            c.Item().AlignRight().Text(_stamp.ToString(_en ? "yyyy-MM-dd HH:mm" : "dd.MM.yyyy HH:mm", _c)).FontColor(Muted);
                            c.Item().AlignRight().Text(T("Planet Redüktör Hesap Atölyesi", "Planetary Gearbox Workshop")).FontColor(Muted).FontSize(7.5f);
                        });
                    });
                    h.Item().PaddingTop(6).LineHorizontal(2).LineColor(Accent);
                });

                page.Content().Column(col =>
                {
                    col.Spacing(10);

                    // Özet şeridi
                    col.Item().Background(Band).Padding(10).Row(row =>
                    {
                        void Kpi(string label, string value, string? color = null)
                        {
                            row.RelativeItem().Column(c =>
                            {
                                c.Item().Text(label.ToUpper(_c)).FontSize(6.8f).FontColor(Muted).LetterSpacing(0.04f);
                                var t = c.Item().Text(value).FontSize(13).SemiBold();
                                if (color != null) t.FontColor(color);
                            });
                        }
                        Kpi(T("Sonuç", "Verdict"), StateText(r.Overall), StateColor(r.Overall));
                        Kpi(T("Oran i", "Ratio i"), N(r.Ratio, "0.000"));
                        Kpi(T("Çıkış torku", "Output torque"), N(r.OutputTorque, "0.0") + " N·m");
                        Kpi(T("Çıkış devri", "Output speed"), N(r.OutputRpm, "0.0") + T(" dev/dk", " rpm"));
                        Kpi(T("En küçük SH / SF", "Min SH / SF"), N(r.MinContactSafety, "0.00") + " / " + N(r.MinBendingSafety, "0.00"));
                    });

                    col.Item().Row(row =>
                    {
                        row.ConstantItem(250).Column(c =>
                        {
                            c.Item().Border(0.6f).BorderColor(Line).Padding(6).Svg(svg).FitArea();
                            c.Item().PaddingTop(3).Text(T($"Ölçekli çizim · {s.Zs}/{s.Zp}/{s.Zr} diş · m = {N(s.Module, "0.##")} mm · {s.Planets} planet",
                                                          $"Scaled drawing · {s.Zs}/{s.Zp}/{s.Zr} teeth · m = {N(s.Module, "0.##")} mm · {s.Planets} planets"))
                                .FontSize(7).FontColor(Muted);
                        });
                        row.ConstantItem(14);
                        row.RelativeItem().Column(c =>
                        {
                            c.Spacing(8);
                            c.Item().Element(e => Section(e, T("Girdiler", "Inputs")));
                            c.Item().Element(e => KeyValues(e,
                            [
                                (T("Giriş gücü", "Input power"), N(inp.PowerKw, "0.##") + " kW"),
                                (T("Giriş devri", "Input speed"), N(inp.InputRpm, "0") + T(" dev/dk", " rpm")),
                                (T("Hedef oran", "Target ratio"), N(inp.TargetRatio, "0.###") + "  (" + T("sapma ", "deviation ") + N(r.RatioError * 100, "+0.00;-0.00;0.00") + " %)"),
                                (T("Modül / diş genişliği", "Module / face width"), N(inp.Module, "0.##") + " mm / " + N(inp.FaceWidth, "0.#") + " mm"),
                                (T("Güneş ve planet malzemesi", "Sun and planet material"), Materials.ByKey(inp.SunMaterial).Name(_en)),
                                (T("Halka malzemesi", "Ring material"), Materials.ByKey(inp.RingMaterial).Name(_en)),
                                ("KA · Kγ · η", N(inp.KA, "0.00") + " · " + N(inp.KGamma, "0.00") + " · " + N(inp.Efficiency, "0.00")),
                                (T("Hedef rulman ömrü", "Target bearing life"), N(inp.TargetLifeHours, "#,0") + T(" saat", " h")),
                            ]));
                            c.Item().Element(e => Section(e, T("Yükler", "Loads")));
                            c.Item().Element(e => KeyValues(e,
                            [
                                (T("Giriş torku", "Input torque"), N(r.InputTorque, "0.00") + " N·m"),
                                (T("Teğetsel kuvvet (planet başına, KA·Kγ dahil)", "Tangential force (per planet, incl. KA·Kγ)"), N(r.TangentialForce, "#,0") + " N"),
                                (T("Bağıl çevre hızı / Kv", "Relative pitch-line speed / Kv"), N(r.PitchVelocity, "0.00") + " m/s / " + N(r.Kv, "0.000")),
                            ]));
                        });
                    });

                    col.Item().Element(e => Section(e, T("Dişli geometrisi (mm)", "Gear geometry (mm)")));
                    col.Item().Table(t =>
                    {
                        t.ColumnsDefinition(cd => { cd.RelativeColumn(2.2f); for (int i = 0; i < 6; i++) cd.RelativeColumn(1); });
                        HeaderRow(t, T("Dişli", "Gear"), "z", T("Bölüm d", "Pitch d"), T("Baş da", "Tip da"), T("Dip df", "Root df"), T("Temel db", "Base db"), T("Diş başı kalınlığı", "Tip thickness"));
                        void G(string name, SpurGear g)
                        {
                            Cell(t, name, false);
                            Cell(t, g.Z.ToString(_c));
                            Cell(t, N(g.PitchDiameter, "0.00"));
                            Cell(t, N(g.TipDiameter, "0.00"));
                            Cell(t, N(g.RootDiameter, "0.00"));
                            Cell(t, N(g.BaseDiameter, "0.00"));
                            Cell(t, g.Internal ? "—" : N(g.TipThickness, "0.00"));
                        }
                        G(GearName("sun"), s.Sun);
                        G(GearName("planet"), s.Planet);
                        G(GearName("ring") + T(" (iç)", " (internal)"), s.Ring);
                    });
                    col.Item().Text(T($"Eksenler arası a = {N(s.CenterDistance, "0.00")} mm · halka dış çapı {N(2 * s.RingOuterRadius, "0.0")} mm · kavrama oranı εα güneş–planet {N(s.ContactRatioSunPlanet, "0.000")}, planet–halka {N(s.ContactRatioPlanetRing, "0.000")} · komşu planet açıklığı {N(s.NeighborGap, "0.00")} mm",
                                      $"Centre distance a = {N(s.CenterDistance, "0.00")} mm · ring outer diameter {N(2 * s.RingOuterRadius, "0.0")} mm · contact ratio εα sun–planet {N(s.ContactRatioSunPlanet, "0.000")}, planet–ring {N(s.ContactRatioPlanetRing, "0.000")} · planet tip clearance {N(s.NeighborGap, "0.00")} mm"))
                        .FontSize(7.6f).FontColor(Muted);

                    col.Item().Element(e => Section(e, T("Diş dibi eğilmesi (Lewis)", "Tooth root bending (Lewis)")));
                    col.Item().Table(t =>
                    {
                        t.ColumnsDefinition(cd => { cd.RelativeColumn(2.2f); for (int i = 0; i < 5; i++) cd.RelativeColumn(1); cd.RelativeColumn(1.2f); });
                        HeaderRow(t, T("Dişli", "Gear"), "z", "Y", "σF (MPa)", "σFP (MPa)", "SF", T("Durum", "Status"));
                        foreach (var b in r.Bending)
                        {
                            Cell(t, GearName(b.Gear) + (b.Alternating ? T(" (iki yönlü)", " (reversed)") : ""), false);
                            Cell(t, b.Z.ToString(_c));
                            Cell(t, N(b.Y, "0.000"));
                            Cell(t, N(b.SigmaF, "0.0"));
                            Cell(t, N(b.SigmaFP, "0"));
                            Cell(t, N(b.Safety, "0.00"));
                            StateCell(t, b.State);
                        }
                    });

                    col.Item().Element(e => Section(e, T("Yüzey basıncı (Hertz)", "Surface contact (Hertz)")));
                    col.Item().Table(t =>
                    {
                        t.ColumnsDefinition(cd => { cd.RelativeColumn(2.2f); for (int i = 0; i < 5; i++) cd.RelativeColumn(1); cd.RelativeColumn(1.2f); });
                        HeaderRow(t, T("Kavrama", "Mesh"), "u", "d1 (mm)", "σH (MPa)", "σHlim (MPa)", "SH", T("Durum", "Status"));
                        foreach (var c in r.Contact)
                        {
                            Cell(t, GearName(c.Mesh) + (c.Internal ? T(" (iç)", " (internal)") : ""), false);
                            Cell(t, N(c.U, "0.000"));
                            Cell(t, N(c.D1, "0.0"));
                            Cell(t, N(c.SigmaH, "0"));
                            Cell(t, N(c.SigmaHlim, "0"));
                            Cell(t, N(c.Safety, "0.00"));
                            StateCell(t, c.State);
                        }
                    });

                    var bc = r.Bearing;
                    col.Item().Element(e => Section(e, T("Planet rulmanı (L10)", "Planet bearing (L10)")));
                    col.Item().Element(e => KeyValues(e,
                    [
                        (T("Rulman", "Bearing"), bc.Bearing is null ? T("göbeğe sığan rulman yok", "no bearing fits the hub")
                            : $"{bc.Bearing.Code}  {N(bc.Bearing.D_in, "0")}×{N(bc.Bearing.D_out, "0")}×{N(bc.Bearing.Width, "0")} mm · C = {N(bc.Bearing.C_kN, "0.0#")} kN · {bc.Count}" + T(" adet/planet", " per planet") + (bc.Auto ? T(" · otomatik seçim", " · auto-selected") : "")),
                        (T("Göbeğe sığan en büyük dış çap", "Largest outer diameter that fits"), N(bc.MaxOuterDiameter, "0.0") + " mm" + (bc.Fits ? "" : T("  · SIĞMIYOR", "  · DOES NOT FIT"))),
                        (T("Rulman başına yük P = 2·Ft / adet", "Load per bearing P = 2·Ft / count"), N(bc.LoadPerBearingN, "#,0") + " N"),
                        (T("Planetin taşıyıcıya göre devri", "Planet speed relative to carrier"), N(bc.RelativeRpm, "0") + T(" dev/dk", " rpm")),
                        ("L10h", (double.IsInfinity(bc.L10Hours) ? T("sınırsız", "unlimited") : N(bc.L10Hours, "#,0")) + T(" saat", " h") + "  →  " + StateText(bc.State)),
                    ]));

                    col.Item().Element(e => Section(e, T("Geometrik koşullar", "Geometric checks")));
                    col.Item().Column(c =>
                    {
                        foreach (var (key, ok) in r.GeometryChecks())
                            c.Item().Row(rr =>
                            {
                                rr.ConstantItem(16).AlignMiddle().Height(9).Svg(ok
                                    ? $"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 10 10\"><path d=\"M1.5 5.2 4 7.6 8.6 2.4\" fill=\"none\" stroke=\"{OkC}\" stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>"
                                    : $"<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 10 10\"><path d=\"M2.2 2.2 7.8 7.8M7.8 2.2 2.2 7.8\" fill=\"none\" stroke=\"{ErrC}\" stroke-width=\"1.8\" stroke-linecap=\"round\"/></svg>").FitArea();
                                rr.RelativeItem().Text(CheckName(key));
                            });
                    });

                    col.Item().Element(e => Section(e, T("Yöntem ve sınırlar", "Method and limits")));
                    col.Item().Text(T(
                        "Profil kaydırmasız, α = 20° standart düz dişli. Eğilme: Lewis formülü, Y katsayısı Shigley tablosundan, halka için kremayer değeri; planet dişi iki yönlü yüklendiğinden izin verilen gerilme 0,7 ile çarpılır. Temas: Hertz, ZH = 2,495, ZE = 189,8 √MPa, Zε = 1. Dinamik katsayı Kv = (5,56 + √V)/5,56, V taşıyıcıya göre. Eşikler: SH ≥ 1,1, SF ≥ 1,5. Rulman ömrü L10 = (C/P)³ · 10⁶ devir. Bu basitleştirilmiş bir ön boyutlandırmadır; ISO 6336 tam hesabının yerini tutmaz.",
                        "Standard 20° spur gears without profile shift. Bending: Lewis equation, Y from the Shigley table, rack value for the ring; planet teeth are loaded in both directions so the allowable stress is multiplied by 0.7. Contact: Hertz, ZH = 2.495, ZE = 189.8 √MPa, Zε = 1. Dynamic factor Kv = (5.56 + √V)/5.56 with V relative to the carrier. Thresholds: SH ≥ 1.1, SF ≥ 1.5. Bearing life L10 = (C/P)³ · 10⁶ revolutions. This is a simplified preliminary sizing and does not replace a full ISO 6336 calculation."))
                        .FontSize(7.6f).FontColor(Muted);
                });

                page.Footer().AlignRight().Text(t =>
                {
                    t.DefaultTextStyle(x => x.FontSize(7).FontColor(Muted));
                    t.Span(T("Sayfa ", "Page "));
                    t.CurrentPageNumber();
                    t.Span(" / ");
                    t.TotalPages();
                });
            });
        });
    }

    private static void Section(IContainer e, string title) =>
        e.PaddingTop(2).BorderBottom(0.8f).BorderColor(Line).PaddingBottom(2).Text(title).FontSize(10).SemiBold();

    private static void KeyValues(IContainer e, (string K, string V)[] rows) =>
        e.Table(t =>
        {
            t.ColumnsDefinition(cd => { cd.RelativeColumn(1.35f); cd.RelativeColumn(1.65f); });
            foreach (var (k, v) in rows)
            {
                t.Cell().BorderBottom(0.4f).BorderColor(Line).PaddingVertical(2.4f).Text(k).FontColor(Muted);
                t.Cell().BorderBottom(0.4f).BorderColor(Line).PaddingVertical(2.4f).Text(v);
            }
        });

    private static void HeaderRow(TableDescriptor t, params string[] cols)
    {
        t.Header(h =>
        {
            for (int i = 0; i < cols.Length; i++)
            {
                var c = h.Cell().Background(Band).PaddingVertical(3).PaddingHorizontal(4);
                (i == 0 ? c.AlignLeft() : c.AlignRight()).Text(cols[i]).FontSize(7.4f).SemiBold().FontColor(Muted);
            }
        });
    }

    private static void Cell(TableDescriptor t, string text, bool right = true)
    {
        var c = t.Cell().BorderBottom(0.4f).BorderColor(Line).PaddingVertical(2.6f).PaddingHorizontal(4);
        (right ? c.AlignRight() : c.AlignLeft()).Text(text);
    }

    private void StateCell(TableDescriptor t, CheckState s)
    {
        t.Cell().BorderBottom(0.4f).BorderColor(Line).PaddingVertical(2.6f).PaddingHorizontal(4).AlignRight()
            .Text(StateText(s)).SemiBold().FontColor(StateColor(s));
    }
}
