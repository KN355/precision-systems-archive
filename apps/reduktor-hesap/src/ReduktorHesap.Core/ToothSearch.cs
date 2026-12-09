namespace ReduktorHesap.Core;

public sealed record Candidate(int Zs, int Zp, int Zr, int Planets, double Ratio, double RelativeError, bool Hunting, double NeighborGapModules)
{
    /// <summary>Halka dış çapı (mm), verilen modül için.</summary>
    public double OuterDiameter(double module) => 2 * (module * Zr / 2.0 + 1.25 * module + 3.5 * module);
}

/// <summary>
/// Hedef orana en yakın diş sayısı üçlülerini tarar. Yalnız montaj (Zs + Zr) / N tam sayı ve
/// komşu koşulu (Zs + Zp)·sin(π/N) &gt; Zp + 2 sağlanan kombinasyonlar döner.
/// </summary>
public static class ToothSearch
{
    public const int DefaultMinTeeth = 17;
    public const int DefaultMaxTeeth = 100;

    public static IReadOnlyList<Candidate> Find(double targetRatio, int planets, int minTeeth = DefaultMinTeeth, int maxTeeth = DefaultMaxTeeth,
        double maxRelativeError = 0.05, int maxResults = 60)
    {
        if (targetRatio <= 2.0) throw new ArgumentOutOfRangeException(nameof(targetRatio), "Halka sabit planet kademede oran 2'den büyük olmalı.");
        if (planets < 2) throw new ArgumentOutOfRangeException(nameof(planets));
        var list = new List<Candidate>();
        double s = Math.Sin(Math.PI / planets);
        for (int zs = minTeeth; zs <= maxTeeth; zs++)
        {
            for (int zp = minTeeth; zp <= maxTeeth; zp++)
            {
                int zr = zs + 2 * zp;
                if ((zs + zr) % planets != 0) continue;
                double gap = (zs + zp) * s - (zp + 2);
                if (gap <= 0) continue;
                double ratio = 1.0 + (double)zr / zs;
                double err = (ratio - targetRatio) / targetRatio;
                if (Math.Abs(err) > maxRelativeError) continue;
                list.Add(new Candidate(zs, zp, zr, planets, ratio, err, GearMath.Gcd(zs, zp) == 1, gap));
            }
        }
        return list
            .OrderBy(c => Math.Round(Math.Abs(c.RelativeError), 6))
            .ThenBy(c => c.Zr)
            .ThenBy(c => c.Zs)
            .Take(maxResults)
            .ToList();
    }
}
