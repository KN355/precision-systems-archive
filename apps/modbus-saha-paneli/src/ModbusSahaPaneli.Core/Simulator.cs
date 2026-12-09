using System.Buffers.Binary;
using System.Net;
using System.Net.Sockets;

namespace ModbusSahaPaneli.Core;

/// <summary>Düğümün register bankası ve PDU işleyicisi (uç birim tarafı). Taşımadan bağımsızdır.</summary>
public sealed class ModbusSlaveCore
{
    private readonly object _lock = new();
    private readonly ushort[] _input = new ushort[NodeMap.InputCount];
    private readonly ushort[] _holding = new ushort[NodeMap.HoldingCount];

    public ModbusSlaveCore()
    {
        _holding[NodeMap.SlaveAddress] = 1;
        _holding[NodeMap.BaudIndex] = 3; // 9600
        _holding[NodeMap.Ch1ScaleMin] = 0;
        _holding[NodeMap.Ch1ScaleMax] = 16;   // bar
        _holding[NodeMap.Ch2ScaleMin] = RegisterCodec.FromInt16(-50);
        _holding[NodeMap.Ch2ScaleMax] = 150;  // °C
        _holding[NodeMap.SampleInterval] = 100;
    }

    public byte SlaveAddress { get { lock (_lock) return (byte)_holding[NodeMap.SlaveAddress]; } }
    public ushort GetHolding(ushort offset) { lock (_lock) return _holding[offset]; }
    public ushort GetInput(ushort offset) { lock (_lock) return _input[offset]; }

    public void SetInputs(ReadOnlySpan<ushort> values)
    {
        lock (_lock) values.CopyTo(_input);
    }

    public byte[] Process(ReadOnlySpan<byte> pdu)
    {
        if (pdu.Length == 0) return ModbusPdu.ExceptionResponse(0, 0x01);
        byte fc = pdu[0];
        lock (_lock)
        {
            switch (fc)
            {
                case FunctionCodes.ReadHoldingRegisters:
                case FunctionCodes.ReadInputRegisters:
                {
                    if (pdu.Length != 5) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    ushort start = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(1));
                    ushort count = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(3));
                    if (count is < 1 or > ModbusPdu.MaxReadCount) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    var bank = fc == FunctionCodes.ReadHoldingRegisters ? _holding : _input;
                    if (start + count > bank.Length) return ModbusPdu.ExceptionResponse(fc, 0x02);
                    var r = new byte[2 + count * 2];
                    r[0] = fc;
                    r[1] = (byte)(count * 2);
                    for (int i = 0; i < count; i++)
                        BinaryPrimitives.WriteUInt16BigEndian(r.AsSpan(2 + i * 2), bank[start + i]);
                    return r;
                }
                case FunctionCodes.WriteSingleRegister:
                {
                    if (pdu.Length != 5) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    ushort addr = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(1));
                    ushort val = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(3));
                    if (addr >= _holding.Length || NodeMap.IsReservedHolding(addr)) return ModbusPdu.ExceptionResponse(fc, 0x02);
                    if (NodeMap.ValidateHoldingWrite(addr, val, o => _holding[o]) != null) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    _holding[addr] = val;
                    return pdu.ToArray();
                }
                case FunctionCodes.WriteMultipleRegisters:
                {
                    if (pdu.Length < 6) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    ushort start = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(1));
                    ushort count = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(3));
                    if (count is < 1 or > ModbusPdu.MaxWriteCount || pdu[5] != count * 2 || pdu.Length != 6 + count * 2)
                        return ModbusPdu.ExceptionResponse(fc, 0x03);
                    if (start + count > _holding.Length) return ModbusPdu.ExceptionResponse(fc, 0x02);
                    var staged = (ushort[])_holding.Clone();
                    for (int i = 0; i < count; i++)
                    {
                        ushort a = (ushort)(start + i);
                        if (NodeMap.IsReservedHolding(a)) return ModbusPdu.ExceptionResponse(fc, 0x02);
                        staged[a] = BinaryPrimitives.ReadUInt16BigEndian(pdu.Slice(6 + i * 2));
                    }
                    // Tüm blok yazıldıktan sonraki durumla doğrula (min/max çifti birlikte yazılabilsin)
                    for (int i = 0; i < count; i++)
                    {
                        ushort a = (ushort)(start + i);
                        if (NodeMap.ValidateHoldingWrite(a, staged[a], o => staged[o]) != null) return ModbusPdu.ExceptionResponse(fc, 0x03);
                    }
                    Array.Copy(staged, _holding, _holding.Length);
                    var r = new byte[5];
                    pdu[..5].CopyTo(r);
                    return r;
                }
                default:
                    return ModbusPdu.ExceptionResponse(fc, 0x01);
            }
        }
    }
}

/// <summary>
/// Sensör düğümü benzetimi: iki 4–20 mA kanal (gürültü + yavaş eğilim), kart sıcaklığı, besleme gerilimi.
/// Kanal 2 belirli aralıklarla ölçüm aralığı dışına çıkar (aşırı akım ya da açık devre) ve alarm üretir.
/// Modbus TCP uç birimi olarak 127.0.0.1:5020'de yayın yapar.
/// </summary>
public sealed class NodeSimulator : IDisposable
{
    public const int DefaultPort = 5020;
    private readonly Random _rng;
    private TcpListener? _listener;
    private CancellationTokenSource? _cts;
    private Timer? _timer;
    private DateTime _lastTick;
    private double _t;            // benzetim zamanı, s
    private double _walk1, _walk2;
    private double _nextEvent = 12, _eventStart = -1;
    private int _eventIndex;
    private readonly object _stepLock = new();

    public ModbusSlaveCore Core { get; } = new();
    public bool IsRunning => _listener != null;
    public int Port { get; private set; }
    /// <summary>Benzetim zamanı çarpanı (1 = gerçek zaman).</summary>
    public double Speed { get; set; } = 1.0;
    public int ConnectedClients;

    public NodeSimulator(int seed = 7) { _rng = new Random(seed); Step(0); }

    public void Start(int port = DefaultPort)
    {
        if (IsRunning) return;
        var l = new TcpListener(IPAddress.Loopback, port);
        l.Start();
        _listener = l;
        Port = port;
        _cts = new CancellationTokenSource();
        _lastTick = DateTime.UtcNow;
        _timer = new Timer(_ => Tick(), null, 0, 20);
        _ = AcceptLoop(l, _cts.Token);
    }

    public void Stop()
    {
        _cts?.Cancel();
        _timer?.Dispose();
        _timer = null;
        try { _listener?.Stop(); } catch { /* yok say */ }
        _listener = null;
    }

    private void Tick()
    {
        var now = DateTime.UtcNow;
        double interval = Math.Max(10, (int)Core.GetHolding(NodeMap.SampleInterval)) / 1000.0;
        double dt = (now - _lastTick).TotalSeconds;
        if (dt < interval) return;
        _lastTick = now;
        lock (_stepLock) Step(dt * Speed);
    }

    /// <summary>Modeli dt benzetim saniyesi ilerletir ve giriş registerlarını günceller.</summary>
    public void Step(double dt)
    {
        _t += dt;
        double Gauss() => Math.Sqrt(-2 * Math.Log(1 - _rng.NextDouble())) * Math.Cos(2 * Math.PI * _rng.NextDouble());
        // Ornstein–Uhlenbeck rastgele yürüyüşü: yavaş, sınırlı sapma
        double k = Math.Min(1, dt / 20.0);
        _walk1 += -_walk1 * k + Gauss() * 0.35 * Math.Sqrt(Math.Max(dt, 1e-3));
        _walk2 += -_walk2 * k + Gauss() * 0.25 * Math.Sqrt(Math.Max(dt, 1e-3));

        double ch1 = 12.6 + 2.1 * Math.Sin(2 * Math.PI * _t / 75) + 0.6 * Math.Sin(2 * Math.PI * _t / 17 + 0.7) + _walk1 + Gauss() * 0.025;
        double ch2 = 9.4 + 1.4 * Math.Sin(2 * Math.PI * _t / 120 + 1.3) + _walk2 + Gauss() * 0.02;

        // Aralık dışı olay: kanal 2 sırayla aşırı akım / açık devre
        if (_eventStart < 0 && _t >= _nextEvent) { _eventStart = _t; }
        if (_eventStart >= 0)
        {
            double e = _t - _eventStart, dur = 7.0;
            double target = _eventIndex % 2 == 0 ? 21.9 : 2.4;
            double w = e < 1.2 ? e / 1.2 : e > dur - 1.2 ? Math.Max(0, (dur - e) / 1.2) : 1.0;
            ch2 = ch2 + (target - ch2) * w;
            if (e >= dur)
            {
                _eventStart = -1;
                _eventIndex++;
                _nextEvent = _t + 30 + _rng.NextDouble() * 20;
            }
        }
        ch1 = Math.Clamp(ch1, 3.9, 20.3);
        ch2 = Math.Clamp(ch2, 0.0, 23.5);

        double temp = 41.5 + 3.5 * Math.Sin(2 * Math.PI * _t / 400) + Gauss() * 0.05;
        double supply = 24.08 + 0.04 * Math.Sin(2 * Math.PI * _t / 33) + Gauss() * 0.01;

        var status = NodeStatus.None;
        if (ch1 < LoopScaling.OpenLoopMa) status |= NodeStatus.Ch1OpenLoop;
        if (ch2 < LoopScaling.OpenLoopMa) status |= NodeStatus.Ch2OpenLoop;
        if (ch1 > LoopScaling.OvercurrentMa || ch2 > LoopScaling.OvercurrentMa) status |= NodeStatus.Overcurrent;

        Span<ushort> regs = stackalloc ushort[NodeMap.InputCount];
        (regs[0], regs[1]) = RegisterCodec.FromFloat((float)ch1);
        (regs[2], regs[3]) = RegisterCodec.FromFloat((float)ch2);
        (regs[4], regs[5]) = RegisterCodec.FromFloat((float)temp);
        regs[6] = (ushort)Math.Round(supply * 100);
        regs[7] = (ushort)status;
        Core.SetInputs(regs);
    }

    private async Task AcceptLoop(TcpListener l, CancellationToken ct)
    {
        while (!ct.IsCancellationRequested)
        {
            TcpClient c;
            try { c = await l.AcceptTcpClientAsync(ct).ConfigureAwait(false); }
            catch { return; }
            _ = Serve(c, ct);
        }
    }

    private async Task Serve(TcpClient client, CancellationToken ct)
    {
        Interlocked.Increment(ref ConnectedClients);
        try
        {
            using (client)
            {
                client.NoDelay = true;
                var s = client.GetStream();
                var head = new byte[7];
                while (!ct.IsCancellationRequested)
                {
                    await s.ReadExactlyAsync(head, ct).ConfigureAwait(false);
                    var (tid, proto, len, unit) = MbapFrame.ParseHeader(head);
                    if (proto != 0 || len < 2 || len > 254) return;
                    var pdu = new byte[len - 1];
                    await s.ReadExactlyAsync(pdu, ct).ConfigureAwait(false);
                    byte[] resp = unit == Core.SlaveAddress || unit == 0xFF
                        ? Core.Process(pdu)
                        : ModbusPdu.ExceptionResponse(pdu.Length > 0 ? pdu[0] : (byte)0, 0x0B);
                    await Task.Delay(1 + Random.Shared.Next(4), ct).ConfigureAwait(false); // gerçekçi yanıt gecikmesi
                    await s.WriteAsync(MbapFrame.Build(tid, unit, resp), ct).ConfigureAwait(false);
                }
            }
        }
        catch { /* istemci koptu */ }
        finally { Interlocked.Decrement(ref ConnectedClients); }
    }

    public void Dispose() => Stop();
}
