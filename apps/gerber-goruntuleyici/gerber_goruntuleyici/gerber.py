"""RS-274X (Gerber X2/X1) ayrıştırıcı.

Qt'ye bağımlı değildir; çıktısı milimetre cinsinden saf geometri nesneleridir.
Desteklenen: %FS, %MO (G70/G71), %AD (C, R, O, P ve makrolar), %AM (0, 1, 2/20,
21, 22, 4, 5, 7 ilkel), D01/D02/D03, G01/G02/G03, G74/G75, G36/G37 bölgeler,
%LPD/%LPC kutupluk, %SR adım ve tekrar, %TF dosya öznitelikleri
(KiCad'in eski "G04 #@! TF..." biçimi dahil).
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

MM_PER_INCH = 25.4
ARC_TOLERANCE_MM = 0.0025  # yay yaklaştırmasında izin verilen kiriş hatası

Point = tuple[float, float]


class GerberError(Exception):
    """Ayrıştırılamayan Gerber içeriği."""


# ---------------------------------------------------------------------------
# Koordinat biçimi
# ---------------------------------------------------------------------------
@dataclass
class CoordinateFormat:
    integer_digits: int = 3
    decimal_digits: int = 6
    zeros: str = "L"  # L: baştaki sıfırlar atılmış, T: sondaki sıfırlar atılmış
    absolute: bool = True

    def parse(self, text: str) -> float:
        """Biçime göre bir koordinat sözcüğünü dosya birimine çevirir."""
        text = text.strip()
        if not text:
            raise GerberError("boş koordinat")
        sign = -1.0 if text[0] == "-" else 1.0
        digits = text.lstrip("+-")
        if "." in digits:  # standart dışı ama bazı araçlar yazar
            return sign * float(digits)
        if not digits.isdigit():
            raise GerberError(f"geçersiz koordinat: {text!r}")
        if self.zeros == "T":
            total = self.integer_digits + self.decimal_digits
            digits = digits.ljust(total, "0")
        return sign * int(digits) / (10 ** self.decimal_digits)


_FS_RE = re.compile(r"^FS([LTD])?([AI])?N?\d*G?\d*D?\d*M?\d*X(\d)(\d)Y(\d)(\d)")


def parse_format_spec(block: str) -> CoordinateFormat:
    """'FSLAX46Y46' gibi bir biçim bloğunu çözer."""
    m = _FS_RE.match(block.strip())
    if not m:
        raise GerberError(f"biçim tanımı çözülemedi: {block!r}")
    zeros = m.group(1) or "L"
    if zeros == "D":  # 'D' (ondalık) eski biçim, baştaki sıfırlar gibi davranır
        zeros = "L"
    mode = m.group(2) or "A"
    xi, xd = int(m.group(3)), int(m.group(4))
    return CoordinateFormat(integer_digits=xi, decimal_digits=xd, zeros=zeros, absolute=(mode == "A"))


# ---------------------------------------------------------------------------
# Geometri yardımcıları
# ---------------------------------------------------------------------------
def rotate(p: Point, deg: float) -> Point:
    if not deg:
        return p
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c - p[1] * s, p[0] * s + p[1] * c)


def signed_area(pts: list[Point]) -> float:
    a = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        a += x0 * y1 - x1 * y0
    return a / 2.0


def ccw(pts: list[Point]) -> list[Point]:
    """Çokgeni saat yönünün tersine çevirir (birleşim için sargı kuralı)."""
    return pts if signed_area(pts) >= 0 else list(reversed(pts))


def circle_segments(radius: float, tol: float = 0.001) -> int:
    if radius <= tol:
        return 12
    step = 2.0 * math.acos(max(-1.0, 1.0 - tol / radius))
    return max(24, min(256, int(math.ceil(2 * math.pi / step))))


def circle_polygon(cx: float, cy: float, d: float) -> list[Point]:
    r = d / 2.0
    n = circle_segments(r)
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def convex_hull(points: list[Point]) -> list[Point]:
    """Monoton zincir; sonuç saat yönünün tersinedir."""
    pts = sorted(set((round(x, 9), round(y, 9)) for x, y in points))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[Point] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[Point] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


# ---------------------------------------------------------------------------
# Yay matematiği
# ---------------------------------------------------------------------------
def arc_sweep(start: Point, end: Point, center: Point, clockwise: bool, full_circle_allowed: bool = True) -> tuple[float, float]:
    """Başlangıç açısını ve işaretli tarama açısını (radyan) verir.

    Saat yönü için tarama negatiftir. Çok çeyrek kipinde başlangıç = bitiş tam
    çemberdir.
    """
    a0 = math.atan2(start[1] - center[1], start[0] - center[0])
    a1 = math.atan2(end[1] - center[1], end[0] - center[0])
    eps = 1e-9
    if clockwise:
        sweep = a0 - a1
        while sweep < -eps:
            sweep += 2 * math.pi
        if sweep <= eps:
            sweep = 2 * math.pi if full_circle_allowed else 0.0
        return a0, -sweep
    sweep = a1 - a0
    while sweep < -eps:
        sweep += 2 * math.pi
    if sweep <= eps:
        sweep = 2 * math.pi if full_circle_allowed else 0.0
    return a0, sweep


def single_quadrant_center(start: Point, end: Point, i: float, j: float, clockwise: bool) -> Point:
    """G74: işaretsiz I/J'den merkezi seçer (tarama ≤ 90°, yarıçap tutarlı)."""
    best = None
    for sx in (1, -1):
        for sy in (1, -1):
            c = (start[0] + sx * abs(i), start[1] + sy * abs(j))
            _, sweep = arc_sweep(start, end, c, clockwise, full_circle_allowed=False)
            if abs(sweep) > math.pi / 2 + 1e-6:
                continue
            r0 = math.hypot(start[0] - c[0], start[1] - c[1])
            r1 = math.hypot(end[0] - c[0], end[1] - c[1])
            err = abs(r0 - r1)
            if best is None or err < best[0]:
                best = (err, c)
    if best is None:
        return (start[0] + i, start[1] + j)
    return best[1]


def arc_points(start: Point, end: Point, center: Point, clockwise: bool, multi_quadrant: bool = True) -> list[Point]:
    """Yayı çoklu doğruya çevirir; başlangıç ve tam bitiş noktası dahildir."""
    a0, sweep = arc_sweep(start, end, center, clockwise, full_circle_allowed=multi_quadrant)
    r = math.hypot(start[0] - center[0], start[1] - center[1])
    if r < 1e-12 or sweep == 0.0:
        return [start, end]
    if r > ARC_TOLERANCE_MM:
        step = 2.0 * math.acos(max(-1.0, 1.0 - ARC_TOLERANCE_MM / r))
    else:
        step = math.pi / 8
    step = min(step, math.radians(10))
    n = max(2, int(math.ceil(abs(sweep) / step)))
    pts = [start]
    for k in range(1, n):
        a = a0 + sweep * k / n
        pts.append((center[0] + r * math.cos(a), center[1] + r * math.sin(a)))
    pts.append(end)
    return pts


# ---------------------------------------------------------------------------
# Makro ifade değerlendirici
# ---------------------------------------------------------------------------
_TOKEN_RE = re.compile(r"\s*(\$\d+|\d+\.?\d*|\.\d+|[-+xX/()])")


def eval_expression(expr: str, variables: dict[int, float]) -> float:
    """Gerber makro aritmetiği: + - x / ( ) ve $n değişkenleri."""
    expr = expr.strip()
    tokens: list[str] = []
    pos = 0
    while pos < len(expr):
        m = _TOKEN_RE.match(expr, pos)
        if not m:
            if expr[pos:].strip() == "":
                break
            raise GerberError(f"makro ifadesi çözülemedi: {expr!r}")
        tokens.append(m.group(1))
        pos = m.end()
    idx = 0

    def peek():
        return tokens[idx] if idx < len(tokens) else None

    def take():
        nonlocal idx
        t = tokens[idx]
        idx += 1
        return t

    def primary() -> float:
        t = peek()
        if t is None:
            raise GerberError(f"eksik ifade: {expr!r}")
        if t in "+-" and len(t) == 1:
            take()
            v = primary()
            return -v if t == "-" else v
        if t == "(":
            take()
            v = additive()
            if peek() != ")":
                raise GerberError(f"kapanmayan parantez: {expr!r}")
            take()
            return v
        take()
        if t.startswith("$"):
            return float(variables.get(int(t[1:]), 0.0))
        return float(t)

    def multiplicative() -> float:
        v = primary()
        while peek() in ("x", "X", "/"):
            op = take()
            r = primary()
            v = v * r if op in ("x", "X") else (v / r if r != 0 else 0.0)
        return v

    def additive() -> float:
        v = multiplicative()
        while peek() in ("+", "-"):
            op = take()
            r = multiplicative()
            v = v + r if op == "+" else v - r
        return v

    if not tokens:
        return 0.0
    value = additive()
    if idx != len(tokens):
        raise GerberError(f"fazla simge: {expr!r}")
    return value


# ---------------------------------------------------------------------------
# Açıklık (aperture) şekilleri
# ---------------------------------------------------------------------------
# Şekil: ("circle", on, cx, cy, d) ya da ("poly", on, [(x, y), ...])  — mm


@dataclass
class ApertureMacro:
    name: str
    blocks: list[str]

    def evaluate(self, params: list[float], scale: float) -> list[tuple]:
        """Makroyu parametrelerle değerlendirip mm cinsinden şekil listesi döndürür."""
        variables = {i + 1: v for i, v in enumerate(params)}
        shapes: list[tuple] = []
        for raw in self.blocks:
            block = raw.strip()
            if not block:
                continue
            if block.startswith("0 ") or block == "0" or block.startswith("0\t"):
                continue  # açıklama
            if block.startswith("$"):
                m = re.match(r"\$(\d+)\s*=\s*(.+)$", block)
                if m:
                    variables[int(m.group(1))] = eval_expression(m.group(2), variables)
                continue
            parts = [p for p in block.split(",")]
            try:
                code = int(eval_expression(parts[0], variables))
            except GerberError:
                continue
            vals = [eval_expression(p, variables) for p in parts[1:] if p.strip() != ""]
            shapes.extend(_macro_primitive(code, vals, scale))
        return shapes


def _exposure(v: float) -> bool:
    return int(round(v)) != 0


def _macro_primitive(code: int, v: list[float], s: float) -> list[tuple]:
    def g(i, default=0.0):
        return v[i] if i < len(v) else default

    if code == 1:  # daire: pozlama, çap, x, y, [dönüş]
        on, d, cx, cy, rot = _exposure(g(0)), g(1) * s, g(2) * s, g(3) * s, g(4)
        cx, cy = rotate((cx, cy), rot)
        return [("circle", on, cx, cy, d)]
    if code in (2, 20):  # vektör çizgi
        on, w, x1, y1, x2, y2, rot = _exposure(g(0)), g(1) * s, g(2) * s, g(3) * s, g(4) * s, g(5) * s, g(6)
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length == 0 or w == 0:
            return []
        nx, ny = -dy / length * w / 2, dx / length * w / 2
        pts = [(x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny)]
        return [("poly", on, ccw([rotate(p, rot) for p in pts]))]
    if code == 21:  # merkez çizgi: pozlama, genişlik, yükseklik, x, y, dönüş
        on, w, h, cx, cy, rot = _exposure(g(0)), g(1) * s, g(2) * s, g(3) * s, g(4) * s, g(5)
        pts = [(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)]
        return [("poly", on, ccw([rotate(p, rot) for p in pts]))]
    if code == 22:  # sol alt çizgi (eski)
        on, w, h, x, y, rot = _exposure(g(0)), g(1) * s, g(2) * s, g(3) * s, g(4) * s, g(5)
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        return [("poly", on, ccw([rotate(p, rot) for p in pts]))]
    if code == 4:  # dış hat: pozlama, n, x0, y0, ..., xn, yn, dönüş
        on = _exposure(g(0))
        n = int(round(g(1)))
        coords = v[2:2 + 2 * (n + 1)]
        rot = g(2 + 2 * (n + 1))
        pts = [(coords[k] * s, coords[k + 1] * s) for k in range(0, len(coords) - 1, 2)]
        if len(pts) >= 2 and math.isclose(pts[0][0], pts[-1][0], abs_tol=1e-9) and math.isclose(pts[0][1], pts[-1][1], abs_tol=1e-9):
            pts = pts[:-1]
        if len(pts) < 3:
            return []
        return [("poly", on, ccw([rotate(p, rot) for p in pts]))]
    if code == 5:  # çokgen: pozlama, köşe sayısı, x, y, çap, dönüş
        on, n, cx, cy, d, rot = _exposure(g(0)), int(round(g(1))), g(2) * s, g(3) * s, g(4) * s, g(5)
        n = max(3, n)
        r = d / 2
        pts = [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        return [("poly", on, ccw([rotate(p, rot) for p in pts]))]
    if code == 7:  # termal: x, y, dış çap, iç çap, boşluk, dönüş
        cx, cy, od, idia, gap, rot = g(0) * s, g(1) * s, g(2) * s, g(3) * s, g(4) * s, g(5)
        c = rotate((cx, cy), rot)
        shapes: list[tuple] = [("circle", True, c[0], c[1], od), ("circle", False, c[0], c[1], idia)]
        for ang in (0.0, 90.0):
            hw, hl = gap / 2, od / 2 + 0.01
            pts = [(-hl, -hw), (hl, -hw), (hl, hw), (-hl, hw)]
            pts = [rotate(p, ang) for p in pts]
            pts = [(p[0] + cx, p[1] + cy) for p in pts]
            shapes.append(("poly", False, ccw([rotate(p, rot) for p in pts])))
        return shapes
    return []  # 6 (moire) ve bilinmeyenler sessizce atlanır


@dataclass
class Aperture:
    code: int
    kind: str  # C, R, O, P ya da makro adı
    params: list[float]  # dosya biriminde ham parametreler
    shapes: list[tuple] = field(default_factory=list)  # mm

    @property
    def is_circle(self) -> bool:
        return self.kind == "C"

    @property
    def diameter(self) -> float:
        """Daire için çap; diğerleri için en küçük kaplayan boyut (mm)."""
        if self.kind == "C":
            return self.shapes[0][4] if self.shapes else 0.0
        xs, ys = [], []
        for sh in self.shapes:
            if sh[0] == "circle":
                r = sh[4] / 2
                xs += [sh[2] - r, sh[2] + r]
                ys += [sh[3] - r, sh[3] + r]
            else:
                xs += [p[0] for p in sh[2]]
                ys += [p[1] for p in sh[2]]
        if not xs:
            return 0.0
        return min(max(xs) - min(xs), max(ys) - min(ys))

    def extents(self) -> tuple[float, float, float, float]:
        """Açıklığın kendi merkezine göre kaplama kutusu (mm)."""
        xs, ys = [0.0], [0.0]
        for sh in self.shapes:
            if not sh[1]:
                continue
            if sh[0] == "circle":
                r = sh[4] / 2
                xs += [sh[2] - r, sh[2] + r]
                ys += [sh[3] - r, sh[3] + r]
            else:
                xs += [p[0] for p in sh[2]]
                ys += [p[1] for p in sh[2]]
        return min(xs), min(ys), max(xs), max(ys)

    def outline_points(self) -> list[Point]:
        """Dışbükey zarf hesabı için şeklin kaba noktaları."""
        pts: list[Point] = []
        for sh in self.shapes:
            if not sh[1]:
                continue
            if sh[0] == "circle":
                pts += circle_polygon(sh[2], sh[3], sh[4])
            else:
                pts += sh[2]
        return pts


def build_standard_aperture(code: int, kind: str, params: list[float], scale: float) -> Aperture:
    shapes: list[tuple] = []
    hole = None
    if kind == "C":
        d = params[0] * scale if params else 0.0
        shapes.append(("circle", True, 0.0, 0.0, d))
        hole = params[1] * scale if len(params) > 1 else None
    elif kind == "R":
        w, h = params[0] * scale, params[1] * scale
        shapes.append(("poly", True, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]))
        hole = params[2] * scale if len(params) > 2 else None
    elif kind == "O":
        w, h = params[0] * scale, params[1] * scale
        shapes.append(("poly", True, obround_polygon(w, h)))
        hole = params[2] * scale if len(params) > 2 else None
    elif kind == "P":
        d = params[0] * scale
        n = max(3, int(round(params[1])))
        rot = params[2] if len(params) > 2 else 0.0
        r = d / 2
        pts = [rotate((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)), rot) for k in range(n)]
        shapes.append(("poly", True, ccw(pts)))
        hole = params[3] * scale if len(params) > 3 else None
    else:
        raise GerberError(f"bilinmeyen açıklık türü {kind}")
    if hole:
        shapes.append(("circle", False, 0.0, 0.0, hole))
    return Aperture(code, kind, params, shapes)


def obround_polygon(w: float, h: float) -> list[Point]:
    if abs(w - h) < 1e-12:
        return circle_polygon(0, 0, w)
    pts: list[Point] = []
    if w > h:
        r = h / 2
        cx = w / 2 - r
        n = max(12, circle_segments(r) // 2)
        for k in range(n + 1):
            a = -math.pi / 2 + math.pi * k / n
            pts.append((cx + r * math.cos(a), r * math.sin(a)))
        for k in range(n + 1):
            a = math.pi / 2 + math.pi * k / n
            pts.append((-cx + r * math.cos(a), r * math.sin(a)))
    else:
        r = w / 2
        cy = h / 2 - r
        n = max(12, circle_segments(r) // 2)
        for k in range(n + 1):
            a = math.pi * k / n
            pts.append((r * math.cos(a), cy + r * math.sin(a)))
        for k in range(n + 1):
            a = math.pi + math.pi * k / n
            pts.append((r * math.cos(a), -cy + r * math.sin(a)))
    return ccw(pts)


# ---------------------------------------------------------------------------
# Grafik nesneleri
# ---------------------------------------------------------------------------
@dataclass
class Stroke:
    dark: bool
    aperture: int
    points: list[Point]
    is_arc: bool = False

    def translated(self, dx, dy):
        return Stroke(self.dark, self.aperture, [(x + dx, y + dy) for x, y in self.points], self.is_arc)


@dataclass
class Flash:
    dark: bool
    aperture: int
    x: float
    y: float

    def translated(self, dx, dy):
        return Flash(self.dark, self.aperture, self.x + dx, self.y + dy)


@dataclass
class Region:
    dark: bool
    contours: list[list[Point]]

    def translated(self, dx, dy):
        return Region(self.dark, [[(x + dx, y + dy) for x, y in c] for c in self.contours])


@dataclass
class GerberLayer:
    name: str = ""
    units: str = "mm"
    format: CoordinateFormat = field(default_factory=CoordinateFormat)
    apertures: dict[int, Aperture] = field(default_factory=dict)
    macros: dict[str, ApertureMacro] = field(default_factory=dict)
    objects: list = field(default_factory=list)
    file_function: str = ""
    file_polarity: str = "Positive"
    warnings: list[str] = field(default_factory=list)

    # --- istatistik -------------------------------------------------------
    def bounds(self) -> tuple[float, float, float, float] | None:
        xs: list[float] = []
        ys: list[float] = []
        for o in self.objects:
            if isinstance(o, Flash):
                ap = self.apertures.get(o.aperture)
                x0, y0, x1, y1 = ap.extents() if ap else (0.0, 0.0, 0.0, 0.0)
                xs += [o.x + x0, o.x + x1]
                ys += [o.y + y0, o.y + y1]
            elif isinstance(o, Stroke):
                ap = self.apertures.get(o.aperture)
                r = max(abs(v) for v in ap.extents()) if ap else 0.0
                for x, y in o.points:
                    xs += [x - r, x + r]
                    ys += [y - r, y + r]
            elif isinstance(o, Region):
                for c in o.contours:
                    xs += [p[0] for p in c]
                    ys += [p[1] for p in c]
        if not xs:
            return None
        return min(xs), min(ys), max(xs), max(ys)

    @property
    def flash_count(self) -> int:
        return sum(1 for o in self.objects if isinstance(o, Flash) and o.dark)

    @property
    def stroke_count(self) -> int:
        return sum(1 for o in self.objects if isinstance(o, Stroke) and o.dark)

    @property
    def region_count(self) -> int:
        return sum(1 for o in self.objects if isinstance(o, Region) and o.dark)

    def min_stroke_width(self) -> float | None:
        widths = [self.apertures[o.aperture].diameter for o in self.objects
                  if isinstance(o, Stroke) and o.dark and o.aperture in self.apertures]
        widths = [w for w in widths if w > 0]
        return min(widths) if widths else None


# ---------------------------------------------------------------------------
# Ayrıştırıcı
# ---------------------------------------------------------------------------
_WORD_RE = re.compile(r"([GDMXYIJ])([+-]?[\d.]+)")
_AD_RE = re.compile(r"^ADD(\d+)([A-Za-z_.$][A-Za-z0-9_.$\-]*)(?:,(.*))?$", re.S)


class _Parser:
    def __init__(self, name: str):
        self.layer = GerberLayer(name=name)
        self.scale = 1.0  # dosya birimi → mm
        self.fmt = self.layer.format
        self.x = 0.0
        self.y = 0.0
        self.interp = 1
        self.multi_quadrant = True  # KiCad G75 kullanır; X2 dosyalarında varsayılan budur
        self.aperture: int | None = None
        self.dark = True
        self.last_d: int | None = None
        self.in_region = False
        self.region_contours: list[list[Point]] = []
        self.contour: list[Point] | None = None
        self.sr: tuple[int, int, float, float] | None = None
        self.sr_start = 0
        self.ended = False

    # --- ana döngü --------------------------------------------------------
    def run(self, text: str) -> GerberLayer:
        i, n = 0, len(text)
        while i < n and not self.ended:
            c = text[i]
            if c in " \r\n\t":
                i += 1
                continue
            if c == "%":
                j = text.find("%", i + 1)
                if j < 0:
                    raise GerberError("kapanmayan % bloğu")
                self._extended(text[i + 1:j])
                i = j + 1
            else:
                j = text.find("*", i)
                if j < 0:
                    break
                self._word(text[i:j].strip())
                i = j + 1
        self._end_step_repeat()
        if self.in_region:
            self._end_region()
        return self.layer

    # --- genişletilmiş komutlar --------------------------------------------
    def _extended(self, content: str) -> None:
        blocks = [b.replace("\r", "").replace("\n", "") for b in content.split("*")]
        blocks = [b for b in blocks]
        first = blocks[0].strip() if blocks else ""
        if first.startswith("AM"):
            name = first[2:].strip()
            body = [b.strip() for b in blocks[1:] if b.strip()]
            self.layer.macros[name] = ApertureMacro(name, body)
            return
        for b in blocks:
            b = b.strip()
            if b:
                self._extended_block(b)

    def _extended_block(self, b: str) -> None:
        if b.startswith("FS"):
            self.fmt = parse_format_spec(b)
            self.layer.format = self.fmt
        elif b.startswith("MO"):
            unit = b[2:4].upper()
            self._set_units("in" if unit == "IN" else "mm")
        elif b.startswith("AD"):
            self._aperture_definition(b)
        elif b.startswith("LP"):
            self.dark = b[2:3].upper() != "C"
        elif b.startswith("SR"):
            self._step_repeat(b)
        elif b.startswith("TF"):
            self._file_attribute(b[2:])
        elif b.startswith(("TA", "TO", "TD", "IN", "LN", "OF", "IP", "AS", "IR", "MI", "SF")):
            if b.startswith("IPNEG"):
                self.layer.warnings.append("IPNEG (negatif görüntü) desteklenmez")
        elif b.startswith("AB"):
            self.layer.warnings.append("açıklık blokları (%AB) desteklenmez")
        elif b.startswith(("LM", "LR", "LS")):
            self.layer.warnings.append(f"açıklık dönüşümü {b[:2]} yok sayıldı")

    def _set_units(self, unit: str) -> None:
        self.layer.units = unit
        self.scale = MM_PER_INCH if unit == "in" else 1.0

    def _file_attribute(self, attr: str) -> None:
        attr = attr.strip().lstrip(".")
        if attr.startswith("FileFunction,"):
            self.layer.file_function = attr[len("FileFunction,"):]
        elif attr.startswith("FilePolarity,"):
            self.layer.file_polarity = attr[len("FilePolarity,"):]

    def _aperture_definition(self, b: str) -> None:
        m = _AD_RE.match(b)
        if not m:
            raise GerberError(f"açıklık tanımı çözülemedi: {b!r}")
        code = int(m.group(1))
        kind = m.group(2)
        params = []
        if m.group(3):
            params = [float(p) for p in m.group(3).split("X") if p.strip() != ""]
        if kind in ("C", "R", "O", "P"):
            ap = build_standard_aperture(code, kind, params, self.scale)
        elif kind in self.layer.macros:
            shapes = self.layer.macros[kind].evaluate(params, self.scale)
            ap = Aperture(code, kind, params, shapes)
        else:
            self.layer.warnings.append(f"tanımsız makro {kind}")
            ap = Aperture(code, kind, params, [])
        self.layer.apertures[code] = ap

    def _step_repeat(self, b: str) -> None:
        self._end_step_repeat()
        m = re.match(r"SRX(\d+)Y(\d+)I([\d.+-]+)J([\d.+-]+)", b)
        if m:
            nx, ny = int(m.group(1)), int(m.group(2))
            dx, dy = float(m.group(3)) * self.scale, float(m.group(4)) * self.scale
            if nx > 1 or ny > 1:
                self.sr = (nx, ny, dx, dy)
                self.sr_start = len(self.layer.objects)

    def _end_step_repeat(self) -> None:
        if not self.sr:
            return
        nx, ny, dx, dy = self.sr
        block = self.layer.objects[self.sr_start:]
        for iy in range(ny):
            for ix in range(nx):
                if ix == 0 and iy == 0:
                    continue
                self.layer.objects.extend(o.translated(ix * dx, iy * dy) for o in block)
        self.sr = None

    # --- sözcük komutları ---------------------------------------------------
    def _word(self, cmd: str) -> None:
        if not cmd:
            return
        cmd = cmd.replace("\r", "").replace("\n", "")
        if cmd.startswith(("G04", "G4 ", "G4#")) or cmd == "G4":
            text = cmd[3:] if cmd.startswith("G04") else cmd[2:]
            text = text.strip()
            if text.startswith("#@!"):
                rest = text[3:].strip()
                if rest.startswith("TF"):
                    self._file_attribute(rest[2:])
            return
        x = y = i = j = None
        d = None
        for letter, val in _WORD_RE.findall(cmd):
            if letter == "G":
                g = int(float(val))
                if g in (1, 2, 3):
                    self.interp = g
                elif g == 36:
                    self._begin_region()
                elif g == 37:
                    self._end_region()
                elif g == 74:
                    self.multi_quadrant = False
                elif g == 75:
                    self.multi_quadrant = True
                elif g == 70:
                    self._set_units("in")
                elif g == 71:
                    self._set_units("mm")
                elif g == 90:
                    self.fmt.absolute = True
                elif g == 91:
                    self.fmt.absolute = False
            elif letter == "M":
                if int(float(val)) in (0, 2, 30):
                    self.ended = True
            elif letter == "X":
                x = self.fmt.parse(val) * self.scale
            elif letter == "Y":
                y = self.fmt.parse(val) * self.scale
            elif letter == "I":
                i = self.fmt.parse(val) * self.scale
            elif letter == "J":
                j = self.fmt.parse(val) * self.scale
            elif letter == "D":
                d = int(float(val))
        if d is not None and d >= 10:
            self.aperture = d
            return
        has_coord = any(v is not None for v in (x, y, i, j))
        if d is None:
            if not has_coord:
                return
            d = self.last_d if self.last_d in (1, 2, 3) else 1
        self.last_d = d
        if self.fmt.absolute:
            nx = self.x if x is None else x
            ny = self.y if y is None else y
        else:
            nx = self.x + (x or 0.0)
            ny = self.y + (y or 0.0)
        if d == 1:
            self._interpolate(nx, ny, i or 0.0, j or 0.0)
        elif d == 2:
            if self.in_region:
                self._close_contour()
        elif d == 3:
            if self.aperture is None:
                self.layer.warnings.append("açıklık seçilmeden flaş")
            else:
                self.layer.objects.append(Flash(self.dark, self.aperture, nx, ny))
        self.x, self.y = nx, ny

    def _segment_points(self, nx: float, ny: float, i: float, j: float) -> tuple[list[Point], bool]:
        start, end = (self.x, self.y), (nx, ny)
        if self.interp == 1:
            return [start, end], False
        cw = self.interp == 2
        if self.multi_quadrant:
            center = (self.x + i, self.y + j)
        else:
            center = single_quadrant_center(start, end, i, j, cw)
        return arc_points(start, end, center, cw, self.multi_quadrant), True

    def _interpolate(self, nx: float, ny: float, i: float, j: float) -> None:
        pts, is_arc = self._segment_points(nx, ny, i, j)
        if self.in_region:
            if self.contour is None:
                self.contour = [(self.x, self.y)]
            self.contour.extend(pts[1:])
            return
        if self.aperture is None:
            self.layer.warnings.append("açıklık seçilmeden çizim")
            return
        self.layer.objects.append(Stroke(self.dark, self.aperture, pts, is_arc))

    # --- bölgeler -----------------------------------------------------------
    def _begin_region(self) -> None:
        self.in_region = True
        self.region_contours = []
        self.contour = None

    def _close_contour(self) -> None:
        c = self.contour
        self.contour = None
        if not c or len(c) < 3:
            return
        self.region_contours.append(close_contour(c))

    def _end_region(self) -> None:
        self._close_contour()
        if self.region_contours:
            self.layer.objects.append(Region(self.dark, self.region_contours))
        self.region_contours = []
        self.in_region = False


def close_contour(points: list[Point], tol: float = 1e-9) -> list[Point]:
    """Dış hattı kapatır: son nokta ilkine eşit değilse ilk nokta eklenir."""
    pts = list(points)
    if not pts:
        return pts
    if abs(pts[0][0] - pts[-1][0]) > tol or abs(pts[0][1] - pts[-1][1]) > tol:
        pts.append(pts[0])
    return pts


def parse_gerber(text: str, name: str = "") -> GerberLayer:
    """Gerber metnini ayrıştırır."""
    return _Parser(name).run(text)


def looks_like_gerber(text: str) -> bool:
    head = text[:4000]
    return ("%FS" in head or "%MO" in head or "%ADD" in head or "G04" in head) and "M48" not in head[:20]
