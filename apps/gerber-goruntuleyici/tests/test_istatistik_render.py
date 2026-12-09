"""İstatistik, ölçüm ve çizim katmanı testleri (örnek kart kodla üretilir)."""
import math
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from gerber_goruntuleyici import istatistik, katmanlar, ornek_uret  # noqa: E402

GERBER_HEADER = "%FSLAX46Y46*%\n%MOMM*%\n"


@pytest.fixture(scope="module")
def sample_layers():
    layers = [katmanlar.load_text(n, txt) for n, txt in ornek_uret.generate().items()]
    return sorted([lay for lay in layers if lay], key=lambda lay: lay.sort_key)


def _layer(name, body):
    return katmanlar.load_text(name, GERBER_HEADER + body + "M02*\n")


def test_counts_from_small_copper_layer():
    lay = _layer("t-F_Cu.gbr",
                 "%ADD10C,0.250*%\n%ADD11C,0.400*%\n%ADD12R,1.0X1.0*%\n"
                 "D10*\nX0Y0D02*\nX10000000Y0D01*\n"
                 "D11*\nX10000000Y5000000D01*\n"
                 "D12*\nX0Y5000000D03*\nX2000000Y5000000D03*\n")
    st = istatistik.compute([lay])
    assert st.copper_layers == 1
    assert st.pads == 2
    assert st.tracks == 2
    assert st.min_track == pytest.approx(0.25)
    # kenar yoksa bakır sınırı kullanılır: 1 mm ped x=0'da (-0,5), 0,4 mm hat x=10'da (+0,2)
    assert st.width == pytest.approx(10.7, abs=0.01)
    assert st.height == pytest.approx(5.7, abs=0.01)  # -0,2 ile 5,5 arası


def test_sample_board_statistics(sample_layers):
    from gerber_goruntuleyici import render
    loops = []
    for lay in sample_layers:
        if lay.kind == "outline":
            loops += render.outline_loops(lay.gerber)
    assert loops, "örnek kart kenarı döngü vermeli"
    xs = [x for lp in loops for x, _ in lp]
    ys = [y for lp in loops for _, y in lp]
    rect = (min(xs), min(ys), max(xs), max(ys))
    st = istatistik.compute(sample_layers, rect, istatistik.outline_area(loops))
    assert st.width == pytest.approx(60.0, abs=1e-3)
    assert st.height == pytest.approx(40.0, abs=1e-3)
    # yuvarlatılmış köşeler ve iç pencere alanı düşürür, ama 60x40'a yakın kalır
    assert 2300 < st.area < 2400
    assert st.copper_layers == 2
    assert st.min_track == pytest.approx(0.25)
    assert st.total_holes == sum(r.count + r.slots for r in st.drills)
    plated = [r for r in st.drills if r.plated]
    nonplated = [r for r in st.drills if r.plated is False]
    assert plated and nonplated
    # kaplamalılar önce gelir, kendi içinde çapa göre sıralı
    assert st.drills.index(plated[-1]) < st.drills.index(nonplated[0])
    assert [r.diameter for r in plated] == sorted(r.diameter for r in plated)
    assert any(r.diameter == pytest.approx(3.2) and r.count == 4 for r in nonplated)


def test_polygon_and_outline_area():
    square = [(0, 0), (10, 0), (10, 10), (0, 10)]
    hole = [(2, 2), (4, 2), (4, 4), (2, 4)]
    assert istatistik.polygon_area(square) == pytest.approx(100)
    assert istatistik.polygon_area(list(reversed(square))) == pytest.approx(100)
    assert istatistik.outline_area([hole, square]) == pytest.approx(96)
    assert istatistik.outline_area([]) == 0


def test_measure_and_mil():
    m = istatistik.measure((0, 0), (3, 4))
    assert m.distance == pytest.approx(5)
    assert m.distance_mil == pytest.approx(5 / 0.0254)
    assert m.angle == pytest.approx(math.degrees(math.atan2(4, 3)))
    assert istatistik.measure((1, 1), (1, 1)).distance == 0


def test_snap_points_and_nearest(sample_layers):
    pts = istatistik.snap_points(sample_layers)
    assert len(pts) > 20
    # J1 pin 1 ve U1 pedine yapışır
    assert istatistik.nearest(pts, 6.05, 13.2, 0.3) == pytest.approx((6.0, 13.19))
    assert istatistik.nearest(pts, 27.5, 18.1, 0.3) == pytest.approx((27.525, 18.095))
    # montaj deliği merkezleri
    assert istatistik.nearest(pts, 4.1, 3.9, 0.5) == pytest.approx((4.0, 4.0))
    # yarıçap dışında yapışma yok
    assert istatistik.nearest(pts, 30.0, 30.0, 0.01) is None
    assert istatistik.nearest(istatistik.snap_points([]), 0, 0, 10) is None


def test_render_smoke(sample_layers):
    from PySide6.QtGui import QTransform
    from PySide6.QtWidgets import QApplication

    from gerber_goruntuleyici import render
    app = QApplication.instance() or QApplication([])
    scene = render.Scene(sample_layers)
    b = scene.bounds()
    assert b[0] <= 0.01 and b[2] >= 59.99
    w, h, s = 640, 440, 10.0
    tr = QTransform(s, 0, 0, -s, 20 - b[0] * s, 20 + b[3] * s)
    board = render.compose_board(scene, w, h, tr, False)
    layers = render.compose_layers(scene, w, h, tr, False)
    assert board.width() == w and layers.height() == h
    # kart ortası maske yeşili olmalı (boş değil, açık yeşil tonlu)
    c = board.pixelColor(w // 2, int(20 + (b[3] - 30.0) * s))
    assert c.alpha() > 200 and c.green() > c.red() and c.green() > c.blue()
    # montaj deliği (4,4) kart görünümünde koyu delik olarak çizilir
    hole = board.pixelColor(int(20 + 4.0 * s), int(20 + (b[3] - 4.0) * s))
    assert max(hole.red(), hole.green(), hole.blue()) < 40
    # kart dışı saydam
    assert board.pixelColor(2, 2).alpha() == 0
    assert app is not None


def test_nice_step():
    from gerber_goruntuleyici import render
    for ppm in (0.5, 3, 13.6, 80, 900):
        step = render.nice_step(ppm, 22)
        assert step * ppm >= 22
        mant = step / 10 ** math.floor(math.log10(step))
        assert round(mant, 6) in (1, 2, 5)
