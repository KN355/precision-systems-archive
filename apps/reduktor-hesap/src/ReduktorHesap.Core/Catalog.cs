namespace ReduktorHesap.Core;

/// <summary>
/// Dişli malzemesi. σHlim: temas yorulma sınırı, σFlim: diş dibi eğilme yorulma sınırı (MPa).
/// Değerler ISO 6336-5 ML/MQ bandından yuvarlanmış örnek değerlerdir.
/// </summary>
public sealed record Material(string Key, string NameTr, string NameEn, string Treatment, double SigmaHlim, double SigmaFlim)
{
    public string Name(bool english) => english ? NameEn : NameTr;
}

public static class Materials
{
    public static readonly IReadOnlyList<Material> All =
    [
        new("16MnCr5", "16MnCr5 sementasyon", "16MnCr5 case-hardened", "58–62 HRC", 1500, 460),
        new("18CrNiMo7-6", "18CrNiMo7-6 sementasyon", "18CrNiMo7-6 case-hardened", "58–62 HRC", 1650, 525),
        new("42CrMo4-N", "42CrMo4 nitrürleme", "42CrMo4 nitrided", "500–600 HV", 1100, 370),
        new("42CrMo4", "42CrMo4 ıslah", "42CrMo4 through-hardened", "300 HB", 750, 300),
        new("C45", "C45 normalize", "C45 normalized", "190 HB", 550, 220),
    ];

    public static Material ByKey(string key) => All.FirstOrDefault(m => m.Key == key) ?? All[0];
}

/// <summary>Sabit bilyalı rulman (ölçüler mm, dinamik yük sayısı C kN).</summary>
public sealed record Bearing(string Code, double D_in, double D_out, double Width, double C_kN)
{
    public override string ToString() => $"{Code}  {D_in:0}×{D_out:0}×{Width:0}";
}

public static class Bearings
{
    public static readonly IReadOnlyList<Bearing> All =
    [
        new("6202", 15, 35, 11, 8.06),
        new("6203", 17, 40, 12, 9.95),
        new("6204", 20, 47, 14, 13.5),
        new("6205", 25, 52, 15, 14.8),
        new("6206", 30, 62, 16, 20.3),
        new("6207", 35, 72, 17, 27.0),
        new("6208", 40, 80, 18, 32.5),
        new("6304", 20, 52, 15, 16.8),
        new("6305", 25, 62, 17, 23.4),
        new("6306", 30, 72, 19, 29.6),
        new("6307", 35, 80, 21, 35.1),
        new("6308", 40, 90, 23, 42.3),
    ];

    public static Bearing? ByCode(string? code) => All.FirstOrDefault(b => b.Code == code);

    /// <summary>
    /// Planet göbeğine sığan (D ≤ dip çapı − 2·2,5·m) rulmanlardan dinamik yük sayısı en büyük olanı.
    /// Hiçbiri sığmazsa null.
    /// </summary>
    public static Bearing? BestFit(SpurGear planet) =>
        All.Where(b => Fits(b, planet)).OrderByDescending(b => b.C_kN).ThenBy(b => b.D_out).FirstOrDefault();

    public static double MaxOuterDiameter(SpurGear planet) => planet.RootDiameter - 2 * 2.5 * planet.Module;

    public static bool Fits(Bearing b, SpurGear planet) => b.D_out <= MaxOuterDiameter(planet) + 1e-9;
}

/// <summary>Standart modül serisi (DIN 780, 1. sıra ağırlıklı).</summary>
public static class Modules
{
    public static readonly IReadOnlyList<double> Standard = [1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0];
}
