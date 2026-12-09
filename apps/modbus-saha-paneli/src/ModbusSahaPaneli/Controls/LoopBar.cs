using System.Globalization;
using System.Windows;
using System.Windows.Media;
using ModbusSahaPaneli.Core;
using ModbusSahaPaneli.Infrastructure;
using ModbusSahaPaneli.ViewModels;

namespace ModbusSahaPaneli.Controls;

/// <summary>0–24 mA yatay döngü çubuğu: NAMUR NE43 bölgeleri, 4/12/20 mA işaretleri ve anlık değer imleci.</summary>
public sealed class LoopBar : FrameworkElement
{
    public static readonly DependencyProperty ValueProperty = DependencyProperty.Register(nameof(Value), typeof(double), typeof(LoopBar),
        new FrameworkPropertyMetadata(double.NaN, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty LevelProperty = DependencyProperty.Register(nameof(Level), typeof(Level), typeof(LoopBar),
        new FrameworkPropertyMetadata(Level.Idle, FrameworkPropertyMetadataOptions.AffectsRender));

    public double Value { get => (double)GetValue(ValueProperty); set => SetValue(ValueProperty, value); }
    public Level Level { get => (Level)GetValue(LevelProperty); set => SetValue(LevelProperty, value); }

    private const double Max = 24;

    protected override Size MeasureOverride(Size availableSize) => new(0, 30);

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth;
        if (w < 40) return;
        double dpi = VisualTreeHelper.GetDpi(this).PixelsPerDip;
        const double barTop = 4, barH = 8;
        double X(double ma) => Math.Clamp(ma, 0, Max) / Max * w;

        dc.DrawRoundedRectangle(Palette.S2, null, new Rect(0, barTop, w, barH), 4, 4);
        // Bölgeler
        dc.DrawRectangle(Palette.ErrSoft, null, new Rect(0, barTop, X(LoopScaling.OpenLoopMa), barH));
        dc.DrawRectangle(Palette.WarnSoft, null, new Rect(X(LoopScaling.OpenLoopMa), barTop, X(LoopScaling.UnderRangeMa) - X(LoopScaling.OpenLoopMa), barH));
        dc.DrawRectangle(Palette.WarnSoft, null, new Rect(X(LoopScaling.OverRangeMa), barTop, X(LoopScaling.OvercurrentMa) - X(LoopScaling.OverRangeMa), barH));
        dc.DrawRectangle(Palette.ErrSoft, null, new Rect(X(LoopScaling.OvercurrentMa), barTop, w - X(LoopScaling.OvercurrentMa), barH));

        double v = Value;
        if (!double.IsNaN(v))
        {
            var fill = Level is Level.Err or Level.Warn ? Palette.Fore(Level) : Palette.Accent;
            double x0 = X(4), x1 = X(v);
            if (x1 > x0)
                dc.DrawRoundedRectangle(fill, null, new Rect(x0, barTop, x1 - x0, barH), 3, 3);
            dc.DrawRoundedRectangle(Palette.Text, null, new Rect(Math.Clamp(x1 - 1.5, 0, w - 3), barTop - 3, 3, barH + 6), 1.5, 1.5);
        }

        foreach (var ma in new[] { 4.0, 12, 20 })
        {
            double x = Math.Round(X(ma)) + 0.5;
            dc.DrawLine(new Pen(Palette.BorderStrong, 1), new Point(x, barTop + barH + 1), new Point(x, barTop + barH + 4));
            var ft = new FormattedText(ma.ToString("0", CultureInfo.InvariantCulture), CultureInfo.InvariantCulture, FlowDirection.LeftToRight,
                new Typeface(Palette.Mono, FontStyles.Normal, FontWeights.Normal, FontStretches.Normal), 10, Palette.Dim, dpi);
            dc.DrawText(ft, new Point(x - ft.Width / 2, barTop + barH + 4));
        }
    }
}

/// <summary>Basit doluluk çubuğu (0..1).</summary>
public sealed class FractionBar : FrameworkElement
{
    public static readonly DependencyProperty FractionProperty = DependencyProperty.Register(nameof(Fraction), typeof(double), typeof(FractionBar),
        new FrameworkPropertyMetadata(0.0, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty LevelProperty = DependencyProperty.Register(nameof(Level), typeof(Level), typeof(FractionBar),
        new FrameworkPropertyMetadata(Level.Idle, FrameworkPropertyMetadataOptions.AffectsRender));
    /// <summary>İsteğe bağlı izin bandı (0..1), ör. besleme için 20–28 V.</summary>
    public static readonly DependencyProperty BandStartProperty = DependencyProperty.Register(nameof(BandStart), typeof(double), typeof(FractionBar),
        new FrameworkPropertyMetadata(double.NaN, FrameworkPropertyMetadataOptions.AffectsRender));
    public static readonly DependencyProperty BandEndProperty = DependencyProperty.Register(nameof(BandEnd), typeof(double), typeof(FractionBar),
        new FrameworkPropertyMetadata(double.NaN, FrameworkPropertyMetadataOptions.AffectsRender));

    public double Fraction { get => (double)GetValue(FractionProperty); set => SetValue(FractionProperty, value); }
    public Level Level { get => (Level)GetValue(LevelProperty); set => SetValue(LevelProperty, value); }
    public double BandStart { get => (double)GetValue(BandStartProperty); set => SetValue(BandStartProperty, value); }
    public double BandEnd { get => (double)GetValue(BandEndProperty); set => SetValue(BandEndProperty, value); }

    protected override Size MeasureOverride(Size availableSize) => new(0, 16);

    protected override void OnRender(DrawingContext dc)
    {
        double w = ActualWidth;
        if (w < 10) return;
        const double top = 4, h = 8;
        dc.DrawRoundedRectangle(Palette.S2, null, new Rect(0, top, w, h), 4, 4);
        if (!double.IsNaN(BandStart) && !double.IsNaN(BandEnd))
            dc.DrawRectangle(Palette.OkSoft, null, new Rect(BandStart * w, top, (BandEnd - BandStart) * w, h));
        if (Level == Level.Idle) return;
        var fill = Level is Level.Err or Level.Warn ? Palette.Fore(Level) : Palette.Accent;
        double fw = Math.Clamp(Fraction, 0, 1) * w;
        if (fw > 1) dc.DrawRoundedRectangle(fill, null, new Rect(0, top, fw, h), 4, 4);
        dc.DrawRoundedRectangle(Palette.Text, null, new Rect(Math.Clamp(fw - 1.5, 0, w - 3), top - 3, 3, h + 6), 1.5, 1.5);
    }
}
