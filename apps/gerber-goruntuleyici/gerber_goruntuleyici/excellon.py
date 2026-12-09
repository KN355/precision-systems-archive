"""Excellon (NC delik) dosyası ayrıştırıcı.

METRIC/INCH, LZ/TZ sıfır bastırma, ondalık noktalı koordinatlar (KiCad),
başlıkta ya da gövdede takım tablosu, G85 oluk ve G00/M15/G01/M16 yönlendirmeli
oluk desteklenir. Tüm çıktılar milimetredir.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

MM_PER_INCH = 25.4


@dataclass
class DrillHit:
    tool: int
    x: float
    y: float


@dataclass
class DrillSlot:
    tool: int
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass
class ExcellonFile:
    name: str = ""
    units: str = "mm"
    tools: dict[int, float] = field(default_factory=dict)  # takım → çap (mm)
    hits: list[DrillHit] = field(default_factory=list)
    slots: list[DrillSlot] = field(default_factory=list)
    plated: bool | None = None
    warnings: list[str] = field(default_factory=list)

    def counts_by_tool(self) -> dict[int, tuple[float, int, int]]:
        """takım → (çap, delik sayısı, oluk sayısı)"""
        out: dict[int, tuple[float, int, int]] = {}
        for t, d in sorted(self.tools.items()):
            n = sum(1 for h in self.hits if h.tool == t)
            s = sum(1 for sl in self.slots if sl.tool == t)
            if n or s:
                out[t] = (d, n, s)
        return out

    def bounds(self):
        xs, ys = [], []
        for h in self.hits:
            r = self.tools.get(h.tool, 0) / 2
            xs += [h.x - r, h.x + r]
            ys += [h.y - r, h.y + r]
        for s in self.slots:
            r = self.tools.get(s.tool, 0) / 2
            xs += [s.x0 - r, s.x0 + r, s.x1 - r, s.x1 + r]
            ys += [s.y0 - r, s.y0 + r, s.y1 - r, s.y1 + r]
        if not xs:
            return None
        return min(xs), min(ys), max(xs), max(ys)


_TOOL_DEF_RE = re.compile(r"^T(\d+)((?:[FSBHZ][\d.]+)*)C([\d.]+)", re.I)
_TOOL_SEL_RE = re.compile(r"^T(\d+)$", re.I)
_COORD_RE = re.compile(r"([XY])([+-]?[\d.]+)", re.I)


class _ExcellonParser:
    def __init__(self, name: str):
        self.f = ExcellonFile(name=name)
        self.scale = 1.0
        self.zeros = "TZ"  # varsayılan: sondaki sıfırlar var, baştakiler atılmış
        self.int_digits = 3
        self.dec_digits = 3
        self.absolute = True
        self.tool: int | None = None
        self.x = 0.0
        self.y = 0.0
        self.route_down = False
        self.route_mode = False

    def _units(self, unit: str, spec: str = "") -> None:
        if unit == "in":
            self.f.units = "in"
            self.scale = MM_PER_INCH
            self.int_digits, self.dec_digits = 2, 4
        else:
            self.f.units = "mm"
            self.scale = 1.0
            self.int_digits, self.dec_digits = 3, 3
        up = spec.upper()
        if "LZ" in up:
            self.zeros = "LZ"
        elif "TZ" in up:
            self.zeros = "TZ"
        m = re.search(r"(0+)\.(0+)", spec)
        if m:
            self.int_digits, self.dec_digits = len(m.group(1)), len(m.group(2))

    def number(self, s: str) -> float:
        """Excellon sayısını mm'ye çevirir."""
        s = s.strip()
        sign = -1.0 if s.startswith("-") else 1.0
        digits = s.lstrip("+-")
        if "." in digits:
            v = float(digits)
        elif self.zeros == "LZ":  # baştaki sıfırlar var → sondakiler atılmış
            v = int(digits.ljust(self.int_digits + self.dec_digits, "0")) / 10 ** self.dec_digits
        else:
            v = int(digits) / 10 ** self.dec_digits
        return sign * v * self.scale

    def run(self, text: str) -> ExcellonFile:
        for raw in text.splitlines():
            line = raw.strip()
            if not line:
                continue
            if line.startswith(";"):
                low = line.lower()
                if "nonplated" in low or "npth" in low:
                    self.f.plated = False
                elif "plated" in low and self.f.plated is None:
                    self.f.plated = True
                continue
            up = line.upper()
            if up.startswith("METRIC"):
                self._units("mm", line[6:])
                continue
            if up.startswith("INCH"):
                self._units("in", line[4:])
                continue
            if up.startswith("M71"):
                self._units("mm")
                continue
            if up.startswith("M72"):
                self._units("in")
                continue
            if up in ("M48", "%", "M95", "FMAT,2", "FMAT,1", "ICI,OFF", "M47", "G05", "G81", "M00", "R"):
                if up == "G05" or up == "G81":
                    self.route_mode = False
                continue
            if up.startswith(("M30", "M00")):
                break
            if up == "G90":
                self.absolute = True
                continue
            if up == "G91":
                self.absolute = False
                continue
            m = _TOOL_DEF_RE.match(up)
            if m:
                self.f.tools[int(m.group(1))] = float(m.group(3)) * self.scale
                continue
            m = _TOOL_SEL_RE.match(up)
            if m:
                t = int(m.group(1))
                self.tool = t if t != 0 else None
                continue
            if up.startswith("M15"):
                self.route_down = True
                continue
            if up.startswith(("M16", "M17")):
                self.route_down = False
                continue
            self._coordinates(up)
        return self.f

    def _xy(self, part: str, base_x: float, base_y: float) -> tuple[float, float, bool]:
        x, y = base_x, base_y
        found = False
        for letter, val in _COORD_RE.findall(part):
            v = self.number(val)
            found = True
            if letter.upper() == "X":
                x = v if self.absolute else base_x + v
            else:
                y = v if self.absolute else base_y + v
        return x, y, found

    def _coordinates(self, up: str) -> None:
        if "G85" in up:  # X..Y..G85X..Y.. oluk
            a, b = up.split("G85", 1)
            x0, y0, _ = self._xy(a, self.x, self.y)
            x1, y1, _ = self._xy(b, x0, y0)
            if self.tool is not None:
                self.f.slots.append(DrillSlot(self.tool, x0, y0, x1, y1))
            self.x, self.y = x1, y1
            return
        g = None
        mg = re.match(r"^G0?([0-3])", up)
        if mg:
            g = int(mg.group(1))
            up = up[mg.end():]
        x, y, found = self._xy(up, self.x, self.y)
        if not found:
            return
        if g == 0:
            self.route_mode = True
            self.x, self.y = x, y
            return
        if g == 1 and self.route_down and self.tool is not None:
            self.f.slots.append(DrillSlot(self.tool, self.x, self.y, x, y))
            self.x, self.y = x, y
            return
        if self.route_mode and g is None and self.route_down:
            if self.tool is not None:
                self.f.slots.append(DrillSlot(self.tool, self.x, self.y, x, y))
            self.x, self.y = x, y
            return
        if self.tool is None:
            self.f.warnings.append("takım seçilmeden delik")
        else:
            self.f.hits.append(DrillHit(self.tool, x, y))
        self.x, self.y = x, y


def parse_excellon(text: str, name: str = "") -> ExcellonFile:
    return _ExcellonParser(name).run(text)


def looks_like_excellon(text: str) -> bool:
    head = text[:3000].upper()
    return "M48" in head or ("METRIC" in head and "T1" in head) or ("INCH" in head and re.search(r"T\d+C", head) is not None)
