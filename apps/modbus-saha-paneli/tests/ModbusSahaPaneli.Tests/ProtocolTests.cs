using ModbusSahaPaneli.Core;

namespace ModbusSahaPaneli.Tests;

public class CrcTests
{
    [Fact]
    public void Crc_CheckString_Is4B37()
        => Assert.Equal(0x4B37, Crc16Modbus.Compute("123456789"u8));

    [Theory]
    // Modbus spesifikasyonu ve yaygın referans çerçeveleri (son iki bayt CRC, düşük bayt önce)
    [InlineData("01 03 00 00 00 0A C5 CD")]
    [InlineData("11 03 00 6B 00 03 76 87")]
    [InlineData("01 04 00 00 00 08 F1 CC")]
    [InlineData("01 06 00 01 00 03 98 0B")]
    public void Crc_KnownFrames(string hex)
    {
        var f = Convert.FromHexString(hex.Replace(" ", ""));
        Assert.True(RtuFrame.CheckCrc(f));
        Assert.Equal(f, RtuFrame.Build(f[0], f.AsSpan(1, f.Length - 3)));
    }

    [Fact]
    public void Crc_TableMatchesBitwise()
    {
        var rng = new Random(1);
        for (int i = 0; i < 200; i++)
        {
            var d = new byte[rng.Next(1, 64)];
            rng.NextBytes(d);
            Assert.Equal(Crc16Modbus.ComputeBitwise(d), Crc16Modbus.Compute(d));
        }
    }

    [Fact]
    public void Crc_CorruptedFrameRejected()
    {
        var f = RtuFrame.Build(1, ModbusPdu.ReadRequest(3, 0, 10));
        f[3] ^= 0x01;
        Assert.False(RtuFrame.CheckCrc(f));
        Assert.Throws<ModbusProtocolException>(() => RtuFrame.Parse(f, 1));
    }
}

public class CodecTests
{
    [Fact]
    public void Float_HighWordFirst()
    {
        // 12.5f = 0x41480000
        Assert.Equal(12.5f, RegisterCodec.ToFloat(0x4148, 0x0000));
        Assert.Equal(((ushort)0x4148, (ushort)0x0000), RegisterCodec.FromFloat(12.5f));
    }

    [Fact]
    public void Float_LowWordFirst()
    {
        // 3.14159f = 0x40490FD0
        Assert.Equal(3.14159f, RegisterCodec.ToFloat(0x0FD0, 0x4049, WordOrder.LowWordFirst));
        Assert.Equal(((ushort)0x0FD0, (ushort)0x4049), RegisterCodec.FromFloat(3.14159f, WordOrder.LowWordFirst));
    }

    [Fact]
    public void Float_WrongWordOrderGivesDifferentValue()
    {
        var (a, b) = RegisterCodec.FromFloat(4.0f);
        Assert.NotEqual(4.0f, RegisterCodec.ToFloat(a, b, WordOrder.LowWordFirst));
    }

    [Theory]
    [InlineData(0.0f)] [InlineData(-50.25f)] [InlineData(20.0f)] [InlineData(3.6f)] [InlineData(float.MaxValue)]
    public void Float_RoundTrip(float v)
    {
        foreach (var o in new[] { WordOrder.HighWordFirst, WordOrder.LowWordFirst })
        {
            var (x, y) = RegisterCodec.FromFloat(v, o);
            Assert.Equal(v, RegisterCodec.ToFloat(x, y, o));
        }
    }

    [Fact]
    public void Int16_SignedRegister()
    {
        Assert.Equal(-50, RegisterCodec.ToInt16(0xFFCE));
        Assert.Equal(0xFFCE, RegisterCodec.FromInt16(-50));
    }

    [Fact]
    public void NodeReading_DecodesRegisterMap()
    {
        var regs = new ushort[8];
        (regs[0], regs[1]) = RegisterCodec.FromFloat(12.0f);
        (regs[2], regs[3]) = RegisterCodec.FromFloat(4.0f);
        (regs[4], regs[5]) = RegisterCodec.FromFloat(38.5f);
        regs[6] = 2410;
        regs[7] = 0b0110;
        var r = NodeReading.Decode(DateTime.Now, regs);
        Assert.Equal(12.0f, r.Ch1Ma);
        Assert.Equal(4.0f, r.Ch2Ma);
        Assert.Equal(38.5f, r.BoardTempC);
        Assert.Equal(24.10, r.SupplyV, 6);
        Assert.Equal(NodeStatus.Ch2OpenLoop | NodeStatus.Overcurrent, r.Status);
    }
}

public class PduTests
{
    [Fact]
    public void ReadRequest_Layout()
        => Assert.Equal(new byte[] { 0x04, 0x00, 0x00, 0x00, 0x08 }, ModbusPdu.ReadRequest(FunctionCodes.ReadInputRegisters, 0, 8));

    [Fact]
    public void ReadRequest_RejectsBadCount()
    {
        Assert.Throws<ArgumentOutOfRangeException>(() => ModbusPdu.ReadRequest(3, 0, 0));
        Assert.Throws<ArgumentOutOfRangeException>(() => ModbusPdu.ReadRequest(3, 0, 126));
        Assert.Throws<ArgumentException>(() => ModbusPdu.ReadRequest(6, 0, 1));
    }

    [Fact]
    public void WriteSingle_Layout()
        => Assert.Equal(new byte[] { 0x06, 0x00, 0x09, 0x01, 0xF4 }, ModbusPdu.WriteSingleRequest(9, 500));

    [Fact]
    public void WriteMultiple_Layout()
        => Assert.Equal(new byte[] { 0x10, 0x00, 0x02, 0x00, 0x02, 0x04, 0x00, 0x00, 0x00, 0x10 },
            ModbusPdu.WriteMultipleRequest(2, [0, 16]));

    [Fact]
    public void ParseRead_Values()
    {
        var regs = ModbusPdu.ParseReadResponse(3, new byte[] { 0x03, 0x04, 0x12, 0x34, 0xAB, 0xCD }, 2);
        Assert.Equal(new ushort[] { 0x1234, 0xABCD }, regs);
    }

    [Fact]
    public void ParseRead_ByteCountMismatch()
        => Assert.Throws<ModbusProtocolException>(() => ModbusPdu.ParseReadResponse(3, new byte[] { 0x03, 0x02, 0x00, 0x01 }, 2));

    [Fact]
    public void ParseRead_ExceptionResponse()
    {
        var ex = Assert.Throws<ModbusException>(() => ModbusPdu.ParseReadResponse(3, new byte[] { 0x83, 0x02 }, 1));
        Assert.Equal(0x02, ex.ExceptionCode);
        Assert.Equal(0x03, ex.FunctionCode);
        Assert.Contains("Illegal Data Address", ex.Message);
    }

    [Fact]
    public void ParseRead_WrongFunction()
        => Assert.Throws<ModbusProtocolException>(() => ModbusPdu.ParseReadResponse(3, new byte[] { 0x04, 0x02, 0, 0 }, 1));

    [Fact]
    public void ParseWriteSingle_EchoMismatch()
        => Assert.Throws<ModbusProtocolException>(() => ModbusPdu.ParseWriteSingleResponse(new byte[] { 0x06, 0, 9, 0, 1 }, 9, 2));

    [Fact]
    public void Rtu_ExpectedLength()
    {
        Assert.Equal(-1, RtuFrame.ExpectedResponseLength(new byte[] { 1 }));
        Assert.Equal(5, RtuFrame.ExpectedResponseLength(new byte[] { 1, 0x83 }));
        Assert.Equal(-1, RtuFrame.ExpectedResponseLength(new byte[] { 1, 0x03 }));
        Assert.Equal(21, RtuFrame.ExpectedResponseLength(new byte[] { 1, 0x04, 16 }));
        Assert.Equal(8, RtuFrame.ExpectedResponseLength(new byte[] { 1, 0x10 }));
    }

    [Fact]
    public void Mbap_BuildAndParse()
    {
        var f = MbapFrame.Build(0x0102, 7, ModbusPdu.ReadRequest(4, 0, 8));
        Assert.Equal(new byte[] { 0x01, 0x02, 0x00, 0x00, 0x00, 0x06, 0x07, 0x04, 0x00, 0x00, 0x00, 0x08 }, f);
        Assert.Equal(((ushort)0x0102, (ushort)0, (ushort)6, (byte)7), MbapFrame.ParseHeader(f));
    }

    [Fact]
    public void Hex_Format() => Assert.Equal("01 0A FF", Hex.Format(new byte[] { 1, 10, 255 }));
}

public class ScalingTests
{
    [Theory]
    [InlineData(4.0, 0, 16, 0.0)]
    [InlineData(20.0, 0, 16, 16.0)]
    [InlineData(12.0, 0, 16, 8.0)]
    [InlineData(12.0, -50, 150, 50.0)]
    [InlineData(8.0, -50, 150, 0.0)]
    public void ToEngineering(double mA, double min, double max, double expected)
        => Assert.Equal(expected, LoopScaling.ToEngineering(mA, min, max), 9);

    [Fact]
    public void ToMilliamp_IsInverse()
    {
        for (double v = -50; v <= 150; v += 12.5)
            Assert.Equal(v, LoopScaling.ToEngineering(LoopScaling.ToMilliamp(v, -50, 150), -50, 150), 9);
        Assert.Throws<ArgumentException>(() => LoopScaling.ToMilliamp(1, 5, 5));
    }

    [Fact]
    public void Percent() => Assert.Equal(50.0, LoopScaling.Percent(12.0), 9);

    [Theory]
    [InlineData(2.0, LoopState.OpenLoop)]
    [InlineData(3.7, LoopState.UnderRange)]
    [InlineData(4.0, LoopState.Normal)]
    [InlineData(20.0, LoopState.Normal)]
    [InlineData(20.8, LoopState.OverRange)]
    [InlineData(21.5, LoopState.Overcurrent)]
    public void Classify(double mA, LoopState s) => Assert.Equal(s, LoopScaling.Classify(mA));

    [Fact]
    public void CsvRow_UsesInvariantCulture()
    {
        var prev = Thread.CurrentThread.CurrentCulture;
        try
        {
            Thread.CurrentThread.CurrentCulture = new System.Globalization.CultureInfo("tr-TR");
            var r = new NodeReading(new DateTime(2026, 12, 9, 10, 0, 0, 250), 12.5f, 4f, 38.25f, 24.1, NodeStatus.Overcurrent);
            Assert.Equal("2026-12-09T10:00:00.250,12.5000,8.000,4.0000,-50.000,38.25,24.10,4",
                CsvRecorder.FormatRow(r, 8.0, -50.0));
        }
        finally { Thread.CurrentThread.CurrentCulture = prev; }
    }
}
