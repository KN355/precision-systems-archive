using System.Buffers.Binary;

namespace ModbusSahaPaneli.Core;

/// <summary>CRC-16/Modbus (poly 0xA001 yansıtılmış, başlangıç 0xFFFF). Çerçevede düşük bayt önce gönderilir.</summary>
public static class Crc16Modbus
{
    private static readonly ushort[] Table = BuildTable();

    private static ushort[] BuildTable()
    {
        var t = new ushort[256];
        for (int i = 0; i < 256; i++)
        {
            ushort c = (ushort)i;
            for (int k = 0; k < 8; k++)
                c = (c & 1) != 0 ? (ushort)((c >> 1) ^ 0xA001) : (ushort)(c >> 1);
            t[i] = c;
        }
        return t;
    }

    public static ushort Compute(ReadOnlySpan<byte> data)
    {
        ushort crc = 0xFFFF;
        foreach (var b in data)
            crc = (ushort)((crc >> 8) ^ Table[(crc ^ b) & 0xFF]);
        return crc;
    }

    /// <summary>Bit bit hesap (tablo doğrulaması için).</summary>
    public static ushort ComputeBitwise(ReadOnlySpan<byte> data)
    {
        ushort crc = 0xFFFF;
        foreach (var b in data)
        {
            crc ^= b;
            for (int k = 0; k < 8; k++)
                crc = (crc & 1) != 0 ? (ushort)((crc >> 1) ^ 0xA001) : (ushort)(crc >> 1);
        }
        return crc;
    }
}

public static class FunctionCodes
{
    public const byte ReadHoldingRegisters = 0x03;
    public const byte ReadInputRegisters = 0x04;
    public const byte WriteSingleRegister = 0x06;
    public const byte WriteMultipleRegisters = 0x10;
}

/// <summary>Uç birimin döndürdüğü Modbus istisna yanıtı (fonksiyon kodu | 0x80).</summary>
public sealed class ModbusException : Exception
{
    public byte FunctionCode { get; }
    public byte ExceptionCode { get; }

    public ModbusException(byte functionCode, byte exceptionCode)
        : base($"Modbus exception 0x{exceptionCode:X2} ({StandardName(exceptionCode)}) for function 0x{functionCode:X2}")
    {
        FunctionCode = functionCode;
        ExceptionCode = exceptionCode;
    }

    public static string StandardName(byte code) => code switch
    {
        0x01 => "Illegal Function",
        0x02 => "Illegal Data Address",
        0x03 => "Illegal Data Value",
        0x04 => "Server Device Failure",
        0x05 => "Acknowledge",
        0x06 => "Server Device Busy",
        0x08 => "Memory Parity Error",
        0x0A => "Gateway Path Unavailable",
        0x0B => "Gateway Target Device Failed to Respond",
        _ => "Unknown"
    };
}

/// <summary>Çerçeve, CRC ya da yanıt biçimi hatası.</summary>
public sealed class ModbusProtocolException(string message) : Exception(message);

/// <summary>PDU (fonksiyon kodu + veri) oluşturma ve çözme. Adresler 0 tabanlı protokol adresidir.</summary>
public static class ModbusPdu
{
    public const int MaxReadCount = 125;
    public const int MaxWriteCount = 123;

    public static byte[] ReadRequest(byte functionCode, ushort start, ushort count)
    {
        if (functionCode is not (FunctionCodes.ReadHoldingRegisters or FunctionCodes.ReadInputRegisters))
            throw new ArgumentException("Function code must be 0x03 or 0x04", nameof(functionCode));
        if (count is < 1 or > MaxReadCount) throw new ArgumentOutOfRangeException(nameof(count));
        var p = new byte[5];
        p[0] = functionCode;
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(1), start);
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(3), count);
        return p;
    }

    public static byte[] WriteSingleRequest(ushort address, ushort value)
    {
        var p = new byte[5];
        p[0] = FunctionCodes.WriteSingleRegister;
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(1), address);
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(3), value);
        return p;
    }

    public static byte[] WriteMultipleRequest(ushort start, IReadOnlyList<ushort> values)
    {
        if (values.Count is < 1 or > MaxWriteCount) throw new ArgumentOutOfRangeException(nameof(values));
        var p = new byte[6 + values.Count * 2];
        p[0] = FunctionCodes.WriteMultipleRegisters;
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(1), start);
        BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(3), (ushort)values.Count);
        p[5] = (byte)(values.Count * 2);
        for (int i = 0; i < values.Count; i++)
            BinaryPrimitives.WriteUInt16BigEndian(p.AsSpan(6 + i * 2), values[i]);
        return p;
    }

    /// <summary>Yanıt bir istisna PDU'su ise ModbusException fırlatır; fonksiyon kodu uyuşmazsa protokol hatası.</summary>
    public static void ThrowIfException(byte expectedFunction, ReadOnlySpan<byte> pdu)
    {
        if (pdu.Length < 1) throw new ModbusProtocolException("Empty PDU");
        if (pdu[0] == (expectedFunction | 0x80))
        {
            if (pdu.Length < 2) throw new ModbusProtocolException("Truncated exception response");
            throw new ModbusException(expectedFunction, pdu[1]);
        }
        if (pdu[0] != expectedFunction)
            throw new ModbusProtocolException($"Unexpected function code 0x{pdu[0]:X2} (expected 0x{expectedFunction:X2})");
    }

    public static ushort[] ParseReadResponse(byte functionCode, ReadOnlySpan<byte> pdu, ushort expectedCount)
    {
        ThrowIfException(functionCode, pdu);
        if (pdu.Length < 2) throw new ModbusProtocolException("Truncated read response");
        int byteCount = pdu[1];
        if (byteCount != expectedCount * 2 || pdu.Length != 2 + byteCount)
            throw new ModbusProtocolException($"Byte count mismatch: {byteCount} (expected {expectedCount * 2})");
        var regs = new ushort[expectedCount];
        for (int i = 0; i < expectedCount; i++)
            regs[i] = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(2 + i * 2));
        return regs;
    }

    public static void ParseWriteSingleResponse(ReadOnlySpan<byte> pdu, ushort address, ushort value)
    {
        ThrowIfException(FunctionCodes.WriteSingleRegister, pdu);
        if (pdu.Length != 5) throw new ModbusProtocolException("Invalid write-single response length");
        if (BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(1)) != address || BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(3)) != value)
            throw new ModbusProtocolException("Write-single echo mismatch");
    }

    public static void ParseWriteMultipleResponse(ReadOnlySpan<byte> pdu, ushort start, ushort count)
    {
        ThrowIfException(FunctionCodes.WriteMultipleRegisters, pdu);
        if (pdu.Length != 5) throw new ModbusProtocolException("Invalid write-multiple response length");
        if (BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(1)) != start || BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(3)) != count)
            throw new ModbusProtocolException("Write-multiple echo mismatch");
    }

    public static byte[] ExceptionResponse(byte functionCode, byte exceptionCode) => [(byte)(functionCode | 0x80), exceptionCode];
}

/// <summary>RTU çerçevesi: adres + PDU + CRC (düşük bayt önce).</summary>
public static class RtuFrame
{
    public static byte[] Build(byte unit, ReadOnlySpan<byte> pdu)
    {
        var f = new byte[pdu.Length + 3];
        f[0] = unit;
        pdu.CopyTo(f.AsSpan(1));
        ushort crc = Crc16Modbus.Compute(f.AsSpan(0, f.Length - 2));
        f[^2] = (byte)(crc & 0xFF);
        f[^1] = (byte)(crc >> 8);
        return f;
    }

    public static bool CheckCrc(ReadOnlySpan<byte> frame)
    {
        if (frame.Length < 4) return false;
        ushort crc = Crc16Modbus.Compute(frame[..^2]);
        return frame[^2] == (byte)(crc & 0xFF) && frame[^1] == (byte)(crc >> 8);
    }

    /// <summary>CRC'yi doğrular, birim adresini denetler ve PDU'yu döndürür.</summary>
    public static byte[] Parse(ReadOnlySpan<byte> frame, byte expectedUnit)
    {
        if (frame.Length < 4) throw new ModbusProtocolException("RTU frame too short");
        if (!CheckCrc(frame)) throw new ModbusProtocolException("CRC error");
        if (frame[0] != expectedUnit) throw new ModbusProtocolException($"Unexpected slave address {frame[0]}");
        return frame[1..^2].ToArray();
    }

    /// <summary>Yanıt çerçevesinin toplam uzunluğunu ilk baytlardan bulur; daha fazla bayt gerekiyorsa -1.</summary>
    public static int ExpectedResponseLength(ReadOnlySpan<byte> head)
    {
        if (head.Length < 2) return -1;
        byte fc = head[1];
        if ((fc & 0x80) != 0) return 5;
        return fc switch
        {
            FunctionCodes.ReadHoldingRegisters or FunctionCodes.ReadInputRegisters => head.Length < 3 ? -1 : 3 + head[2] + 2,
            FunctionCodes.WriteSingleRegister or FunctionCodes.WriteMultipleRegisters => 8,
            _ => throw new ModbusProtocolException($"Unsupported function code 0x{fc:X2} in response")
        };
    }

    /// <summary>3,5 karakterlik çerçeveler arası sessizlik (19200 baud üzerinde 1,75 ms sabit).</summary>
    public static double InterFrameDelayMs(int baud) => baud > 19200 ? 1.75 : 3.5 * 11 * 1000.0 / baud;
}

/// <summary>Modbus TCP MBAP başlığı (7 bayt).</summary>
public static class MbapFrame
{
    public static byte[] Build(ushort transactionId, byte unit, ReadOnlySpan<byte> pdu)
    {
        var f = new byte[7 + pdu.Length];
        BinaryPrimitives.WriteUInt16BigEndian(f, transactionId);
        BinaryPrimitives.WriteUInt16BigEndian(f.AsSpan(2), 0);
        BinaryPrimitives.WriteUInt16BigEndian(f.AsSpan(4), (ushort)(pdu.Length + 1));
        f[6] = unit;
        pdu.CopyTo(f.AsSpan(7));
        return f;
    }

    public static (ushort Tid, ushort Protocol, ushort Length, byte Unit) ParseHeader(ReadOnlySpan<byte> h)
        => (BinaryPrimitives.ReadUInt16BigEndian(h), BinaryPrimitives.ReadUInt16BigEndian(h.Slice(2)),
            BinaryPrimitives.ReadUInt16BigEndian(h.Slice(4)), h[6]);
}

public static class Hex
{
    public static string Format(ReadOnlySpan<byte> data) => Convert.ToHexString(data) is var s && s.Length > 0
        ? string.Join(' ', Enumerable.Range(0, s.Length / 2).Select(i => s.Substring(i * 2, 2)))
        : string.Empty;
}
