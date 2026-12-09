"""Zincir dosyası (JSON) okuma/yazma ve CSV dışa aktarma."""
from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass, field

from .hesap import DISTRIBUTIONS, Link, Requirement, StackResult

FORMAT = "tolerans-zinciri"
VERSION = 1


@dataclass
class Project:
    title: str = ""
    links: list[Link] = field(default_factory=list)
    req: Requirement = field(default_factory=Requirement)
    samples: int = 200_000
    seed: int = 1
    unit: str = "mm"


def to_dict(pr: Project) -> dict:
    return {
        "format": FORMAT,
        "surum": VERSION,
        "baslik": pr.title,
        "birim": pr.unit,
        "gereksinim": {"min": pr.req.min, "max": pr.req.max},
        "monte_carlo": {"ornek": pr.samples, "tohum": pr.seed},
        "halkalar": [
            {"ad": lk.name, "nominal": lk.nominal, "ust": lk.upper, "alt": lk.lower, "yon": lk.direction,
             "dagilim": lk.dist, "cp": lk.cp, "cpk": lk.cpk}
            for lk in pr.links
        ],
    }


def from_dict(d: dict) -> Project:
    if not isinstance(d, dict) or d.get("format") != FORMAT:
        raise ValueError("bad_format")
    links = []
    for h in d.get("halkalar", []):
        dist = h.get("dagilim", "normal")
        if dist not in DISTRIBUTIONS:
            raise ValueError("bad_format")
        cpk = h.get("cpk")
        links.append(Link(str(h.get("ad", "")), float(h["nominal"]), float(h.get("ust", 0.0)),
                          float(h.get("alt", 0.0)), -1 if int(h.get("yon", 1)) < 0 else 1, dist,
                          float(h.get("cp", 1.0)), None if cpk is None else float(cpk)))
    g = d.get("gereksinim") or {}
    mc = d.get("monte_carlo") or {}

    def opt(v):
        return None if v is None else float(v)

    return Project(str(d.get("baslik", "")), links, Requirement(opt(g.get("min")), opt(g.get("max"))),
                   int(mc.get("ornek", 200_000)), int(mc.get("tohum", 1)), str(d.get("birim", "mm")))


def save_json(path: str, pr: Project) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(to_dict(pr), f, ensure_ascii=False, indent=2)


def load_json(path: str) -> Project:
    with open(path, encoding="utf-8") as f:
        return from_dict(json.load(f))


def _f(v, digits: int = 4) -> str:
    return "" if v is None else f"{v:.{digits}f}"


def to_csv(pr: Project, res: StackResult | None, header: dict[str, str]) -> str:
    """Noktalı virgülle ayrılmış CSV metni. Sayılar nokta ondalıklıdır.

    header: sütun ve bölüm başlıkları (dile göre)."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow([header["title"], pr.title])
    w.writerow([header["req_min"], _f(pr.req.min), header["req_max"], _f(pr.req.max)])
    w.writerow([])
    w.writerow([header["col_name"], header["col_nominal"], header["col_upper"], header["col_lower"],
                header["col_dir"], header["col_dist"], "Cp", "Cpk", "sigma", header["col_contrib"]])
    contrib = {c.index: c.variance_pct for c in res.contributions} if res else {}
    for i, lk in enumerate(pr.links):
        w.writerow([lk.name, _f(lk.nominal), _f(lk.upper), _f(lk.lower), "+" if lk.direction > 0 else "-",
                    lk.dist, _f(lk.cp, 2) if lk.dist == "normal" else "",
                    _f(lk.cpk_eff, 2) if lk.dist == "normal" else "", _f(lk.sigma, 5),
                    _f(contrib.get(i), 2)])
    if res:
        w.writerow([])
        w.writerow([header["col_method"], header["col_min"], header["col_max"], header["col_out"], "PPM", "Cpk",
                    header["col_pass"]])
        for m in res.methods():
            w.writerow([header["m_" + m.key], _f(m.lo), _f(m.hi),
                        _f(None if m.out_fraction is None else 100 * m.out_fraction, 4),
                        _f(m.ppm, 1), _f(m.cpk, 3), header["yes"] if m.passed else header["no"]])
        if res.monte:
            w.writerow([])
            w.writerow([header["mc_info"], res.monte.n, header["seed"], res.monte.seed])
    return buf.getvalue()


def save_csv(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        f.write(text)
