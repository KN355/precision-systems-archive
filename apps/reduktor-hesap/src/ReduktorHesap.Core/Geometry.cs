namespace ReduktorHesap.Core;

/// <summary>Düzlemde nokta (mm).</summary>
public readonly record struct Pt(double X, double Y)
{
    public static Pt Polar(Pt c, double r, double a) => new(c.X + r * Math.Cos(a), c.Y + r * Math.Sin(a));
    public double Length => Math.Sqrt(X * X + Y * Y);
}

public static class GearMath
{
    /// <summary>İnvolüt fonksiyonu: inv(α) = tan α − α.</summary>
    public static double Inv(double a) => Math.Tan(a) - a;

    public static double Rad(double deg) => deg * Math.PI / 180.0;

    /// <summary>Kesilmesiz en az diş sayısı (kuramsal): 2 / sin²α. 20° için 17,1.</summary>
    public static double MinTeethNoUndercut(double alphaDeg) => 2.0 / Math.Pow(Math.Sin(Rad(alphaDeg)), 2);

    /// <summary>Lewis biçim katsayısı Y, 20° tam diş yüksekliği (Shigley, Tablo 14-2).</summary>
    private static readonly (int Z, double Y)[] LewisTable =
    [
        (12, 0.245), (13, 0.261), (14, 0.277), (15, 0.290), (16, 0.296), (17, 0.303), (18, 0.309), (19, 0.314),
        (20, 0.322), (21, 0.328), (22, 0.331), (24, 0.337), (26, 0.346), (28, 0.353), (30, 0.359), (34, 0.371),
        (38, 0.384), (43, 0.397), (50, 0.409), (60, 0.422), (75, 0.435), (100, 0.447), (150, 0.460), (300, 0.472),
        (400, 0.480),
    ];

    /// <summary>Kremayer (sonsuz diş) için Lewis katsayısı; iç dişli için de güvenli yaklaşım olarak kullanılır.</summary>
    public const double LewisRack = 0.485;

    /// <summary>Tablodan doğrusal ara değerle Y. 12'den az diş için hata verir.</summary>
    public static double LewisY(int z)
    {
        if (z < 12) throw new ArgumentOutOfRangeException(nameof(z), "Lewis tablosu 12 dişten başlar.");
        if (z >= 400) return 0.480 + (LewisRack - 0.480) * (1 - 400.0 / z);
        for (int i = 1; i < LewisTable.Length; i++)
        {
            var (z1, y1) = LewisTable[i - 1];
            var (z2, y2) = LewisTable[i];
            if (z <= z2) return y1 + (y2 - y1) * (z - z1) / (z2 - z1);
        }
        return 0.480;
    }

    public static int Gcd(int a, int b)
    {
        while (b != 0) (a, b) = (b, a % b);
        return Math.Abs(a);
    }
}

/// <summary>
/// Düz dişli (standart, profil kaydırmasız): α = 20°, diş başı 1,0·m, diş dibi 1,25·m.
/// İç dişlide (halka) diş başı içe, diş dibi dışa bakar.
/// </summary>
public sealed record SpurGear(int Z, double Module, bool Internal = false, double PressureAngleDeg = 20)
{
    public double Alpha => GearMath.Rad(PressureAngleDeg);
    public double PitchRadius => Module * Z / 2.0;
    public double BaseRadius => PitchRadius * Math.Cos(Alpha);
    public double TipRadius => Internal ? PitchRadius - Module : PitchRadius + Module;
    public double RootRadius => Internal ? PitchRadius + 1.25 * Module : PitchRadius - 1.25 * Module;

    public double PitchDiameter => 2 * PitchRadius;
    public double BaseDiameter => 2 * BaseRadius;
    public double TipDiameter => 2 * TipRadius;
    public double RootDiameter => 2 * RootRadius;
    public double CircularPitch => Math.PI * Module;
    public double BasePitch => CircularPitch * Math.Cos(Alpha);

    /// <summary>
    /// r yarıçapında diş (dış dişli) ya da diş boşluğu (iç dişli) yarı açısı:
    /// φ(r) = π/(2z) + inv α − inv(arccos(rb/r)). Temel dairenin altında temel dairedeki değer kullanılır.
    /// </summary>
    public double HalfAngleAt(double r)
    {
        double rr = Math.Max(r, BaseRadius);
        double ar = Math.Acos(Math.Clamp(BaseRadius / rr, -1, 1));
        return Math.PI / (2.0 * Z) + GearMath.Inv(Alpha) - GearMath.Inv(ar);
    }

    /// <summary>Dış dişlide diş başı kalınlığı (yay uzunluğu, mm).</summary>
    public double TipThickness => Internal ? double.NaN : 2 * TipRadius * HalfAngleAt(TipRadius);

    /// <summary>
    /// Kapalı diş profili (saat yönünün tersine). Dış dişlide dişler, iç dişlide boşluklar
    /// <paramref name="rotation"/> + k·2π/z açılarında ortalanır.
    /// </summary>
    public List<Pt> Outline(Pt center, double rotation, int flankSteps = 10)
    {
        var pts = new List<Pt>(Z * (2 * flankSteps + 12));
        double step = 2 * Math.PI / Z;
        double ra = TipRadius, rf = RootRadius;

        if (!Internal)
        {
            double rStart = Math.Max(BaseRadius, rf);
            double phiA = Math.Max(HalfAngleAt(ra), 1e-4);
            double phiS = HalfAngleAt(rStart);
            for (int k = 0; k < Z; k++)
            {
                double c = rotation + k * step;
                if (rf < rStart) pts.Add(Pt.Polar(center, rf, c - phiS));
                for (int i = 0; i <= flankSteps; i++)
                {
                    double r = rStart + (ra - rStart) * i / flankSteps;
                    pts.Add(Pt.Polar(center, r, c - Math.Max(HalfAngleAt(r), 1e-4)));
                }
                for (int j = 1; j <= 2; j++) pts.Add(Pt.Polar(center, ra, c - phiA + 2 * phiA * j / 3));
                for (int i = flankSteps; i >= 0; i--)
                {
                    double r = rStart + (ra - rStart) * i / flankSteps;
                    pts.Add(Pt.Polar(center, r, c + Math.Max(HalfAngleAt(r), 1e-4)));
                }
                if (rf < rStart) pts.Add(Pt.Polar(center, rf, c + phiS));
                double a0 = c + phiS, a1 = c + step - phiS;
                for (int j = 1; j <= 3; j++) pts.Add(Pt.Polar(center, rf, a0 + (a1 - a0) * j / 4));
            }
        }
        else
        {
            // Boşluk, dış dişlinin dişi gibi biçimlenir: iç (baş) dairede geniş, dış (dip) dairede dar.
            double phiTip = HalfAngleAt(ra);
            double phiRoot = Math.Max(HalfAngleAt(rf), 1e-4);
            for (int k = 0; k < Z; k++)
            {
                double c = rotation + k * step;
                for (int i = 0; i <= flankSteps; i++)
                {
                    double r = ra + (rf - ra) * i / flankSteps;
                    pts.Add(Pt.Polar(center, r, c - Math.Max(HalfAngleAt(r), 1e-4)));
                }
                for (int j = 1; j <= 2; j++) pts.Add(Pt.Polar(center, rf, c - phiRoot + 2 * phiRoot * j / 3));
                for (int i = flankSteps; i >= 0; i--)
                {
                    double r = ra + (rf - ra) * i / flankSteps;
                    pts.Add(Pt.Polar(center, r, c + Math.Max(HalfAngleAt(r), 1e-4)));
                }
                double a0 = c + phiTip, a1 = c + step - phiTip;
                for (int j = 1; j <= 3; j++) pts.Add(Pt.Polar(center, ra, a0 + (a1 - a0) * j / 4));
            }
        }
        return pts;
    }
}

public sealed record PlanetPose(Pt Center, double Rotation);

public sealed record StagePose(double SunRotation, double CarrierRotation, double RingRotation, IReadOnlyList<PlanetPose> Planets);

/// <summary>
/// Tek kademeli planet dişli: güneş girişli, halka sabit, taşıyıcı çıkışlı.
/// Zr = Zs + 2·Zp (aynı modül, profil kaydırmasız), i = 1 + Zr/Zs.
/// </summary>
public sealed class PlanetStage
{
    public PlanetStage(int zs, int zp, int planets, double module, double pressureAngleDeg = 20)
    {
        if (zs < 6 || zp < 6) throw new ArgumentOutOfRangeException(nameof(zs), "Diş sayısı en az 6 olmalı.");
        if (planets < 2) throw new ArgumentOutOfRangeException(nameof(planets), "En az iki planet gerekir.");
        if (module <= 0) throw new ArgumentOutOfRangeException(nameof(module));
        Zs = zs; Zp = zp; Planets = planets; Module = module; PressureAngleDeg = pressureAngleDeg;
        Sun = new SpurGear(zs, module, false, pressureAngleDeg);
        Planet = new SpurGear(zp, module, false, pressureAngleDeg);
        Ring = new SpurGear(Zr, module, true, pressureAngleDeg);
    }

    public int Zs { get; }
    public int Zp { get; }
    public int Zr => Zs + 2 * Zp;
    public int Planets { get; }
    public double Module { get; }
    public double PressureAngleDeg { get; }
    public SpurGear Sun { get; }
    public SpurGear Planet { get; }
    public SpurGear Ring { get; }

    public double Ratio => 1.0 + (double)Zr / Zs;
    public double CenterDistance => Module * (Zs + Zp) / 2.0;

    /// <summary>Montaj koşulu: (Zs + Zr) / N tam sayı olmalı (eşit aralıklı planetler).</summary>
    public bool AssemblyOk => (Zs + Zr) % Planets == 0;

    /// <summary>Komşu planetlerin diş başı daireleri arasındaki açıklık (mm). Pozitif olmalı.</summary>
    public double NeighborGap => 2 * CenterDistance * Math.Sin(Math.PI / Planets) - Planet.TipDiameter;

    public bool NeighborOk => NeighborGap > 0;

    public bool UndercutFree => Zs >= 17 && Zp >= 17;

    /// <summary>Güneş–planet (dış) kavrama oranı εα.</summary>
    public double ContactRatioSunPlanet
    {
        get
        {
            double a = CenterDistance, al = Sun.Alpha;
            double l = Math.Sqrt(Sq(Sun.TipRadius) - Sq(Sun.BaseRadius)) + Math.Sqrt(Sq(Planet.TipRadius) - Sq(Planet.BaseRadius)) - a * Math.Sin(al);
            return l / Sun.BasePitch;
        }
    }

    /// <summary>Planet–halka (iç) kavrama oranı εα.</summary>
    public double ContactRatioPlanetRing
    {
        get
        {
            double a = CenterDistance, al = Sun.Alpha;
            double ringTip = Math.Max(Ring.TipRadius, Ring.BaseRadius);
            double l = Math.Sqrt(Sq(Planet.TipRadius) - Sq(Planet.BaseRadius)) - Math.Sqrt(Sq(ringTip) - Sq(Ring.BaseRadius)) + a * Math.Sin(al);
            return l / Sun.BasePitch;
        }
    }

    /// <summary>Halka diş başı temel dairenin dışında mı (involüt tanımlı mı)?</summary>
    public bool RingTipAboveBase => Ring.TipRadius > Ring.BaseRadius;

    /// <summary>Halka dış yarıçapı: dip dairesi + 3,5·m çember.</summary>
    public double RingOuterRadius => Ring.RootRadius + 3.5 * Module;

    /// <summary>
    /// Güneş açısı φs için konum. Taşıyıcı φc = φs / i. Her planet, güneşle kavraşacak biçimde döndürülür;
    /// halka açısı planet 0'dan bulunur (kinematik olarak sabittir).
    /// </summary>
    public StagePose PoseAt(double sunRotation)
    {
        double phiC = sunRotation / Ratio;
        double a = CenterDistance;
        var planets = new PlanetPose[Planets];
        for (int k = 0; k < Planets; k++)
        {
            double theta = phiC + 2 * Math.PI * k / Planets;
            double fs = (theta - sunRotation) * Zs / (2 * Math.PI);
            double fp = 0.5 - fs;
            double psi = theta + Math.PI - fp * 2 * Math.PI / Zp;
            planets[k] = new PlanetPose(Pt.Polar(default, a, theta), psi);
        }
        double fpr = (phiC - planets[0].Rotation) * Zp / (2 * Math.PI);
        double ringRot = phiC - fpr * 2 * Math.PI / Zr;
        return new StagePose(sunRotation, phiC, ringRot, planets);
    }

    private static double Sq(double v) => v * v;
}
