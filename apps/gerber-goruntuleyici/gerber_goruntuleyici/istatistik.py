"""Kart istatistikleri: boyut, ped/hat sayısı, en ince hat, delik tablosu, ölçüm.

Arayüzden bağımsızdır; testler doğrudan bu modülü çağırır.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from .gerber import Flash
from .katmanlar import LoadedLayer

COPPER = ("cu_top", "cu_bot", "cu_in")
MIL_PER_MM = 1000.0 / 25.4


@dataclass
class DrillRow:
    diameter: float
    count: int
    slots: int
    plated: bool | None


@dataclass
class BoardStats:
    width: float = 0.0
    height: float = 0.0
    area: float = 0.0
    pads: int = 0
    tracks: int = 0
    regions: int = 0
    min_track: float | None = None
    copper_layers: int = 0
    total_holes: int = 0
    drills: list[DrillRow] = field(default_factory=list)
    warnings: int = 0


def compute(layers: list[LoadedLayer], board_rect=None, board_area: float | None = None) -> BoardStats:
    """board_rect: (x0, y0, x1, y1) kart kenarı; yoksa bakır katmanlarının sınırı kullanılır."""
    st = BoardStats()
    cu = [lay for lay in layers if lay.kind in COPPER and lay.gerber is not None]
    st.copper_layers = len(cu)
    widths = []
    for lay in cu:
        g = lay.gerber
        st.pads += g.flash_count
        st.tracks += g.stroke_count
        st.regions += g.region_count
        w = g.min_stroke_width()
        if w is not None:
            widths.append(w)
    st.min_track = min(widths) if widths else None

    if board_rect is None:
        bs = [lay.gerber.bounds() for lay in cu if lay.gerber.bounds()]
        if bs:
            board_rect = (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))
    if board_rect:
        st.width = board_rect[2] - board_rect[0]
        st.height = board_rect[3] - board_rect[1]
        st.area = board_area if board_area is not None else st.width * st.height

    rows: dict[tuple[float, bool | None], DrillRow] = {}
    for lay in layers:
        ex = lay.drill
        if ex is None:
            continue
        for _tool, (dia, n, slots) in sorted(ex.counts_by_tool().items()):
            key = (round(dia, 4), ex.plated)
            row = rows.setdefault(key, DrillRow(round(dia, 4), 0, 0, ex.plated))
            row.count += n
            row.slots += slots
    st.drills = sorted(rows.values(), key=lambda r: (r.plated is False, r.diameter))
    st.total_holes = sum(r.count + r.slots for r in st.drills)
    st.warnings = sum(len(lay.errors) + (len(lay.gerber.warnings) if lay.gerber else 0)
                      + (len(lay.drill.warnings) if lay.drill else 0) for lay in layers)
    return st


def polygon_area(loop) -> float:
    a = 0.0
    for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1]):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


def outline_area(loops) -> float:
    """En büyük döngü dış kenar, diğerleri (içindeki kesikler) çıkarılır."""
    if not loops:
        return 0.0
    areas = sorted((polygon_area(lp) for lp in loops), reverse=True)
    return areas[0] - sum(areas[1:])


def snap_points(layers: list[LoadedLayer]) -> np.ndarray:
    """Ölçüm aracının yapışacağı noktalar: bakır ped merkezleri ve delik merkezleri."""
    pts = []
    for lay in layers:
        if lay.kind in COPPER and lay.gerber is not None:
            pts += [(o.x, o.y) for o in lay.gerber.objects if isinstance(o, Flash) and o.dark]
        if lay.drill is not None:
            pts += [(h.x, h.y) for h in lay.drill.hits]
            pts += [((s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2) for s in lay.drill.slots]
    if not pts:
        return np.zeros((0, 2))
    return np.unique(np.round(np.array(pts, dtype=float), 6), axis=0)


def nearest(points: np.ndarray, x: float, y: float, radius: float):
    if len(points) == 0:
        return None
    d2 = (points[:, 0] - x) ** 2 + (points[:, 1] - y) ** 2
    i = int(np.argmin(d2))
    if d2[i] <= radius * radius:
        return float(points[i, 0]), float(points[i, 1])
    return None


@dataclass
class Measurement:
    dx: float
    dy: float
    distance: float
    angle: float

    @property
    def distance_mil(self) -> float:
        return self.distance * MIL_PER_MM


def measure(a, b) -> Measurement:
    dx, dy = b[0] - a[0], b[1] - a[1]
    return Measurement(dx, dy, math.hypot(dx, dy), math.degrees(math.atan2(dy, dx)))
