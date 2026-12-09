using System.Globalization;
using System.Text.RegularExpressions;
using System.Xml.Linq;
using ReduktorHesap.Core;

namespace ReduktorHesap.Tests;

public class ExportTests
{
    private static List<(int Code, string Value)> Pairs(string dxf)
    {
        var lines = dxf.Split("\r\n");
        if (lines[^1] == "") lines = lines[..^1];
        Assert.True(lines.Length % 2 == 0, "DXF satır sayısı çift olmalı (kod/değer çiftleri)");
        var list = new List<(int, string)>();
        for (int i = 0; i < lines.Length; i += 2)
            list.Add((int.Parse(lines[i].Trim(), CultureInfo.InvariantCulture), lines[i + 1].Trim()));
        return list;
    }

    [Fact]
    public void Dxf_structure_is_valid_r12()
    {
        var stage = new PlanetStage(21, 33, 3, 2.0);
        var p = Pairs(DxfWriter.Write(stage, 0.2));

        Assert.Equal((0, "SECTION"), p[0]);
        Assert.Equal((0, "EOF"), p[^1]);
        Assert.Contains((1, "AC1009"), p);
        Assert.Equal(3, p.Count(x => x == (0, "SECTION")));
        Assert.Equal(3, p.Count(x => x == (0, "ENDSEC")));

        // Her POLYLINE bir SEQEND ile kapanır: güneş + 3 planet + halka
        Assert.Equal(5, p.Count(x => x == (0, "POLYLINE")));
        Assert.Equal(5, p.Count(x => x == (0, "SEQEND")));

        foreach (var (name, _) in DxfWriter.Layers)
            Assert.Contains((2, name), p);
    }

    [Fact]
    public void Dxf_uses_invariant_numbers_even_under_turkish_culture()
    {
        var old = CultureInfo.CurrentCulture;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("tr-TR");
            var p = Pairs(DxfWriter.Write(new PlanetStage(18, 27, 3, 2.5)));
            foreach (var (code, value) in p.Where(x => x.Code is >= 10 and <= 59))
            {
                Assert.DoesNotContain(",", value);
                Assert.True(double.TryParse(value, NumberStyles.Float, CultureInfo.InvariantCulture, out _), value);
            }
        }
        finally { CultureInfo.CurrentCulture = old; }
    }

    [Fact]
    public void Dxf_vertices_lie_inside_ring_outer_circle()
    {
        var stage = new PlanetStage(24, 30, 4, 3.0);
        var p = Pairs(DxfWriter.Write(stage));
        double max = 0;
        int start = p.IndexOf((2, "ENTITIES"));
        Assert.True(start > 0);
        for (int i = start; i + 1 < p.Count; i++)
            if (p[i].Code == 10 && p[i + 1].Code == 20)
            {
                double x = double.Parse(p[i].Value, CultureInfo.InvariantCulture), y = double.Parse(p[i + 1].Value, CultureInfo.InvariantCulture);
                max = Math.Max(max, Math.Sqrt(x * x + y * y));
            }
        Assert.InRange(max, stage.Planet.TipRadius, stage.RingOuterRadius + 1e-6);
    }

    [Fact]
    public void Svg_is_well_formed()
    {
        var old = CultureInfo.CurrentCulture;
        string svg;
        try
        {
            CultureInfo.CurrentCulture = CultureInfo.GetCultureInfo("tr-TR");
            svg = SvgWriter.Write(new PlanetStage(21, 33, 3, 2.0), 0.3, 400);
        }
        finally { CultureInfo.CurrentCulture = old; }
        var x = XDocument.Parse(svg);
        Assert.Equal("svg", x.Root!.Name.LocalName);
        Assert.Equal(1 + 1 + 3 * 3 + 2, x.Root.Elements().Count());
        // Koordinatlar "x,y" çiftleridir; ondalık virgül olsaydı bir çiftte iki virgül görülürdü
        foreach (Match m in Regex.Matches(svg, @"[ML]([-\d.,]+)"))
            Assert.Single(m.Groups[1].Value.Split(',').Skip(1));
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Pdf_report_is_generated(bool english)
    {
        var r = Analyzer.Run(new DesignInput());
        var builder = new ReportBuilder(r, english, new DateTime(2026, 12, 9, 12, 0, 0));
        var pdf = builder.Pdf();
        Assert.True(pdf.Length > 10_000);
        Assert.Equal("%PDF", System.Text.Encoding.ASCII.GetString(pdf, 0, 4));
        var pages = builder.Images(48);
        Assert.InRange(pages.Count, 1, 3);
        Assert.Equal(0x89, pages[0][0]); // PNG imzası
    }
}
