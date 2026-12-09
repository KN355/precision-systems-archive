using System.Collections.Concurrent;
using ModbusSahaPaneli.Core;

namespace ModbusSahaPaneli.Tests;

/// <summary>Usta → RTU çerçevesi → uç birim çekirdeği → RTU yanıtı. Kablo gerektirmeyen geri döngü.</summary>
internal sealed class LoopbackRtu(ModbusSlaveCore slave, Func<byte[], byte[]>? tamper = null, bool silent = false) : IRtuTransport
{
    private readonly ConcurrentQueue<byte> _rx = new();
    public bool IsOpen => true;
    public int Baud => 115200;

    public void Write(byte[] data)
    {
        if (silent) return;
        if (!RtuFrame.CheckCrc(data) || data[0] != slave.SlaveAddress) return; // gerçek uç birim gibi sessiz kal
        var resp = RtuFrame.Build(data[0], slave.Process(data.AsSpan(1, data.Length - 3)));
        if (tamper != null) resp = tamper(resp);
        foreach (var b in resp) _rx.Enqueue(b);
    }

    public int Read(byte[] buffer, int offset, int count, int timeoutMs)
    {
        if (_rx.IsEmpty) { Thread.Sleep(Math.Min(timeoutMs, 5)); return 0; }
        int n = 0;
        while (n < count && _rx.TryDequeue(out var b)) buffer[offset + n++] = b;
        return n;
    }

    public void DiscardInput() => _rx.Clear();
    public void Dispose() { }
}

public class RtuLoopbackTests
{
    private static (ModbusRtuMaster m, NodeSimulator sim) Make(Func<byte[], byte[]>? tamper = null, bool silent = false)
    {
        var sim = new NodeSimulator();
        return (new ModbusRtuMaster(new LoopbackRtu(sim.Core, tamper, silent), "loop") { Timeout = TimeSpan.FromMilliseconds(200) }, sim);
    }

    [Fact]
    public async Task ReadInputs_DecodesSimulatedNode()
    {
        var (m, _) = Make();
        var regs = await m.ReadInputAsync(1, 0, NodeMap.InputCount);
        var r = NodeReading.Decode(DateTime.Now, regs);
        Assert.InRange(r.Ch1Ma, 4f, 20.5f);
        Assert.InRange(r.BoardTempC, 30f, 50f);
        Assert.InRange(r.SupplyV, 23.5, 24.5);
    }

    [Fact]
    public async Task WriteAndReadBack_Holding()
    {
        var (m, sim) = Make();
        await m.WriteSingleAsync(1, NodeMap.SampleInterval, 250);
        await m.WriteMultipleAsync(1, NodeMap.Ch1ScaleMin, [RegisterCodec.FromInt16(-1), 10]);
        var h = await m.ReadHoldingAsync(1, 0, NodeMap.HoldingCount);
        var cfg = NodeConfig.Decode(h);
        Assert.Equal(250, cfg.SampleIntervalMs);
        Assert.Equal(-1, cfg.Ch1Min);
        Assert.Equal(10, cfg.Ch1Max);
        Assert.Equal(250, sim.Core.GetHolding(NodeMap.SampleInterval));
    }

    [Fact]
    public async Task InvalidValue_ReturnsException03()
    {
        var (m, _) = Make();
        var ex = await Assert.ThrowsAsync<ModbusException>(() => m.WriteSingleAsync(1, NodeMap.SampleInterval, 5));
        Assert.Equal(0x03, ex.ExceptionCode);
    }

    [Fact]
    public async Task ReservedOrOutOfRange_ReturnsException02()
    {
        var (m, _) = Make();
        Assert.Equal(0x02, (await Assert.ThrowsAsync<ModbusException>(() => m.WriteSingleAsync(1, 7, 1))).ExceptionCode);
        Assert.Equal(0x02, (await Assert.ThrowsAsync<ModbusException>(() => m.ReadInputAsync(1, 4, 8))).ExceptionCode);
    }

    [Fact]
    public async Task CorruptedResponse_ThrowsCrcError()
    {
        var (m, _) = Make(tamper: f => { f[3] ^= 0xFF; return f; });
        var ex = await Assert.ThrowsAsync<ModbusProtocolException>(() => m.ReadHoldingAsync(1, 0, 2));
        Assert.Contains("CRC", ex.Message);
    }

    [Fact]
    public async Task SilentSlave_TimesOut()
    {
        var (m, _) = Make(silent: true);
        await Assert.ThrowsAsync<TimeoutException>(() => m.ReadHoldingAsync(1, 0, 2));
    }

    [Fact]
    public async Task WrongAddress_TimesOut()
    {
        var (m, _) = Make();
        await Assert.ThrowsAsync<TimeoutException>(() => m.ReadHoldingAsync(9, 0, 2));
    }

    [Fact]
    public async Task FrameEvents_Raised()
    {
        var (m, _) = Make();
        var frames = new List<FrameEvent>();
        m.FrameTraffic += frames.Add;
        await m.ReadHoldingAsync(1, 0, 1);
        Assert.Equal(2, frames.Count);
        Assert.Equal(FrameDirection.Tx, frames[0].Direction);
        Assert.Equal("01 03 00 00 00 01 84 0A", Hex.Format(frames[0].Bytes));
    }
}

public class SlaveCoreTests
{
    [Fact]
    public void UnknownFunction_Exception01()
        => Assert.Equal(new byte[] { 0x85, 0x01 }, new ModbusSlaveCore().Process(new byte[] { 0x05, 0, 0, 0xFF, 0 }));

    [Fact]
    public void BadCount_Exception03()
        => Assert.Equal(new byte[] { 0x83, 0x03 }, new ModbusSlaveCore().Process(new byte[] { 0x03, 0, 0, 0, 0 }));

    [Fact]
    public void ScaleMinMustStayBelowMax()
    {
        var s = new ModbusSlaveCore();
        // Tek tek yazımda min >= max reddedilir
        Assert.Equal(new byte[] { 0x86, 0x03 }, s.Process(ModbusPdu.WriteSingleRequest(NodeMap.Ch1ScaleMin, 20)));
        // Blok yazımda çift birlikte değerlendirilir
        var ok = s.Process(ModbusPdu.WriteMultipleRequest(NodeMap.Ch1ScaleMin, [20, 40]));
        Assert.Equal(0x10, ok[0]);
        Assert.Equal(20, s.GetHolding(NodeMap.Ch1ScaleMin));
    }

    [Fact]
    public void Simulator_ProducesOutOfRangeEvent()
    {
        var sim = new NodeSimulator();
        bool sawOvercurrent = false;
        for (int i = 0; i < 400 && !sawOvercurrent; i++)
        {
            sim.Step(0.1);
            sawOvercurrent = (((NodeStatus)sim.Core.GetInput(NodeMap.Status)) & NodeStatus.Overcurrent) != 0;
        }
        Assert.True(sawOvercurrent);
    }

    [Fact]
    public async Task Tcp_MasterAgainstSimulator()
    {
        using var sim = new NodeSimulator();
        sim.Start(FreePort());
        using var m = new ModbusTcpMaster("127.0.0.1", sim.Port) { Timeout = TimeSpan.FromSeconds(2) };
        var regs = await m.ReadInputAsync(1, 0, 8);
        Assert.InRange(NodeReading.Decode(DateTime.Now, regs).Ch1Ma, 4f, 20.5f);
        var ex = await Assert.ThrowsAsync<ModbusException>(() => m.ReadInputAsync(5, 0, 8));
        Assert.Equal(0x0B, ex.ExceptionCode);
        await m.WriteSingleAsync(1, NodeMap.SampleInterval, 500);
        Assert.Equal(500, (await m.ReadHoldingAsync(1, NodeMap.SampleInterval, 1))[0]);
    }

    private static int FreePort()
    {
        var l = new System.Net.Sockets.TcpListener(System.Net.IPAddress.Loopback, 0);
        l.Start();
        int p = ((System.Net.IPEndPoint)l.LocalEndpoint).Port;
        l.Stop();
        return p;
    }
}
