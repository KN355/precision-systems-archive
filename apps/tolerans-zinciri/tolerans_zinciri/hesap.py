"""Tek boyutlu tolerans zinciri hesabı.

Her halka bir nominal ölçü, üst (+) ve alt (−) tolerans, yön (+1 / −1) ve dağılım taşır.
Boşluk (kapanış ölçüsü) = Σ yön·ölçü.

Yöntemler:
  * En kötü durum (WC): orta değer ± Σh
  * RSS: orta değer ± √Σh²  (her toleransın ±3σ olduğu varsayılır)
  * Değiştirilmiş RSS (Bender): orta değer ± 1,5·√Σh², en kötü durumu aşmaz
  * Monte Carlo: her halkadan numpy ile örnek çekilir, sabit tohumla tekrarlanabilir

Burada h yarı tolerans genişliğidir: h = (üst + alt) / 2. Orta değer = nominal + (üst − alt) / 2.

İstatistik model (RSS/MRSS ve katkılar için):
  normal      σ = h / (3·Cp), ortalama Cpk < Cp ise üst sınıra doğru 3σ(Cp − Cpk) kayar
  düzgün      σ = T / √12   (T = tam tolerans genişliği)
  üçgen       σ = T / √24
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

DISTRIBUTIONS = ("normal", "uniform", "triangular")
SQRT12 = math.sqrt(12.0)
SQRT24 = math.sqrt(24.0)


@dataclass
class Link:
    name: str
    nominal: float
    upper: float = 0.0  # + tolerans (nominalin üstüne izin verilen)
    lower: float = 0.0  # − tolerans, pozitif sayı olarak (nominalin altına izin verilen)
    direction: int = 1  # +1 boşluğu büyütür, −1 küçültür
    dist: str = "normal"
    cp: float = 1.0
    cpk: float | None = None  # None ise Cp ile aynı (merkezli süreç)

    # -- türetilen büyüklükler --------------------------------------------
    @property
    def width(self) -> float:
        return self.upper + self.lower

    @property
    def half(self) -> float:
        return self.width / 2.0

    @property
    def mid(self) -> float:
        return self.nominal + (self.upper - self.lower) / 2.0

    @property
    def lo(self) -> float:
        return self.nominal - self.lower

    @property
    def hi(self) -> float:
        return self.nominal + self.upper

    @property
    def cpk_eff(self) -> float:
        cpk = self.cp if self.cpk is None else self.cpk
        return min(max(cpk, 0.0), self.cp)

    @property
    def sigma(self) -> float:
        if self.width <= 0:
            return 0.0
        if self.dist == "uniform":
            return self.width / SQRT12
        if self.dist == "triangular":
            return self.width / SQRT24
        cp = self.cp if self.cp > 0 else 1.0
        return self.half / (3.0 * cp)

    @property
    def shift(self) -> float:
        """Ortalamanın orta değerden kayması (yalnız normal dağılımda)."""
        if self.dist != "normal":
            return 0.0
        cp = self.cp if self.cp > 0 else 1.0
        return 3.0 * self.sigma * (cp - self.cpk_eff)

    @property
    def mean(self) -> float:
        return self.mid + self.shift

    @property
    def equivalent_cp(self) -> float:
        """Tolerans aralığının denk Cp değeri: h / 3σ."""
        s = self.sigma
        return self.half / (3.0 * s) if s > 0 else float("inf")

    def validate(self) -> list[str]:
        errs = []
        if self.upper < 0 or self.lower < 0:
            errs.append("negative_tol")
        if self.dist not in DISTRIBUTIONS:
            errs.append("bad_dist")
        if self.direction not in (1, -1):
            errs.append("bad_dir")
        if self.dist == "normal" and self.cp <= 0:
            errs.append("bad_cp")
        return errs


@dataclass
class Requirement:
    min: float | None = None
    max: float | None = None

    def out_probability(self, mean: float, sigma: float) -> float:
        """Normal varsayımıyla sınır dışı kalma olasılığı (0..1)."""
        p = 0.0
        if sigma <= 0:
            if self.min is not None and mean < self.min:
                return 1.0
            if self.max is not None and mean > self.max:
                return 1.0
            return 0.0
        if self.min is not None:
            p += _phi((self.min - mean) / sigma)
        if self.max is not None:
            p += 1.0 - _phi((self.max - mean) / sigma)
        return min(max(p, 0.0), 1.0)

    def cpk(self, mean: float, sigma: float) -> float | None:
        if sigma <= 0:
            return None
        sides = []
        if self.min is not None:
            sides.append((mean - self.min) / (3.0 * sigma))
        if self.max is not None:
            sides.append((self.max - mean) / (3.0 * sigma))
        return min(sides) if sides else None

    def contains(self, lo: float, hi: float) -> bool:
        if self.min is not None and lo < self.min - 1e-12:
            return False
        if self.max is not None and hi > self.max + 1e-12:
            return False
        return True


def _phi(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


# ---------------------------------------------------------------------------
# Sonuç yapıları
# ---------------------------------------------------------------------------
@dataclass
class MethodResult:
    key: str          # wc | rss | mrss | mc
    center: float     # aralığın merkezi (WC/RSS/MRSS: orta değer, MC: ortalama)
    lo: float
    hi: float
    sigma: float      # boşluğun standart sapması (WC için 0)
    out_fraction: float | None  # sınır dışı oranı (0..1); WC için None
    cpk: float | None
    passed: bool      # aralık gereksinim içinde mi

    @property
    def half(self) -> float:
        return (self.hi - self.lo) / 2.0

    @property
    def ppm(self) -> float | None:
        return None if self.out_fraction is None else self.out_fraction * 1e6


@dataclass
class MonteCarlo:
    samples: np.ndarray
    seed: int
    n: int
    mean: float
    std: float
    lo: float  # 0,135 yüzdelik (−3σ eşdeğeri)
    hi: float  # 99,865 yüzdelik (+3σ eşdeğeri)
    vmin: float
    vmax: float
    out_count: int

    @property
    def out_fraction(self) -> float:
        return self.out_count / self.n if self.n else 0.0


@dataclass
class Contribution:
    name: str
    variance_pct: float  # σ² payı (%)
    wc_pct: float        # h payı (%)
    sensitivity: int
    index: int  # zincirdeki sırası


@dataclass
class StackResult:
    nominal_gap: float
    mid_gap: float
    mean_gap: float
    sigma_gap: float
    wc: MethodResult
    rss: MethodResult
    mrss: MethodResult
    mc: MethodResult | None
    monte: MonteCarlo | None
    contributions: list[Contribution] = field(default_factory=list)

    def methods(self) -> list[MethodResult]:
        return [m for m in (self.wc, self.rss, self.mrss, self.mc) if m is not None]


# ---------------------------------------------------------------------------
# Hesap
# ---------------------------------------------------------------------------
def nominal_gap(links: list[Link]) -> float:
    return sum(lk.direction * lk.nominal for lk in links)


def mid_gap(links: list[Link]) -> float:
    return sum(lk.direction * lk.mid for lk in links)


def mean_gap(links: list[Link]) -> float:
    return sum(lk.direction * lk.mean for lk in links)


def sigma_gap(links: list[Link]) -> float:
    return math.sqrt(sum(lk.sigma ** 2 for lk in links))


def worst_case(links: list[Link], req: Requirement) -> MethodResult:
    mid = mid_gap(links)
    h = sum(lk.half for lk in links)
    lo, hi = mid - h, mid + h
    return MethodResult("wc", mid, lo, hi, 0.0, None, None, req.contains(lo, hi))


def rss(links: list[Link], req: Requirement) -> MethodResult:
    mid = mid_gap(links)
    h = math.sqrt(sum(lk.half ** 2 for lk in links))
    lo, hi = mid - h, mid + h
    mu, s = mean_gap(links), sigma_gap(links)
    return MethodResult("rss", mid, lo, hi, s, req.out_probability(mu, s), req.cpk(mu, s), req.contains(lo, hi))


def modified_rss(links: list[Link], req: Requirement, factor: float = 1.5) -> MethodResult:
    """Bender'in değiştirilmiş RSS'i: RSS × 1,5, en kötü durumla sınırlı."""
    mid = mid_gap(links)
    h_rss = math.sqrt(sum(lk.half ** 2 for lk in links))
    h_wc = sum(lk.half for lk in links)
    h = min(factor * h_rss, h_wc)
    lo, hi = mid - h, mid + h
    mu = mean_gap(links)
    s = sigma_gap(links) * (h / h_rss if h_rss > 0 else 1.0)
    return MethodResult("mrss", mid, lo, hi, s, req.out_probability(mu, s), req.cpk(mu, s), req.contains(lo, hi))


def sample_link(lk: Link, n: int, rng: np.random.Generator) -> np.ndarray:
    if lk.width <= 0:
        return np.full(n, lk.nominal)
    if lk.dist == "uniform":
        return rng.uniform(lk.lo, lk.hi, n)
    if lk.dist == "triangular":
        return rng.triangular(lk.lo, lk.mid, lk.hi, n)
    return rng.normal(lk.mean, lk.sigma, n)


def monte_carlo(links: list[Link], req: Requirement, n: int = 200_000, seed: int = 1) -> MonteCarlo:
    n = int(max(1, n))
    rng = np.random.default_rng(int(seed))
    gap = np.zeros(n, dtype=np.float64)
    for lk in links:
        gap += lk.direction * sample_link(lk, n, rng)
    out = np.zeros(n, dtype=bool)
    if req.min is not None:
        out |= gap < req.min
    if req.max is not None:
        out |= gap > req.max
    p_lo, p_hi = np.percentile(gap, [0.135, 99.865])
    return MonteCarlo(gap, int(seed), n, float(gap.mean()), float(gap.std(ddof=1)) if n > 1 else 0.0,
                      float(p_lo), float(p_hi), float(gap.min()), float(gap.max()), int(out.sum()))


def mc_result(mc: MonteCarlo, req: Requirement) -> MethodResult:
    return MethodResult("mc", mc.mean, mc.lo, mc.hi, mc.std, mc.out_fraction, req.cpk(mc.mean, mc.std),
                        req.contains(mc.lo, mc.hi))


def contributions(links: list[Link]) -> list[Contribution]:
    var = [lk.sigma ** 2 for lk in links]
    hs = [lk.half for lk in links]
    tv, th = sum(var), sum(hs)
    out = [Contribution(lk.name, 100.0 * v / tv if tv > 0 else 0.0, 100.0 * h / th if th > 0 else 0.0,
                        lk.direction, i) for i, (lk, v, h) in enumerate(zip(links, var, hs))]
    return sorted(out, key=lambda c: c.variance_pct, reverse=True)


def analyze(links: list[Link], req: Requirement, n: int = 200_000, seed: int = 1,
            run_mc: bool = True) -> StackResult:
    mc = monte_carlo(links, req, n, seed) if (run_mc and links) else None
    return StackResult(
        nominal_gap=nominal_gap(links), mid_gap=mid_gap(links), mean_gap=mean_gap(links),
        sigma_gap=sigma_gap(links), wc=worst_case(links, req), rss=rss(links, req),
        mrss=modified_rss(links, req), mc=mc_result(mc, req) if mc else None, monte=mc,
        contributions=contributions(links))


# ---------------------------------------------------------------------------
# Örnekler
# ---------------------------------------------------------------------------
EXAMPLES = ("dislikutu", "pcb")


def example(key: str) -> tuple[str, list[Link], Requirement]:
    """(başlık anahtarı, halkalar, gereksinim)."""
    if key == "pcb":
        return "ex_pcb", [
            Link("Muhafaza iç yüksekliği", 22.00, 0.15, 0.15, +1),
            Link("Kapak kalınlığı", 1.20, 0.10, 0.10, -1),
            Link("Ara direk", 6.00, 0.10, 0.10, -1),
            Link("Baskılı devre kartı", 1.60, 0.16, 0.16, -1),
            Link("En uzun bileşen", 10.20, 0.30, 0.30, -1, "uniform"),
            Link("Lehim yüksekliği", 0.10, 0.05, 0.05, -1, "triangular"),
        ], Requirement(2.40, None)
    return "ex_gearbox", [
        Link("Gövde yuva derinliği", 45.80, 0.10, 0.00, +1, "normal", 1.33),
        Link("Rulman A genişliği", 12.00, 0.00, 0.12, -1, "normal", 1.33),
        Link("Ara burç", 20.00, 0.05, 0.05, -1, "normal", 1.33, 1.0),
        Link("Rulman B genişliği", 12.00, 0.00, 0.12, -1, "normal", 1.33),
        Link("Segman kalınlığı", 1.75, 0.00, 0.06, -1, "normal", 1.0),
    ], Requirement(0.05, 0.45)
