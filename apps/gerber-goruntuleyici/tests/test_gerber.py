import math

import pytest

from gerber_goruntuleyici.gerber import (
    ApertureMacro, CoordinateFormat, Flash, Region, Stroke, arc_points, arc_sweep,
    close_contour, eval_expression, parse_format_spec, parse_gerber, signed_area,
    single_quadrant_center,
)

HEAD = "%FSLAX46Y46*%\n%MOMM*%\n"


# --- koordinat biçimi --------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("1000000", 1.0), ("-2500000", -2.5), ("0", 0.0), ("123456789", 123.456789), ("+5", 0.000005),
])
def test_leading_zero_omission(text, expected):
    assert CoordinateFormat(3, 6, "L").parse(text) == pytest.approx(expected)


def test_trailing_zero_omission():
    f = CoordinateFormat(2, 4, "T")
    assert f.parse("15") == pytest.approx(15.0)      # 15 → 150000 → 15.0000
    assert f.parse("-0125") == pytest.approx(-1.25)  # 012500 → 1.25


def test_format_spec_block():
    f = parse_format_spec("FSLAX24Y24")
    assert (f.integer_digits, f.decimal_digits, f.zeros, f.absolute) == (2, 4, "L", True)
    f = parse_format_spec("FSTAX36Y36")
    assert (f.integer_digits, f.decimal_digits, f.zeros) == (3, 6, "T")


def test_inch_units_scaled_to_mm():
    text = "%FSLAX24Y24*%\n%MOIN*%\n%ADD10C,0.010*%\nD10*\nX10000Y0D03*\nM02*\n"
    g = parse_gerber(text)
    fl = [o for o in g.objects if isinstance(o, Flash)][0]
    assert fl.x == pytest.approx(25.4)
    assert g.apertures[10].diameter == pytest.approx(0.254)


def test_modal_coordinates_keep_previous_axis():
    text = HEAD + "%ADD10C,0.1*%\nD10*\nX1000000Y2000000D02*\nX3000000D01*\nY5000000D01*\nM02*\n"
    g = parse_gerber(text)
    strokes = [o for o in g.objects if isinstance(o, Stroke)]
    pts = [p for s in strokes for p in s.points]
    assert (3.0, 2.0) in [(round(x, 6), round(y, 6)) for x, y in pts]
    assert (round(pts[-1][0], 6), round(pts[-1][1], 6)) == (3.0, 5.0)


# --- makro -------------------------------------------------------------------
def test_expression_precedence_and_variables():
    v = {1: 2.0, 2: 3.0}
    assert eval_expression("$1+$2x2", v) == pytest.approx(8.0)
    assert eval_expression("($1+$2)x2", v) == pytest.approx(10.0)
    assert eval_expression("-$1/4", v) == pytest.approx(-0.5)
    assert eval_expression("1.5X2-0.5", v) == pytest.approx(2.5)


def test_macro_circle_and_variable_assignment():
    m = ApertureMacro("T", ["0 comment", "$3=$1x2", "1,1,$3,$2,0"])
    shapes = m.evaluate([0.5, 1.0], 1.0)
    assert shapes == [("circle", True, 1.0, 0.0, 1.0)]


def test_macro_center_line_rotated():
    m = ApertureMacro("CL", ["21,1,4,2,0,0,90"])
    (kind, on, pts), = m.evaluate([], 1.0)
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    assert kind == "poly" and on
    assert max(xs) - min(xs) == pytest.approx(2.0)
    assert max(ys) - min(ys) == pytest.approx(4.0)


def test_macro_vector_line_width():
    m = ApertureMacro("VL", ["20,1,0.5,0,0,3,0,0"])
    (_, _, pts), = m.evaluate([], 1.0)
    assert abs(signed_area(pts)) == pytest.approx(1.5)


def test_macro_outline_and_polygon():
    m = ApertureMacro("OP", ["4,1,3,0,0,2,0,2,2,0,0,0", "5,1,6,5,0,2,0"])
    shapes = m.evaluate([], 1.0)
    tri = shapes[0][2]
    assert len(tri) == 3 and abs(signed_area(tri)) == pytest.approx(2.0)
    hexa = shapes[1][2]
    assert len(hexa) == 6
    assert abs(signed_area(hexa)) == pytest.approx(3 * math.sqrt(3) / 2 * 1.0 ** 2)


def test_roundrect_macro_from_kicad():
    text = HEAD + (
        "%AMRoundRect*\n0 comment*\n4,1,4,$2,$3,$4,$5,$6,$7,$8,$9,$2,$3,0*\n"
        "1,1,$1+$1,$2,$3*\n1,1,$1+$1,$4,$5*\n1,1,$1+$1,$6,$7*\n1,1,$1+$1,$8,$9*\n"
        "20,1,$1+$1,$2,$3,$4,$5,0*\n20,1,$1+$1,$4,$5,$6,$7,0*\n20,1,$1+$1,$6,$7,$8,$9,0*\n"
        "20,1,$1+$1,$8,$9,$2,$3,0*%\n"
        "%ADD10RoundRect,0.15X-0.825X-0.15X0.825X-0.15X0.825X0.15X-0.825X0.15*%\n"
        "D10*\nX0Y0D03*\nM02*\n"
    )
    g = parse_gerber(text)
    ap = g.apertures[10]
    assert len(ap.shapes) == 9
    xs = [p[0] for p in ap.outline_points()]
    ys = [p[1] for p in ap.outline_points()]
    assert max(xs) - min(xs) == pytest.approx(1.95, abs=1e-3)
    assert max(ys) - min(ys) == pytest.approx(0.6, abs=1e-3)


# --- yaylar ------------------------------------------------------------------
def test_arc_sweep_directions():
    _, s = arc_sweep((1, 0), (0, 1), (0, 0), clockwise=False)
    assert s == pytest.approx(math.pi / 2)
    _, s = arc_sweep((1, 0), (0, 1), (0, 0), clockwise=True)
    assert s == pytest.approx(-3 * math.pi / 2)


def test_g75_full_circle_when_start_equals_end():
    _, s = arc_sweep((1, 0), (1, 0), (0, 0), clockwise=True)
    assert s == pytest.approx(-2 * math.pi)
    pts = arc_points((1, 0), (1, 0), (0, 0), clockwise=False)
    assert all(math.hypot(x, y) == pytest.approx(1.0) for x, y in pts)
    assert len(pts) > 36


def test_arc_points_end_exact_and_on_radius():
    pts = arc_points((2, 0), (0, 2), (0, 0), clockwise=False)
    assert pts[0] == (2, 0) and pts[-1] == (0, 2)
    for x, y in pts:
        assert math.hypot(x, y) == pytest.approx(2.0)
    # yay üzerinde açı monoton artar (saat yönünün tersi)
    angs = [math.atan2(y, x) for x, y in pts]
    assert all(b > a for a, b in zip(angs, angs[1:]))


def test_g74_single_quadrant_center_selection():
    # (1,0) → (0,1) CCW; işaretsiz I=1 J=0 → merkez (0,0) olmalı
    c = single_quadrant_center((1, 0), (0, 1), 1.0, 0.0, clockwise=False)
    assert c == pytest.approx((0.0, 0.0))
    c = single_quadrant_center((0, 1), (1, 0), 0.0, 1.0, clockwise=True)
    assert c == pytest.approx((0.0, 0.0))


def test_parsed_g02_g03_arcs_in_file():
    text = HEAD + ("%ADD10C,0.1*%\nD10*\nG75*\nX5000000Y0D02*\n"
                   "G03X0Y5000000I-5000000J0D01*\n"
                   "G02X-5000000Y0I0J-5000000D01*\nM02*\n")
    g = parse_gerber(text)
    arcs = [o for o in g.objects if isinstance(o, Stroke) and o.is_arc]
    assert len(arcs) == 2
    for s in arcs:
        for x, y in s.points:
            assert math.hypot(x, y) == pytest.approx(5.0, abs=1e-6)
    assert arcs[0].points[-1] == pytest.approx((0.0, 5.0))
    assert arcs[1].points[-1] == pytest.approx((-5.0, 0.0))
    # CCW ilk yay çeyrek çemberdir; CW ikinci yay (90°'den 180°'ye) 270° tarar, alttan geçer
    assert all(y >= -1e-9 for x, y in arcs[0].points)
    assert min(y for x, y in arcs[1].points) == pytest.approx(-5.0, abs=1e-3)
    assert max(x for x, y in arcs[1].points) == pytest.approx(5.0, abs=1e-3)


# --- bölgeler ----------------------------------------------------------------
def test_close_contour_adds_start_point():
    c = close_contour([(0, 0), (1, 0), (1, 1)])
    assert c[0] == c[-1] == (0, 0)
    c2 = close_contour([(0, 0), (1, 0), (1, 1), (0, 0)])
    assert len(c2) == 4


def test_region_auto_closed_and_area():
    text = HEAD + ("G36*\nX0Y0D02*\nG01*\nX10000000Y0D01*\nX10000000Y5000000D01*\n"
                   "X0Y5000000D01*\nG37*\nM02*\n")
    g = parse_gerber(text)
    (reg,) = [o for o in g.objects if isinstance(o, Region)]
    (contour,) = reg.contours
    assert contour[0] == pytest.approx(contour[-1])
    assert abs(signed_area(contour)) == pytest.approx(50.0)


def test_region_with_two_contours_and_arc_edge():
    text = HEAD + ("G36*\nX0Y0D02*\nG01*\nX2000000Y0D01*\nX2000000Y2000000D01*\nX0Y0D01*\n"
                   "X5000000Y0D02*\nX7000000Y0D01*\nG75*\nG03X5000000Y0I-1000000J0D01*\nG37*\nM02*\n")
    g = parse_gerber(text)
    (reg,) = [o for o in g.objects if isinstance(o, Region)]
    assert len(reg.contours) == 2
    semi = reg.contours[1]
    assert abs(signed_area(semi)) == pytest.approx(math.pi / 2, rel=1e-2)


def test_polarity_and_step_repeat():
    text = HEAD + ("%ADD10C,1*%\n%SRX3Y2I10J5*%\nD10*\nX0Y0D03*\n%SR*%\n%LPC*%\nX0Y0D03*\nM02*\n")
    g = parse_gerber(text)
    flashes = [o for o in g.objects if isinstance(o, Flash)]
    assert len(flashes) == 7
    assert sum(1 for f in flashes if f.dark) == 6
    assert sorted({(f.x, f.y) for f in flashes if f.dark}) == [
        (0, 0), (0, 5), (10, 0), (10, 5), (20, 0), (20, 5)]


def test_standard_apertures_and_stats():
    text = HEAD + ("%ADD10R,2X1*%\n%ADD11O,1X3*%\n%ADD12P,2X6*%\n%ADD13C,0.2*%\n%ADD14C,0.4*%\n"
                   "D10*\nX0Y0D03*\nD11*\nX5000000Y0D03*\nD12*\nX10000000Y0D03*\n"
                   "D13*\nX0Y0D02*\nX5000000Y0D01*\nD14*\nX0Y5000000D02*\nX5000000Y5000000D01*\nM02*\n")
    g = parse_gerber(text)
    assert g.flash_count == 3 and g.stroke_count == 2
    assert g.min_stroke_width() == pytest.approx(0.2)
    assert g.apertures[10].diameter == pytest.approx(1.0)
    assert g.apertures[11].diameter == pytest.approx(1.0, abs=1e-3)
    b = g.bounds()
    assert b[0] == pytest.approx(-1.0) and b[2] == pytest.approx(11.0, abs=1e-3)


def test_kicad_file_function_attribute():
    g = parse_gerber("G04 #@! TF.FileFunction,Copper,L1,Top*\n" + HEAD + "M02*\n")
    assert g.file_function.startswith("Copper,L1,Top")
    g = parse_gerber("%TF.FileFunction,Soldermask,Bot*%\n" + HEAD + "M02*\n")
    assert g.file_function.startswith("Soldermask,Bot")
