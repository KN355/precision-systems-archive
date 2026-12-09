using System.Globalization;
using System.Text;

namespace ReduktorHesap.Core;

/// <summary>
/// Elle yazılmış DXF çıktısı (AutoCAD R12 / AC1009 ASCII). Dış kitaplık kullanılmaz.
/// Katmanlar: GUNES, PLANET, HALKA, TASIYICI, BOLUM_DAIRESI. Birim mm.
/// </summary>
public static class DxfWriter
{
    public static readonly (string Name, int Color)[] Layers =
    [
        ("GUNES", 3),          // yeşil
        ("PLANET", 4),         // camgöbeği
        ("HALKA", 7),          // beyaz/siyah
        ("TASIYICI", 8),       // gri
        ("BOLUM_DAIRESI", 9),  // açık gri
    ];

    public static string Write(PlanetStage stage, double sunRotation = 0, int flankSteps = 12)
    {
        var pose = stage.PoseAt(sunRotation);
        var w = new Writer();
        double ext = stage.RingOuterRadius;

        w.Pair(0, "SECTION"); w.Pair(2, "HEADER");
        w.Pair(9, "$ACADVER"); w.Pair(1, "AC1009");
        w.Pair(9, "$INSBASE"); w.Xyz(0, 0);
        w.Pair(9, "$EXTMIN"); w.Xyz(-ext, -ext);
        w.Pair(9, "$EXTMAX"); w.Xyz(ext, ext);
        w.Pair(0, "ENDSEC");

        w.Pair(0, "SECTION"); w.Pair(2, "TABLES");
        w.Pair(0, "TABLE"); w.Pair(2, "LTYPE"); w.Pair(70, 1);
        w.Pair(0, "LTYPE"); w.Pair(2, "CONTINUOUS"); w.Pair(70, 0); w.Pair(3, "Solid line"); w.Pair(72, 65); w.Pair(73, 0); w.Pair(40, 0.0);
        w.Pair(0, "ENDTAB");
        w.Pair(0, "TABLE"); w.Pair(2, "LAYER"); w.Pair(70, Layers.Length);
        foreach (var (name, color) in Layers)
        {
            w.Pair(0, "LAYER"); w.Pair(2, name); w.Pair(70, 0); w.Pair(62, color); w.Pair(6, "CONTINUOUS");
        }
        w.Pair(0, "ENDTAB");
        w.Pair(0, "ENDSEC");

        w.Pair(0, "SECTION"); w.Pair(2, "ENTITIES");
        w.Polyline("GUNES", stage.Sun.Outline(default, pose.SunRotation, flankSteps));
        w.Circle("GUNES", default, stage.Module * 2);
        foreach (var p in pose.Planets)
        {
            w.Polyline("PLANET", stage.Planet.Outline(p.Center, p.Rotation, flankSteps));
            w.Circle("PLANET", p.Center, Math.Max(stage.Module, 0.25 * stage.Planet.RootRadius));
        }
        w.Polyline("HALKA", stage.Ring.Outline(default, pose.RingRotation, flankSteps));
        w.Circle("HALKA", default, stage.RingOuterRadius);
        w.Circle("TASIYICI", default, stage.CenterDistance);
        w.Circle("BOLUM_DAIRESI", default, stage.Sun.PitchRadius);
        w.Circle("BOLUM_DAIRESI", default, stage.Ring.PitchRadius);
        foreach (var p in pose.Planets)
        {
            w.Line("TASIYICI", default, p.Center);
            w.Circle("BOLUM_DAIRESI", p.Center, stage.Planet.PitchRadius);
        }
        w.Pair(0, "ENDSEC");
        w.Pair(0, "EOF");
        return w.ToString();
    }

    private sealed class Writer
    {
        private readonly StringBuilder _sb = new();
        private static readonly CultureInfo Inv = CultureInfo.InvariantCulture;

        public void Pair(int code, string value) => _sb.Append(code.ToString(Inv).PadLeft(3)).Append("\r\n").Append(value).Append("\r\n");
        public void Pair(int code, int value) => Pair(code, value.ToString(Inv).PadLeft(6));
        public void Pair(int code, double value) => Pair(code, value.ToString("0.0#####", Inv));

        public void Xyz(double x, double y) { Pair(10, x); Pair(20, y); Pair(30, 0.0); }

        public void Polyline(string layer, IReadOnlyList<Pt> pts)
        {
            Pair(0, "POLYLINE"); Pair(8, layer); Pair(66, 1); Xyz(0, 0); Pair(70, 1);
            foreach (var p in pts)
            {
                Pair(0, "VERTEX"); Pair(8, layer); Xyz(p.X, p.Y);
            }
            Pair(0, "SEQEND"); Pair(8, layer);
        }

        public void Circle(string layer, Pt c, double r)
        {
            Pair(0, "CIRCLE"); Pair(8, layer); Xyz(c.X, c.Y); Pair(40, r);
        }

        public void Line(string layer, Pt a, Pt b)
        {
            Pair(0, "LINE"); Pair(8, layer); Xyz(a.X, a.Y); Pair(11, b.X); Pair(21, b.Y); Pair(31, 0.0);
        }

        public override string ToString() => _sb.ToString();
    }
}

/// <summary>Rapor için açık zeminli SVG çizimi (y ekseni yukarı, ölçek mm → px).</summary>
public static class SvgWriter
{
    public static string Write(PlanetStage stage, double sunRotation = 0, double sizePx = 520)
    {
        var pose = stage.PoseAt(sunRotation);
        double R = stage.RingOuterRadius * 1.04;
        double k = sizePx / (2 * R);
        var inv = CultureInfo.InvariantCulture;
        string P(Pt p) => string.Create(inv, $"{(p.X + R) * k:0.##},{(R - p.Y) * k:0.##}");
        string Path(IEnumerable<Pt> pts) => "M" + string.Join("L", pts.Select(P)) + "Z";
        string Circle(Pt c, double r) =>
            string.Create(inv, $"M{(c.X + R + r) * k:0.##},{(R - c.Y) * k:0.##}a{r * k:0.##},{r * k:0.##} 0 1,0 {-2 * r * k:0.##},0a{r * k:0.##},{r * k:0.##} 0 1,0 {2 * r * k:0.##},0Z");

        var sb = new StringBuilder();
        sb.Append(string.Create(inv, $"<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"{sizePx:0}\" height=\"{sizePx:0}\" viewBox=\"0 0 {sizePx:0} {sizePx:0}\">"));
        // Halka: dış daire + iç diş profili, evenodd ile delik
        sb.Append($"<path d=\"{Circle(default, stage.RingOuterRadius)}{Path(stage.Ring.Outline(default, pose.RingRotation, 8))}\" fill=\"#D9DDE3\" fill-rule=\"evenodd\" stroke=\"#3A3F47\" stroke-width=\"0.8\"/>");
        sb.Append(string.Create(inv, $"<path d=\"{Circle(default, stage.CenterDistance)}\" fill=\"none\" stroke=\"#9AA3AE\" stroke-width=\"0.7\" stroke-dasharray=\"5 4\"/>"));
        foreach (var p in pose.Planets)
        {
            sb.Append($"<path d=\"{Path(stage.Planet.Outline(p.Center, p.Rotation, 8))}\" fill=\"#C8E7F5\" stroke=\"#2B6F8F\" stroke-width=\"0.8\"/>");
            sb.Append($"<path d=\"{Circle(p.Center, stage.Planet.PitchRadius)}\" fill=\"none\" stroke=\"#2B6F8F\" stroke-opacity=\"0.45\" stroke-width=\"0.6\" stroke-dasharray=\"3 3\"/>");
            sb.Append($"<path d=\"{Circle(p.Center, Math.Max(stage.Module, 0.25 * stage.Planet.RootRadius))}\" fill=\"#FFFFFF\" stroke=\"#2B6F8F\" stroke-width=\"0.8\"/>");
        }
        sb.Append($"<path d=\"{Path(stage.Sun.Outline(default, pose.SunRotation, 8))}\" fill=\"#DDF2A6\" stroke=\"#5D7A12\" stroke-width=\"0.8\"/>");
        sb.Append($"<path d=\"{Circle(default, stage.Module * 2)}\" fill=\"#FFFFFF\" stroke=\"#5D7A12\" stroke-width=\"0.8\"/>");
        sb.Append("</svg>");
        return sb.ToString();
    }
}
