using System.Globalization;
using System.Windows;
using System.Windows.Data;
using System.Windows.Media;
using ModbusSahaPaneli.ViewModels;

namespace ModbusSahaPaneli.Infrastructure;

/// <summary>Seviye → yazı/çizgi rengi.</summary>
public sealed class LevelBrushConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture) => Palette.Fore(value as Level? ?? Level.Idle);
    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => Binding.DoNothing;
}

/// <summary>Seviye → yumuşak zemin rengi (çip arka planı).</summary>
public sealed class LevelSoftBrushConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture) => Palette.Soft(value as Level? ?? Level.Idle);
    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => Binding.DoNothing;
}

public sealed class BoolToVisibilityConverter : IValueConverter
{
    public bool Invert { get; set; }
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture)
        => (value is true) ^ Invert ? Visibility.Visible : Visibility.Collapsed;
    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => Binding.DoNothing;
}

public sealed class InverseBoolConverter : IValueConverter
{
    public object Convert(object value, Type targetType, object parameter, CultureInfo culture) => value is not true;
    public object ConvertBack(object value, Type targetType, object parameter, CultureInfo culture) => value is not true;
}

/// <summary>Uygulamanın sabit renkleri (tema sözlüğüyle aynı değerler).</summary>
public static class Palette
{
    private static SolidColorBrush B(uint argb)
    {
        var b = new SolidColorBrush(Color.FromArgb((byte)(argb >> 24), (byte)(argb >> 16), (byte)(argb >> 8), (byte)argb));
        b.Freeze();
        return b;
    }

    public static readonly SolidColorBrush Bg = B(0xFF0A0A0A);
    public static readonly SolidColorBrush S0 = B(0xFF0F0F0F);
    public static readonly SolidColorBrush S1 = B(0xFF141414);
    public static readonly SolidColorBrush S2 = B(0xFF1C1C1C);
    public static readonly SolidColorBrush Border = B(0xFF262626);
    public static readonly SolidColorBrush BorderStrong = B(0xFF3A3A3A);
    public static readonly SolidColorBrush Text = B(0xFFF5F5F5);
    public static readonly SolidColorBrush Text2 = B(0xFF9A9A9A);
    public static readonly SolidColorBrush Dim = B(0xFF6B6B6B);
    public static readonly SolidColorBrush Accent = B(0xFFC6F135);
    public static readonly SolidColorBrush AccentSoft = B(0x26C6F135);
    public static readonly SolidColorBrush Ok = B(0xFF3FB950);
    public static readonly SolidColorBrush OkSoft = B(0x1F3FB950);
    public static readonly SolidColorBrush Warn = B(0xFFD29922);
    public static readonly SolidColorBrush WarnSoft = B(0x24D29922);
    public static readonly SolidColorBrush Err = B(0xFFF85149);
    public static readonly SolidColorBrush ErrSoft = B(0x26F85149);
    /// <summary>Kanal 2 çizgisi (kanal 1 yeşil-sarı vurgu rengini kullanır).</summary>
    public static readonly SolidColorBrush Series2 = B(0xFF6CC4F0);

    public static SolidColorBrush Fore(Level l) => l switch
    {
        Level.Ok => Ok,
        Level.Warn => Warn,
        Level.Err => Err,
        Level.Info => Text2,
        _ => Dim
    };

    public static SolidColorBrush Soft(Level l) => l switch
    {
        Level.Ok => OkSoft,
        Level.Warn => WarnSoft,
        Level.Err => ErrSoft,
        _ => S2
    };

    public static readonly FontFamily Mono = new("Cascadia Mono, Consolas");
    public static readonly FontFamily Ui = new("Segoe UI Variable Text, Segoe UI");
}
