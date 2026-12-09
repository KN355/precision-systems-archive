namespace ReduktorHesap.Core;

/// <summary>Hesap girdileri. Birimler: kW, dev/dk, mm, saat.</summary>
public sealed record DesignInput
{
    public double PowerKw { get; init; } = 11;
    public double InputRpm { get; init; } = 1450;
    public double TargetRatio { get; init; } = 5.0;
    public int Planets { get; init; } = 3;
    public int Zs { get; init; } = 18;
    public int Zp { get; init; } = 27;
    public double Module { get; init; } = 3.0;
    public double FaceWidth { get; init; } = 30;
    public string SunMaterial { get; init; } = "16MnCr5";
    public string RingMaterial { get; init; } = "42CrMo4-N";
    /// <summary>Uygulama katsayısı KA (darbe, çalışma türü).</summary>
    public double KA { get; init; } = 1.25;
    /// <summary>Planetler arası yük paylaşım katsayısı Kγ.</summary>
    public double KGamma { get; init; } = 1.15;
    public double Efficiency { get; init; } = 0.97;
    /// <summary>null: göbeğe sığan en güçlü rulman otomatik seçilir.</summary>
    public string? BearingCode { get; init; }
    public int BearingsPerPlanet { get; init; } = 2;
    public double TargetLifeHours { get; init; } = 20000;

    public const double MinSafetyContact = 1.1;
    public const double MinSafetyBending = 1.5;
    public const double MinContactRatio = 1.2;
}

public enum CheckState { Ok, Warn, Fail }

public sealed record BendingCheck(string Gear, int Z, double Y, double SigmaF, double SigmaFP, double Safety, bool Alternating)
{
    public CheckState State => Safety >= DesignInput.MinSafetyBending ? CheckState.Ok : Safety >= 1.0 ? CheckState.Warn : CheckState.Fail;
}

public sealed record ContactCheck(string Mesh, double U, bool Internal, double D1, double SigmaH, double SigmaHlim, double Safety)
{
    public CheckState State => Safety >= DesignInput.MinSafetyContact ? CheckState.Ok : Safety >= 1.0 ? CheckState.Warn : CheckState.Fail;
}

public sealed record BearingCheck(Bearing? Bearing, bool Auto, bool Fits, double MaxOuterDiameter, int Count, double LoadPerBearingN, double RelativeRpm, double L10Hours, double TargetHours)
{
    public CheckState State => Bearing is null || !Fits ? CheckState.Fail
        : L10Hours >= TargetHours ? CheckState.Ok
        : L10Hours >= 0.5 * TargetHours ? CheckState.Warn : CheckState.Fail;
}

public sealed record AnalysisResult
{
    public required DesignInput Input { get; init; }
    public required PlanetStage Stage { get; init; }
    public double Ratio => Stage.Ratio;
    public double RatioError => (Stage.Ratio - Input.TargetRatio) / Input.TargetRatio;
    public double InputTorque { get; init; }
    public double OutputTorque { get; init; }
    public double OutputRpm { get; init; }
    public double CarrierRpm => OutputRpm;
    public double PitchVelocity { get; init; }
    public double Kv { get; init; }
    /// <summary>Planet başına güneş–planet teğetsel kuvveti, KA ve Kγ dahil (N).</summary>
    public double TangentialForce { get; init; }
    public double NominalTangentialForce { get; init; }
    public double OutputPowerKw => Input.PowerKw * Input.Efficiency;
    public required IReadOnlyList<BendingCheck> Bending { get; init; }
    public required IReadOnlyList<ContactCheck> Contact { get; init; }
    public required BearingCheck Bearing { get; init; }

    public IEnumerable<(string Key, bool Ok)> GeometryChecks()
    {
        yield return ("assembly", Stage.AssemblyOk);
        yield return ("neighbor", Stage.NeighborOk);
        yield return ("undercut", Stage.UndercutFree);
        yield return ("contact_ratio", Stage.ContactRatioSunPlanet >= DesignInput.MinContactRatio && Stage.ContactRatioPlanetRing >= DesignInput.MinContactRatio);
        yield return ("ring_tip", Stage.RingTipAboveBase);
    }

    public double MinBendingSafety => Bending.Min(b => b.Safety);
    public double MinContactSafety => Contact.Min(c => c.Safety);

    public CheckState Overall
    {
        get
        {
            if (GeometryChecks().Any(g => !g.Ok)) return CheckState.Fail;
            var states = Bending.Select(b => b.State).Concat(Contact.Select(c => c.State)).Append(Bearing.State).ToList();
            if (states.Contains(CheckState.Fail)) return CheckState.Fail;
            if (states.Contains(CheckState.Warn)) return CheckState.Warn;
            return CheckState.Ok;
        }
    }
}

public static class Strength
{
    /// <summary>Bölge katsayısı ZH, α = 20° düz dişli.</summary>
    public const double ZH = 2.495;
    /// <summary>Esneklik katsayısı ZE, çelik/çelik (√MPa).</summary>
    public const double ZE = 189.8;
    /// <summary>Planet dişi iki yönlü eğilir (güneş ve halka tarafı); izin verilen gerilme bu katsayıyla düşürülür.</summary>
    public const double AlternatingFactor = 0.7;

    /// <summary>Lewis diş dibi eğilme gerilmesi σF = Ft·K / (b·m·Y) (MPa).</summary>
    public static double LewisStress(double ft, double faceWidth, double module, double y, double k = 1.0) =>
        ft * k / (faceWidth * module * y);

    /// <summary>
    /// Hertz temas gerilmesi σH = ZH·ZE·Zε·√(Ft/(b·d1) · (u ± 1)/u · K) (MPa).
    /// Dış kavramada (u + 1), iç kavramada (u − 1) kullanılır.
    /// </summary>
    public static double HertzStress(double ft, double faceWidth, double d1, double u, bool internalMesh = false, double k = 1.0, double zEps = 1.0)
    {
        double uf = internalMesh ? (u - 1) / u : (u + 1) / u;
        return ZH * ZE * zEps * Math.Sqrt(ft / (faceWidth * d1) * uf * k);
    }

    /// <summary>Dinamik katsayı (AGMA, kesme profili) Kv = (5,56 + √V)/5,56, V m/s.</summary>
    public static double DynamicFactor(double v) => (5.56 + Math.Sqrt(Math.Max(v, 0))) / 5.56;

    /// <summary>L10 ömrü saat cinsinden: (C/P)³·10⁶ / (60·n). C ve P aynı birimde.</summary>
    public static double L10Hours(double c, double p, double rpm) =>
        p <= 0 || rpm <= 0 ? double.PositiveInfinity : Math.Pow(c / p, 3) * 1e6 / (60.0 * rpm);

    /// <summary>Tork N·m: T = 9549·P/n.</summary>
    public static double Torque(double powerKw, double rpm) => 9549.0 * powerKw / rpm;
}

public static class Analyzer
{
    public static AnalysisResult Run(DesignInput input)
    {
        var stage = new PlanetStage(input.Zs, input.Zp, input.Planets, input.Module);
        var sunMat = Materials.ByKey(input.SunMaterial);
        var ringMat = Materials.ByKey(input.RingMaterial);

        double tIn = Strength.Torque(input.PowerKw, input.InputRpm);
        double nOut = input.InputRpm / stage.Ratio;
        double tOut = tIn * stage.Ratio * input.Efficiency;

        double ds = stage.Sun.PitchDiameter;
        double ftNom = 2000.0 * tIn / (ds * input.Planets);
        double ft = ftNom * input.KA * input.KGamma;

        // Kavrama hızı taşıyıcıya göre bağıl: V = π·ds·(ns − nc)/60000
        double v = Math.PI * ds * (input.InputRpm - nOut) / 60000.0;
        double kv = Strength.DynamicFactor(v);

        double b = input.FaceWidth, m = input.Module;
        var bending = new List<BendingCheck>();
        void Bend(string name, int z, double y, double flim, bool alt)
        {
            double sf = Strength.LewisStress(ft, b, m, y, kv);
            double allow = flim * (alt ? Strength.AlternatingFactor : 1.0);
            bending.Add(new BendingCheck(name, z, y, sf, allow, allow / sf, alt));
        }
        Bend("sun", stage.Zs, GearMath.LewisY(stage.Zs), sunMat.SigmaFlim, false);
        Bend("planet", stage.Zp, GearMath.LewisY(stage.Zp), sunMat.SigmaFlim, true);
        Bend("ring", stage.Zr, GearMath.LewisRack, ringMat.SigmaFlim, false);

        var contact = new List<ContactCheck>();
        {
            double u = (double)stage.Zp / stage.Zs;
            double sh = Strength.HertzStress(ft, b, ds, u, false, kv);
            contact.Add(new ContactCheck("sun_planet", u, false, ds, sh, sunMat.SigmaHlim, sunMat.SigmaHlim / sh));
        }
        {
            double u = (double)stage.Zr / stage.Zp;
            double dp = stage.Planet.PitchDiameter;
            double sh = Strength.HertzStress(ft, b, dp, u, true, kv);
            double lim = Math.Min(sunMat.SigmaHlim, ringMat.SigmaHlim);
            contact.Add(new ContactCheck("planet_ring", u, true, dp, sh, lim, lim / sh));
        }

        // Planet rulmanı: güneş ve halka kuvvetleri aynı yönde → pim yükü 2·Ft.
        var auto = input.BearingCode is null;
        var bearing = auto ? Bearings.BestFit(stage.Planet) : Bearings.ByCode(input.BearingCode) ?? Bearings.BestFit(stage.Planet);
        int count = Math.Clamp(input.BearingsPerPlanet, 1, 2);
        double pPer = 2 * ft / count;
        double nRel = Math.Abs(input.InputRpm - nOut) * stage.Zs / stage.Zp;
        double life = bearing is null ? 0 : Strength.L10Hours(bearing.C_kN * 1000, pPer, nRel);
        var bc = new BearingCheck(bearing, auto, bearing is not null && Bearings.Fits(bearing, stage.Planet),
            Bearings.MaxOuterDiameter(stage.Planet), count, pPer, nRel, life, input.TargetLifeHours);

        return new AnalysisResult
        {
            Input = input,
            Stage = stage,
            InputTorque = tIn,
            OutputTorque = tOut,
            OutputRpm = nOut,
            PitchVelocity = v,
            Kv = kv,
            TangentialForce = ft,
            NominalTangentialForce = ftNom,
            Bending = bending,
            Contact = contact,
            Bearing = bc,
        };
    }
}
