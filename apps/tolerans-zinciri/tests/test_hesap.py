"""Hesap çekirdeği: elle hesapla karşılaştırma, Monte Carlo yakınsaması, katkılar."""
import math

import numpy as np
import pytest

from tolerans_zinciri import hesap
from tolerans_zinciri.hesap import Link, Requirement


def three_links():
    # elle hesap: boşluk = 50 - 20 - 29,5 = 0,5 ; h = 0,10 + 0,05 + 0,08
    return [Link("gövde", 50.0, 0.10, 0.10, +1),
            Link("parça 1", 20.0, 0.05, 0.05, -1),
            Link("parça 2", 29.5, 0.08, 0.08, -1)]


def test_worst_case_hand_calc():
    r = hesap.worst_case(three_links(), Requirement(0.3, 0.7))
    assert r.center == pytest.approx(0.5)
    assert r.lo == pytest.approx(0.5 - 0.23)
    assert r.hi == pytest.approx(0.5 + 0.23)
    assert r.passed is False  # 0,27 < 0,3
    assert hesap.worst_case(three_links(), Requirement(0.25, 0.75)).passed is True


def test_rss_hand_calc():
    r = hesap.rss(three_links(), Requirement(0.3, 0.7))
    h = math.sqrt(0.10 ** 2 + 0.05 ** 2 + 0.08 ** 2)  # 0,13748
    assert r.lo == pytest.approx(0.5 - h)
    assert r.hi == pytest.approx(0.5 + h)
    assert r.passed is True
    # Cp=1 normal halkalarda σ = h/3, boşluk σ = √Σσ²
    assert r.sigma == pytest.approx(h / 3)
    # gereksinim ±0,2 → z = 0,2 / (h/3)
    z = 0.2 / (h / 3)
    expected = 2 * (1 - 0.5 * (1 + math.erf(z / math.sqrt(2))))
    assert r.out_fraction == pytest.approx(expected)
    assert r.cpk == pytest.approx(0.2 / h)


def test_asymmetric_tolerances_use_mid_value():
    links = [Link("yuva", 45.80, 0.10, 0.0, +1), Link("rulman", 12.0, 0.0, 0.12, -1)]
    wc = hesap.worst_case(links, Requirement())
    # nominal boşluk 33,80 ; orta değerler 45,85 - 11,94 = 33,91 ; h = 0,05 + 0,06
    assert hesap.nominal_gap(links) == pytest.approx(33.80)
    assert wc.center == pytest.approx(33.91)
    assert (wc.lo, wc.hi) == pytest.approx((33.80, 34.02))


def test_modified_rss_is_capped_by_worst_case():
    links = three_links()
    m = hesap.modified_rss(links, Requirement())
    h_rss = math.sqrt(0.10 ** 2 + 0.05 ** 2 + 0.08 ** 2)
    assert m.half == pytest.approx(min(1.5 * h_rss, 0.23))
    # tek halkada RSS = WC, 1,5 kat WC'yi aşamaz
    one = [Link("tek", 10, 0.1, 0.1, 1)]
    assert hesap.modified_rss(one, Requirement()).half == pytest.approx(0.1)


def test_sigma_by_distribution():
    assert Link("n", 0, 0.3, 0.3, 1, "normal", 1.0).sigma == pytest.approx(0.1)
    assert Link("n", 0, 0.3, 0.3, 1, "normal", 1.5).sigma == pytest.approx(0.3 / 4.5)
    assert Link("u", 0, 0.3, 0.3, 1, "uniform").sigma == pytest.approx(0.6 / math.sqrt(12))
    assert Link("t", 0, 0.3, 0.3, 1, "triangular").sigma == pytest.approx(0.6 / math.sqrt(24))
    # Cpk < Cp ortalamayı üst sınıra doğru 3σ(Cp-Cpk) kaydırır
    lk = Link("k", 10, 0.3, 0.3, 1, "normal", 1.33, 1.0)
    assert lk.shift == pytest.approx(3 * lk.sigma * 0.33)
    assert lk.mean - lk.mid == pytest.approx(lk.shift)
    assert Link("z", 5, 0, 0, 1).sigma == 0


def test_contributions_sum_to_100():
    for key in hesap.EXAMPLES:
        _, links, req = hesap.example(key)
        cs = hesap.contributions(links)
        assert sum(c.variance_pct for c in cs) == pytest.approx(100.0)
        assert sum(c.wc_pct for c in cs) == pytest.approx(100.0)
        assert [c.variance_pct for c in cs] == sorted((c.variance_pct for c in cs), reverse=True)
        assert sorted(c.index for c in cs) == list(range(len(links)))
    # en büyük σ² payını düzgün dağılımlı bileşen alır
    _, links, _ = hesap.example("pcb")
    assert hesap.contributions(links)[0].name == links[4].name


def test_monte_carlo_seed_is_repeatable():
    _, links, req = hesap.example("pcb")
    a = hesap.monte_carlo(links, req, 50_000, seed=7)
    b = hesap.monte_carlo(links, req, 50_000, seed=7)
    c = hesap.monte_carlo(links, req, 50_000, seed=8)
    assert np.array_equal(a.samples, b.samples)
    assert a.out_count == b.out_count
    assert a.mean != c.mean


def test_monte_carlo_converges_to_analytic():
    links = three_links()
    req = Requirement(0.35, 0.65)
    mc = hesap.monte_carlo(links, req, 1_000_000, seed=2024)
    r = hesap.rss(links, req)
    assert mc.mean == pytest.approx(0.5, abs=2e-4)
    assert mc.std == pytest.approx(r.sigma, rel=0.005)
    # normal halkalarda MC sınır dışı oranı erf sonucuna yakınsar
    assert mc.out_fraction == pytest.approx(r.out_fraction, rel=0.03)
    # ±3σ yüzdelikleri RSS aralığına yakın
    assert mc.lo == pytest.approx(r.lo, abs=0.004)
    assert mc.hi == pytest.approx(r.hi, abs=0.004)


def test_monte_carlo_error_shrinks_with_samples():
    links = three_links()
    req = Requirement(0.35, 0.65)
    exact = hesap.rss(links, req).out_fraction
    errs = []
    for n in (10_000, 1_000_000):
        vals = [hesap.monte_carlo(links, req, n, seed=s).out_fraction for s in range(1, 6)]
        errs.append(max(abs(v - exact) for v in vals))
    assert errs[1] < errs[0]


def test_uniform_and_triangular_sampling_moments():
    links = [Link("u", 10, 0.3, 0.3, 1, "uniform"), Link("t", 5, 0.2, 0.2, -1, "triangular")]
    mc = hesap.monte_carlo(links, Requirement(), 400_000, seed=3)
    assert mc.mean == pytest.approx(5.0, abs=1e-3)
    assert mc.std == pytest.approx(hesap.sigma_gap(links), rel=0.01)
    assert mc.vmin >= 5 - 0.5 - 1e-9 and mc.vmax <= 5 + 0.5 + 1e-9


def test_examples_tell_the_intended_story():
    _, links, req = hesap.example("dislikutu")
    res = hesap.analyze(links, req, 200_000, 1)
    assert res.nominal_gap == pytest.approx(0.05)
    assert res.mid_gap == pytest.approx(0.25)
    assert res.wc.passed is False and res.rss.passed is True
    assert (res.wc.lo, res.wc.hi) == pytest.approx((0.0, 0.5))
    _, links, req = hesap.example("pcb")
    res = hesap.analyze(links, req, 200_000, 1)
    assert res.nominal_gap == pytest.approx(2.90)
    assert res.wc.lo == pytest.approx(2.04) and not res.wc.passed
    # klasik RSS aralığı geçer ama düzgün dağılımlı bileşen yüzünden gerçek sınır dışı oranı sıfır değildir
    assert res.rss.passed and 0 < res.mc.out_fraction < res.rss.out_fraction


def test_requirement_helpers():
    req = Requirement(None, 1.0)
    assert req.out_probability(1.0, 0.1) == pytest.approx(0.5)
    assert req.cpk(0.7, 0.1) == pytest.approx(1.0)
    assert Requirement().cpk(0, 1) is None
    assert Requirement(0, 1).out_probability(2, 0) == 1.0
    assert Requirement(0, 1).out_probability(0.5, 0) == 0.0


def test_validation():
    assert Link("x", 1, -0.1, 0.1).validate() == ["negative_tol"]
    assert Link("x", 1, 0.1, 0.1, 1, "normal", 0).validate() == ["bad_cp"]
    assert Link("x", 1, 0.1, 0.1).validate() == []
