using System.Collections.ObjectModel;
using System.Globalization;
using System.IO;
using System.Text;
using System.Windows.Input;
using System.Windows.Media.Imaging;
using Microsoft.Win32;
using ReduktorHesap.Core;
using ReduktorHesap.Infrastructure;

namespace ReduktorHesap.ViewModels;

public sealed record StatRow(string Label, string Value);
public sealed record KpiCard(string Label, string Value, string Unit, string Sub);
public sealed record SafetyRow(string Title, string Detail, double Safety, string SafetyText, double Required, Level Level, string StateText);
public sealed record CheckRow(string Text, Level Level, string StateText);
public sealed record DimRow(string Gear, string Z, string D, string Da, string Df, string Db);

public sealed class ModuleOption(double value)
{
    public double Value { get; } = value;
    public override string ToString() => Value.ToString("0.##", Loc.Instance.Culture);
}

public sealed class MaterialOption(Material m) : Observable
{
    public Material Material { get; } = m;
    public string Name => Material.Name(Loc.Instance.IsEnglish);
    public void Refresh() => Raise(nameof(Name));
    public override string ToString() => Name;
}

public sealed class CandidateRow : Observable
{
    public Candidate C { get; }
    public string Zs => C.Zs.ToString(CultureInfo.InvariantCulture);
    public string Zp => C.Zp.ToString(CultureInfo.InvariantCulture);
    public string Zr => C.Zr.ToString(CultureInfo.InvariantCulture);
    public string Ratio { get; }
    public string Error { get; }
    public string Hunt { get; }
    public Level HuntLevel { get; }
    public string Gap { get; }
    public string Od { get; }
    public ICommand ApplyCommand { get; }
    private bool _isCurrent;
    public bool IsCurrent { get => _isCurrent; set => Set(ref _isCurrent, value); }

    public CandidateRow(Candidate c, double module, Action<Candidate> apply)
    {
        C = c;
        var L = Loc.Instance;
        var k = L.Culture;
        Ratio = c.Ratio.ToString("0.0000", k);
        Error = (c.RelativeError >= 0 ? "+" : "−") + Math.Abs(c.RelativeError * 100).ToString("0.00", k) + " %";
        Hunt = c.Hunting ? L["hunt_yes"] : L.F("hunt_no", GearMath.Gcd(c.Zs, c.Zp));
        HuntLevel = c.Hunting ? Level.Ok : Level.Idle;
        Gap = (c.NeighborGapModules * module).ToString("0.0", k) + " mm";
        Od = c.OuterDiameter(module).ToString("0", k) + " mm";
        ApplyCommand = new RelayCommand(() => apply(c));
    }
}

public sealed class MainViewModel : Observable
{
    private static Loc L => Loc.Instance;
    private static CultureInfo K => Loc.Instance.Culture;

    public MainViewModel()
    {
        Modules = Core.Modules.Standard.Select(m => new ModuleOption(m)).ToList();
        _module = Modules.First(m => m.Value == 3.0);
        MaterialOptions = Materials.All.Select(m => new MaterialOption(m)).ToList();
        _sunMat = MaterialOptions.First(m => m.Material.Key == "16MnCr5");
        _ringMat = MaterialOptions.First(m => m.Material.Key == "42CrMo4-N");
        BearingOptions = Bearings.All;
        _bearing = Bearings.ByCode("6304");

        ResetTexts();
        SaveDxfCommand = new RelayCommand(SaveDxf, () => Result != null);
        SavePdfCommand = new RelayCommand(() => _ = SavePdfAsync(), () => Result != null && !_pdfBusy);
        RefreshReportCommand = new RelayCommand(() => { _reportFor = null; _ = EnsureReportAsync(); }, () => Result != null);
        ShowCandidatesCommand = new RelayCommand(() => RequestTab?.Invoke("aday"));

        L.LanguageChanged += () =>
        {
            foreach (var m in MaterialOptions) m.Refresh();
            ResetTexts(keepValues: true);
            Raise(nameof(IsEnglish)); Raise(nameof(IsTurkish));
            _reportFor = null;
            Recompute();
            RefreshCandidates();
            if (ReportVisible) _ = EnsureReportAsync();
        };

        Recompute();
        RefreshCandidates();
        StatusText = L["sb_ready"];
    }

    public event Action<string>? RequestTab;

    // ================= Dil =================
    public bool IsEnglish { get => L.IsEnglish; set { if (value) L.SetEnglish(true); } }
    public bool IsTurkish { get => !L.IsEnglish; set { if (value) L.SetEnglish(false); } }

    // ================= Girdiler =================
    private string _powerText = "", _rpmText = "", _ratioText = "", _zsText = "", _zpText = "", _faceText = "",
                   _kaText = "", _kgText = "", _etaText = "", _lifeText = "";

    private double _power = 11, _rpm = 1450, _target = 5.0, _face = 30, _ka = 1.25, _kg = 1.15, _eta = 0.97, _life = 20000;
    private int _zs = 18, _zp = 27, _planets = 3, _perPlanet = 2;

    private void ResetTexts(bool keepValues = false)
    {
        _powerText = N(_power, "0.##"); _rpmText = N(_rpm, "0.##"); _ratioText = N(_target, "0.###");
        _zsText = _zs.ToString(CultureInfo.InvariantCulture); _zpText = _zp.ToString(CultureInfo.InvariantCulture);
        _faceText = N(_face, "0.##"); _kaText = N(_ka, "0.00"); _kgText = N(_kg, "0.00"); _etaText = N(_eta, "0.00");
        _lifeText = N(_life, "0");
        if (keepValues)
            foreach (var p in new[] { nameof(PowerText), nameof(RpmText), nameof(TargetRatioText), nameof(ZsText), nameof(ZpText),
                                      nameof(FaceText), nameof(KaText), nameof(KgText), nameof(EtaText), nameof(LifeText) })
                Raise(p);
    }

    public string PowerText { get => _powerText; set { if (Set(ref _powerText, value)) Recompute(); } }
    public string RpmText { get => _rpmText; set { if (Set(ref _rpmText, value)) Recompute(); } }
    public string TargetRatioText { get => _ratioText; set { if (Set(ref _ratioText, value)) { Recompute(); RefreshCandidates(); } } }
    public string ZsText { get => _zsText; set { if (Set(ref _zsText, value)) Recompute(); } }
    public string ZpText { get => _zpText; set { if (Set(ref _zpText, value)) Recompute(); } }
    public string FaceText { get => _faceText; set { if (Set(ref _faceText, value)) Recompute(); } }
    public string KaText { get => _kaText; set { if (Set(ref _kaText, value)) Recompute(); } }
    public string KgText { get => _kgText; set { if (Set(ref _kgText, value)) Recompute(); } }
    public string EtaText { get => _etaText; set { if (Set(ref _etaText, value)) Recompute(); } }
    public string LifeText { get => _lifeText; set { if (Set(ref _lifeText, value)) Recompute(); } }

    public bool IsN3 { get => _planets == 3; set { if (value) SetPlanets(3); } }
    public bool IsN4 { get => _planets == 4; set { if (value) SetPlanets(4); } }
    public bool IsN5 { get => _planets == 5; set { if (value) SetPlanets(5); } }
    private void SetPlanets(int n)
    {
        if (_planets == n) return;
        _planets = n;
        Raise(nameof(IsN3)); Raise(nameof(IsN4)); Raise(nameof(IsN5));
        Recompute();
        RefreshCandidates();
    }

    public IReadOnlyList<ModuleOption> Modules { get; }
    private ModuleOption _module;
    public ModuleOption SelectedModule { get => _module; set { if (value != null && Set(ref _module, value)) { Recompute(); RefreshCandidates(); } } }

    public IReadOnlyList<MaterialOption> MaterialOptions { get; }
    private MaterialOption _sunMat, _ringMat;
    public MaterialOption SunMaterial { get => _sunMat; set { if (value != null && Set(ref _sunMat, value)) Recompute(); } }
    public MaterialOption RingMaterial { get => _ringMat; set { if (value != null && Set(ref _ringMat, value)) Recompute(); } }
    public string SunMaterialDetail => MatDetail(_sunMat.Material);
    public string RingMaterialDetail => MatDetail(_ringMat.Material);
    private static string MatDetail(Material m) => L.F("mat_limits", N(m.SigmaHlim, "0"), N(m.SigmaFlim, "0"), m.Treatment);

    public IReadOnlyList<Bearing> BearingOptions { get; }
    private bool _bearingAuto = true;
    public bool BearingAuto { get => _bearingAuto; set { if (Set(ref _bearingAuto, value)) { Raise(nameof(BearingManual)); Recompute(); } } }
    public bool BearingManual => !_bearingAuto;
    private Bearing? _bearing;
    public Bearing? SelectedBearing { get => _bearing; set { if (Set(ref _bearing, value) && !_bearingAuto) Recompute(); } }
    public bool IsOneBearing { get => _perPlanet == 1; set { if (value && _perPlanet != 1) { _perPlanet = 1; Raise(nameof(IsTwoBearings)); Raise(); Recompute(); } } }
    public bool IsTwoBearings { get => _perPlanet == 2; set { if (value && _perPlanet != 2) { _perPlanet = 2; Raise(nameof(IsOneBearing)); Raise(); Recompute(); } } }

    // ================= Çizim =================
    private bool _isAnimating = true;
    public bool IsAnimating { get => _isAnimating; set => Set(ref _isAnimating, value); }
    private double _speed = 0.5;
    public double Speed { get => _speed; set => Set(ref _speed, value); }
    private double _sunAngle = 0.35;
    public double SunAngle { get => _sunAngle; set => Set(ref _sunAngle, value); }

    // ================= Sonuçlar =================
    private AnalysisResult? _result;
    public AnalysisResult? Result { get => _result; private set => Set(ref _result, value); }
    private PlanetStage? _stage;
    public PlanetStage? Stage { get => _stage; private set => Set(ref _stage, value); }

    private string? _inputError;
    public string? InputError { get => _inputError; private set { if (Set(ref _inputError, value)) Raise(nameof(HasInputError)); } }
    public bool HasInputError => _inputError != null;

    public string ZrText { get; private set; } = "";
    public string ActualRatioText { get; private set; } = "";
    public Level RatioLevel { get; private set; }

    public string RatioChip { get; private set; } = "";
    public string SfChip { get; private set; } = "";
    public Level SfLevel { get; private set; }
    public string ShChip { get; private set; } = "";
    public Level ShLevel { get; private set; }
    public string L10Chip { get; private set; } = "";
    public Level L10Level { get; private set; }
    public string OverallText { get; private set; } = "";
    public Level OverallLevel { get; private set; }

    public ObservableCollection<KpiCard> Kpis { get; } = [];
    public ObservableCollection<StatRow> KinRows { get; } = [];
    public ObservableCollection<SafetyRow> BendingRows { get; } = [];
    public ObservableCollection<SafetyRow> ContactRows { get; } = [];
    public ObservableCollection<StatRow> BearingRows { get; } = [];
    public ObservableCollection<CheckRow> GeometryRows { get; } = [];
    public ObservableCollection<DimRow> DimRows { get; } = [];
    public ObservableCollection<StatRow> StageFacts { get; } = [];
    private SafetyRow? _bearingBar;
    public SafetyRow? BearingBar { get => _bearingBar; private set => Set(ref _bearingBar, value); }
    public string BearingHeadline { get; private set; } = "";
    public string BearingFitText { get; private set; } = "";
    public Level BearingFitLevel { get; private set; }

    private static string N(double v, string f) => v.ToString(f, K);

    private bool TryNum(string text, string labelKey, double min, double max, out double v, List<string> errs)
    {
        var t = (text ?? "").Trim().Replace(" ", "").Replace(',', '.');
        if (!double.TryParse(t, NumberStyles.Float, CultureInfo.InvariantCulture, out v) || double.IsNaN(v))
        {
            errs.Add(L.F("err_number", L[labelKey]));
            return false;
        }
        if (v < min || v > max)
        {
            errs.Add(L.F("err_range", L[labelKey], N(min, "0.###"), N(max, "0.###")));
            return false;
        }
        return true;
    }

    private bool TryInt(string text, string labelKey, int min, int max, out int v, List<string> errs)
    {
        if (!int.TryParse((text ?? "").Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out v))
        {
            errs.Add(L.F("err_int", L[labelKey]));
            return false;
        }
        if (v < min || v > max)
        {
            errs.Add(L.F("err_range", L[labelKey], min, max));
            return false;
        }
        return true;
    }

    private void Recompute()
    {
        var errs = new List<string>();
        if (TryNum(_powerText, "power", 0.01, 5000, out var p, errs)) _power = p;
        if (TryNum(_rpmText, "rpm", 1, 30000, out var n, errs)) _rpm = n;
        if (TryNum(_ratioText, "target_ratio", 2.2, 20, out var t, errs)) _target = t;
        if (TryInt(_zsText, "zs", 6, 300, out var zs, errs)) _zs = zs;
        if (TryInt(_zpText, "zp", 6, 300, out var zp, errs)) _zp = zp;
        if (TryNum(_faceText, "face", 1, 1000, out var b, errs)) _face = b;
        if (TryNum(_kaText, "ka", 1, 3, out var ka, errs)) _ka = ka;
        if (TryNum(_kgText, "kg", 1, 2, out var kg, errs)) _kg = kg;
        if (TryNum(_etaText, "eta", 0.5, 1, out var eta, errs)) _eta = eta;
        if (TryNum(_lifeText, "life", 100, 1_000_000, out var life, errs)) _life = life;

        if (errs.Count > 0)
        {
            InputError = errs[0] + " · " + L["input_hint"];
            return;
        }

        var input = new DesignInput
        {
            PowerKw = _power, InputRpm = _rpm, TargetRatio = _target, Planets = _planets,
            Zs = _zs, Zp = _zp, Module = _module.Value, FaceWidth = _face,
            SunMaterial = _sunMat.Material.Key, RingMaterial = _ringMat.Material.Key,
            KA = _ka, KGamma = _kg, Efficiency = _eta,
            BearingCode = _bearingAuto ? null : _bearing?.Code,
            BearingsPerPlanet = _perPlanet, TargetLifeHours = _life,
        };

        AnalysisResult r;
        try { r = Analyzer.Run(input); }
        catch (Exception ex)
        {
            InputError = L.F("err_calc", ex.Message) + " · " + L["input_hint"];
            return;
        }
        InputError = null;
        Result = r;
        Stage = r.Stage;
        Fill(r);
        MarkCurrentCandidate();
        _reportStale = true;
        if (ReportVisible) ScheduleReport();
    }

    private void Fill(AnalysisResult r)
    {
        var s = r.Stage;
        ZrText = s.Zr.ToString(CultureInfo.InvariantCulture);
        ActualRatioText = N(r.Ratio, "0.000") + "  (" + (r.RatioError >= 0 ? "+" : "−") + N(Math.Abs(r.RatioError * 100), "0.00") + " %)";
        RatioLevel = Math.Abs(r.RatioError) <= 0.01 ? Level.Ok : Math.Abs(r.RatioError) <= 0.03 ? Level.Warn : Level.Err;

        RatioChip = L.F("chip_ratio", N(r.Ratio, "0.000"));
        SfChip = L.F("chip_sf", N(r.MinBendingSafety, "0.00"));
        SfLevel = r.Bending.Select(x => x.State).Max().ToLevel();
        ShChip = L.F("chip_sh", N(r.MinContactSafety, "0.00"));
        ShLevel = r.Contact.Select(x => x.State).Max().ToLevel();
        L10Chip = L.F("chip_l10", r.Bearing.Bearing is null ? "—" : FormatHours(r.Bearing.L10Hours));
        L10Level = r.Bearing.State.ToLevel();
        OverallText = StateText(r.Overall);
        OverallLevel = r.Overall.ToLevel();

        // Hareket ve kuvvet
        Kpis.Clear();
        Kpis.Add(new KpiCard(L["k_ratio"], N(r.Ratio, "0.000"), "", L["k_err"] + " " + (r.RatioError >= 0 ? "+" : "−") + N(Math.Abs(r.RatioError * 100), "0.00") + " %"));
        Kpis.Add(new KpiCard(L["k_tout"], N(r.OutputTorque, "0.0"), L["u_nm"], L["k_tin"] + " " + N(r.InputTorque, "0.00") + " " + L["u_nm"]));
        Kpis.Add(new KpiCard(L["k_nout"], N(r.OutputRpm, "0.0"), L["u_rpm"], L["k_pout"] + " " + N(r.OutputPowerKw, "0.00") + " " + L["u_kw"]));
        Kpis.Add(new KpiCard(L["k_ft"], N(r.TangentialForce, "0"), L["u_n"], "Kv " + N(r.Kv, "0.000") + " · v " + N(r.PitchVelocity, "0.00") + " " + L["u_ms"]));

        KinRows.Clear();
        KinRows.Add(new StatRow(L["k_tin"], N(r.InputTorque, "0.00") + " " + L["u_nm"]));
        KinRows.Add(new StatRow(L["k_v"], N(r.PitchVelocity, "0.00") + " " + L["u_ms"]));
        KinRows.Add(new StatRow(L["k_kv"], N(r.Kv, "0.000")));

        BendingRows.Clear();
        foreach (var x in r.Bending)
            BendingRows.Add(new SafetyRow(L["gear_" + x.Gear],
                L.F("bend_row", N(x.SigmaF, "0"), N(x.SigmaFP, "0"), x.Z, N(x.Y, "0.000")),
                x.Safety, N(x.Safety, "0.00"), DesignInput.MinSafetyBending, x.State.ToLevel(), StateText(x.State)));

        ContactRows.Clear();
        foreach (var x in r.Contact)
            ContactRows.Add(new SafetyRow(L["mesh_" + x.Mesh],
                L.F("contact_row", N(x.SigmaH, "0"), N(x.SigmaHlim, "0"), N(x.U, "0.000")),
                x.Safety, N(x.Safety, "0.00"), DesignInput.MinSafetyContact, x.State.ToLevel(), StateText(x.State)));

        // Rulman
        var bc = r.Bearing;
        BearingRows.Clear();
        if (bc.Bearing is { } br)
        {
            BearingHeadline = br.ToString() + "  ·  " + (bc.Auto ? L["b_auto"] : L["b_manual"]);
            BearingRows.Add(new StatRow(L["b_c"], N(br.C_kN, "0.0") + " kN"));
            BearingRows.Add(new StatRow(L["b_load"], N(bc.LoadPerBearingN, "0") + " " + L["u_n"] + "  ×" + bc.Count));
            BearingRows.Add(new StatRow(L["b_rpm"], N(bc.RelativeRpm, "0") + " " + L["u_rpm"]));
            BearingBar = new SafetyRow(L["b_life"], L.F("b_life_row", FormatHours(bc.L10Hours), N(bc.TargetHours, "N0")),
                bc.TargetHours > 0 ? bc.L10Hours / bc.TargetHours : 0, "×" + N(bc.TargetHours > 0 ? bc.L10Hours / bc.TargetHours : 0, "0.00"),
                1.0, bc.State.ToLevel(), StateText(bc.State));
            BearingFitText = bc.Fits ? L.F("b_fit", N(bc.MaxOuterDiameter, "0.0")) : L.F("b_nofit", N(bc.MaxOuterDiameter, "0.0"));
            BearingFitLevel = bc.Fits ? Level.Ok : Level.Err;
        }
        else
        {
            BearingHeadline = "—";
            BearingBar = new SafetyRow(L["b_life"], "—", 0, "—", 1.0, Level.Err, StateText(CheckState.Fail));
            BearingFitText = L.F("b_none", N(bc.MaxOuterDiameter, "0.0"));
            BearingFitLevel = Level.Err;
        }

        GeometryRows.Clear();
        foreach (var (key, ok) in r.GeometryChecks())
            GeometryRows.Add(new CheckRow(L["chk_" + key], ok ? Level.Ok : Level.Err, ok ? L["state_ok"] : L["state_fail"]));

        // Ölçüler
        DimRows.Clear();
        AddDim(L["gear_sun"], s.Sun);
        AddDim(L["gear_planet"] + " ×" + s.Planets, s.Planet);
        AddDim(L["gear_ring"], s.Ring);

        StageFacts.Clear();
        StageFacts.Add(new StatRow(L["center_distance"], N(s.CenterDistance, "0.00") + " mm"));
        StageFacts.Add(new StatRow(L["ring_outer"], N(2 * s.RingOuterRadius, "0.0") + " mm"));
        StageFacts.Add(new StatRow(L["neighbor_gap"], N(s.NeighborGap, "0.00") + " mm"));
        StageFacts.Add(new StatRow(L["eps_sp"], N(s.ContactRatioSunPlanet, "0.000")));
        StageFacts.Add(new StatRow(L["eps_pr"], N(s.ContactRatioPlanetRing, "0.000")));
        StageFacts.Add(new StatRow(L["carrier_turn"], N(360.0 / s.Ratio, "0.0") + "°"));

        foreach (var name in new[] { nameof(ZrText), nameof(ActualRatioText), nameof(RatioLevel), nameof(RatioChip), nameof(SfChip), nameof(SfLevel),
                                     nameof(ShChip), nameof(ShLevel), nameof(L10Chip), nameof(L10Level), nameof(OverallText), nameof(OverallLevel),
                                     nameof(SunMaterialDetail), nameof(RingMaterialDetail), nameof(BearingHeadline), nameof(BearingFitText), nameof(BearingFitLevel) })
            Raise(name);
    }

    private void AddDim(string name, SpurGear g) =>
        DimRows.Add(new DimRow(name, g.Z.ToString(CultureInfo.InvariantCulture), N(g.PitchDiameter, "0.00"), N(g.TipDiameter, "0.00"),
            N(g.RootDiameter, "0.00"), N(g.BaseDiameter, "0.00")));

    private static string FormatHours(double h) =>
        double.IsInfinity(h) || h > 9.99e7 ? "> 10⁸" : h.ToString("#,0", K);

    private static string StateText(CheckState s) => s switch
    {
        CheckState.Ok => L["state_ok"],
        CheckState.Warn => L["state_warn"],
        _ => L["state_fail"],
    };

    // ================= Adaylar =================
    public ObservableCollection<CandidateRow> Candidates { get; } = [];
    public string CandidateDesc { get; private set; } = "";
    public string CandidateCount { get; private set; } = "";
    public string CandidateFoot { get; private set; } = "";
    public bool HasCandidates => Candidates.Count > 0;

    private void RefreshCandidates()
    {
        Candidates.Clear();
        try
        {
            foreach (var c in ToothSearch.Find(_target, _planets))
                Candidates.Add(new CandidateRow(c, _module.Value, Apply));
        }
        catch (ArgumentOutOfRangeException) { }
        CandidateDesc = L.F("cand_desc", N(_target, "0.###"), _planets);
        CandidateCount = L.F("cand_count", Candidates.Count);
        CandidateFoot = L.F("cand_foot", _module.ToString());
        MarkCurrentCandidate();
        Raise(nameof(CandidateDesc)); Raise(nameof(CandidateCount)); Raise(nameof(CandidateFoot)); Raise(nameof(HasCandidates));
    }

    private void MarkCurrentCandidate()
    {
        foreach (var c in Candidates) c.IsCurrent = c.C.Zs == _zs && c.C.Zp == _zp;
    }

    public void Apply(Candidate c)
    {
        _zsText = c.Zs.ToString(CultureInfo.InvariantCulture);
        _zpText = c.Zp.ToString(CultureInfo.InvariantCulture);
        Raise(nameof(ZsText)); Raise(nameof(ZpText));
        Recompute();
        StatusText = L.F("applied_msg", c.Zs, c.Zp, c.Zr);
    }

    // ================= Rapor =================
    public ObservableCollection<BitmapSource> ReportPages { get; } = [];
    private bool _reportBusy;
    public bool ReportBusy { get => _reportBusy; private set => Set(ref _reportBusy, value); }
    private string _reportInfo = "";
    public string ReportInfo { get => _reportInfo; private set => Set(ref _reportInfo, value); }
    private bool _reportVisible;
    public bool ReportVisible
    {
        get => _reportVisible;
        set { if (Set(ref _reportVisible, value) && value) ScheduleReport(); }
    }

    private bool _reportStale = true;
    private AnalysisResult? _reportFor;
    private int _reportVersion;
    private CancellationTokenSource? _debounce;

    private void ScheduleReport()
    {
        _debounce?.Cancel();
        var cts = _debounce = new CancellationTokenSource();
        _ = Task.Delay(350, cts.Token).ContinueWith(t =>
        {
            if (!t.IsCanceled) _ = EnsureReportAsync();
        }, TaskScheduler.FromCurrentSynchronizationContext());
    }

    private Task? _reportTask;
    private AnalysisResult? _reportTaskFor;

    /// <summary>Önizleme sayfalarını gerekiyorsa üretir; aynı sonuç için süren üretimi paylaşır.</summary>
    public Task EnsureReportAsync()
    {
        var r = Result;
        if (r is null) return Task.CompletedTask;
        if (!_reportStale && ReferenceEquals(_reportFor, r) && ReportPages.Count > 0) return Task.CompletedTask;
        if (_reportTask is { IsCompleted: false } && ReferenceEquals(_reportTaskFor, r)) return _reportTask;
        _reportTaskFor = r;
        return _reportTask = BuildReportAsync(r);
    }

    private async Task BuildReportAsync(AnalysisResult r)
    {
        int version = ++_reportVersion;
        bool en = L.IsEnglish;
        ReportBusy = true;
        ReportInfo = L["report_building"];
        try
        {
            var stamp = DateTime.Now;
            var pages = await Task.Run(() =>
            {
                var imgs = new ReportBuilder(r, en, stamp).Images(110);
                var list = new List<BitmapSource>(imgs.Count);
                foreach (var png in imgs)
                {
                    var bi = new BitmapImage();
                    bi.BeginInit();
                    bi.CacheOption = BitmapCacheOption.OnLoad;
                    bi.StreamSource = new MemoryStream(png);
                    bi.EndInit();
                    bi.Freeze();
                    list.Add(bi);
                }
                return list;
            });
            if (version != _reportVersion) return;
            ReportPages.Clear();
            foreach (var pg in pages) ReportPages.Add(pg);
            _reportFor = r;
            _reportStale = false;
            ReportInfo = L.F("report_pages", pages.Count, stamp.ToString("g", K));
        }
        catch (Exception ex)
        {
            if (version == _reportVersion) ReportInfo = L.F("err_calc", ex.Message);
        }
        finally
        {
            if (version == _reportVersion) ReportBusy = false;
        }
    }

    // ================= Dosya =================
    public ICommand SaveDxfCommand { get; }
    public ICommand SavePdfCommand { get; }
    public ICommand RefreshReportCommand { get; }
    public ICommand ShowCandidatesCommand { get; }
    private bool _pdfBusy;

    private string _statusText = "";
    public string StatusText { get => _statusText; set => Set(ref _statusText, value); }
    private Level _statusLevel = Level.Ok;
    public Level StatusLevel { get => _statusLevel; set => Set(ref _statusLevel, value); }

    private string FileStem()
    {
        var s = Result!.Stage;
        return $"{L["file_stem"]}-{s.Zs}-{s.Zp}-{s.Zr}-m{s.Module.ToString("0.##", CultureInfo.InvariantCulture)}";
    }

    private void SaveDxf()
    {
        if (Result is null) return;
        var dlg = new SaveFileDialog { Filter = L["dlg_dxf"], FileName = FileStem() + ".dxf", AddExtension = true, DefaultExt = ".dxf" };
        if (dlg.ShowDialog() != true) return;
        try
        {
            File.WriteAllText(dlg.FileName, DxfWriter.Write(Result.Stage, SunAngle), new UTF8Encoding(false));
            StatusText = L.F("saved", dlg.FileName);
            StatusLevel = Level.Ok;
        }
        catch (Exception ex)
        {
            StatusText = L.F("save_err", ex.Message);
            StatusLevel = Level.Err;
        }
    }

    private async Task SavePdfAsync()
    {
        var r = Result;
        if (r is null) return;
        var dlg = new SaveFileDialog { Filter = L["dlg_pdf"], FileName = FileStem() + ".pdf", AddExtension = true, DefaultExt = ".pdf" };
        if (dlg.ShowDialog() != true) return;
        bool en = L.IsEnglish;
        _pdfBusy = true;
        try
        {
            var path = dlg.FileName;
            await Task.Run(() => new ReportBuilder(r, en).SavePdf(path));
            StatusText = L.F("saved", path);
            StatusLevel = Level.Ok;
        }
        catch (Exception ex)
        {
            StatusText = L.F("save_err", ex.Message);
            StatusLevel = Level.Err;
        }
        finally
        {
            _pdfBusy = false;
            CommandManager.InvalidateRequerySuggested();
        }
    }
}
