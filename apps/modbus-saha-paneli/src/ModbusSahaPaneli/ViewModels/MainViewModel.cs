using System.Collections.ObjectModel;
using System.Diagnostics;
using System.IO;
using System.IO.Ports;
using System.Net.Sockets;
using System.Windows.Input;
using System.Windows.Threading;
using ModbusSahaPaneli.Core;
using ModbusSahaPaneli.Infrastructure;

namespace ModbusSahaPaneli.ViewModels;

public sealed class MainViewModel : Observable, IDisposable
{
    private static Loc L => Loc.Instance;
    private readonly Dispatcher _ui = Dispatcher.CurrentDispatcher;

    public MainViewModel()
    {
        Ch1 = new ChannelViewModel(1, "ch1_tag", "bar", 0, 16);
        Ch2 = new ChannelViewModel(2, "ch2_tag", "°C", -50, 150);
        Ch1.SetScale(0, 16, true);
        Ch2.SetScale(-50, 150, true);
        Bits = [new BitChip(0, "bit0"), new BitChip(1, "bit1"), new BitChip(2, "bit2"), new BitChip(3, "bit3")];

        Registers =
        [
            new RegisterRow(30001, "reg_ch1", "float32", false, "mA", NodeMap.Ch1Ma, 2),
            new RegisterRow(30003, "reg_ch2", "float32", false, "mA", NodeMap.Ch2Ma, 2),
            new RegisterRow(30005, "reg_temp", "float32", false, "°C", NodeMap.BoardTemp, 2),
            new RegisterRow(30007, "reg_supply", "uint16", false, "V", NodeMap.SupplyX100, 1),
            new RegisterRow(30008, "reg_status", "bits", false, "", NodeMap.Status, 1),
            new RegisterRow(40001, "reg_addr", "uint16", true, "", NodeMap.SlaveAddress, 1),
            new RegisterRow(40002, "reg_baud", "uint16", true, "baud", NodeMap.BaudIndex, 1),
            new RegisterRow(40003, "reg_ch1min", "int16", true, "bar", NodeMap.Ch1ScaleMin, 1),
            new RegisterRow(40004, "reg_ch1max", "int16", true, "bar", NodeMap.Ch1ScaleMax, 1),
            new RegisterRow(40005, "reg_ch2min", "int16", true, "°C", NodeMap.Ch2ScaleMin, 1),
            new RegisterRow(40006, "reg_ch2max", "int16", true, "°C", NodeMap.Ch2ScaleMax, 1),
            new RegisterRow(40010, "reg_interval", "uint16", true, "ms", NodeMap.SampleInterval, 1),
        ];

        RefreshPorts();
        ConnectCommand = new RelayCommand(() => _ = ToggleConnectionAsync(), () => !IsBusy);
        RefreshPortsCommand = new RelayCommand(RefreshPorts);
        WriteCommand = new RelayCommand(() => _ = WriteSelectedAsync(), () => IsConnected && SelectedRegister?.Writable == true);
        ManualReadCommand = new RelayCommand(() => _ = ManualReadAsync(), () => IsConnected);
        WriteScaleCommand = new RelayCommand(() => _ = WriteScaleAsync(), () => IsConnected);
        ClearAlarmsCommand = new RelayCommand(ClearAlarms);
        ToggleRecordCommand = new RelayCommand(ToggleRecording);
        BrowseCsvCommand = new RelayCommand(BrowseCsv, () => !IsRecording);
        ClearFramesCommand = new RelayCommand(() => Frames.Clear());

        CsvPath = DefaultCsvPath();
        L.LanguageChanged += OnLanguageChanged;
    }

    // ===================== Bağlantı ayarları =====================
    private bool _isTcp = true;
    public bool IsTcp { get => _isTcp; set { if (Set(ref _isTcp, value)) Raise(nameof(IsRtu)); } }
    public bool IsRtu { get => !_isTcp; set => IsTcp = !value; }
    private string _host = "127.0.0.1";
    public string Host { get => _host; set => Set(ref _host, value); }
    private string _portText = NodeSimulator.DefaultPort.ToString();
    public string PortText { get => _portText; set => Set(ref _portText, value); }

    public ObservableCollection<string> ComPorts { get; } = new();
    private string? _selectedCom;
    public string? SelectedCom { get => _selectedCom; set => Set(ref _selectedCom, value); }
    public bool HasComPorts => ComPorts.Count > 0;
    public int[] BaudOptions => NodeMap.BaudRates;
    private int _selectedBaud = 9600;
    public int SelectedBaud { get => _selectedBaud; set => Set(ref _selectedBaud, value); }
    public string[] FramingOptions { get; } = ["8N1", "8E1", "8O1", "8N2"];
    private string _framing = "8N1";
    public string SelectedFraming { get => _framing; set => Set(ref _framing, value); }

    private string _unitText = "1";
    public string UnitText { get => _unitText; set => Set(ref _unitText, value); }
    private bool _cdab;
    public bool WordOrderCdab { get => _cdab; set { if (Set(ref _cdab, value)) Raise(nameof(WordOrderAbcd)); } }
    public bool WordOrderAbcd { get => !_cdab; set => WordOrderCdab = !value; }
    private WordOrder Order => _cdab ? WordOrder.LowWordFirst : WordOrder.HighWordFirst;
    private double _pollMs = 250;
    public double PollMs { get => _pollMs; set { if (Set(ref _pollMs, Math.Round(value / 50) * 50)) Raise(nameof(PollText)); } }
    public string PollText => $"{PollMs:0} ms";
    private string _timeoutText = "1000";
    public string TimeoutText { get => _timeoutText; set => Set(ref _timeoutText, value); }

    public ICommand ConnectCommand { get; }
    public ICommand RefreshPortsCommand { get; }

    private void RefreshPorts()
    {
        var current = SelectedCom;
        ComPorts.Clear();
        try
        {
            foreach (var p in SerialPort.GetPortNames().Distinct().OrderBy(p => p.Length).ThenBy(p => p)) ComPorts.Add(p);
        }
        catch { /* seri port listesi alınamadı */ }
        SelectedCom = current != null && ComPorts.Contains(current) ? current : ComPorts.FirstOrDefault();
        Raise(nameof(HasComPorts));
    }

    // ===================== Benzetici =====================
    private NodeSimulator? _sim;
    private bool _simEnabled;
    public bool SimEnabled
    {
        get => _simEnabled;
        set
        {
            if (_simEnabled == value) return;
            if (value) StartSimulator(); else StopSimulator();
        }
    }
    public StatusLine SimStatus { get; } = new();
    public string SimStateText => _sim?.IsRunning == true ? L.F("sim_on", _sim.ConnectedClients) : L["sim_off"];
    public bool SimRunning => _sim?.IsRunning == true;

    public NodeSimulator? Simulator => _sim;

    public void StartSimulator(NodeSimulator? prepared = null)
    {
        if (_sim?.IsRunning == true) return;
        var sim = prepared ?? new NodeSimulator();
        try
        {
            sim.Start(NodeSimulator.DefaultPort);
        }
        catch (SocketException)
        {
            SimStatus.Show(Level.Err, "sim_port_busy");
            _simEnabled = false;
            Raise(nameof(SimEnabled)); Raise(nameof(SimStateText)); Raise(nameof(SimRunning));
            return;
        }
        _sim = sim;
        _simEnabled = true;
        SimStatus.Clear();
        AddAlarm(Level.Info, "src_sim", "m_sim_start", NodeSimulator.DefaultPort);
        Raise(nameof(SimEnabled)); Raise(nameof(SimStateText)); Raise(nameof(SimRunning));
    }

    private void StopSimulator()
    {
        _sim?.Stop();
        _sim = null;
        _simEnabled = false;
        AddAlarm(Level.Info, "src_sim", "m_sim_stop");
        Raise(nameof(SimEnabled)); Raise(nameof(SimStateText)); Raise(nameof(SimRunning));
    }

    // ===================== Bağlantı durumu =====================
    private IModbusMaster? _master;
    private CancellationTokenSource? _pollCts;
    private bool _isConnected, _isBusy;
    private bool _masterIsTcp;
    private byte _unit = 1;
    public bool IsConnected { get => _isConnected; private set { if (Set(ref _isConnected, value)) { RaiseConnection(); CommandManager.InvalidateRequerySuggested(); } } }
    public bool IsBusy { get => _isBusy; private set { if (Set(ref _isBusy, value)) { RaiseConnection(); CommandManager.InvalidateRequerySuggested(); } } }
    public bool CanEditConnection => !IsConnected && !IsBusy;
    public string ConnectButtonText => IsBusy ? L["connecting"] : IsConnected ? L["disconnect"] : L["connect"];
    public StatusLine ConnectStatus { get; } = new();

    private string? _commError;
    public Level ConnLevel => !IsConnected ? Level.Idle : _commError != null ? Level.Err : Level.Ok;
    public string ConnPillText => !IsConnected ? L["pill_disconnected"]
        : _commError != null ? L.F("pill_commerr", _master?.Description ?? "") : L.F("pill_connected", _master?.Description ?? "");

    private void RaiseConnection()
    {
        Raise(nameof(CanEditConnection)); Raise(nameof(ConnectButtonText)); Raise(nameof(IsConnected));
        Raise(nameof(ConnLevel)); Raise(nameof(ConnPillText));
    }

    private async Task ToggleConnectionAsync()
    {
        if (IsConnected) { Disconnect(); return; }
        await ConnectAsync();
    }

    public async Task<bool> ConnectAsync()
    {
        ConnectStatus.Clear();
        if (!byte.TryParse(UnitText.Trim(), out var unit)) { ConnectStatus.Show(Level.Err, "invalid_conn", L["invalid_unit"]); return false; }
        if (!int.TryParse(TimeoutText.Trim(), out var tmo) || tmo is < 50 or > 10000) { ConnectStatus.Show(Level.Err, "invalid_conn", L["invalid_timeout"]); return false; }

        IModbusMaster master;
        IsBusy = true;
        try
        {
            if (IsTcp)
            {
                if (!int.TryParse(PortText.Trim(), out var port) || port is < 1 or > 65535) { ConnectStatus.Show(Level.Err, "invalid_conn", L["invalid_port"]); return false; }
                var tcp = new ModbusTcpMaster(Host.Trim(), port) { Timeout = TimeSpan.FromMilliseconds(tmo) };
                await tcp.ConnectAsync();
                master = tcp;
            }
            else
            {
                if (string.IsNullOrEmpty(SelectedCom)) { ConnectStatus.Show(Level.Err, "invalid_conn", L["invalid_com"]); return false; }
                var (parity, stop) = SelectedFraming switch
                {
                    "8E1" => (Parity.Even, StopBits.One),
                    "8O1" => (Parity.Odd, StopBits.One),
                    "8N2" => (Parity.None, StopBits.Two),
                    _ => (Parity.None, StopBits.One)
                };
                var tr = new SerialRtuTransport(SelectedCom, SelectedBaud, parity, stop);
                master = new ModbusRtuMaster(tr, $"RTU {SelectedCom} {SelectedBaud} {SelectedFraming}") { Timeout = TimeSpan.FromMilliseconds(tmo) };
            }
        }
        catch (Exception ex) when (ex is SocketException or TimeoutException or IOException or UnauthorizedAccessException or ArgumentException or InvalidOperationException)
        {
            ConnectStatus.Show(Level.Err, "m_connect_fail", ex.Message);
            AddAlarm(Level.Err, "src_comm", "m_connect_fail", ex.Message);
            return false;
        }
        finally { IsBusy = false; }

        _unit = unit;
        _masterIsTcp = IsTcp;
        _master = master;
        _master.FrameTraffic += OnFrame;
        _commError = null;
        ResetStats();
        _forceHolding = true;
        IsConnected = true;
        AddAlarm(Level.Info, "src_comm", "m_connected", master.Description);
        _pollCts = new CancellationTokenSource();
        _ = PollLoopAsync(_pollCts.Token);
        return true;
    }

    public void Disconnect()
    {
        _pollCts?.Cancel();
        _pollCts = null;
        if (_master != null)
        {
            _master.FrameTraffic -= OnFrame;
            _master.Dispose();
            _master = null;
            AddAlarm(Level.Info, "src_comm", "m_disconnected");
        }
        _commError = null;
        _activeComm = false;
        _lastCycleStart = default;
        _cycleMs = 0;
        IsConnected = false;
        RaiseAlarmSummary();
        Raise(nameof(StatusCycleText));
    }

    // ===================== İstatistik =====================
    private long _req, _resp, _timeouts, _exc, _proto;
    private double _lastRtt, _rttSum;
    private long _rttCount;
    public long Requests => _req;
    public long Responses => _resp;
    public long Timeouts => _timeouts;
    public long Exceptions => _exc;
    public long ProtoErrors => _proto;
    public string RttText => _rttCount == 0 ? "— / —" : $"{_lastRtt.ToString("0.0", L.Culture)} / {(_rttSum / _rttCount).ToString("0.0", L.Culture)} ms";
    public string SuccessText => _req == 0 ? "—" : Pct(100.0 * (_resp - _exc) / _req);
    public double SuccessRatio => _req == 0 ? 0 : (double)(_resp - _exc) / _req;

    private static string Pct(double v) => L.IsEnglish ? $"{v.ToString("0.0", L.Culture)} %" : $"%{v.ToString("0.0", L.Culture)}";

    private void ResetStats()
    {
        _req = _resp = _timeouts = _exc = _proto = _rttCount = 0;
        _lastRtt = _rttSum = 0;
        RaiseStats();
    }

    private void RaiseStats()
    {
        Raise(nameof(Requests)); Raise(nameof(Responses)); Raise(nameof(Timeouts)); Raise(nameof(Exceptions));
        Raise(nameof(ProtoErrors)); Raise(nameof(RttText)); Raise(nameof(SuccessText)); Raise(nameof(SuccessRatio));
        Raise(nameof(StatusRttText));
    }

    /// <summary>Tek bir Modbus işlemini sayaçlarla sarar.</summary>
    private async Task<T> Counted<T>(Func<Task<T>> op)
    {
        _req++;
        try
        {
            var r = await op();
            _resp++;
            _lastRtt = _master?.LastRoundTripMs ?? 0;
            _rttSum += _lastRtt;
            _rttCount++;
            return r;
        }
        catch (ModbusException) { _resp++; _exc++; throw; }
        catch (TimeoutException) { _timeouts++; throw; }
        catch (ModbusProtocolException) { _proto++; throw; }
        finally { RaiseStats(); }
    }

    private Task Counted(Func<Task> op) => Counted(async () => { await op(); return true; });

    // ===================== Okuma döngüsü =====================
    private ushort[]? _holding;
    private bool _forceHolding = true;
    private DateTime _lastCycleStart;
    private double _cycleMs;

    private async Task PollLoopAsync(CancellationToken ct)
    {
        int cycle = 0;
        while (!ct.IsCancellationRequested && _master != null)
        {
            var sw = Stopwatch.StartNew();
            var now = DateTime.Now;
            if (_lastCycleStart != default) _cycleMs = (now - _lastCycleStart).TotalMilliseconds;
            _lastCycleStart = now;
            bool readHolding = _forceHolding || cycle % 5 == 0;
            cycle++;
            await PollOnceAsync(readHolding, ct);
            if (ct.IsCancellationRequested) break;
            var delay = (int)(PollMs - sw.ElapsedMilliseconds);
            try { await Task.Delay(Math.Max(5, delay), ct); }
            catch (OperationCanceledException) { break; }
        }
    }

    private async Task PollOnceAsync(bool readHolding, CancellationToken ct)
    {
        var m = _master;
        if (m == null) return;
        try
        {
            var regs = await Counted(() => m.ReadInputAsync(_unit, 0, NodeMap.InputCount, ct));
            if (ct.IsCancellationRequested) return;
            var reading = NodeReading.Decode(DateTime.Now, regs, Order);
            UpdateInputRows(regs);
            ProcessReading(reading, true);

            if (readHolding)
            {
                var h = await Counted(() => m.ReadHoldingAsync(_unit, 0, NodeMap.HoldingCount, ct));
                if (ct.IsCancellationRequested) return;
                ApplyHolding(h);
                _forceHolding = false;
            }
            SetCommOk();
        }
        catch (OperationCanceledException) { }
        catch (ModbusException ex) { SetCommError("m_comm_exc", ex.ExceptionCode, ModbusException.StandardName(ex.ExceptionCode), ex.FunctionCode); }
        catch (TimeoutException ex) { SetCommError("m_comm_timeout", ex.Message); }
        catch (ModbusProtocolException ex) { SetCommError("m_comm_proto", ex.Message); }
        catch (Exception ex) when (ex is IOException or SocketException or ObjectDisposedException or InvalidOperationException)
        {
            SetCommError("m_comm_io", ex.Message);
        }
        Raise(nameof(StatusCycleText));
    }

    private bool _activeComm;

    private void SetCommError(string key, params object?[] args)
    {
        if (_commError == null)
        {
            AddAlarm(Level.Err, "src_comm", key, args);
            _activeComm = true;
            RaiseAlarmSummary();
        }
        _commError = key;
        RaiseConnection();
    }

    private void SetCommOk()
    {
        if (_commError != null)
        {
            _commError = null;
            _activeComm = false;
            AddAlarm(Level.Ok, "src_comm", "m_comm_ok");
            RaiseAlarmSummary();
            RaiseConnection();
        }
    }

    // ===================== Canlı değerler =====================
    public ChannelViewModel Ch1 { get; }
    public ChannelViewModel Ch2 { get; }
    public BitChip[] Bits { get; }
    public TrendData Trend { get; } = new();

    private double _temp = double.NaN, _supply = double.NaN;
    public string TempText => double.IsNaN(_temp) ? "—" : _temp.ToString("0.0", L.Culture);
    public string SupplyText => double.IsNaN(_supply) ? "—" : _supply.ToString("0.00", L.Culture);
    public Level TempLevel => double.IsNaN(_temp) ? Level.Idle : _tempHigh ? Level.Warn : Level.Ok;
    public Level SupplyLevel => double.IsNaN(_supply) ? Level.Idle : _supply is < 20 or > 28 ? Level.Err : Level.Ok;
    public string TempStateText => double.IsNaN(_temp) ? L["state_nodata"] : _tempHigh ? L["state_warn"] : L["state_normal"];
    public string SupplyStateText => double.IsNaN(_supply) ? L["state_nodata"] : SupplyLevel == Level.Err ? L["state_warn"] : L["state_normal"];
    /// <summary>Sıcaklık göstergesi için 0..1 (0–100 °C).</summary>
    public double TempFraction => double.IsNaN(_temp) ? 0 : Math.Clamp(_temp / 100.0, 0, 1);
    /// <summary>Besleme göstergesi için 0..1 (16–32 V).</summary>
    public double SupplyFraction => double.IsNaN(_supply) ? 0 : Math.Clamp((_supply - 16) / 16.0, 0, 1);
    private ushort _statusRaw;
    public string StatusHex => $"0x{_statusRaw:X4}";

    private DateTime? _lastRead;
    public string StatusLastReadText => _lastRead == null ? L["sb_never"] : L.F("sb_lastread", _lastRead.Value.ToString("HH:mm:ss.fff"));
    public string StatusCycleText => _cycleMs <= 0 ? "" : L.F("sb_cycle", _cycleMs.ToString("0", L.Culture));
    public string StatusRttText => _rttCount == 0 ? "" : $"RTT {_lastRtt.ToString("0.0", L.Culture)} ms";

    // Alarm durum makinesi
    private readonly LoopState[] _chState = [LoopState.Normal, LoopState.Normal];
    private readonly LoopState[] _chPending = [LoopState.Normal, LoopState.Normal];
    private readonly int[] _chPendingCount = [0, 0];
    private bool _tempHigh, _supplyBad, _rs485;

    /// <summary>Bir okuma setini işler: kutucuklar, trend, alarmlar, CSV.</summary>
    public void ProcessReading(NodeReading r, bool live)
    {
        Ch1.Update(r.Ch1Ma);
        Ch2.Update(r.Ch2Ma);
        _temp = r.BoardTempC;
        _supply = r.SupplyV;
        _statusRaw = (ushort)r.Status;
        for (int i = 0; i < Bits.Length; i++) Bits[i].On = ((ushort)r.Status & (1 << i)) != 0;
        Trend.Add(r.Time, r.Ch1Ma, r.Ch2Ma);
        _lastRead = r.Time;

        EvaluateChannel(0, r.Ch1Ma, r.Time);
        EvaluateChannel(1, r.Ch2Ma, r.Time);

        bool tempHigh = _tempHigh ? r.BoardTempC > 68 : r.BoardTempC > 70; // 2 °C histerezis
        if (tempHigh != _tempHigh)
        {
            _tempHigh = tempHigh;
            AddAlarmAt(r.Time, tempHigh ? Level.Warn : Level.Ok, "src_board", tempHigh ? "m_temp_hi" : "m_temp_ok", [(double)r.BoardTempC]);
        }
        bool supplyBad = r.SupplyV is < 20 or > 28;
        if (supplyBad != _supplyBad)
        {
            _supplyBad = supplyBad;
            AddAlarmAt(r.Time, supplyBad ? Level.Err : Level.Ok, "src_board", supplyBad ? "m_supply_bad" : "m_supply_ok", [r.SupplyV]);
        }
        bool rs = r.Status.HasFlag(NodeStatus.Rs485Fault);
        if (rs != _rs485)
        {
            _rs485 = rs;
            AddAlarmAt(r.Time, rs ? Level.Err : Level.Ok, "src_node", rs ? "m_rs485" : "m_rs485_clear", []);
        }

        if (live && _recorder != null)
        {
            try
            {
                _recorder.Append(r, Ch1.Eng, Ch2.Eng);
                LastCsvRow = CsvRecorder.FormatRow(r, Ch1.Eng, Ch2.Eng);
                RaiseRecording();
            }
            catch (IOException ex)
            {
                AddAlarm(Level.Err, "src_csv", "m_csv_fail", ex.Message);
                StopRecording();
            }
        }

        Raise(nameof(TempText)); Raise(nameof(SupplyText)); Raise(nameof(TempLevel)); Raise(nameof(SupplyLevel));
        Raise(nameof(TempStateText)); Raise(nameof(SupplyStateText)); Raise(nameof(TempFraction)); Raise(nameof(SupplyFraction));
        Raise(nameof(StatusHex)); Raise(nameof(StatusLastReadText));
        RaiseAlarmSummary();
    }

    /// <summary>Kanal durumunu iki ardışık örnekle doğrulayıp (titreşimsiz) kayda geçirir.</summary>
    private void EvaluateChannel(int i, double mA, DateTime t)
    {
        var s = LoopScaling.Classify(mA);
        if (s == _chState[i]) { _chPendingCount[i] = 0; return; }
        if (s != _chPending[i] || _chPendingCount[i] == 0) { _chPending[i] = s; _chPendingCount[i] = 1; return; }
        if (++_chPendingCount[i] < 2) return;
        _chState[i] = s;
        _chPendingCount[i] = 0;
        string src = i == 0 ? "src_ch1" : "src_ch2";
        var (level, key) = s switch
        {
            LoopState.OpenLoop => (Level.Err, "m_open"),
            LoopState.Overcurrent => (Level.Err, "m_overcurrent"),
            LoopState.UnderRange => (Level.Warn, "m_under"),
            LoopState.OverRange => (Level.Warn, "m_over"),
            _ => (Level.Ok, "m_normal")
        };
        AddAlarmAt(t, level, src, key, [mA]);
    }

    // ===================== Trend =====================
    private int _trendWindow = 120;
    public int TrendWindowSec
    {
        get => _trendWindow;
        set { if (Set(ref _trendWindow, value)) { Raise(nameof(Win1)); Raise(nameof(Win2)); Raise(nameof(Win10)); } }
    }
    public bool Win1 { get => _trendWindow == 60; set { if (value) TrendWindowSec = 60; } }
    public bool Win2 { get => _trendWindow == 120; set { if (value) TrendWindowSec = 120; } }
    public bool Win10 { get => _trendWindow == 600; set { if (value) TrendWindowSec = 600; } }

    // ===================== Register tablosu =====================
    public ObservableCollection<RegisterRow> Registers { get; }
    private RegisterRow? _selected;
    public RegisterRow? SelectedRegister
    {
        get => _selected;
        set
        {
            if (!Set(ref _selected, value)) return;
            WriteResult.Clear();
            if (value?.Writable == true && _holding != null)
                WriteValueText = HoldingDisplay(value.Offset, _holding[value.Offset]);
            RaiseWritePanel();
            CommandManager.InvalidateRequerySuggested();
        }
    }
    private string _writeValue = "";
    public string WriteValueText { get => _writeValue; set => Set(ref _writeValue, value); }
    private bool _skipValidation;
    public bool SkipValidation { get => _skipValidation; set => Set(ref _skipValidation, value); }
    public StatusLine WriteResult { get; } = new();
    public ICommand WriteCommand { get; }

    public bool HasWritableSelection => SelectedRegister?.Writable == true;
    public bool HasSelection => SelectedRegister != null;
    public string WriteHintText => SelectedRegister == null ? L["write_hint"] : SelectedRegister.Writable ? "" : L["write_readonly"];
    public string SelectedTitle => SelectedRegister == null ? "—" : $"{SelectedRegister.Address} · {SelectedRegister.Name}";
    public string SelectedCurrentText => SelectedRegister?.Value ?? "—";
    public string SelectedAllowedText => SelectedRegister switch
    {
        null or { Writable: false } => "",
        { Offset: NodeMap.SlaveAddress } => L["allow_addr"],
        { Offset: NodeMap.BaudIndex } => L["allow_baud"],
        { Offset: NodeMap.SampleInterval } => L["allow_interval"],
        _ => L["allow_scale"]
    };

    private void RaiseWritePanel()
    {
        Raise(nameof(HasWritableSelection)); Raise(nameof(HasSelection)); Raise(nameof(WriteHintText)); Raise(nameof(SelectedTitle));
        Raise(nameof(SelectedCurrentText)); Raise(nameof(SelectedAllowedText));
    }

    private static bool IsInt16Register(ushort offset) => offset is NodeMap.Ch1ScaleMin or NodeMap.Ch1ScaleMax or NodeMap.Ch2ScaleMin or NodeMap.Ch2ScaleMax;

    private static string HoldingDisplay(ushort offset, ushort raw) => IsInt16Register(offset) ? RegisterCodec.ToInt16(raw).ToString() : raw.ToString();

    private void UpdateInputRows(ushort[] regs)
    {
        var c = L.Culture;
        foreach (var row in Registers.Where(r => !r.IsHolding))
        {
            int o = row.Offset;
            string raw, value;
            switch (row.Offset)
            {
                case NodeMap.Ch1Ma or NodeMap.Ch2Ma or NodeMap.BoardTemp:
                    raw = $"{regs[o]:X4} {regs[o + 1]:X4}";
                    var f = RegisterCodec.ToFloat(regs[o], regs[o + 1], Order);
                    value = f.ToString(row.Offset == NodeMap.BoardTemp ? "0.00" : "0.000", c);
                    break;
                case NodeMap.SupplyX100:
                    raw = $"{regs[o]:X4}";
                    value = $"{regs[o]} → {(regs[o] / 100.0).ToString("0.00", c)}";
                    break;
                default:
                    raw = $"{regs[o]:X4}";
                    value = "0b" + Convert.ToString(regs[o] & 0xF, 2).PadLeft(4, '0');
                    break;
            }
            row.Changed = row.Raw != "—" && row.Raw != raw && row.Offset == NodeMap.Status;
            row.Raw = raw;
            row.Value = value;
        }
        if (SelectedRegister is { IsHolding: false }) Raise(nameof(SelectedCurrentText));
    }

    private void ApplyHolding(ushort[] h)
    {
        bool first = _holding == null;
        var previous = _holding;
        _holding = h;
        foreach (var row in Registers.Where(r => r.IsHolding))
        {
            ushort raw = h[row.Offset];
            row.Changed = !first && previous![row.Offset] != raw;
            row.Raw = $"{raw:X4}";
            row.Value = row.Offset switch
            {
                NodeMap.BaudIndex => raw < NodeMap.BaudRates.Length ? $"{raw} → {NodeMap.BaudRates[raw]}" : raw.ToString(),
                _ => HoldingDisplay(row.Offset, raw)
            };
        }
        var cfg = NodeConfig.Decode(h);
        Ch1.SetScale(cfg.Ch1Min, cfg.Ch1Max, first);
        Ch2.SetScale(cfg.Ch2Min, cfg.Ch2Max, first);
        if (first && SelectedRegister is { Writable: true } sel) WriteValueText = HoldingDisplay(sel.Offset, h[sel.Offset]);
        Raise(nameof(SelectedCurrentText));
    }

    public async Task WriteSelectedAsync()
    {
        var row = SelectedRegister;
        var m = _master;
        if (row is not { Writable: true }) return;
        if (m == null) { WriteResult.Show(Level.Err, "not_connected"); return; }

        ushort value;
        var text = WriteValueText.Trim().Replace('−', '-');
        if (!int.TryParse(text, out var iv)) { WriteResult.Show(Level.Err, "bad_number"); return; }
        if (IsInt16Register(row.Offset))
        {
            if (iv is < short.MinValue or > short.MaxValue) { WriteResult.Show(Level.Err, "val_int16"); return; }
            value = RegisterCodec.FromInt16((short)iv);
        }
        else
        {
            if (iv is < 0 or > ushort.MaxValue) { WriteResult.Show(Level.Err, "val_uint16"); return; }
            value = (ushort)iv;
        }

        if (!SkipValidation)
        {
            var err = NodeMap.ValidateHoldingWrite(row.Offset, value, o => _holding?[o] ?? 0);
            if (err != null)
            {
                WriteResult.Show(Level.Warn, "val_" + err);
                return;
            }
        }

        try
        {
            await Counted(() => m.WriteSingleAsync(_unit, row.Offset, value));
            WriteResult.Show(Level.Ok, "write_ok", row.Reference, text);
            AddAlarm(Level.Info, "src_user", "m_write", row.Reference, text);
            _forceHolding = true;
        }
        catch (ModbusException ex)
        {
            WriteResult.Show(Level.Err, "write_exc", ex.ExceptionCode, ModbusException.StandardName(ex.ExceptionCode));
            AddAlarm(Level.Warn, "src_user", "m_write_exc", row.Reference, ex.ExceptionCode, ModbusException.StandardName(ex.ExceptionCode));
        }
        catch (Exception ex) when (ex is TimeoutException or ModbusProtocolException or IOException or SocketException or InvalidOperationException)
        {
            WriteResult.Show(Level.Err, "write_fail", ex.Message);
        }
    }

    // Elle okuma
    private string _manualStart = "40001", _manualCount = "10";
    public string ManualStartText { get => _manualStart; set => Set(ref _manualStart, value); }
    public string ManualCountText { get => _manualCount; set => Set(ref _manualCount, value); }
    public StatusLine ManualResult { get; } = new();
    public ICommand ManualReadCommand { get; }

    public async Task ManualReadAsync()
    {
        var m = _master;
        if (m == null) { ManualResult.Show(Level.Err, "not_connected"); return; }
        if (!int.TryParse(ManualStartText.Trim(), out var addr) || !int.TryParse(ManualCountText.Trim(), out var count)
            || count is < 1 or > ModbusPdu.MaxReadCount || addr is < 30001 or > 49999 || (addr is > 39999 and < 40001))
        {
            ManualResult.Show(Level.Err, "bad_address");
            return;
        }
        bool input = addr < 40001;
        ushort start = (ushort)(addr - (input ? 30001 : 40001));
        byte fc = input ? FunctionCodes.ReadInputRegisters : FunctionCodes.ReadHoldingRegisters;
        try
        {
            var regs = await Counted(() => input ? m.ReadInputAsync(_unit, start, (ushort)count) : m.ReadHoldingAsync(_unit, start, (ushort)count));
            var shown = string.Join(" ", regs.Take(16).Select(v => v.ToString("X4"))) + (regs.Length > 16 ? " …" : "");
            ManualResult.Show(Level.Ok, "manual_ok", regs.Length, shown);
        }
        catch (ModbusException ex)
        {
            ManualResult.Show(Level.Err, "manual_exc", ex.ExceptionCode, ModbusException.StandardName(ex.ExceptionCode), fc);
        }
        catch (Exception ex) when (ex is TimeoutException or ModbusProtocolException or IOException or SocketException or InvalidOperationException)
        {
            ManualResult.Show(Level.Err, "write_fail", ex.Message);
        }
    }

    // Çerçeve günlüğü
    public ObservableCollection<FrameLogEntry> Frames { get; } = new();
    private bool _framesPaused;
    public bool FramesPaused { get => _framesPaused; set => Set(ref _framesPaused, value); }
    public ICommand ClearFramesCommand { get; }
    private const int MaxFrames = 300;

    private void OnFrame(FrameEvent e)
    {
        if (_framesPaused) return;
        bool tcp = _masterIsTcp;
        var entry = new FrameLogEntry(e.Time.ToString("HH:mm:ss.fff"), e.Direction == FrameDirection.Tx ? "TX" : "RX",
            Hex.Format(e.Bytes), DescribeFrame(e.Bytes, tcp, e.Direction), e.Direction == FrameDirection.Tx,
            IsExceptionFrame(e.Bytes, tcp));
        _ui.BeginInvoke(() =>
        {
            Frames.Insert(0, entry);
            while (Frames.Count > MaxFrames) Frames.RemoveAt(Frames.Count - 1);
        });
    }

    private static bool IsExceptionFrame(byte[] b, bool tcp)
    {
        int i = tcp ? 7 : 1;
        return b.Length > i && (b[i] & 0x80) != 0;
    }

    public static string DescribeFrame(byte[] b, bool tcp, FrameDirection dir)
    {
        int i = tcp ? 7 : 1;
        int tail = tcp ? 0 : 2;
        if (b.Length <= i + tail) return "";
        byte fc = b[i];
        var pdu = b.AsSpan(i, b.Length - i - tail);
        if ((fc & 0x80) != 0 && pdu.Length >= 2)
            return $"FC{fc & 0x7F:00} ✕ 0x{pdu[1]:X2} {ModbusException.StandardName(pdu[1])}";
        int Word(ReadOnlySpan<byte> p, int k) => p.Length >= k + 2 ? (p[k] << 8) | p[k + 1] : 0;
        string bank = fc == 0x04 ? "3" : "4";
        return (fc, dir) switch
        {
            (0x03 or 0x04, FrameDirection.Tx) => $"FC{fc:00} {bank}{Word(pdu, 1) + 1:0000} ×{Word(pdu, 3)}",
            (0x03 or 0x04, FrameDirection.Rx) => $"FC{fc:00} {(pdu.Length > 1 ? pdu[1] : 0)} B",
            (0x06, _) => $"FC06 4{Word(pdu, 1) + 1:0000} = {Word(pdu, 3)}",
            (0x10, FrameDirection.Tx) => $"FC16 4{Word(pdu, 1) + 1:0000} ×{Word(pdu, 3)}",
            (0x10, FrameDirection.Rx) => $"FC16 4{Word(pdu, 1) + 1:0000} ×{Word(pdu, 3)} ✓",
            _ => $"FC{fc:00}"
        };
    }

    // ===================== Alarmlar =====================
    public ObservableCollection<AlarmEntry> Alarms { get; } = new();
    public ICommand ClearAlarmsCommand { get; }
    private const int MaxAlarms = 2000;

    public void AddAlarm(Level level, string sourceKey, string messageKey, params object?[] args) => AddAlarmAt(DateTime.Now, level, sourceKey, messageKey, args);

    public void AddAlarmAt(DateTime time, Level level, string sourceKey, string messageKey, object?[] args)
    {
        Alarms.Insert(0, new AlarmEntry(time, level, sourceKey, null, messageKey, args));
        while (Alarms.Count > MaxAlarms) Alarms.RemoveAt(Alarms.Count - 1);
        RaiseAlarmSummary();
    }

    private void ClearAlarms()
    {
        Alarms.Clear();
        RaiseAlarmSummary();
    }

    public int ActiveAlarmCount =>
        _chState.Count(s => s != LoopState.Normal) + (_tempHigh ? 1 : 0) + (_supplyBad ? 1 : 0) + (_rs485 ? 1 : 0) + (_activeComm ? 1 : 0);
    public Level AlarmLevel => ActiveAlarmCount == 0 ? Level.Ok
        : _chState.Any(s => s is LoopState.OpenLoop or LoopState.Overcurrent) || _supplyBad || _rs485 || _activeComm ? Level.Err : Level.Warn;
    public string AlarmPillText => ActiveAlarmCount == 0 ? L["pill_noalarm"] : L.F("pill_alarms", ActiveAlarmCount);
    public int AlarmTotal => Alarms.Count;
    public int AlarmErrCount => Alarms.Count(a => a.Severity == Level.Err);
    public int AlarmWarnCount => Alarms.Count(a => a.Severity == Level.Warn);

    private void RaiseAlarmSummary()
    {
        Raise(nameof(ActiveAlarmCount)); Raise(nameof(AlarmLevel)); Raise(nameof(AlarmPillText));
        Raise(nameof(AlarmTotal)); Raise(nameof(AlarmErrCount)); Raise(nameof(AlarmWarnCount));
    }

    // ===================== Ölçekleme =====================
    public StatusLine ScaleResult { get; } = new();
    public ICommand WriteScaleCommand { get; }

    public async Task WriteScaleAsync()
    {
        var m = _master;
        if (m == null) { ScaleResult.Show(Level.Err, "not_connected"); return; }
        if (!Ch1.TryGetEditScale(out var a1, out var b1) || !Ch2.TryGetEditScale(out var a2, out var b2))
        {
            ScaleResult.Show(Level.Err, "scale_bad");
            return;
        }
        ushort[] values = [RegisterCodec.FromInt16(a1), RegisterCodec.FromInt16(b1), RegisterCodec.FromInt16(a2), RegisterCodec.FromInt16(b2)];
        try
        {
            await Counted(() => m.WriteMultipleAsync(_unit, NodeMap.Ch1ScaleMin, values));
            ScaleResult.Show(Level.Ok, "scale_ok");
            AddAlarm(Level.Info, "src_user", "m_scale_write", a1, b1, a2, b2);
            _forceHolding = true;
        }
        catch (ModbusException ex)
        {
            ScaleResult.Show(Level.Err, "write_exc", ex.ExceptionCode, ModbusException.StandardName(ex.ExceptionCode));
        }
        catch (Exception ex) when (ex is TimeoutException or ModbusProtocolException or IOException or SocketException or InvalidOperationException)
        {
            ScaleResult.Show(Level.Err, "write_fail", ex.Message);
        }
    }

    // ===================== CSV kaydı =====================
    private CsvRecorder? _recorder;
    private string _csvPath = "";
    private bool _csvPathChosen;
    public string CsvPath { get => _csvPath; set { if (Set(ref _csvPath, value)) Raise(nameof(CsvPathDisplay)); } }
    /// <summary>Kullanıcı klasörü "~" ile kısaltılır (ekran görüntülerinde kullanıcı adı görünmez).</summary>
    public string CsvPathDisplay => ShortenPath(CsvPath);
    public bool IsRecording => _recorder != null;
    public long RecRows => _recorder?.Rows ?? _lastRows;
    private long _lastRows;
    public string RecButtonText => IsRecording ? L["rec_stop"] : L["rec_start"];
    public string RecPillText => L.F("pill_rec", RecRows);
    public string RecStateText => IsRecording ? L.F("rec_rows", RecRows, CsvPathDisplay) : L["rec_idle"];
    private string _lastCsvRow = "";
    public string LastCsvRow { get => _lastCsvRow; private set => Set(ref _lastCsvRow, value); }
    public string CsvHeader => CsvRecorder.Header;
    public ICommand ToggleRecordCommand { get; }
    public ICommand BrowseCsvCommand { get; }

    public static string ShortenPath(string p)
    {
        var home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        return !string.IsNullOrEmpty(home) && p.StartsWith(home, StringComparison.OrdinalIgnoreCase) ? "~" + p[home.Length..] : p;
    }

    private static string DefaultCsvPath()
        => Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "ModbusSahaPaneli", $"olcum-{DateTime.Now:yyyyMMdd-HHmmss}.csv");

    public void UseCsvPath(string path)
    {
        CsvPath = path;
        _csvPathChosen = true;
    }

    private void BrowseCsv()
    {
        var dlg = new Microsoft.Win32.SaveFileDialog
        {
            Filter = "CSV (*.csv)|*.csv",
            FileName = Path.GetFileName(CsvPath),
            InitialDirectory = Path.GetDirectoryName(CsvPath) is { } d && Directory.Exists(d) ? d : Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments),
            OverwritePrompt = false
        };
        if (dlg.ShowDialog() == true) UseCsvPath(dlg.FileName);
    }

    private void ToggleRecording()
    {
        if (IsRecording) StopRecording(); else StartRecording();
    }

    public void StartRecording()
    {
        if (!_csvPathChosen) CsvPath = DefaultCsvPath();
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(CsvPath)!);
            _recorder = new CsvRecorder(CsvPath);
            AddAlarm(Level.Info, "src_csv", "m_csv_start", CsvPathDisplay);
        }
        catch (Exception ex) when (ex is IOException or UnauthorizedAccessException or ArgumentException or NotSupportedException)
        {
            _recorder = null;
            AddAlarm(Level.Err, "src_csv", "m_csv_fail", ex.Message);
        }
        RaiseRecording();
        CommandManager.InvalidateRequerySuggested();
    }

    public void StopRecording()
    {
        if (_recorder == null) return;
        _lastRows = _recorder.Rows;
        try { _recorder.Dispose(); } catch (IOException) { }
        _recorder = null;
        AddAlarm(Level.Info, "src_csv", "m_csv_stop", _lastRows);
        RaiseRecording();
        CommandManager.InvalidateRequerySuggested();
    }

    private void RaiseRecording()
    {
        Raise(nameof(IsRecording)); Raise(nameof(RecRows)); Raise(nameof(RecButtonText));
        Raise(nameof(RecPillText)); Raise(nameof(RecStateText));
    }

    // ===================== Dil =====================
    public bool IsEnglish
    {
        get => L.IsEnglish;
        set { if (value != L.IsEnglish) L.SetEnglish(value); }
    }
    public bool IsTurkish
    {
        get => !L.IsEnglish;
        set { if (value == L.IsEnglish) L.SetEnglish(!value); }
    }

    private void OnLanguageChanged()
    {
        foreach (var a in Alarms) a.Refresh();
        foreach (var r in Registers) r.Refresh();
        foreach (var b in Bits) b.Refresh();
        Ch1.RefreshLanguage();
        Ch2.RefreshLanguage();
        foreach (var s in new[] { WriteResult, ManualResult, ScaleResult, ConnectStatus, SimStatus }) s.Refresh();
        if (_holding != null) ApplyHolding(_holding);
        Raise(string.Empty);
    }

    /// <summary>Saniyede bir çağrılır (istemci sayısı vb.).</summary>
    public void Tick() => Raise(nameof(SimStateText));

    public void Dispose()
    {
        L.LanguageChanged -= OnLanguageChanged;
        _pollCts?.Cancel();
        _master?.Dispose();
        _recorder?.Dispose();
        _sim?.Stop();
    }
}
