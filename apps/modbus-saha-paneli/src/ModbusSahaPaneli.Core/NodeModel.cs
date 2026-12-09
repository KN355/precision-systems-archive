namespace ModbusSahaPaneli.Core;

public enum WordOrder
{
    /// <summary>ABCD: yüksek anlamlı kelime ilk registerda (düğümün varsayılanı).</summary>
    HighWordFirst,
    /// <summary>CDAB: kelimeler yer değiştirmiş.</summary>
    LowWordFirst
}

public static class RegisterCodec
{
    public static float ToFloat(ushort first, ushort second, WordOrder order = WordOrder.HighWordFirst)
    {
        uint bits = order == WordOrder.HighWordFirst
            ? ((uint)first << 16) | second
            : ((uint)second << 16) | first;
        return BitConverter.UInt32BitsToSingle(bits);
    }

    public static (ushort First, ushort Second) FromFloat(float value, WordOrder order = WordOrder.HighWordFirst)
    {
        uint bits = BitConverter.SingleToUInt32Bits(value);
        ushort hi = (ushort)(bits >> 16), lo = (ushort)(bits & 0xFFFF);
        return order == WordOrder.HighWordFirst ? (hi, lo) : (lo, hi);
    }

    public static short ToInt16(ushort raw) => unchecked((short)raw);
    public static ushort FromInt16(short value) => unchecked((ushort)value);
}

public enum LoopState { Normal, UnderRange, OverRange, OpenLoop, Overcurrent }

/// <summary>4–20 mA akım döngüsü ölçekleme ve NAMUR NE43 sınıflandırması.</summary>
public static class LoopScaling
{
    public const double ZeroMa = 4.0;
    public const double SpanMa = 16.0;
    public const double OpenLoopMa = 3.6;    // düğümün bit0/bit1 eşiği
    public const double OvercurrentMa = 21.0; // düğümün bit2 eşiği
    public const double UnderRangeMa = 3.8;  // NAMUR NE43 ölçüm alt sınırı
    public const double OverRangeMa = 20.5;  // NAMUR NE43 ölçüm üst sınırı

    public static double ToEngineering(double mA, double min, double max) => min + (mA - ZeroMa) / SpanMa * (max - min);

    public static double ToMilliamp(double value, double min, double max)
    {
        if (max == min) throw new ArgumentException("Scale span must be non-zero");
        return ZeroMa + (value - min) / (max - min) * SpanMa;
    }

    public static double Percent(double mA) => (mA - ZeroMa) / SpanMa * 100.0;

    public static LoopState Classify(double mA) => mA switch
    {
        < OpenLoopMa => LoopState.OpenLoop,
        > OvercurrentMa => LoopState.Overcurrent,
        < UnderRangeMa => LoopState.UnderRange,
        > OverRangeMa => LoopState.OverRange,
        _ => LoopState.Normal
    };
}

[Flags]
public enum NodeStatus : ushort
{
    None = 0,
    Ch1OpenLoop = 1 << 0,
    Ch2OpenLoop = 1 << 1,
    Overcurrent = 1 << 2,
    Rs485Fault = 1 << 3
}

/// <summary>ESP32-S3 sensör düğümünün register haritası. Sabitler 0 tabanlı protokol ofsetleridir.</summary>
public static class NodeMap
{
    // Giriş registerları (3xxxx, FC04)
    public const ushort Ch1Ma = 0;        // 30001-30002 float32
    public const ushort Ch2Ma = 2;        // 30003-30004 float32
    public const ushort BoardTemp = 4;    // 30005-30006 float32 °C
    public const ushort SupplyX100 = 6;   // 30007 uint16, V×100
    public const ushort Status = 7;       // 30008 bitler
    public const ushort InputCount = 8;

    // Tutma registerları (4xxxx, FC03/06/16)
    public const ushort SlaveAddress = 0; // 40001
    public const ushort BaudIndex = 1;    // 40002
    public const ushort Ch1ScaleMin = 2;  // 40003 int16
    public const ushort Ch1ScaleMax = 3;  // 40004 int16
    public const ushort Ch2ScaleMin = 4;  // 40005 int16
    public const ushort Ch2ScaleMax = 5;  // 40006 int16
    public const ushort SampleInterval = 9; // 40010 ms
    public const ushort HoldingCount = 10;

    public static readonly int[] BaudRates = [1200, 2400, 4800, 9600, 19200, 38400, 57600, 115200];

    public static bool IsReservedHolding(ushort offset) => offset is 6 or 7 or 8;

    /// <summary>Düğümün yazma doğrulaması. Geçersizse hata açıklaması (İngilizce anahtar) döner.</summary>
    public static string? ValidateHoldingWrite(ushort offset, ushort value, Func<ushort, ushort> current)
    {
        switch (offset)
        {
            case SlaveAddress: return value is >= 1 and <= 247 ? null : "range_1_247";
            case BaudIndex: return value < BaudRates.Length ? null : "range_baud";
            case Ch1ScaleMin: return RegisterCodec.ToInt16(value) < RegisterCodec.ToInt16(current(Ch1ScaleMax)) ? null : "min_lt_max";
            case Ch1ScaleMax: return RegisterCodec.ToInt16(value) > RegisterCodec.ToInt16(current(Ch1ScaleMin)) ? null : "min_lt_max";
            case Ch2ScaleMin: return RegisterCodec.ToInt16(value) < RegisterCodec.ToInt16(current(Ch2ScaleMax)) ? null : "min_lt_max";
            case Ch2ScaleMax: return RegisterCodec.ToInt16(value) > RegisterCodec.ToInt16(current(Ch2ScaleMin)) ? null : "min_lt_max";
            case SampleInterval: return value is >= 10 and <= 10000 ? null : "range_interval";
            default: return "not_writable";
        }
    }
}

/// <summary>Bir okuma döngüsünde çözülen ölçümler.</summary>
public sealed record NodeReading(DateTime Time, float Ch1Ma, float Ch2Ma, float BoardTempC, double SupplyV, NodeStatus Status)
{
    public static NodeReading Decode(DateTime time, IReadOnlyList<ushort> r, WordOrder order = WordOrder.HighWordFirst)
    {
        if (r.Count < NodeMap.InputCount) throw new ArgumentException("8 input registers required");
        return new NodeReading(time,
            RegisterCodec.ToFloat(r[0], r[1], order),
            RegisterCodec.ToFloat(r[2], r[3], order),
            RegisterCodec.ToFloat(r[4], r[5], order),
            r[6] / 100.0,
            (NodeStatus)r[7]);
    }
}

public sealed record NodeConfig(int SlaveAddress, int BaudIndex, short Ch1Min, short Ch1Max, short Ch2Min, short Ch2Max, int SampleIntervalMs)
{
    public static NodeConfig Decode(IReadOnlyList<ushort> h) => new(
        h[NodeMap.SlaveAddress], h[NodeMap.BaudIndex],
        RegisterCodec.ToInt16(h[NodeMap.Ch1ScaleMin]), RegisterCodec.ToInt16(h[NodeMap.Ch1ScaleMax]),
        RegisterCodec.ToInt16(h[NodeMap.Ch2ScaleMin]), RegisterCodec.ToInt16(h[NodeMap.Ch2ScaleMax]),
        h[NodeMap.SampleInterval]);

    public int Baud => BaudIndex >= 0 && BaudIndex < NodeMap.BaudRates.Length ? NodeMap.BaudRates[BaudIndex] : 0;
}
