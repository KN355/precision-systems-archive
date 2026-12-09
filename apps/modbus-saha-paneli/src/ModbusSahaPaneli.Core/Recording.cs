using System.Globalization;
using System.Text;

namespace ModbusSahaPaneli.Core;

/// <summary>Ölçümleri CSV dosyasına yazar (virgül ayraçlı, ondalık nokta, ISO 8601 zaman).</summary>
public sealed class CsvRecorder : IDisposable
{
    private readonly StreamWriter _w;
    public string Path { get; }
    public long Rows { get; private set; }

    public const string Header = "time_iso,ch1_mA,ch1_eng,ch2_mA,ch2_eng,board_temp_C,supply_V,status_bits";

    public CsvRecorder(string path)
    {
        Path = path;
        bool exists = File.Exists(path) && new FileInfo(path).Length > 0;
        _w = new StreamWriter(new FileStream(path, FileMode.Append, FileAccess.Write, FileShare.Read), new UTF8Encoding(false));
        if (!exists) _w.WriteLine(Header);
    }

    public static string FormatRow(NodeReading r, double ch1Eng, double ch2Eng)
    {
        var c = CultureInfo.InvariantCulture;
        return string.Join(',',
            r.Time.ToString("yyyy-MM-ddTHH:mm:ss.fff", c),
            r.Ch1Ma.ToString("0.0000", c), ch1Eng.ToString("0.000", c),
            r.Ch2Ma.ToString("0.0000", c), ch2Eng.ToString("0.000", c),
            r.BoardTempC.ToString("0.00", c), r.SupplyV.ToString("0.00", c),
            ((ushort)r.Status).ToString(c));
    }

    public void Append(NodeReading r, double ch1Eng, double ch2Eng)
    {
        _w.WriteLine(FormatRow(r, ch1Eng, ch2Eng));
        Rows++;
        if (Rows % 20 == 0) _w.Flush();
    }

    public void Dispose()
    {
        _w.Flush();
        _w.Dispose();
    }
}
