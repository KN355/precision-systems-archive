using ReduktorHesap.Core;

namespace ReduktorHesap.Infrastructure;

/// <summary>Arayüzdeki durum seviyesi (renk seçimi için).</summary>
public enum Level { Idle, Ok, Info, Warn, Err }

public static class LevelExt
{
    public static Level ToLevel(this CheckState s) => s switch
    {
        CheckState.Ok => Level.Ok,
        CheckState.Warn => Level.Warn,
        _ => Level.Err,
    };
}
