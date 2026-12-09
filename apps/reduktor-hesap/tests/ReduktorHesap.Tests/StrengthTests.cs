using ReduktorHesap.Core;

namespace ReduktorHesap.Tests;

public class StrengthTests
{
    [Fact]
    public void Lewis_stress_hand_calculation()
    {
        // Ft = 1000 N, b = 20 mm, m = 2 mm, Y = 0,322 → 1000 / (20·2·0,322) = 77,64 MPa
        Assert.Equal(77.64, Strength.LewisStress(1000, 20, 2, 0.322), 2);
        Assert.Equal(2 * 77.64, Strength.LewisStress(1000, 20, 2, 0.322, k: 2), 1);
    }

    [Fact]
    public void Hertz_stress_hand_calculation()
    {
        // 2,495 · 189,8 · √(1000/(20·50) · 3/2) = 579,97 MPa
        Assert.Equal(579.97, Strength.HertzStress(1000, 20, 50, 2.0), 1);
    }

    [Fact]
    public void Internal_mesh_has_lower_contact_stress()
    {
        double ext = Strength.HertzStress(1500, 20, 60, 2.6, internalMesh: false);
        double inn = Strength.HertzStress(1500, 20, 60, 2.6, internalMesh: true);
        Assert.True(inn < ext);
        Assert.Equal(Math.Sqrt(1.6 / 3.6), inn / ext, 9);
    }

    [Fact]
    public void Torque_and_dynamic_factor()
    {
        Assert.Equal(36.22, Strength.Torque(5.5, 1450), 2);
        Assert.Equal(1.0, Strength.DynamicFactor(0), 12);
        Assert.Equal((5.56 + 2) / 5.56, Strength.DynamicFactor(4), 12);
    }

    [Fact]
    public void Bearing_life_formula()
    {
        // C = P → 10⁶ devir; 1000 dev/dk'da 16,67 saat
        Assert.Equal(1e6 / 60000.0, Strength.L10Hours(5000, 5000, 1000), 9);
        // Yük yarıya inince ömür 8 katı
        Assert.Equal(8.0, Strength.L10Hours(5000, 2500, 1000) / Strength.L10Hours(5000, 5000, 1000), 9);
    }

    [Fact]
    public void Best_fitting_bearing_respects_hub_rim()
    {
        var planet = new SpurGear(27, 2.5);           // df = 61,25 → D ≤ 48,75
        Assert.Equal(48.75, Bearings.MaxOuterDiameter(planet), 9);
        Assert.Equal("6204", Bearings.BestFit(planet)!.Code);
        Assert.Null(Bearings.BestFit(new SpurGear(17, 1.0)));
    }

    [Fact]
    public void Analyzer_is_consistent_with_the_hand_formulas()
    {
        var input = new DesignInput { PowerKw = 7.5, InputRpm = 1450, Zs = 21, Zp = 33, Planets = 3, Module = 2.5, FaceWidth = 28, KA = 1.25, KGamma = 1.15 };
        var r = Analyzer.Run(input);

        double tIn = 9549 * 7.5 / 1450;
        Assert.Equal(tIn, r.InputTorque, 9);
        Assert.Equal(1 + 87.0 / 21, r.Ratio, 12);
        Assert.Equal(tIn * r.Ratio * 0.97, r.OutputTorque, 9);
        Assert.Equal(1450 / r.Ratio, r.OutputRpm, 9);

        double ds = 2.5 * 21;
        double ft = 2000 * tIn / (ds * 3) * 1.25 * 1.15;
        Assert.Equal(ft, r.TangentialForce, 9);

        double v = Math.PI * ds * (1450 - r.OutputRpm) / 60000;
        Assert.Equal(v, r.PitchVelocity, 9);

        var sun = r.Bending.Single(b => b.Gear == "sun");
        Assert.Equal(Strength.LewisStress(ft, 28, 2.5, GearMath.LewisY(21), r.Kv), sun.SigmaF, 9);
        var planet = r.Bending.Single(b => b.Gear == "planet");
        Assert.True(planet.Alternating);
        Assert.Equal(Materials.ByKey("16MnCr5").SigmaFlim * 0.7, planet.SigmaFP, 9);

        var sp = r.Contact.Single(c => c.Mesh == "sun_planet");
        Assert.Equal(Strength.HertzStress(ft, 28, ds, 33.0 / 21, false, r.Kv), sp.SigmaH, 9);
        var pr = r.Contact.Single(c => c.Mesh == "planet_ring");
        Assert.True(pr.SigmaH < sp.SigmaH);

        Assert.True(r.Bearing.Auto);
        Assert.NotNull(r.Bearing.Bearing);
        Assert.True(r.Bearing.Fits);
        double nRel = (1450 - r.OutputRpm) * 21 / 33;
        Assert.Equal(nRel, r.Bearing.RelativeRpm, 9);
        Assert.Equal(Strength.L10Hours(r.Bearing.Bearing!.C_kN * 1000, ft, nRel), r.Bearing.L10Hours, 6);
    }

    [Fact]
    public void Overloaded_design_fails()
    {
        var r = Analyzer.Run(new DesignInput { PowerKw = 90, Module = 1.5, FaceWidth = 12, Zs = 21, Zp = 33 });
        Assert.Equal(CheckState.Fail, r.Overall);
    }

    [Fact]
    public void Default_demo_design_passes()
    {
        var r = Analyzer.Run(new DesignInput());
        Assert.Equal(CheckState.Ok, r.Overall);
    }
}

public class ToothSearchTests
{
    [Fact]
    public void Exact_ratio_is_found_first_and_all_candidates_are_valid()
    {
        var list = ToothSearch.Find(5.0, 3);
        Assert.NotEmpty(list);
        Assert.Equal(5.0, list[0].Ratio, 12);
        Assert.All(list, c =>
        {
            Assert.Equal(c.Zs + 2 * c.Zp, c.Zr);
            Assert.Equal(0, (c.Zs + c.Zr) % 3);
            Assert.True((c.Zs + c.Zp) * Math.Sin(Math.PI / 3) > c.Zp + 2);
            Assert.InRange(c.Zs, 17, 100);
            Assert.InRange(c.Zp, 17, 100);
            Assert.True(Math.Abs(c.RelativeError) <= 0.05);
        });
        for (int i = 1; i < list.Count; i++)
            Assert.True(Math.Abs(list[i].RelativeError) >= Math.Abs(list[i - 1].RelativeError) - 1e-6);
    }

    [Fact]
    public void Smallest_ring_wins_among_equal_errors()
    {
        var list = ToothSearch.Find(5.0, 3);
        var exact = list.Where(c => Math.Abs(c.RelativeError) < 1e-9).ToList();
        Assert.Equal(exact.Min(c => c.Zr), list[0].Zr);
        Assert.Equal(72, list[0].Zr); // 18 / 27 / 72
    }

    [Theory]
    [InlineData(3.6, 3)]
    [InlineData(4.2, 4)]
    [InlineData(7.0, 3)]
    [InlineData(4.5, 5)]
    public void Search_returns_close_candidates(double target, int n)
    {
        var list = ToothSearch.Find(target, n);
        Assert.NotEmpty(list);
        Assert.True(Math.Abs(list[0].RelativeError) < 0.01);
        Assert.All(list, c => Assert.True(new PlanetStage(c.Zs, c.Zp, n, 2).AssemblyOk));
    }

    [Fact]
    public void Ratio_two_or_less_is_rejected()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => ToothSearch.Find(2.0, 3));
    }

    [Fact]
    public void Hunting_flag_uses_greatest_common_divisor()
    {
        var list = ToothSearch.Find(5.0, 3, maxRelativeError: 0.03);
        Assert.All(list, c => Assert.Equal(GearMath.Gcd(c.Zs, c.Zp) == 1, c.Hunting));
    }
}
