"""JSON gidiş-dönüş ve CSV dışa aktarma."""
import json

import pytest

from tolerans_zinciri import dosya, hesap
from tolerans_zinciri.dosya import Project

HEADER = {k: k for k in ("title", "req_min", "req_max", "col_name", "col_nominal", "col_upper", "col_lower",
                         "col_dir", "col_dist", "col_contrib", "col_method", "col_min", "col_max", "col_out",
                         "col_pass", "m_wc", "m_rss", "m_mrss", "m_mc", "yes", "no", "mc_info", "seed")}


def test_json_round_trip(tmp_path):
    _, links, req = hesap.example("dislikutu")
    pr = Project("Dişli kutusu", links, req, 250_000, 42)
    p = tmp_path / "zincir.json"
    dosya.save_json(str(p), pr)
    back = dosya.load_json(str(p))
    assert back.title == "Dişli kutusu"
    assert back.samples == 250_000 and back.seed == 42
    assert back.req.min == pytest.approx(0.05) and back.req.max == pytest.approx(0.45)
    assert len(back.links) == len(links)
    for a, b in zip(links, back.links):
        assert (a.name, a.nominal, a.upper, a.lower, a.direction, a.dist, a.cp, a.cpk) == \
               (b.name, b.nominal, b.upper, b.lower, b.direction, b.dist, b.cp, b.cpk)
    # Türkçe karakterler kaçışsız yazılır
    assert "Dişli" in p.read_text(encoding="utf-8")


def test_json_rejects_foreign_file(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"format": "baska"}), encoding="utf-8")
    with pytest.raises(ValueError):
        dosya.load_json(str(p))


def test_open_requirement_side_survives():
    _, links, req = hesap.example("pcb")
    back = dosya.from_dict(dosya.to_dict(Project("pcb", links, req)))
    assert back.req.max is None and back.req.min == pytest.approx(2.4)
    assert [lk.dist for lk in back.links][-2:] == ["uniform", "triangular"]


def test_csv_export(tmp_path):
    _, links, req = hesap.example("pcb")
    res = hesap.analyze(links, req, 20_000, 1)
    text = dosya.to_csv(Project("pcb", links, req), res, HEADER)
    rows = [r.split(";") for r in text.strip().splitlines()]
    link_rows = [r for r in rows if r and r[0] in {lk.name for lk in links}]
    assert len(link_rows) == len(links)
    assert sum(float(r[9]) for r in link_rows) == pytest.approx(100.0, abs=0.05)
    assert any(r[0] == "m_mc" for r in rows)
    p = tmp_path / "z.csv"
    dosya.save_csv(str(p), text)
    assert p.read_bytes().startswith(b"\xef\xbb\xbf")
