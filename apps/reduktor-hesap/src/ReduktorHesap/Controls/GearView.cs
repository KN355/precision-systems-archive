using System.Diagnostics;
using System.Globalization;
using System.Windows;
using System.Windows.Media;
using ReduktorHesap.Core;
using ReduktorHesap.Infrastructure;

namespace ReduktorHesap.Controls;

/// <summary>
/// Planet kademenin canlı evolvent çizimi. Diş profilleri bir kez (dönüşsüz, merkezde) hesaplanır,
/// her karede yalnız döndürme/öteleme dönüşümü uygulanır. Sağ altta güneş–planet kavrama bölgesinin büyütmesi.
/// </summary>
public sealed class GearView : FrameworkElement
{
    public static readonly DependencyProperty StageProperty = DependencyProperty.Register(
        nameof(Stage), typeof(PlanetStage), typeof(GearView),
        new FrameworkPropertyMetadata(null, FrameworkPropertyMetadataOptions.AffectsRender, (d, _) => ((GearView)d).Rebuild()));

    public static readonly DependencyProperty SunAngleProperty = DependencyProperty.Register(
        nameof(SunAngle), typeof(double), typeof(GearView),
        new FrameworkPropertyMetadata(0.35, FrameworkPropertyMetadataOptions.AffectsRender));

    public static readonly DependencyProperty IsAnimatingProperty = DependencyProperty.Register(
        nameof(IsAnimating), typeof(bool), typeof(GearView),
        new PropertyMetadata(false, (d, _) => ((GearView)d).UpdateAnimation()));

    public static readonly DependencyProperty SpeedProperty = DependencyProperty.Register(
        nameof(Speed), typeof(double), typeof(GearView), new PropertyMetadata(0.5));

    public static readonly DependencyProperty ShowInsetProperty = DependencyProperty.Register(
        nameof(ShowInset), typeof(bool), typeof(GearView),
        new FrameworkPropertyMetadata(true, FrameworkPropertyMetadataOptions.AffectsRender));

    public static readonly DependencyProperty InsetCaptionProperty = DependencyProperty.Register(
        nameof(InsetCaption), typeof(string), typeof(GearView),
        new FrameworkPropertyMetadata("", FrameworkPropertyMetadataOptions.AffectsRender));

    public static readonly DependencyProperty HoleBrushProperty = DependencyProperty.Register(
        nameof(HoleBrush), typeof(Brush), typeof(GearView),
        new FrameworkPropertyMetadata(Palette.S1, FrameworkPropertyMetadataOptions.AffectsRender));

    public PlanetStage? Stage { get => (PlanetStage?)GetValue(StageProperty); set => SetValue(StageProperty, value); }
    /// <summary>Güneş dişlisinin dönme açısı (rad).</summary>
    public double SunAngle { get => (double)GetValue(SunAngleProperty); set => SetValue(SunAngleProperty, value); }
    public bool IsAnimating { get => (bool)GetValue(IsAnimatingProperty); set => SetValue(IsAnimatingProperty, value); }
    /// <summary>Güneşin görsel açısal hızı (rad/s).</summary>
    public double Speed { get => (double)GetValue(SpeedProperty); set => SetValue(SpeedProperty, value); }
    public bool ShowInset { get => (bool)GetValue(ShowInsetProperty); set => SetValue(ShowInsetProperty, value); }
    public string InsetCaption { get => (string)GetValue(InsetCaptionProperty); set => SetValue(InsetCaptionProperty, value); }
    public Brush HoleBrush { get => (Brush)GetValue(HoleBrushProperty); set => SetValue(HoleBrushProperty, value); }

    private static readonly Brush SunFill = Frozen(Color.FromArgb(0x30, 0xC6, 0xF1, 0x35));
    private static readonly Brush PlanetFill = Frozen(Color.FromArgb(0x2C, 0x6C, 0xC4, 0xF0));
    private static readonly Brush RingFill = Frozen(Color.FromRgb(0x1E, 0x1E, 0x1E));
    private static readonly Brush RingStroke = Frozen(Color.FromRgb(0x6A, 0x6A, 0x6A));
    private static readonly Brush PitchStroke = Frozen(Color.FromArgb(0x70, 0x9A, 0x9A, 0x9A));
    private static readonly Brush CarrierStroke = Frozen(Color.FromRgb(0x55, 0x55, 0x55));

    private Geometry? _sun, _planet, _ring;
    private readonly Stopwatch _clock = new();
    private bool _hooked;

    public GearView()
    {
        Loaded += (_, _) => UpdateAnimation();
        Unloaded += (_, _) => Unhook();
    }

    private static SolidColorBrush Frozen(Color c)
    {
        var b = new SolidColorBrush(c);
        b.Freeze();
        return b;
    }

    private void Rebuild()
    {
        var s = Stage;
        if (s is null) { _sun = _planet = _ring = null; return; }
        _sun = Poly(s.Sun.Outline(default, 0, 14));
        _planet = Poly(s.Planet.Outline(default, 0, 14));
        var ring = new GeometryGroup { FillRule = FillRule.EvenOdd };
        ring.Children.Add(new EllipseGeometry(new Point(0, 0), s.RingOuterRadius, s.RingOuterRadius));
        ring.Children.Add(Poly(s.Ring.Outline(default, 0, 14)));
        ring.Freeze();
        _ring = ring;
    }

    private static Geometry Poly(IReadOnlyList<Pt> pts)
    {
        var g = new StreamGeometry();
        using (var c = g.Open())
        {
            c.BeginFigure(new Point(pts[0].X, pts[0].Y), true, true);
            var rest = new List<Point>(pts.Count - 1);
            for (int i = 1; i < pts.Count; i++) rest.Add(new Point(pts[i].X, pts[i].Y));
            c.PolyLineTo(rest, true, true);
        }
        g.Freeze();
        return g;
    }

    // ---------- Canlandırma ----------
    private void UpdateAnimation()
    {
        if (IsAnimating && IsLoaded) Hook(); else Unhook();
    }

    private void Hook()
    {
        if (_hooked) return;
        _hooked = true;
        _clock.Restart();
        CompositionTarget.Rendering += OnFrame;
    }

    private void Unhook()
    {
        if (!_hooked) return;
        _hooked = false;
        CompositionTarget.Rendering -= OnFrame;
        _clock.Stop();
    }

    private void OnFrame(object? sender, EventArgs e)
    {
        double dt = _clock.Elapsed.TotalSeconds;
        _clock.Restart();
        if (dt > 0.1) dt = 0.1;
        SunAngle = (SunAngle + Speed * dt) % (2 * Math.PI * 1000);
    }

    // ---------- Çizim ----------
    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        dc.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, w, h));
        var s = Stage;
        if (s is null || _sun is null || w < 20 || h < 20) return;
        var pose = s.PoseAt(SunAngle);

        double R = s.RingOuterRadius * 1.04;
        double k = Math.Min(w, h) / (2 * R);
        DrawScene(dc, s, pose, new Point(w / 2, h / 2), default, k, false);

        if (!ShowInset) return;
        double size = Math.Clamp(Math.Min(w, h) * 0.36, 150, 250);
        var box = new Rect(w - size - 12, h - size - 12, size, size);
        var clip = new RectangleGeometry(box, 10, 10);
        dc.DrawGeometry(Palette.S0, null, clip);
        dc.PushClip(clip);

        // Kavrama noktası: güneş merkezinden ilk planete giden çizgi üzerinde, güneş bölüm dairesinde
        var pc = pose.Planets[0].Center;
        double phi = Math.Atan2(pc.Y, pc.X);
        var pitch = Pt.Polar(default, s.Sun.PitchRadius, phi);
        double k2 = size / (6.0 * s.Module);
        var mid = new Point(box.X + size / 2, box.Y + size / 2 + 8);
        DrawScene(dc, s, pose, mid, pitch, k2, true);

        // Etki doğrusu: ortak teğete α kadar eğik
        double a = s.Sun.Alpha;
        double dir = phi + Math.PI / 2 - a;
        double L = 3.2 * s.Module;
        Point M(Pt p) => new(mid.X + k2 * (p.X - pitch.X), mid.Y - k2 * (p.Y - pitch.Y));
        var lp = new Pen(Palette.Accent, 1.2) { DashStyle = new DashStyle([5, 4], 0) };
        dc.DrawLine(lp, M(Pt.Polar(pitch, L, dir)), M(Pt.Polar(pitch, -L, dir)));
        var cl = new Pen(PitchStroke, 1) { DashStyle = new DashStyle([2, 3], 0) };
        dc.DrawLine(cl, M(Pt.Polar(pitch, L, phi)), M(Pt.Polar(pitch, -L, phi)));
        dc.DrawEllipse(Palette.Accent, null, M(pitch), 3.5, 3.5);
        dc.Pop();

        dc.DrawRoundedRectangle(null, new Pen(Palette.BorderStrong, 1), box, 10, 10);
        double dpi = VisualTreeHelper.GetDpi(this).PixelsPerDip;
        var cap = new FormattedText(InsetCaption ?? "", CultureInfo.CurrentUICulture, FlowDirection.LeftToRight,
            new Typeface(Palette.Ui, FontStyles.Normal, FontWeights.SemiBold, FontStretches.Normal), 11.5, Palette.Text2, dpi);
        var zoom = new FormattedText(string.Create(CultureInfo.InvariantCulture, $"×{k2 / k:0}"), CultureInfo.InvariantCulture, FlowDirection.LeftToRight,
            new Typeface(Palette.Mono, FontStyles.Normal, FontWeights.Normal, FontStretches.Normal), 11.5, Palette.Accent, dpi);
        dc.DrawRoundedRectangle(Palette.S0, null, new Rect(box.X + 1, box.Y + 1, size - 2, 26), 9, 9);
        dc.DrawText(cap, new Point(box.X + 10, box.Y + 7));
        dc.DrawText(zoom, new Point(box.Right - zoom.Width - 10, box.Y + 7));
    }

    private void DrawScene(DrawingContext dc, PlanetStage s, StagePose pose, Point screen, Pt focus, double k, bool detail)
    {
        // Model (mm, y yukarı) → ekran (px, y aşağı)
        dc.PushTransform(new MatrixTransform(k, 0, 0, -k, screen.X - k * focus.X, screen.Y + k * focus.Y));
        double px = 1.0 / k;
        var ringPen = new Pen(RingStroke, 1.1 * px);
        var sunPen = new Pen(Palette.Accent, 1.3 * px);
        var planetPen = new Pen(Palette.Series2, 1.3 * px);
        var pitchPen = new Pen(PitchStroke, 0.9 * px) { DashStyle = new DashStyle([5, 4], 0) };
        var carrierPen = new Pen(CarrierStroke, (detail ? 1.0 : 2.0) * px);

        // Halka
        Place(dc, default, pose.RingRotation, _ring!, RingFill, ringPen);

        // Taşıyıcı kolları ve yörünge dairesi
        if (!detail)
        {
            var dash = new Pen(CarrierStroke, 1.0 * px) { DashStyle = new DashStyle([6, 5], 0) };
            dc.DrawEllipse(null, dash, new Point(0, 0), s.CenterDistance, s.CenterDistance);
        }

        // Planetler
        foreach (var p in pose.Planets)
        {
            Place(dc, p.Center, p.Rotation, _planet!, PlanetFill, planetPen);
            dc.DrawEllipse(null, pitchPen, new Point(p.Center.X, p.Center.Y), s.Planet.PitchRadius, s.Planet.PitchRadius);
            if (!detail)
            {
                double hole = Math.Max(s.Module, 0.25 * s.Planet.RootRadius);
                dc.DrawEllipse(HoleBrush, planetPen, new Point(p.Center.X, p.Center.Y), hole, hole);
                Mark(dc, p.Center, p.Rotation, 0.62 * s.Planet.RootRadius, Palette.Series2, px);
            }
        }
        if (!detail)
            foreach (var p in pose.Planets)
                dc.DrawLine(carrierPen, new Point(0, 0), new Point(p.Center.X, p.Center.Y));

        // Güneş
        Place(dc, default, pose.SunRotation, _sun!, SunFill, sunPen);
        dc.DrawEllipse(null, pitchPen, new Point(0, 0), s.Sun.PitchRadius, s.Sun.PitchRadius);
        dc.DrawEllipse(null, pitchPen, new Point(0, 0), s.Ring.PitchRadius, s.Ring.PitchRadius);
        if (!detail)
        {
            dc.DrawEllipse(HoleBrush, sunPen, new Point(0, 0), s.Module * 2, s.Module * 2);
            Mark(dc, default, pose.SunRotation, 0.62 * s.Sun.RootRadius, Palette.Accent, px);
            dc.DrawEllipse(Palette.Text2, null, new Point(0, 0), 2.2 * px, 2.2 * px);
        }
        dc.Pop();
    }

    private static void Place(DrawingContext dc, Pt center, double rotation, Geometry g, Brush fill, Pen pen)
    {
        var m = Matrix.Identity;
        m.Rotate(rotation * 180.0 / Math.PI);
        m.Translate(center.X, center.Y);
        dc.PushTransform(new MatrixTransform(m));
        dc.DrawGeometry(fill, pen, g);
        dc.Pop();
    }

    /// <summary>Dönmeyi gözle izlemek için dişli üzerinde küçük bir işaret.</summary>
    private static void Mark(DrawingContext dc, Pt center, double rotation, double r, Brush b, double px)
    {
        var p = Pt.Polar(center, r, rotation);
        dc.DrawEllipse(b, null, new Point(p.X, p.Y), 3.2 * px, 3.2 * px);
    }
}

/// <summary>Emniyet katsayısı çubuğu: dolgu = S / ölçek, dikey çizgi = gereken en küçük S.</summary>
public sealed class SafetyBar : FrameworkElement
{
    public static readonly DependencyProperty ValueProperty = DependencyProperty.Register(nameof(Value), typeof(double), typeof(SafetyBar),
        new FrameworkPropertyMetadata(0.0, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty RequiredProperty = DependencyProperty.Register(nameof(Required), typeof(double), typeof(SafetyBar),
        new FrameworkPropertyMetadata(1.0, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty ScaleProperty = DependencyProperty.Register(nameof(Scale), typeof(double), typeof(SafetyBar),
        new FrameworkPropertyMetadata(4.0, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty LevelProperty = DependencyProperty.Register(nameof(Level), typeof(Level), typeof(SafetyBar),
        new FrameworkPropertyMetadata(Level.Ok, FrameworkPropertyMetadataOptions.AffectsRender));

    public double Value { get => (double)GetValue(ValueProperty); set => SetValue(ValueProperty, value); }
    public double Required { get => (double)GetValue(RequiredProperty); set => SetValue(RequiredProperty, value); }
    public double Scale { get => (double)GetValue(ScaleProperty); set => SetValue(ScaleProperty, value); }
    public Level Level { get => (Level)GetValue(LevelProperty); set => SetValue(LevelProperty, value); }

    public SafetyBar() { Height = 12; }

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        if (w <= 0) return;
        double th = 6, y = (h - th) / 2;
        dc.DrawRoundedRectangle(Palette.S2, null, new Rect(0, y, w, th), 3, 3);
        double f = Math.Clamp(Value / Scale, 0, 1);
        if (f > 0) dc.DrawRoundedRectangle(Palette.Fore(Level), null, new Rect(0, y, Math.Max(th, w * f), th), 3, 3);
        double x = Math.Round(w * Math.Clamp(Required / Scale, 0, 1)) + 0.5;
        dc.DrawLine(new Pen(Palette.Text, 1.5), new Point(x, 0), new Point(x, h));
    }
}
