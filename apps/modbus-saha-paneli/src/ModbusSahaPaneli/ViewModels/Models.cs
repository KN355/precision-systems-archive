using ModbusSahaPaneli.Core;
using ModbusSahaPaneli.Infrastructure;

namespace ModbusSahaPaneli.ViewModels;

public enum Level { Idle, Ok, Info, Warn, Err }

/// <summary>Alarm kaydı satırı. İleti anahtar + bağımsız değişkenlerle tutulur; dil değişince yeniden biçimlenir.</summary>
public sealed class AlarmEntry(DateTime time, Level severity, string sourceKey, string? sourceSuffix, string messageKey, params object?[] args) : Observable
{
    public DateTime Time { get; } = time;
    public Level Severity { get; } = severity;
    public string TimeText => Time.ToString("HH:mm:ss.fff");
    public string DateText => Time.ToString("yyyy-MM-dd");
    public string SeverityText => Loc.Instance[Severity switch { Level.Err => "sev_err", Level.Warn => "sev_warn", Level.Ok => "sev_ok", _ => "sev_info" }];
    public string Source => sourceSuffix == null ? Loc.Instance[sourceKey] : $"{Loc.Instance[sourceKey]} {sourceSuffix}";
    public string Message => Loc.Instance.F(messageKey, args);

    public void Refresh()
    {
        Raise(nameof(SeverityText));
        Raise(nameof(Source));
        Raise(nameof(Message));
    }
}

public sealed record FrameLogEntry(string Time, string Dir, string Bytes, string Note, bool IsTx, bool IsError);

/// <summary>Register tablosunda bir satır (float32 için iki register tek satırda gösterilir).</summary>
public sealed class RegisterRow(int reference, string nameKey, string type, bool writable, string unit, ushort offset, int width) : Observable
{
    public int Reference { get; } = reference;
    public string Address => Width == 2 ? $"{Reference}–{Reference + 1}" : Reference.ToString();
    public string NameKey { get; } = nameKey;
    public string Name => Loc.Instance[NameKey];
    public string Type { get; } = type;
    public bool Writable { get; } = writable;
    public bool IsHolding => Reference >= 40001;
    public string Access => Loc.Instance[Writable ? "acc_rw" : "acc_r"];
    public string Unit { get; } = unit;
    public ushort Offset { get; } = offset;
    public int Width { get; } = width;

    private string _raw = "—", _value = "—";
    private bool _changed;
    public string Raw { get => _raw; set => Set(ref _raw, value); }
    public string Value { get => _value; set => Set(ref _value, value); }
    /// <summary>Son okumada ham değer değiştiyse kısa süre vurgulanır.</summary>
    public bool Changed { get => _changed; set => Set(ref _changed, value); }

    public void Refresh()
    {
        Raise(nameof(Name));
        Raise(nameof(Access));
    }
}

/// <summary>Bir 4–20 mA kanalının canlı durumu ve ölçek düzenleme alanları.</summary>
public sealed class ChannelViewModel(int index, string tagKey, string unit, short min, short max) : Observable
{
    private static Loc L => Loc.Instance;
    public int Index { get; } = index;
    public string TagKey { get; } = tagKey;
    public string Header => $"{ChannelName} · {Tag}";
    public string ChannelName => L[Index == 1 ? "ch1" : "ch2"];

    // Etiket ve birim yerel ayardır (düğümde tutulmaz)
    private string? _customTag;
    public string Tag => string.IsNullOrWhiteSpace(_customTag) ? L[TagKey] : _customTag!;
    public string TagEdit
    {
        get => Tag;
        set
        {
            _customTag = string.IsNullOrWhiteSpace(value) || value.Trim() == L[TagKey] ? null : value.Trim();
            Raise(); Raise(nameof(Tag)); Raise(nameof(Header));
        }
    }

    private readonly string _defaultUnit = unit;
    private string _unit = unit;
    public string Unit
    {
        get => _unit;
        set
        {
            if (Set(ref _unit, string.IsNullOrWhiteSpace(value) ? _defaultUnit : value.Trim()))
            {
                Raise(nameof(ScaleText)); RaiseLive();
            }
        }
    }

    private short _min = min, _max = max;
    public short ScaleMin { get => _min; private set { if (Set(ref _min, value)) { Raise(nameof(ScaleText)); RecalcCalc(); } } }
    public short ScaleMax { get => _max; private set { if (Set(ref _max, value)) { Raise(nameof(ScaleText)); RecalcCalc(); } } }
    public string ScaleText => $"{ScaleMin} … {ScaleMax} {Unit}";

    private double _ma = double.NaN;
    private LoopState _state = LoopState.Normal;
    public bool HasData => !double.IsNaN(_ma);
    public double Ma => _ma;
    public double Eng => HasData ? LoopScaling.ToEngineering(_ma, ScaleMin, ScaleMax) : double.NaN;
    public LoopState State => _state;
    public string EngText => HasData ? Eng.ToString(Math.Abs(ScaleMax - ScaleMin) >= 100 ? "0.0" : "0.00", L.Culture) : "—";
    public string MaText => HasData ? $"{_ma.ToString("0.000", L.Culture)} mA" : "— mA";
    public string PercentText => HasData ? $"%{LoopScaling.Percent(_ma).ToString("0.0", L.Culture)}" : "";
    public string PercentTextEn => HasData ? $"{LoopScaling.Percent(_ma).ToString("0.0", L.Culture)} %" : "";
    public string PercentDisplay => L.IsEnglish ? PercentTextEn : PercentText;
    public string StateText => !HasData ? L["state_nodata"] : L[State switch
    {
        LoopState.OpenLoop => "state_open",
        LoopState.Overcurrent => "state_overcurrent",
        LoopState.UnderRange => "state_under",
        LoopState.OverRange => "state_over",
        _ => "state_normal"
    }];
    public Level StateLevel => !HasData ? Level.Idle : State switch
    {
        LoopState.OpenLoop or LoopState.Overcurrent => Level.Err,
        LoopState.UnderRange or LoopState.OverRange => Level.Warn,
        _ => Level.Ok
    };

    public void Update(double mA)
    {
        _ma = mA;
        _state = LoopScaling.Classify(mA);
        RaiseLive();
    }

    public void SetScale(short min, short max, bool overwriteEdit)
    {
        ScaleMin = min;
        ScaleMax = max;
        if (overwriteEdit || string.IsNullOrWhiteSpace(EditMin)) EditMin = min.ToString();
        if (overwriteEdit || string.IsNullOrWhiteSpace(EditMax)) EditMax = max.ToString();
        RaiseLive();
    }

    private void RaiseLive()
    {
        Raise(nameof(Ma)); Raise(nameof(Eng)); Raise(nameof(HasData));
        Raise(nameof(EngText)); Raise(nameof(MaText)); Raise(nameof(PercentDisplay));
        Raise(nameof(State)); Raise(nameof(StateText)); Raise(nameof(StateLevel));
        Raise(nameof(LiveCalcText));
    }

    // Ölçek düzenleme
    private string _editMin = "", _editMax = "";
    public string EditMin { get => _editMin; set { if (Set(ref _editMin, value)) RecalcCalc(); } }
    public string EditMax { get => _editMax; set { if (Set(ref _editMax, value)) RecalcCalc(); } }

    public bool TryGetEditScale(out short min, out short max)
    {
        min = max = 0;
        return short.TryParse(EditMin.Trim(), out min) && short.TryParse(EditMax.Trim(), out max) && min < max;
    }

    // Dönüştürücü (düzenlenen ölçekle hesaplar)
    private string _calcMa = "12", _calcEng = "";
    private bool _calcGuard;
    public string CalcMa
    {
        get => _calcMa;
        set { if (Set(ref _calcMa, value) && !_calcGuard) FromMa(); }
    }
    public string CalcEng
    {
        get => _calcEng;
        set { if (Set(ref _calcEng, value) && !_calcGuard) FromEng(); }
    }

    private (double min, double max) CalcScale()
        => TryGetEditScale(out var a, out var b) ? (a, b) : (ScaleMin, ScaleMax);

    private void FromMa()
    {
        if (!Num.TryParse(_calcMa, out var ma)) return;
        var (a, b) = CalcScale();
        _calcGuard = true;
        CalcEng = LoopScaling.ToEngineering(ma, a, b).ToString("0.###", L.Culture);
        _calcGuard = false;
        Raise(nameof(CalcPercent));
    }

    private void FromEng()
    {
        if (!Num.TryParse(_calcEng, out var v)) return;
        var (a, b) = CalcScale();
        if (a == b) return;
        _calcGuard = true;
        CalcMa = LoopScaling.ToMilliamp(v, a, b).ToString("0.###", L.Culture);
        _calcGuard = false;
        Raise(nameof(CalcPercent));
    }

    public string CalcPercent => Num.TryParse(_calcMa, out var ma)
        ? $"{L[LoopScaling.Classify(ma) switch { LoopState.OpenLoop => "state_open", LoopState.Overcurrent => "state_overcurrent", LoopState.UnderRange => "state_under", LoopState.OverRange => "state_over", _ => "state_normal" }]} · {(L.IsEnglish ? $"{LoopScaling.Percent(ma).ToString("0.0", L.Culture)} %" : $"%{LoopScaling.Percent(ma).ToString("0.0", L.Culture)}")}"
        : "";

    public string LiveCalcText => HasData ? $"{MaText} → {EngText} {Unit}" : "—";

    private void RecalcCalc() => FromMa();

    public void RefreshLanguage()
    {
        Raise(nameof(Header)); Raise(nameof(Tag)); Raise(nameof(TagEdit)); Raise(nameof(ChannelName));
        _calcGuard = true;
        if (Num.TryParse(_calcMa, out var ma)) CalcMa = ma.ToString("0.###", L.Culture);
        _calcGuard = false;
        FromMa();
        RaiseLive();
    }
}

public static class Num
{
    /// <summary>Hem virgül hem nokta ondalık ayıracını kabul eder.</summary>
    public static bool TryParse(string? s, out double v)
    {
        v = 0;
        if (string.IsNullOrWhiteSpace(s)) return false;
        s = s.Trim().Replace(" ", "").Replace('−', '-');
        if (s.Count(c => c is ',' or '.') > 1) return false;
        return double.TryParse(s.Replace(',', '.'), System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out v)
               && double.IsFinite(v);
    }
}

/// <summary>Trend grafiği için sabit kapasiteli örnek arabelleği.</summary>
public sealed class TrendData
{
    public readonly record struct Sample(DateTime Time, float Ch1, float Ch2);
    private readonly List<Sample> _samples = new();
    public int Capacity { get; } = 12000;
    public event Action? Changed;
    public IReadOnlyList<Sample> Samples => _samples;

    public void Add(DateTime t, float ch1, float ch2)
    {
        _samples.Add(new Sample(t, ch1, ch2));
        if (_samples.Count > Capacity) _samples.RemoveRange(0, _samples.Count - Capacity);
        Changed?.Invoke();
    }

    public void Clear()
    {
        _samples.Clear();
        Changed?.Invoke();
    }
}

/// <summary>Bir işlemin sonuç satırı (anahtar + bağımsız değişken; dil değişince yeniden biçimlenir).</summary>
public sealed class StatusLine : Observable
{
    private string? _key;
    private object?[] _args = [];
    private Level _level = Level.Idle;
    public Level Level { get => _level; private set => Set(ref _level, value); }
    public string Text => _key == null ? "" : Loc.Instance.F(_key, _args);
    public bool HasText => _key != null;

    public void Show(Level level, string key, params object?[] args)
    {
        _key = key; _args = args;
        Level = level;
        Raise(nameof(Text)); Raise(nameof(HasText));
    }

    public void Clear()
    {
        _key = null;
        Level = Level.Idle;
        Raise(nameof(Text)); Raise(nameof(HasText));
    }

    public void Refresh() => Raise(nameof(Text));
}

/// <summary>Durum biti göstergesi.</summary>
public sealed class BitChip(int bit, string key) : Observable
{
    public int Bit { get; } = bit;
    public string Label => $"bit {Bit} · {Loc.Instance[key]}";
    private bool _on;
    public bool On { get => _on; set => Set(ref _on, value); }
    public void Refresh() => Raise(nameof(Label));
}
