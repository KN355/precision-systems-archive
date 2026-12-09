using System.Globalization;
using System.Windows;
using System.Windows.Media;
using ModbusSahaPaneli.Core;
using ModbusSahaPaneli.Infrastructure;
using ModbusSahaPaneli.ViewModels;

namespace ModbusSahaPaneli.Controls;

/// <summary>
/// İki kanalın mA trendini çizer: 0–24 mA ekseni, 4–20 mA ölçüm bandı, 3,6 / 21 mA alarm eşikleri (kesikli kırmızı).
/// Örnekler arasında 3 sn'den uzun boşluk varsa çizgi kesilir.
/// </summary>
public sealed class TrendChart : FrameworkElement
{
    public static readonly DependencyProperty DataProperty = DependencyProperty.Register(nameof(Data), typeof(TrendData), typeof(TrendChart),
        new FrameworkPropertyMetadata(null, FrameworkPropertyMetadataOptions.AffectsRender, OnDataChanged));
    public static readonly DependencyProperty WindowSecondsProperty = DependencyProperty.Register(nameof(WindowSeconds), typeof(int), typeof(TrendChart),
        new FrameworkPropertyMetadata(120, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty Label1Property = DependencyProperty.Register(nameof(Label1), typeof(string), typeof(TrendChart),
        new FrameworkPropertyMetadata("", FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty Label2Property = DependencyProperty.Register(nameof(Label2), typeof(string), typeof(TrendChart),
        new FrameworkPropertyMetadata("", FrameworkPropertyMetadataOptions.AffectsRender));

    public TrendData? Data { get => (TrendData?)GetValue(DataProperty); set => SetValue(DataProperty, value); }
    public int WindowSeconds { get => (int)GetValue(WindowSecondsProperty); set => SetValue(WindowSecondsProperty, value); }
    public string Label1 { get => (string)GetValue(Label1Property); set => SetValue(Label1Property, value); }
    public string Label2 { get => (string)GetValue(Label2Property); set => SetValue(Label2Property, value); }

    private static readonly Pen GridPen = Frozen(new Pen(Palette.Border, 1));
    private static readonly Pen AxisPen = Frozen(new Pen(Palette.BorderStrong, 1));
    private static readonly Pen AlarmPen = Frozen(new Pen(new SolidColorBrush(Color.FromArgb(0xC0, 0xF8, 0x51, 0x49)), 1.2) { DashStyle = new DashStyle([5, 4], 0) });
    private static readonly Pen Ch1Pen = Frozen(new Pen(Palette.Accent, 2) { LineJoin = PenLineJoin.Round });
    private static readonly Pen Ch2Pen = Frozen(new Pen(Palette.Series2, 2) { LineJoin = PenLineJoin.Round });
    private static readonly Brush BandBrush = Frozen(new SolidColorBrush(Color.FromArgb(0x0C, 0xF5, 0xF5, 0xF5)));

    private static T Frozen<T>(T f) where T : Freezable { f.Freeze(); return f; }

    private bool _pending;

    private static void OnDataChanged(DependencyObject d, DependencyPropertyChangedEventArgs e)
    {
        var c = (TrendChart)d;
        if (e.OldValue is TrendData o) o.Changed -= c.OnSamples;
        if (e.NewValue is TrendData n) n.Changed += c.OnSamples;
    }

    // Birden çok örnek aynı karede gelirse tek çizim yapılır
    private void OnSamples()
    {
        if (_pending) return;
        _pending = true;
        Dispatcher.BeginInvoke(() => { _pending = false; InvalidateVisual(); }, System.Windows.Threading.DispatcherPriority.Render);
    }

    private const double MaxMa = 24;

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth, h = ActualHeight;
        if (w < 80 || h < 60) return;
        double dpi = VisualTreeHelper.GetDpi(this).PixelsPerDip;
        const double left = 44, right = 12, top = 10, bottom = 26;
        var plot = new Rect(left, top, Math.Max(10, w - left - right), Math.Max(10, h - top - bottom));
        dc.DrawRectangle(Brushes.Transparent, null, new Rect(0, 0, w, h));

        double Y(double ma) => plot.Bottom - Math.Clamp(ma, 0, MaxMa) / MaxMa * plot.Height;

        // 4–20 mA ölçüm bandı
        dc.DrawRectangle(BandBrush, null, new Rect(plot.Left, Y(20), plot.Width, Y(4) - Y(20)));

        var culture = Loc.Instance.Culture;
        foreach (var ma in new[] { 0.0, 4, 8, 12, 16, 20, 24 })
        {
            double y = Math.Round(Y(ma)) + 0.5;
            dc.DrawLine(ma == 0 ? AxisPen : GridPen, new Point(plot.Left, y), new Point(plot.Right, y));
            var ft = Text(ma.ToString("0", culture), 11, Palette.Dim, dpi);
            dc.DrawText(ft, new Point(left - 8 - ft.Width, y - ft.Height / 2));
        }
        foreach (var ma in new[] { LoopScaling.OpenLoopMa, LoopScaling.OvercurrentMa })
        {
            double y = Math.Round(Y(ma)) + 0.5;
            dc.DrawLine(AlarmPen, new Point(plot.Left, y), new Point(plot.Right, y));
            var ft = Text(ma.ToString("0.0", culture), 10, Palette.Err, dpi);
            dc.DrawText(ft, new Point(plot.Right - ft.Width - 2, y - ft.Height - 1));
        }

        var data = Data;
        int win = Math.Max(10, WindowSeconds);
        DateTime end = data != null && data.Samples.Count > 0 ? data.Samples[^1].Time : DateTime.Now;
        DateTime start = end.AddSeconds(-win);
        double X(DateTime t) => plot.Left + (t - start).TotalSeconds / win * plot.Width;

        // Zaman ekseni: 5 bölme
        int step = win switch { <= 60 => 10, <= 120 => 20, _ => 120 };
        for (int s = 0; s <= win; s += step)
        {
            double x = Math.Round(plot.Right - s / (double)win * plot.Width) + 0.5;
            if (s > 0) dc.DrawLine(GridPen, new Point(x, plot.Top), new Point(x, plot.Bottom));
            string label = s == 0 ? (Loc.Instance.IsEnglish ? "now" : "şimdi") : win > 120 ? $"−{s / 60} min" : $"−{s} s";
            if (!Loc.Instance.IsEnglish && win > 120 && s > 0) label = $"−{s / 60} dk";
            if (!Loc.Instance.IsEnglish && win <= 120 && s > 0) label = $"−{s} sn";
            var ft = Text(label, 11, Palette.Dim, dpi);
            double tx = Math.Clamp(x - ft.Width / 2, plot.Left, w - ft.Width - 2);
            dc.DrawText(ft, new Point(tx, plot.Bottom + 7));
        }

        if (data != null && data.Samples.Count > 1)
        {
            dc.PushClip(new RectangleGeometry(new Rect(plot.Left, plot.Top - 2, plot.Width, plot.Height + 4)));
            DrawSeries(dc, data.Samples, start, X, Y, s => s.Ch1, Ch1Pen);
            DrawSeries(dc, data.Samples, start, X, Y, s => s.Ch2, Ch2Pen);
            dc.Pop();

            // Son değer noktaları
            var last = data.Samples[^1];
            dc.DrawEllipse(Palette.Accent, null, new Point(X(last.Time), Y(last.Ch1)), 3.5, 3.5);
            dc.DrawEllipse(Palette.Series2, null, new Point(X(last.Time), Y(last.Ch2)), 3.5, 3.5);
        }

        // Gösterge
        double lx = plot.Left + 10, ly = plot.Top + 6;
        foreach (var (label, brush) in new[] { (Label1, (Brush)Palette.Accent), (Label2, Palette.Series2) })
        {
            if (string.IsNullOrEmpty(label)) continue;
            var ft = Text(label, 11.5, Palette.Text2, dpi, Palette.Ui);
            var box = new Rect(lx - 6, ly - 3, ft.Width + 28, ft.Height + 6);
            dc.DrawRoundedRectangle(new SolidColorBrush(Color.FromArgb(0xE6, 0x14, 0x14, 0x14)), null, box, 5, 5);
            dc.DrawRoundedRectangle(brush, null, new Rect(lx, ly + ft.Height / 2 - 1.5, 12, 3), 1.5, 1.5);
            dc.DrawText(ft, new Point(lx + 18, ly));
            lx += box.Width + 8;
        }
    }

    private static void DrawSeries(DrawingContext dc, IReadOnlyList<TrendData.Sample> samples, DateTime start,
        Func<DateTime, double> x, Func<double, double> y, Func<TrendData.Sample, float> sel, Pen pen)
    {
        // Görünür aralığın ilk örneğini ikili aramayla bul
        int lo = 0, hi = samples.Count - 1;
        while (lo < hi)
        {
            int mid = (lo + hi) / 2;
            if (samples[mid].Time < start) lo = mid + 1; else hi = mid;
        }
        int first = Math.Max(0, lo - 1);
        var geo = new StreamGeometry();
        using (var ctx = geo.Open())
        {
            bool open = false;
            DateTime prev = default;
            for (int i = first; i < samples.Count; i++)
            {
                var s = samples[i];
                var p = new Point(x(s.Time), y(sel(s)));
                if (!open || (s.Time - prev).TotalSeconds > 3)
                {
                    ctx.BeginFigure(p, false, false);
                    open = true;
                }
                else ctx.LineTo(p, true, true);
                prev = s.Time;
            }
        }
        geo.Freeze();
        dc.DrawGeometry(null, pen, geo);
    }

    private static FormattedText Text(string s, double size, Brush brush, double dpi, FontFamily? family = null)
        => new(s, CultureInfo.InvariantCulture, FlowDirection.LeftToRight, new Typeface(family ?? Palette.Mono, FontStyles.Normal, FontWeights.Normal, FontStretches.Normal), size, brush, dpi);
}
