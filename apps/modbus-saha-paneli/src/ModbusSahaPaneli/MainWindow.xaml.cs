using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;
using System.Windows.Threading;
using ModbusSahaPaneli.ViewModels;

namespace ModbusSahaPaneli;

public partial class MainWindow : Window
{
    public MainViewModel Vm { get; }
    private readonly DispatcherTimer _tick;

    public MainWindow() : this(new MainViewModel()) { }

    public MainWindow(MainViewModel vm)
    {
        Vm = vm;
        InitializeComponent();
        DataContext = vm;
        _tick = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1) };
        _tick.Tick += (_, _) => Vm.Tick();
        _tick.Start();
        SourceInitialized += (_, _) => UseDarkTitleBar();
        Closed += (_, _) => { _tick.Stop(); Vm.Dispose(); };
    }

    /// <summary>Sekmeyi adına göre seçer: canli, register, alarm, olcek (İngilizce karşılıkları da kabul edilir).</summary>
    public void SelectTab(string name)
    {
        int index = name.Trim().ToLowerInvariant() switch
        {
            "canli" or "dashboard" or "live" => 0,
            "register" or "registers" or "regs" => 1,
            "alarm" or "alarms" => 2,
            "olcek" or "scaling" or "csv" => 3,
            _ => 0
        };
        Tabs.SelectedIndex = index;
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
