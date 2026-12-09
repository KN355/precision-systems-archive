using System.Diagnostics;
using System.IO.Ports;
using System.Net.Sockets;

namespace ModbusSahaPaneli.Core;

public enum FrameDirection { Tx, Rx }

public sealed record FrameEvent(DateTime Time, FrameDirection Direction, byte[] Bytes);

public interface IModbusMaster : IDisposable
{
    bool IsConnected { get; }
    string Description { get; }
    TimeSpan Timeout { get; set; }
    double LastRoundTripMs { get; }
    event Action<FrameEvent>? FrameTraffic;
    Task<ushort[]> ReadHoldingAsync(byte unit, ushort start, ushort count, CancellationToken ct = default);
    Task<ushort[]> ReadInputAsync(byte unit, ushort start, ushort count, CancellationToken ct = default);
    Task WriteSingleAsync(byte unit, ushort address, ushort value, CancellationToken ct = default);
    Task WriteMultipleAsync(byte unit, ushort start, IReadOnlyList<ushort> values, CancellationToken ct = default);
}

/// <summary>Taşıma katmanından bağımsız ortak usta mantığı: PDU kur, işlem yap, yanıtı çöz.</summary>
public abstract class ModbusMasterBase : IModbusMaster
{
    private readonly SemaphoreSlim _gate = new(1, 1);
    public TimeSpan Timeout { get; set; } = TimeSpan.FromMilliseconds(1000);
    public double LastRoundTripMs { get; private set; }
    public abstract bool IsConnected { get; }
    public abstract string Description { get; }
    public event Action<FrameEvent>? FrameTraffic;

    protected void Raise(FrameDirection d, byte[] bytes) => FrameTraffic?.Invoke(new FrameEvent(DateTime.Now, d, bytes));

    /// <summary>Tek bir istek/yanıt işlemi; yanıt PDU'sunu döndürür.</summary>
    protected abstract Task<byte[]> TransactCoreAsync(byte unit, byte[] pdu, CancellationToken ct);

    private async Task<byte[]> TransactAsync(byte unit, byte[] pdu, CancellationToken ct)
    {
        await _gate.WaitAsync(ct).ConfigureAwait(false);
        try
        {
            var sw = Stopwatch.StartNew();
            var resp = await TransactCoreAsync(unit, pdu, ct).ConfigureAwait(false);
            LastRoundTripMs = sw.Elapsed.TotalMilliseconds;
            return resp;
        }
        finally { _gate.Release(); }
    }

    public async Task<ushort[]> ReadHoldingAsync(byte unit, ushort start, ushort count, CancellationToken ct = default)
        => ModbusPdu.ParseReadResponse(FunctionCodes.ReadHoldingRegisters,
            await TransactAsync(unit, ModbusPdu.ReadRequest(FunctionCodes.ReadHoldingRegisters, start, count), ct).ConfigureAwait(false), count);

    public async Task<ushort[]> ReadInputAsync(byte unit, ushort start, ushort count, CancellationToken ct = default)
        => ModbusPdu.ParseReadResponse(FunctionCodes.ReadInputRegisters,
            await TransactAsync(unit, ModbusPdu.ReadRequest(FunctionCodes.ReadInputRegisters, start, count), ct).ConfigureAwait(false), count);

    public async Task WriteSingleAsync(byte unit, ushort address, ushort value, CancellationToken ct = default)
        => ModbusPdu.ParseWriteSingleResponse(await TransactAsync(unit, ModbusPdu.WriteSingleRequest(address, value), ct).ConfigureAwait(false), address, value);

    public async Task WriteMultipleAsync(byte unit, ushort start, IReadOnlyList<ushort> values, CancellationToken ct = default)
        => ModbusPdu.ParseWriteMultipleResponse(await TransactAsync(unit, ModbusPdu.WriteMultipleRequest(start, values), ct).ConfigureAwait(false), start, (ushort)values.Count);

    public abstract void Dispose();
}

/// <summary>Modbus TCP ustası (MBAP). Zaman aşımından sonra bağlantı bir sonraki istekte yeniden kurulur.</summary>
public sealed class ModbusTcpMaster(string host, int port) : ModbusMasterBase
{
    private TcpClient? _client;
    private NetworkStream? _stream;
    private ushort _tid;

    public override bool IsConnected => _client?.Connected == true && _stream != null;
    public override string Description => $"TCP {host}:{port}";

    public async Task ConnectAsync(CancellationToken ct = default)
    {
        Close();
        var c = new TcpClient { NoDelay = true };
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
        cts.CancelAfter(Timeout);
        try
        {
            await c.ConnectAsync(host, port, cts.Token).ConfigureAwait(false);
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            c.Dispose();
            throw new TimeoutException($"Connection to {host}:{port} timed out");
        }
        catch
        {
            c.Dispose();
            throw;
        }
        _client = c;
        _stream = c.GetStream();
    }

    protected override async Task<byte[]> TransactCoreAsync(byte unit, byte[] pdu, CancellationToken ct)
    {
        if (!IsConnected) await ConnectAsync(ct).ConfigureAwait(false);
        var s = _stream!;
        ushort tid = ++_tid;
        var adu = MbapFrame.Build(tid, unit, pdu);
        using var cts = CancellationTokenSource.CreateLinkedTokenSource(ct);
        cts.CancelAfter(Timeout);
        try
        {
            Raise(FrameDirection.Tx, adu);
            await s.WriteAsync(adu, cts.Token).ConfigureAwait(false);
            var head = new byte[7];
            while (true)
            {
                await s.ReadExactlyAsync(head, cts.Token).ConfigureAwait(false);
                var (rtid, proto, len, _) = MbapFrame.ParseHeader(head);
                if (proto != 0 || len < 2 || len > 254) throw new ModbusProtocolException("Invalid MBAP header");
                var body = new byte[len - 1];
                await s.ReadExactlyAsync(body, cts.Token).ConfigureAwait(false);
                Raise(FrameDirection.Rx, [.. head, .. body]);
                if (rtid != tid) continue; // geç kalmış eski yanıt: at
                return body;
            }
        }
        catch (OperationCanceledException) when (!ct.IsCancellationRequested)
        {
            Close();
            throw new TimeoutException($"No response within {Timeout.TotalMilliseconds:0} ms");
        }
        catch (EndOfStreamException)
        {
            Close();
            throw new IOException("Connection closed by remote host");
        }
        catch (IOException)
        {
            Close();
            throw;
        }
    }

    private void Close()
    {
        _stream?.Dispose();
        _client?.Dispose();
        _stream = null;
        _client = null;
    }

    public override void Dispose() => Close();
}

/// <summary>RTU taşıması: seri port ya da test için geri döngü.</summary>
public interface IRtuTransport : IDisposable
{
    bool IsOpen { get; }
    int Baud { get; }
    void Write(byte[] data);
    /// <summary>En çok count bayt okur; veri yoksa zaman aşımına kadar bekler ve 0 döndürür.</summary>
    int Read(byte[] buffer, int offset, int count, int timeoutMs);
    void DiscardInput();
}

public sealed class SerialRtuTransport : IRtuTransport
{
    private readonly SerialPort _port;
    public int Baud => _port.BaudRate;
    public bool IsOpen => _port.IsOpen;

    public SerialRtuTransport(string portName, int baud, Parity parity, StopBits stopBits)
    {
        _port = new SerialPort(portName, baud, parity, 8, stopBits) { ReadTimeout = 50, WriteTimeout = 500 };
        _port.Open();
    }

    public void Write(byte[] data) => _port.Write(data, 0, data.Length);

    public int Read(byte[] buffer, int offset, int count, int timeoutMs)
    {
        _port.ReadTimeout = Math.Max(1, timeoutMs);
        try { return _port.Read(buffer, offset, count); }
        catch (System.TimeoutException) { return 0; }
    }

    public void DiscardInput() => _port.DiscardInBuffer();
    public void Dispose() => _port.Dispose();
}

/// <summary>Modbus RTU ustası. Yanıt uzunluğu fonksiyon koduna göre çözülür, CRC doğrulanır.</summary>
public sealed class ModbusRtuMaster(IRtuTransport transport, string description) : ModbusMasterBase
{
    public override bool IsConnected => transport.IsOpen;
    public override string Description => description;

    protected override Task<byte[]> TransactCoreAsync(byte unit, byte[] pdu, CancellationToken ct)
        => Task.Run(() => Transact(unit, pdu, ct), ct);

    private byte[] Transact(byte unit, byte[] pdu, CancellationToken ct)
    {
        var adu = RtuFrame.Build(unit, pdu);
        transport.DiscardInput();
        var gap = RtuFrame.InterFrameDelayMs(transport.Baud);
        var sw = Stopwatch.StartNew();
        while (sw.Elapsed.TotalMilliseconds < gap) Thread.SpinWait(50);
        Raise(FrameDirection.Tx, adu);
        transport.Write(adu);
        if (unit == 0) return pdu; // yayın: yanıt beklenmez

        var buf = new byte[256];
        int got = 0, expected = -1;
        var deadline = Stopwatch.StartNew();
        while (expected < 0 || got < expected)
        {
            ct.ThrowIfCancellationRequested();
            int remaining = (int)(Timeout.TotalMilliseconds - deadline.Elapsed.TotalMilliseconds);
            if (remaining <= 0)
            {
                if (got > 0) Raise(FrameDirection.Rx, buf[..got]);
                throw new TimeoutException(got == 0
                    ? $"No response within {Timeout.TotalMilliseconds:0} ms"
                    : $"Incomplete response ({got} bytes) within {Timeout.TotalMilliseconds:0} ms");
            }
            int want = expected < 0 ? (got < 3 ? 3 - got : 1) : expected - got;
            int n = transport.Read(buf, got, Math.Min(want, buf.Length - got), Math.Min(remaining, 50));
            got += n;
            if (expected < 0 && got >= 2)
            {
                expected = RtuFrame.ExpectedResponseLength(buf.AsSpan(0, got));
                if (expected > buf.Length) throw new ModbusProtocolException("Response too long");
            }
        }
        var frame = buf[..got];
        Raise(FrameDirection.Rx, frame);
        return RtuFrame.Parse(frame, unit);
    }

    public override void Dispose() => transport.Dispose();
}
