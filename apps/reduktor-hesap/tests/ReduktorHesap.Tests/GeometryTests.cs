using ReduktorHesap.Core;

namespace ReduktorHesap.Tests;

public class GeometryTests
{
    [Fact]
    public void Involute_function_matches_known_value()
    {
        Assert.Equal(0.014904, GearMath.Inv(GearMath.Rad(20)), 6);
        Assert.Equal(0.0, GearMath.Inv(0), 12);
    }

    [Fact]
    public void Standard_gear_dimensions()
    {
        var g = new SpurGear(20, 2.0);
        Assert.Equal(40.0, g.PitchDiameter, 9);
        Assert.Equal(44.0, g.TipDiameter, 9);
        Assert.Equal(35.0, g.RootDiameter, 9);
        Assert.Equal(40.0 * Math.Cos(GearMath.Rad(20)), g.BaseDiameter, 9);
    }

    [Fact]
    public void Internal_gear_tip_and_root_are_swapped()
    {
        var r = new SpurGear(80, 2.0, Internal: true);
        Assert.Equal(156.0, r.TipDiameter, 9);
        Assert.Equal(165.0, r.RootDiameter, 9);
    }

    [Theory]
    [InlineData(17, 1.0)]
    [InlineData(24, 2.5)]
    [InlineData(60, 4.0)]
    public void Tooth_thickness_at_pitch_circle_is_half_the_circular_pitch(int z, double m)
    {
        var g = new SpurGear(z, m);
        double s = 2 * g.PitchRadius * g.HalfAngleAt(g.PitchRadius);
        Assert.Equal(Math.PI * m / 2, s, 9);
    }

    [Fact]
    public void Tip_thickness_is_positive_for_standard_teeth()
    {
        Assert.True(new SpurGear(17, 2).TipThickness > 0.25 * 2);
        Assert.True(new SpurGear(100, 2).TipThickness > 0.6 * 2);
    }

    [Theory]
    [InlineData(false)]
    [InlineData(true)]
    public void Outline_stays_between_tip_and_root(bool internalGear)
    {
        var g = new SpurGear(internalGear ? 87 : 21, 2.0, internalGear);
        var pts = g.Outline(new Pt(10, -5), 0.3);
        double lo = Math.Min(g.TipRadius, g.RootRadius) - 1e-9, hi = Math.Max(g.TipRadius, g.RootRadius) + 1e-9;
        Assert.All(pts, p =>
        {
            double r = new Pt(p.X - 10, p.Y + 5).Length;
            Assert.InRange(r, lo, hi);
        });
    }

    [Fact]
    public void Stage_relations()
    {
        var s = new PlanetStage(24, 36, 3, 2.0);
        Assert.Equal(96, s.Zr);
        Assert.Equal(5.0, s.Ratio, 12);
        Assert.Equal(60.0, s.CenterDistance, 12);
        Assert.True(s.AssemblyOk);
        Assert.True(s.NeighborOk);
        Assert.Equal(2 * 60 * Math.Sin(Math.PI / 3) - 76, s.NeighborGap, 9);
    }

    [Fact]
    public void Assembly_condition_rejects_uneven_spacing()
    {
        var s = new PlanetStage(20, 31, 3, 1.5); // Zr = 82, (20 + 82) / 3 = 34 → uygun
        Assert.True(s.AssemblyOk);
        var bad = new PlanetStage(20, 30, 3, 1.5); // Zr = 80, (20 + 80) / 3 tam değil
        Assert.False(bad.AssemblyOk);
    }

    [Fact]
    public void Neighbor_condition_fails_for_large_planets_with_many_carriers()
    {
        var s = new PlanetStage(17, 60, 5, 1.0);
        Assert.False(s.NeighborOk);
    }

    [Fact]
    public void Contact_ratios_are_in_plausible_range()
    {
        var s = new PlanetStage(21, 33, 3, 2.0);
        Assert.InRange(s.ContactRatioSunPlanet, 1.4, 1.8);
        Assert.InRange(s.ContactRatioPlanetRing, 1.6, 2.1);
        Assert.True(s.ContactRatioPlanetRing > s.ContactRatioSunPlanet);
    }

    [Fact]
    public void Carrier_turns_one_ratio_slower_than_the_sun()
    {
        var s = new PlanetStage(18, 27, 3, 2.0);
        var pose = s.PoseAt(2 * Math.PI);
        Assert.Equal(2 * Math.PI / s.Ratio, pose.CarrierRotation, 12);
        Assert.Equal(3, pose.Planets.Count);
        Assert.All(pose.Planets, p => Assert.Equal(s.CenterDistance, p.Center.Length, 9));
    }

    [Fact]
    public void Ring_stays_fixed_while_the_sun_turns()
    {
        var s = new PlanetStage(21, 33, 3, 2.0);
        double r0 = s.PoseAt(0).RingRotation;
        double step = 2 * Math.PI / s.Zr;
        foreach (var a in new[] { 0.37, 1.9, 5.2, 13.0 })
        {
            double r = s.PoseAt(a).RingRotation;
            double k = (r - r0) / step;
            Assert.Equal(Math.Round(k), k, 6); // tam diş adımı kadar fark: görünüşte aynı
        }
    }

    [Theory]
    [InlineData(21, 33, 3, 0.0)]
    [InlineData(21, 33, 3, 0.41)]
    [InlineData(18, 27, 3, 1.3)]
    [InlineData(24, 30, 4, 2.2)]
    [InlineData(17, 19, 4, 0.9)]
    public void Teeth_do_not_interpenetrate_in_any_pose(int zs, int zp, int n, double sunAngle)
    {
        var s = new PlanetStage(zs, zp, n, 2.0);
        var pose = s.PoseAt(sunAngle);
        var sun = s.Sun.Outline(default, pose.SunRotation, 24);
        var ringHole = s.Ring.Outline(default, pose.RingRotation, 24);
        double tol = 0.02 * s.Module;
        foreach (var p in pose.Planets)
        {
            var planet = s.Planet.Outline(p.Center, p.Rotation, 24);
            // Güneş köşeleri planet malzemesinin içine girmemeli
            foreach (var q in sun)
                if (Inside(planet, q)) Assert.True(DistToPolygon(planet, q) < tol, $"güneş noktası planet içinde: {q}");
            foreach (var q in planet)
            {
                if (Inside(sun, q)) Assert.True(DistToPolygon(sun, q) < tol, $"planet noktası güneş içinde: {q}");
                // Planet halkanın boşluğunda kalmalı
                if (!Inside(ringHole, q)) Assert.True(DistToPolygon(ringHole, q) < tol, $"planet noktası halka malzemesinde: {q}");
            }
        }
    }

    [Fact]
    public void Lewis_form_factor_table_and_interpolation()
    {
        Assert.Equal(0.245, GearMath.LewisY(12), 9);
        Assert.Equal(0.322, GearMath.LewisY(20), 9);
        Assert.Equal(0.334, GearMath.LewisY(23), 9);
        Assert.True(GearMath.LewisY(1000) < GearMath.LewisRack);
        Assert.Throws<ArgumentOutOfRangeException>(() => GearMath.LewisY(10));
    }

    internal static bool Inside(IReadOnlyList<Pt> poly, Pt p)
    {
        bool inside = false;
        for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++)
        {
            var a = poly[i]; var b = poly[j];
            if ((a.Y > p.Y) != (b.Y > p.Y) && p.X < (b.X - a.X) * (p.Y - a.Y) / (b.Y - a.Y) + a.X) inside = !inside;
        }
        return inside;
    }

    internal static double DistToPolygon(IReadOnlyList<Pt> poly, Pt p)
    {
        double best = double.MaxValue;
        for (int i = 0, j = poly.Count - 1; i < poly.Count; j = i++)
        {
            var a = poly[j]; var b = poly[i];
            double dx = b.X - a.X, dy = b.Y - a.Y;
            double t = Math.Clamp(((p.X - a.X) * dx + (p.Y - a.Y) * dy) / (dx * dx + dy * dy + 1e-18), 0, 1);
            double ex = a.X + t * dx - p.X, ey = a.Y + t * dy - p.Y;
            best = Math.Min(best, Math.Sqrt(ex * ex + ey * ey));
        }
        return best;
    }
}
