using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using ModbusSahaPaneli.Core;
using ModbusSahaPaneli.Infrastructure;
using ModbusSahaPaneli.ViewModels;

namespace ModbusSahaPaneli;

public partial class App : Application
{
    protected override void OnStartup(StartupEventArgs e)
    {
        base.OnStartup(e);
        string? shot = null, tab = null;
        bool english = false;
        var a = e.Args;
        for (int i = 0; i < a.Length; i++)
        {
            switch (a[i].ToLowerInvariant())
            {
                case "--screenshot" when i + 1 < a.Length: shot = a[++i]; break;
                case "--tab" when i + 1 < a.Length: tab = a[++i]; break;
                case "--lang" when i + 1 < a.Length: english = a[++i].Equals("en", StringComparison.OrdinalIgnoreCase); break;
            }
        }
        if (english) Loc.Instance.SetEnglish(true);

        if (shot == null)
        {
            var w = new MainWindow();
            MainWindow = w;
            w.Show();
            return;
        }
        _ = RunScreenshotAsync(shot, tab ?? "canli");
    }

    /// <summary>Örnek veriyle 1600×1000 ekran görüntüsü alır ve çıkar.</summary>
    private async Task RunScreenshotAsync(string path, string tab)
    {
        int code = 0;
        MainWindow? w = null;
        try
        {
            var vm = new MainViewModel();
            // Geçmiş: simülatörü 120 sn ileri sar, trendi ve alarmları doldur
            var sim = new NodeSimulator();
            var now = DateTime.Now;
            const int steps = 480;
            var regs = new ushort[NodeMap.InputCount];
            for (int i = 0; i < steps; i++)
            {
                sim.Step(0.25);
                for (int k = 0; k < regs.Length; k++) regs[k] = sim.Core.GetInput((ushort)k);
                vm.ProcessReading(NodeReading.Decode(now.AddSeconds(-(steps - i) * 0.25), regs), false);
            }
            vm.StartSimulator(sim);

            w = new MainWindow(vm)
            {
                WindowStyle = WindowStyle.None,
                ResizeMode = ResizeMode.NoResize,
                ShowActivated = false,
                ShowInTaskbar = false,
                WindowStartupLocation = WindowStartupLocation.Manual,
                Left = -20000,
                Top = -20000,
                Width = 1600,
                Height = 1000,
            };
            MainWindow = w;
            w.Show();
            w.SelectTab(tab);

            await vm.ConnectAsync();
            await Task.Delay(3000);

            string t = tab.ToLowerInvariant();
            if (t is "register" or "registers" or "regs")
            {
                vm.SelectedRegister = vm.Registers.FirstOrDefault(r => r.Reference == 40004) ?? vm.Registers.FirstOrDefault(r => r.Writable);
                await Task.Delay(300);
                vm.WriteValueText = "25";
                vm.ManualStartText = "30001";
                vm.ManualCountText = "8";
                vm.ManualReadCommand.Execute(null);
                await Task.Delay(600);
            }
            if (t is "olcek" or "scaling" or "csv")
            {
                vm.UseCsvPath(Path.Combine(Path.GetTempPath(), "ModbusSahaPaneli", $"olcum-{DateTime.Now:yyyyMMdd-HHmmss}.csv"));
                vm.ToggleRecordCommand.Execute(null);
                await Task.Delay(2500);
            }

            w.UpdateLayout();
            var root = (FrameworkElement)w.Content;
            root.Measure(new Size(1600, 1000));
            root.Arrange(new Rect(0, 0, 1600, 1000));
            root.UpdateLayout();
            await Dispatcher.InvokeAsync(() => { }, System.Windows.Threading.DispatcherPriority.ApplicationIdle);

            var rtb = new RenderTargetBitmap(1600, 1000, 96, 96, PixelFormats.Pbgra32);
            var dv = new DrawingVisual();
            using (var dc = dv.RenderOpen())
            {
                dc.DrawRectangle(Palette.Bg, null, new Rect(0, 0, 1600, 1000));
                dc.DrawRectangle(new VisualBrush(root), null, new Rect(0, 0, 1600, 1000));
            }
            rtb.Render(dv);
            var enc = new PngBitmapEncoder();
            enc.Frames.Add(BitmapFrame.Create(rtb));
            var full = Path.GetFullPath(path);
            Directory.CreateDirectory(Path.GetDirectoryName(full)!);
            using (var fs = File.Create(full)) enc.Save(fs);

            if (vm.IsRecording) vm.ToggleRecordCommand.Execute(null);
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine(ex);
            File.WriteAllText(Path.ChangeExtension(Path.GetFullPath(path), ".hata.txt"), ex.ToString());
            code = 1;
        }
        finally
        {
            w?.Close();
            Shutdown(code);
        }
    }
}
