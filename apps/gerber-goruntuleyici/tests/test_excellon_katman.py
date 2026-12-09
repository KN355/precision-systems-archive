import pytest

from gerber_goruntuleyici import ornek_uret
from gerber_goruntuleyici.excellon import parse_excellon
from gerber_goruntuleyici.katmanlar import classify_by_function, classify_by_name, load_text


def test_metric_tool_table_and_decimal_hits():
    ex = parse_excellon("M48\nMETRIC\nT1C0.300\nT2C1.000\n%\nG90\nG05\nT1\nX1.5Y2.25\nX3Y4\nT2\nX10Y10\nM30\n")
    assert ex.units == "mm"
    assert ex.tools == {1: pytest.approx(0.3), 2: pytest.approx(1.0)}
    assert ex.counts_by_tool() == {1: (pytest.approx(0.3), 2, 0), 2: (pytest.approx(1.0), 1, 0)}
    assert (ex.hits[0].x, ex.hits[0].y) == (pytest.approx(1.5), pytest.approx(2.25))


def test_inch_tool_table_with_feed_and_speed():
    ex = parse_excellon("M48\nINCH,LZ\nT01F100S20C0.0394\nT02C.125\n%\nT01\nX010000Y005000\nM30\n")
    assert ex.units == "in"
    assert ex.tools[1] == pytest.approx(0.0394 * 25.4)
    assert ex.tools[2] == pytest.approx(3.175)
    # LZ, 2.4 biçimi: 010000 → 01.0000 in
    assert ex.hits[0].x == pytest.approx(25.4)
    assert ex.hits[0].y == pytest.approx(12.7)


def test_trailing_zero_format_and_g85_slot():
    ex = parse_excellon("M48\nMETRIC,TZ,000.000\nT1C3.2\nT2C1.0\n%\nT1\nX4000Y4000\nT2\nX55500Y4000G85X57500Y4000\nM30\n")
    assert ex.hits[0].x == pytest.approx(4.0)
    (sl,) = ex.slots
    assert (sl.x0, sl.x1, sl.y0) == (pytest.approx(55.5), pytest.approx(57.5), pytest.approx(4.0))


def test_routed_slot_and_plating_comment():
    ex = parse_excellon("M48\n; #@! TF.FileFunction,Plated,1,2,PTH\nMETRIC\nT3C0.9\n%\nT3\n"
                        "G00X1.0Y1.0\nM15\nG01X1.0Y2.0\nM16\nG05\nX5.0Y5.0\nM30\n")
    assert ex.plated is True
    assert len(ex.slots) == 1 and len(ex.hits) == 1
    assert (ex.slots[0].y0, ex.slots[0].y1) == (pytest.approx(1.0), pytest.approx(2.0))


@pytest.mark.parametrize("name,kind", [
    ("board-F_Cu.gbr", "cu_top"), ("board-B_Cu.gbr", "cu_bot"), ("board-In1_Cu.gbr", "cu_in"),
    ("board-F_Mask.gbr", "mask_top"), ("board-B_SilkS.gbr", "silk_bot"), ("board-F_Silkscreen.gbr", "silk_top"),
    ("board-Edge_Cuts.gbr", "outline"), ("board.GTL", "cu_top"), ("board.gbo", "silk_bot"),
    ("board.GKO", "outline"), ("board-PTH.drl", "drill"), ("board-F_Paste.gbr", "paste_top"),
])
def test_layer_names(name, kind):
    assert classify_by_name(name) == kind


def test_file_function_classification():
    assert classify_by_function("Copper,L2,Bot") == "cu_bot"
    assert classify_by_function("Copper,L3,Inr") == "cu_in"
    assert classify_by_function("Legend,Top") == "silk_top"
    assert classify_by_function("Profile,NP") == "outline"


def test_generated_sample_board_parses_cleanly():
    files = ornek_uret.generate()
    kinds = {}
    for name, text in files.items():
        layer = load_text(name, text)
        assert layer is not None and not layer.errors
        if layer.gerber:
            assert not layer.gerber.warnings
        kinds[layer.kind] = layer
    for k in ("cu_top", "cu_bot", "mask_top", "silk_top", "paste_top", "outline", "drill"):
        assert k in kinds
    b = kinds["outline"].gerber.bounds()
    assert b[2] - b[0] == pytest.approx(60.05, abs=0.01)
    assert b[3] - b[1] == pytest.approx(40.05, abs=0.01)
