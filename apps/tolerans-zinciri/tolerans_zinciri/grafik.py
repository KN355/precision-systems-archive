"""QPainter grafikleri: vektör döngüsü, Pareto, histogram, yöntem karşılaştırması.

Çizim işlevleri yalnız QPainter ve bir dikdörtgen alır; hem ekrandaki bileşenler hem rapor aynı kodu kullanır.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QSizePolicy, QWidget

from . import tema
from .dil import count, link_name, num, t
from .hesap import Link, Requirement, StackResult


@dataclass(frozen=True)
class Palette:
    bg: str
    grid: str
    axis: str
    text: str
    text2: str
    dim: str
    bar: str
    bar_edge: str
    accent_line: str
    ok: str
    error: str
    band: str
    neg: str


DARK = Palette(bg=tema.SURFACE_1, grid="#1F1F1F", axis=tema.BORDER_STRONG, text=tema.TEXT, text2=tema.TEXT_2,
               dim=tema.TEXT_DIM, bar=tema.LIME, bar_edge=tema.LIME, accent_line=tema.LIME, ok=tema.OK,
               error=tema.ERROR, band="#16210A", neg="#8A8A8A")
LIGHT = Palette(bg="#FFFFFF", grid="#ECECEC", axis="#BDBDBD", text="#111111", text2="#555555", dim="#8A8A8A",
                bar="#C6F135", bar_edge="#7FA012", accent_line="#5E7D0A", ok="#1F883D", error="#CF222E",
                band="#F1F8DC", neg="#6E6E6E")


# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
def ui_font(px: float, bold: bool = False) -> QFont:
    f = QFont(tema.ui_font_family())
    f.setPixelSize(max(1, int(round(px))))
    if bold:
        f.setWeight(QFont.Weight.DemiBold)
    return f


def mono(px: float, bold: bool = False) -> QFont:
    return tema.mono_font(max(1, int(round(px))), bold)


def nice_ticks(lo: float, hi: float, target: int = 6) -> list[float]:
    if not math.isfinite(lo) or not math.isfinite(hi):
        return []
    if hi <= lo:
        hi = lo + 1.0
    raw = (hi - lo) / max(1, target)
    mag = 10 ** math.floor(math.log10(raw))
    step = mag
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw:
            step = m * mag
            break
    start = math.ceil(lo / step - 1e-9) * step
    out = []
    v = start
    while v <= hi + step * 1e-9:
        out.append(0.0 if abs(v) < step * 1e-9 else v)
        v += step
    return out


def tick_digits(ticks: list[float]) -> int:
    if len(ticks) < 2:
        return 2
    step = abs(ticks[1] - ticks[0])
    return max(0, min(4, -int(math.floor(math.log10(step) + 1e-9)) + (1 if step / 10 ** math.floor(math.log10(step)) == 2.5 else 0)))


def header(p: QPainter, rect: QRectF, title: str, sub: str, pal: Palette, scale: float = 1.0) -> QRectF:
    """Başlık ve alt başlık çizer, kalan alanı döndürür."""
    p.setPen(QColor(pal.text))
    p.setFont(ui_font(15 * scale, True))
    p.drawText(QRectF(rect.left(), rect.top(), rect.width(), 22 * scale), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)
    p.setPen(QColor(pal.text2))
    p.setFont(ui_font(12 * scale))
    p.drawText(QRectF(rect.left(), rect.top() + 22 * scale, rect.width(), 18 * scale),
               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sub)
    return rect.adjusted(0, 54 * scale, 0, 0)


def _arrow(p: QPainter, x0: float, x1: float, y: float, color: QColor, width: float, head: float) -> None:
    pen = QPen(color, width)
    pen.setCapStyle(Qt.PenCapStyle.FlatCap)
    p.setPen(pen)
    d = 1 if x1 >= x0 else -1
    length = abs(x1 - x0)
    hl = min(head, length * 0.6) if length > 0 else head
    p.drawLine(QPointF(x0, y), QPointF(x1 - d * hl * 0.8, y))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawPolygon(QPolygonF([QPointF(x1, y), QPointF(x1 - d * hl, y - hl * 0.5), QPointF(x1 - d * hl, y + hl * 0.5)]))
    p.setBrush(Qt.BrushStyle.NoBrush)


def empty(p: QPainter, rect: QRectF, pal: Palette, text: str = "—") -> None:
    p.setPen(QColor(pal.dim))
    p.setFont(ui_font(13))
    p.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)


# ---------------------------------------------------------------------------
# 1) Vektör döngüsü
# ---------------------------------------------------------------------------
def draw_chain(p: QPainter, rect: QRectF, links: list[Link], res: StackResult | None, pal: Palette,
               scale: float = 1.0, with_header: bool = True) -> None:
    if with_header:
        rect = header(p, rect, t("chart_chain"), t("chart_chain_sub"), pal, scale)
    if not links:
        empty(p, rect, pal)
        return
    pos = [0.0]
    for lk in links:
        pos.append(pos[-1] + lk.direction * lk.nominal)
    gap = pos[-1]
    lo, hi = min(pos), max(pos)
    span = hi - lo or 1.0
    label_w = 210 * scale
    plot = rect.adjusted(label_w, 26 * scale, -110 * scale, -34 * scale)

    def X(v: float) -> float:
        return plot.left() + (v - lo) / span * plot.width()

    rows = len(links) + 1
    row_h = min(64 * scale, plot.height() / rows)
    top = plot.top() + (plot.height() - row_h * rows) / 2

    # eksen ızgarası
    ticks = nice_ticks(lo, hi, 8)
    dg = tick_digits(ticks)
    p.setFont(mono(11 * scale))
    for tv in ticks:
        x = X(tv)
        p.setPen(QPen(QColor(pal.grid), 1))
        p.drawLine(QPointF(x, top - 4 * scale), QPointF(x, top + row_h * rows))
        p.setPen(QColor(pal.dim))
        p.drawText(QRectF(x - 40 * scale, top + row_h * rows + 6 * scale, 80 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, num(tv, dg))

    # başlangıç ve bitiş dikey çizgileri
    dash = QPen(QColor(pal.axis), 1 * scale, Qt.PenStyle.DashLine)
    for v in (0.0, gap):
        p.setPen(dash)
        p.drawLine(QPointF(X(v), top - 10 * scale), QPointF(X(v), top + row_h * rows))
    p.setPen(QColor(pal.text2))
    p.setFont(ui_font(11 * scale))
    p.drawText(QRectF(X(0) - 60 * scale, top - 26 * scale, 120 * scale, 14 * scale), Qt.AlignmentFlag.AlignCenter,
               t("datum"))

    head = 10 * scale
    for i, lk in enumerate(links):
        y = top + row_h * (i + 0.62)
        x0, x1 = X(pos[i]), X(pos[i + 1])
        col = QColor(pal.text if lk.direction > 0 else pal.neg)
        # önceki halkanın ucundan bağlantı
        if i > 0:
            p.setPen(QPen(QColor(pal.axis), 1 * scale, Qt.PenStyle.DotLine))
            p.drawLine(QPointF(x0, y - row_h), QPointF(x0, y))
        _arrow(p, x0, x1, y, col, 3 * scale, head)
        # sol etiket: işaret rozeti + ad
        badge = QRectF(rect.left(), y - 10 * scale, 20 * scale, 20 * scale)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.grid))
        p.drawRoundedRect(badge, 4 * scale, 4 * scale)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(col)
        p.setFont(mono(13 * scale, True))
        p.drawText(badge, Qt.AlignmentFlag.AlignCenter, "+" if lk.direction > 0 else "−")
        p.setPen(QColor(pal.text))
        p.setFont(ui_font(12.5 * scale))
        fm = QFontMetricsF(p.font())
        name = fm.elidedText(link_name(lk.name), Qt.TextElideMode.ElideRight, label_w - 40 * scale)
        p.drawText(QRectF(rect.left() + 28 * scale, y - 11 * scale, label_w - 36 * scale, 22 * scale),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
        # ok üstünde ölçü
        p.setPen(QColor(pal.text2))
        p.setFont(mono(11 * scale))
        txt = f"{num(lk.nominal, 2)}  +{num(lk.upper, 2)} / −{num(lk.lower, 2)}"
        cx = (x0 + x1) / 2
        p.drawText(QRectF(cx - 120 * scale, y - 24 * scale, 240 * scale, 16 * scale), Qt.AlignmentFlag.AlignCenter, txt)

    # boşluk (döngüyü kapatan vektör)
    y = top + row_h * (len(links) + 0.62)
    gx0, gx1 = X(0), X(gap)
    p.setPen(QPen(QColor(pal.axis), 1 * scale, Qt.PenStyle.DotLine))
    p.drawLine(QPointF(gx1, y - row_h), QPointF(gx1, y))
    lime = QColor(pal.accent_line)
    if abs(gx1 - gx0) < 14 * scale:
        # çok kısa boşluk: köşeli ayraç ile işaretle
        p.setPen(QPen(lime, 2.5 * scale))
        a, b = min(gx0, gx1), max(gx0, gx1)
        p.drawLine(QPointF(a, y - 7 * scale), QPointF(a, y + 7 * scale))
        p.drawLine(QPointF(b, y - 7 * scale), QPointF(b, y + 7 * scale))
        p.drawLine(QPointF(a, y), QPointF(b, y))
    else:
        _arrow(p, gx0, gx1, y, lime, 3.5 * scale, head * 1.1)
    badge = QRectF(rect.left(), y - 10 * scale, 20 * scale, 20 * scale)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(pal.bar))
    p.drawRoundedRect(badge, 4 * scale, 4 * scale)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QColor("#0A0A0A"))
    p.setFont(mono(12 * scale, True))
    p.drawText(badge, Qt.AlignmentFlag.AlignCenter, "G")
    p.setPen(lime)
    p.setFont(ui_font(12.5 * scale, True))
    p.drawText(QRectF(rect.left() + 28 * scale, y - 11 * scale, label_w - 36 * scale, 22 * scale),
               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t("gap"))
    txt = f"{t('gap')} = {num(gap, 3)}"
    if res is not None:
        txt += f"   WC {num(res.wc.lo, 3)} … {num(res.wc.hi, 3)}"
    p.setFont(mono(12 * scale, True))
    fm = QFontMetricsF(p.font())
    w = fm.horizontalAdvance(txt) + 16 * scale
    tx = max(gx0, gx1) + 14 * scale
    if tx + w > rect.right():
        tx = min(gx0, gx1) - 14 * scale - w
    p.drawText(QRectF(tx, y - 11 * scale, w, 22 * scale), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, txt)


# ---------------------------------------------------------------------------
# 2) Pareto
# ---------------------------------------------------------------------------
def draw_pareto(p: QPainter, rect: QRectF, res: StackResult | None, pal: Palette, scale: float = 1.0,
                with_header: bool = True) -> None:
    if with_header:
        rect = header(p, rect, t("chart_pareto"), t("chart_pareto_sub"), pal, scale)
    if res is None or not res.contributions:
        empty(p, rect, pal)
        return
    cs = res.contributions
    plot = rect.adjusted(52 * scale, 14 * scale, -52 * scale, -64 * scale)
    n = len(cs)
    slot = plot.width() / n
    bw = min(slot * 0.62, 120 * scale)
    vmax = 100.0

    def Y(v: float) -> float:
        return plot.bottom() - v / vmax * plot.height()

    # ızgara ve eksenler (sol: pay %, sağ: birikimli %)
    p.setFont(mono(11 * scale))
    for v in range(0, 101, 20):
        y = Y(v)
        p.setPen(QPen(QColor(pal.grid), 1))
        p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        p.setPen(QColor(pal.dim))
        p.drawText(QRectF(plot.left() - 48 * scale, y - 8 * scale, 40 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, f"{v}")
        p.drawText(QRectF(plot.right() + 8 * scale, y - 8 * scale, 44 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{v}%")
    # %80 kılavuzu
    p.setPen(QPen(QColor(pal.axis), 1 * scale, Qt.PenStyle.DashLine))
    p.drawLine(QPointF(plot.left(), Y(80)), QPointF(plot.right(), Y(80)))

    cum = 0.0
    pts = []
    for i, c in enumerate(cs):
        cx = plot.left() + slot * (i + 0.5)
        y = Y(c.variance_pct)
        bar = QRectF(cx - bw / 2, y, bw, plot.bottom() - y)
        p.setPen(QPen(QColor(pal.bar_edge), 1 * scale))
        p.setBrush(QColor(pal.bar))
        p.drawRect(bar)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setFont(mono(12 * scale, True))
        if bar.height() > 34 * scale:  # değer çubuğun içinde, birikimli noktayla çakışmaz
            p.setPen(QColor(tema.ON_LIME))
            label = QRectF(cx - slot / 2, y + 10 * scale, slot, 16 * scale)
        else:
            p.setPen(QColor(pal.text))
            label = QRectF(cx - slot / 2, y - 20 * scale, slot, 16 * scale)
        p.drawText(label, Qt.AlignmentFlag.AlignCenter, num(c.variance_pct, 1) + "%")
        # ad (iki satıra kadar)
        p.setPen(QColor(pal.text2))
        p.setFont(ui_font(11.5 * scale))
        sign = "+ " if c.sensitivity > 0 else "− "
        p.drawText(QRectF(cx - slot / 2 + 4 * scale, plot.bottom() + 8 * scale, slot - 8 * scale, 34 * scale),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop | Qt.TextFlag.TextWordWrap,
                   sign + link_name(c.name))
        cum += c.variance_pct
        pts.append(QPointF(cx, Y(cum)))
    # birikimli çizgi
    p.setPen(QPen(QColor(pal.text), 2 * scale))
    p.drawPolyline(QPolygonF(pts))
    p.setBrush(QColor(pal.bg))
    for q in pts:
        p.drawEllipse(q, 4 * scale, 4 * scale)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QColor(pal.text2))
    p.setFont(ui_font(11 * scale))
    p.drawText(QRectF(plot.right() - 160 * scale, Y(100) - 20 * scale, 156 * scale, 16 * scale),
               Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, "— " + t("cumulative"))
    p.setPen(QPen(QColor(pal.axis), 1))
    p.drawLine(QPointF(plot.left(), plot.bottom()), QPointF(plot.right(), plot.bottom()))


# ---------------------------------------------------------------------------
# 3) Histogram
# ---------------------------------------------------------------------------
def draw_histogram(p: QPainter, rect: QRectF, res: StackResult | None, req: Requirement, pal: Palette,
                   scale: float = 1.0, with_header: bool = True) -> None:
    mc = res.monte if res else None
    if with_header:
        sub = t("chart_hist_sub", n=count(mc.n), seed=mc.seed) if mc else ""
        rect = header(p, rect, t("chart_hist"), sub, pal, scale)
    if mc is None or mc.n < 2:
        empty(p, rect, pal)
        return
    data = mc.samples
    lo, hi = mc.vmin, mc.vmax
    for v in (req.min, req.max):
        if v is not None:
            lo, hi = min(lo, v), max(hi, v)
    pad = (hi - lo) * 0.06 or 0.01
    lo, hi = lo - pad, hi + pad
    bins = 90
    edges = np.linspace(lo, hi, bins + 1)
    out_mask = np.zeros(data.shape, dtype=bool)
    if req.min is not None:
        out_mask |= data < req.min
    if req.max is not None:
        out_mask |= data > req.max
    h_in, _ = np.histogram(data[~out_mask], edges)
    h_out, _ = np.histogram(data[out_mask], edges) if out_mask.any() else (np.zeros(bins, dtype=int), None)
    total = h_in + h_out
    peak = int(total.max())
    if mc.std > 0:  # normal eğrinin tepesi de çizim alanına sığsın
        peak = max(peak, mc.n * (edges[1] - edges[0]) / (mc.std * math.sqrt(2 * math.pi)))
    ymax = max(1.0, peak) * 1.12

    plot = rect.adjusted(56 * scale, 18 * scale, -16 * scale, -34 * scale)

    def X(v: float) -> float:
        return plot.left() + (v - lo) / (hi - lo) * plot.width()

    def Y(c: float) -> float:
        return plot.bottom() - c / ymax * plot.height()

    # ızgara (y: örneklerin yüzdesi)
    p.setFont(mono(11 * scale))
    pct_max = ymax / mc.n * 100
    for v in nice_ticks(0, pct_max, 5):
        c = v / 100 * mc.n
        if c > ymax:
            break
        y = Y(c)
        p.setPen(QPen(QColor(pal.grid), 1))
        p.drawLine(QPointF(plot.left(), y), QPointF(plot.right(), y))
        p.setPen(QColor(pal.dim))
        p.drawText(QRectF(plot.left() - 54 * scale, y - 8 * scale, 48 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, num(v, 1) + "%")
    ticks = nice_ticks(lo, hi, 8)
    dg = tick_digits(ticks)
    for tv in ticks:
        x = X(tv)
        p.setPen(QPen(QColor(pal.axis), 1))
        p.drawLine(QPointF(x, plot.bottom()), QPointF(x, plot.bottom() + 4 * scale))
        p.setPen(QColor(pal.dim))
        p.drawText(QRectF(x - 40 * scale, plot.bottom() + 6 * scale, 80 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, num(tv, dg))

    # spek bandı
    band_l = X(req.min) if req.min is not None else plot.left()
    band_r = X(req.max) if req.max is not None else plot.right()
    if req.min is not None or req.max is not None:
        p.fillRect(QRectF(band_l, plot.top(), band_r - band_l, plot.height()), QColor(pal.band))

    # çubuklar
    bw = plot.width() / bins
    p.setPen(Qt.PenStyle.NoPen)
    for i in range(bins):
        x = plot.left() + i * bw
        if h_in[i]:
            p.setBrush(QColor(pal.bar))
            p.drawRect(QRectF(x + 0.5, Y(h_in[i]), max(1.0, bw - 1.0), plot.bottom() - Y(h_in[i])))
        if h_out[i]:
            top = Y(h_in[i] + h_out[i])
            hh = max(2.0 * scale, Y(h_in[i]) - top)
            p.setBrush(QColor(pal.error))
            p.drawRect(QRectF(x + 0.5, Y(h_in[i]) - hh, max(1.0, bw - 1.0), hh))
    p.setBrush(Qt.BrushStyle.NoBrush)

    # normal eğri (MC ortalama ve σ ile)
    if mc.std > 0:
        path = QPainterPath()
        k = mc.n * (edges[1] - edges[0]) / (mc.std * math.sqrt(2 * math.pi))
        for j in range(201):
            v = lo + (hi - lo) * j / 200
            c = k * math.exp(-0.5 * ((v - mc.mean) / mc.std) ** 2)
            pt = QPointF(X(v), Y(c))
            path.moveTo(pt) if j == 0 else path.lineTo(pt)
        p.setPen(QPen(QColor(pal.text2), 1.5 * scale, Qt.PenStyle.DashLine))
        p.drawPath(path)

    # sınır çizgileri
    p.setFont(ui_font(11.5 * scale, True))
    for v, key, align in ((req.min, "lsl", Qt.AlignmentFlag.AlignRight), (req.max, "usl", Qt.AlignmentFlag.AlignLeft)):
        if v is None:
            continue
        x = X(v)
        p.setPen(QPen(QColor(pal.error), 2 * scale))
        p.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        p.setPen(QColor(pal.error))
        label = f"{t(key)} {num(v, 3)}"
        tw = QFontMetricsF(p.font()).horizontalAdvance(label) + 4 * scale
        left_side = align == Qt.AlignmentFlag.AlignRight
        if left_side and x - tw - 6 * scale < rect.left():
            left_side = False  # dışarı taşacaksa bandın içine yaz
        elif not left_side and x + tw + 6 * scale > rect.right():
            left_side = True
        r = QRectF(x - tw - 6 * scale, plot.top() + 2 * scale, tw, 16 * scale) if left_side \
            else QRectF(x + 6 * scale, plot.top() + 2 * scale, tw, 16 * scale)
        p.drawText(r, (Qt.AlignmentFlag.AlignRight if left_side else Qt.AlignmentFlag.AlignLeft)
                   | Qt.AlignmentFlag.AlignVCenter, label)
    # ortalama
    x = X(mc.mean)
    p.setPen(QPen(QColor(pal.text), 1.5 * scale))
    p.drawLine(QPointF(x, plot.top() + 22 * scale), QPointF(x, plot.bottom()))
    p.setFont(mono(11 * scale))
    p.drawText(QRectF(x + 5 * scale, plot.top() + 22 * scale, 160 * scale, 16 * scale),
               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, f"{t('mean')} {num(mc.mean, 4)}")
    p.setPen(QPen(QColor(pal.axis), 1))
    p.drawLine(QPointF(plot.left(), plot.bottom()), QPointF(plot.right(), plot.bottom()))

    # özet kutusu
    lines = [(t("mean_gap"), num(mc.mean, 4)), ("σ", num(mc.std, 4)),
             (t("out_spec"), num(100 * mc.out_fraction, 3) + "%"), (t("ppm"), count(int(round(mc.out_fraction * 1e6))))]
    bx_w, line_h = 220 * scale, 19 * scale
    box = QRectF(plot.right() - bx_w - 8 * scale, plot.top() + 46 * scale, bx_w, line_h * len(lines) + 14 * scale)
    p.setPen(QPen(QColor(pal.axis), 1))
    p.setBrush(QColor(pal.bg))
    p.drawRoundedRect(box, 6 * scale, 6 * scale)
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i, (k, v) in enumerate(lines):
        r = QRectF(box.left() + 10 * scale, box.top() + 7 * scale + i * line_h, box.width() - 20 * scale, line_h)
        p.setPen(QColor(pal.text2))
        p.setFont(ui_font(11.5 * scale))
        p.drawText(r, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, k)
        p.setPen(QColor(pal.text))
        p.setFont(mono(12 * scale, True))
        p.drawText(r, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, v)


# ---------------------------------------------------------------------------
# 4) Yöntem karşılaştırması
# ---------------------------------------------------------------------------
def draw_compare(p: QPainter, rect: QRectF, res: StackResult | None, req: Requirement, pal: Palette,
                 scale: float = 1.0, with_header: bool = True) -> None:
    if with_header:
        rect = header(p, rect, t("chart_compare"), t("chart_compare_sub"), pal, scale)
    if res is None:
        empty(p, rect, pal)
        return
    methods = res.methods()
    lo = min(m.lo for m in methods)
    hi = max(m.hi for m in methods)
    for v in (req.min, req.max, res.nominal_gap):
        if v is not None:
            lo, hi = min(lo, v), max(hi, v)
    pad = (hi - lo) * 0.08 or 0.01
    lo, hi = lo - pad, hi + pad
    label_w = 190 * scale
    plot = rect.adjusted(label_w, 10 * scale, -20 * scale, -34 * scale)

    def X(v: float) -> float:
        return plot.left() + (v - lo) / (hi - lo) * plot.width()

    # spek bandı
    if req.min is not None or req.max is not None:
        bl = X(req.min) if req.min is not None else plot.left()
        br = X(req.max) if req.max is not None else plot.right()
        p.fillRect(QRectF(bl, plot.top(), br - bl, plot.height()), QColor(pal.band))
    ticks = nice_ticks(lo, hi, 8)
    dg = tick_digits(ticks)
    p.setFont(mono(11 * scale))
    for tv in ticks:
        x = X(tv)
        p.setPen(QPen(QColor(pal.grid), 1))
        p.drawLine(QPointF(x, plot.top()), QPointF(x, plot.bottom()))
        p.setPen(QColor(pal.dim))
        p.drawText(QRectF(x - 40 * scale, plot.bottom() + 6 * scale, 80 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, num(tv, dg))
    for v, key in ((req.min, "lsl"), (req.max, "usl")):
        if v is None:
            continue
        p.setPen(QPen(QColor(pal.error), 1.5 * scale))
        p.drawLine(QPointF(X(v), plot.top()), QPointF(X(v), plot.bottom()))
    # nominal boşluk
    p.setPen(QPen(QColor(pal.text2), 1 * scale, Qt.PenStyle.DashLine))
    p.drawLine(QPointF(X(res.nominal_gap), plot.top()), QPointF(X(res.nominal_gap), plot.bottom()))
    p.setFont(ui_font(11 * scale))
    p.setPen(QColor(pal.text2))
    p.drawText(QRectF(X(res.nominal_gap) + 4 * scale, plot.top(), 160 * scale, 14 * scale),
               Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t("nominal_gap"))

    n = len(methods)
    row_h = min(84 * scale, (plot.height() - 20 * scale) / n)
    top = plot.top() + 20 * scale + (plot.height() - 20 * scale - row_h * n) / 2
    for i, m in enumerate(methods):
        y = top + row_h * (i + 0.5)
        col = QColor(pal.ok if m.passed else pal.error)
        if req.min is None and req.max is None:
            col = QColor(pal.text)
        p.setPen(QColor(pal.text))
        p.setFont(ui_font(13 * scale, True))
        p.drawText(QRectF(rect.left(), y - 18 * scale, label_w - 16 * scale, 20 * scale),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, t("m_" + m.key))
        p.setPen(QColor(pal.text2))
        p.setFont(ui_font(11 * scale))
        sub = t("m_mc_sub", n=count(res.monte.n)) if m.key == "mc" and res.monte else t("m_" + m.key + "_sub")
        p.drawText(QRectF(rect.left(), y + 1 * scale, label_w - 16 * scale, 18 * scale),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, sub)
        x0, x1 = X(m.lo), X(m.hi)
        pen = QPen(col, 6 * scale)
        pen.setCapStyle(Qt.PenCapStyle.FlatCap)
        p.setPen(pen)
        p.drawLine(QPointF(x0, y), QPointF(x1, y))
        p.setPen(QPen(col, 2 * scale))
        p.drawLine(QPointF(x0, y - 10 * scale), QPointF(x0, y + 10 * scale))
        p.drawLine(QPointF(x1, y - 10 * scale), QPointF(x1, y + 10 * scale))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(pal.text))
        p.drawEllipse(QPointF(X(m.center), y), 4.5 * scale, 4.5 * scale)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QColor(pal.text))
        p.setFont(mono(11.5 * scale))
        p.drawText(QRectF(x0 - 110 * scale, y - 26 * scale, 106 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, num(m.lo, 3))
        p.drawText(QRectF(x1 + 4 * scale, y - 26 * scale, 110 * scale, 16 * scale),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, num(m.hi, 3))
        if m.ppm is not None and (req.min is not None or req.max is not None):
            p.setPen(QColor(pal.text2))
            p.setFont(mono(11 * scale))
            p.drawText(QRectF(x1 + 4 * scale, y + 8 * scale, 200 * scale, 16 * scale),
                       Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                       f"{count(int(round(m.ppm)))} PPM")


# ---------------------------------------------------------------------------
# Ekran bileşeni
# ---------------------------------------------------------------------------
class ChartWidget(QWidget):
    def __init__(self, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.links: list[Link] = []
        self.res: StackResult | None = None
        self.req = Requirement()
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumSize(400, 300)

    def set_data(self, links: list[Link], res: StackResult | None, req: Requirement) -> None:
        self.links, self.res, self.req = links, res, req
        self.update()

    def paintEvent(self, _ev) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect()).adjusted(22, 18, -22, -16)
        draw(self.kind, p, r, self.links, self.res, self.req, DARK)
        p.end()


def draw(kind: str, p: QPainter, rect: QRectF, links, res, req, pal: Palette, scale: float = 1.0) -> None:
    if kind == "chain":
        draw_chain(p, rect, links, res, pal, scale)
    elif kind == "pareto":
        draw_pareto(p, rect, res, pal, scale)
    elif kind == "hist":
        draw_histogram(p, rect, res, req, pal, scale)
    else:
        draw_compare(p, rect, res, req, pal, scale)
