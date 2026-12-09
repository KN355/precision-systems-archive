using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Interop;
using ReduktorHesap.ViewModels;

namespace ReduktorHesap;

public partial class MainWindow : Window
{
    private const int ReportIndex = 3;
    public MainViewModel Vm { get; }

    public MainWindow() : this(new MainViewModel()) { }

    public MainWindow(MainViewModel vm)
    {
        Vm = vm;
        InitializeComponent();
        DataContext = vm;
        vm.RequestTab += SelectTab;
        SourceInitialized += (_, _) => UseDarkTitleBar();
        Closed += (_, _) => vm.RequestTab -= SelectTab;
    }

    /// <summary>Sekmeyi adına göre seçer: cizim, aday, sonuc, rapor (İngilizce karşılıkları da kabul edilir).</summary>
    public void SelectTab(string name)
    {
        Tabs.SelectedIndex = name.Trim().ToLowerInvariant() switch
        {
            "cizim" or "drawing" or "gear" or "gears" => 0,
            "aday" or "adaylar" or "candidates" or "search" => 1,
            "sonuc" or "sonuclar" or "results" or "checks" => 2,
            "rapor" or "report" or "pdf" => ReportIndex,
            _ => 0,
        };
    }

    public bool IsReportTab => Tabs.SelectedIndex == ReportIndex;

    private void Tabs_SelectionChanged(object sender, SelectionChangedEventArgs e)
    {
        if (!ReferenceEquals(e.OriginalSource, Tabs)) return;
        Vm.ReportVisible = IsReportTab;
    }

    [DllImport("dwmapi.dll")]
    private static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

    private void UseDarkTitleBar()
    {
        try
        {
            var hwnd = new WindowInteropHelper(this).Handle;
            int on = 1;
            DwmSetWindowAttribute(hwnd, 20, ref on, sizeof(int));
        }
        catch (DllNotFoundException) { }
        catch (EntryPointNotFoundException) { }
    }
}
