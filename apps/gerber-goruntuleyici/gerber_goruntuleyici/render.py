"""Katmanları QPainter ile çizer.

Her katman bir kez QPicture olarak kaydedilir (mm koordinatında, beyaz, LPC
nesneleri Clear kipinde). Görünüm değiştikçe kayıtlar ekran boyutunda saydam
görüntülere oynatılır ve renklendirilip birleştirilir. Böylece Python döngüsü
yalnız yüklemede çalışır; yakınlaştırma ve kaydırma C++ tarafında kalır.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QImage, QPainter, QPainterPath, QPainterPathStroker, QPen, QPicture,
                           QPolygonF, QRadialGradient, QTransform)

from .gerber import Aperture, Flash, GerberLayer, Region, Stroke, ccw, convex_hull
from .katmanlar import LAYER_ORDER, LoadedLayer

WHITE = QColor(255, 255, 255)

# Gerçekçi görünüm renkleri
MASK_GREEN = QColor("#1B5A37")
COPPER_UNDER_MASK = QColor("#2E8452")
FR4 = QColor("#A8945C")
GOLD = QColor("#DDB252")
SILK = QColor("#F3F3EE")
EDGE = QColor("#0F3A22")


# ---------------------------------------------------------------------------
# Yol üretimi
# ---------------------------------------------------------------------------
def _poly(pts) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in pts])


def aperture_path(ap: Aperture) -> QPainterPath:
    """Açıklığın açık/kapalı şekillerinden tek bir yol (delikler çıkarılmış)."""
    path: QPainterPath | None = None
    for sh in ap.shapes:
        sp = QPainterPath()
        if sh[0] == "circle":
            r = sh[4] / 2
            if r <= 0:
                continue
            sp.addEllipse(QPointF(sh[2], sh[3]), r, r)
        else:
            if len(sh[2]) < 3:
                continue
            sp.addPolygon(_poly(sh[2]))
            sp.closeSubpath()
        if path is None:
            path = sp if sh[1] else QPainterPath()
            continue
        path = path.united(sp) if sh[1] else path.subtracted(sp)
    return path or QPainterPath()


def _stroke_hull_path(ap: Aperture, pts) -> QPainterPath:
    """Dairesel olmayan açıklıkla çizilen hat: her parça iki uçtaki şeklin dışbükey zarfı."""
    outline = ap.outline_points()
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        hull = convex_hull([(x0 + px, y0 + py) for px, py in outline] + [(x1 + px, y1 + py) for px, py in outline])
        if len(hull) >= 3:
            path.addPolygon(_poly(ccw(hull)))
            path.closeSubpath()
    return path


def _region_path(r: Region) -> QPainterPath:
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.WindingFill)
    for c in r.contours:
        if len(c) >= 3:
            path.addPolygon(_poly(ccw(c)))
            path.closeSubpath()
    return path


def record_gerber(g: GerberLayer) -> QPicture:
    pic = QPicture()
    p = QPainter(pic)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    ap_cache: dict[int, QPainterPath] = {}
    dark_state: bool | None = None
    for o in g.objects:
        if o.dark != dark_state:
            dark_state = o.dark
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver if o.dark
                                 else QPainter.CompositionMode.CompositionMode_Clear)
        if isinstance(o, Flash):
            ap = g.apertures.get(o.aperture)
            if ap is None:
                continue
            if o.aperture not in ap_cache:
                ap_cache[o.aperture] = aperture_path(ap)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(WHITE)
            p.drawPath(ap_cache[o.aperture].translated(o.x, o.y))
        elif isinstance(o, Stroke):
            ap = g.apertures.get(o.aperture)
            if ap is None or len(o.points) < 1:
                continue
            if ap.is_circle or not ap.shapes:
                d = ap.diameter if ap.shapes else 0.0
                pen = QPen(WHITE, d) if d > 0 else QPen(WHITE, 0)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
                pen.setCosmetic(d <= 0)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                pts = o.points
                if len(pts) == 1 or all(abs(x - pts[0][0]) < 1e-12 and abs(y - pts[0][1]) < 1e-12 for x, y in pts):
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(WHITE)
                    p.drawEllipse(QPointF(*pts[0]), d / 2, d / 2)
                else:
                    p.drawPolyline(_poly(pts))
            else:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(WHITE)
                p.drawPath(_stroke_hull_path(ap, o.points))
        elif isinstance(o, Region):
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(WHITE)
            p.drawPath(_region_path(o))
    p.end()
    return pic


def record_drill(layer: LoadedLayer, rings: bool = False) -> QPicture:
    """Delikleri dolu daire (ya da halka) olarak kaydeder."""
    ex = layer.drill
    pic = QPicture()
    p = QPainter(pic)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if ex is not None:
        if rings:
            pen = QPen(WHITE, 1.2)
            pen.setCosmetic(True)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
        else:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(WHITE)
        for h in ex.hits:
            r = ex.tools.get(h.tool, 0.0) / 2
            if r > 0:
                p.drawEllipse(QPointF(h.x, h.y), r, r)
        for s in ex.slots:
            d = ex.tools.get(s.tool, 0.0)
            if d <= 0:
                continue
            path = QPainterPath(QPointF(s.x0, s.y0))
            path.lineTo(s.x1, s.y1)
            st = QPainterPathStroker()
            st.setWidth(d)
            st.setCapStyle(Qt.PenCapStyle.RoundCap)
            outline = st.createStroke(path)
            if rings:
                p.drawPath(outline.simplified())
            else:
                p.fillPath(outline.simplified(), WHITE)
    p.end()
    return pic


# ---------------------------------------------------------------------------
# Kart kenarı
# ---------------------------------------------------------------------------
def outline_loops(g: GerberLayer, tol: float = 0.02) -> list[list[tuple[float, float]]]:
    """Kenar katmanındaki hatları uç uca ekleyerek kapalı döngüler çıkarır."""
    segs = [list(o.points) for o in g.objects if isinstance(o, Stroke) and len(o.points) >= 2]
    loops: list[list[tuple[float, float]]] = []

    def close(a, b):
        return abs(a[0] - b[0]) <= tol and abs(a[1] - b[1]) <= tol

    while segs:
        chain = segs.pop(0)
        grown = True
        while grown and not close(chain[0], chain[-1]):
            grown = False
            for i, s in enumerate(segs):
                if close(chain[-1], s[0]):
                    chain += s[1:]
                elif close(chain[-1], s[-1]):
                    chain += list(reversed(s))[1:]
                elif close(chain[0], s[-1]):
                    chain = s[:-1] + chain
                elif close(chain[0], s[0]):
                    chain = list(reversed(s))[:-1] + chain
                else:
                    continue
                segs.pop(i)
                grown = True
                break
        if len(chain) >= 4 and close(chain[0], chain[-1]):
            loops.append(chain)
    return loops


def board_shape(layers: list[LoadedLayer]) -> QPainterPath:
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for layer in layers:
        if layer.kind == "outline" and layer.gerber is not None:
            for loop in outline_loops(layer.gerber):
                path.addPolygon(_poly(loop))
                path.closeSubpath()
    if path.isEmpty():
        b = union_bounds([lay for lay in layers if lay.kind.startswith("cu")] or layers)
        if b:
            m = 1.0
            path.addRoundedRect(QRectF(b[0] - m, b[1] - m, b[2] - b[0] + 2 * m, b[3] - b[1] + 2 * m), 1.0, 1.0)
    return path


def layer_bounds(layer: LoadedLayer):
    if layer.gerber is not None:
        return layer.gerber.bounds()
    if layer.drill is not None:
        return layer.drill.bounds()
    return None


def union_bounds(layers: list[LoadedLayer]):
    bs = [b for b in (layer_bounds(lay) for lay in layers) if b]
    if not bs:
        return None
    return min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs)


# ---------------------------------------------------------------------------
# Birleştirme
# ---------------------------------------------------------------------------
class Scene:
    """Yüklü katmanların kayıtları ve görünüm ayarları."""

    def __init__(self, layers: list[LoadedLayer]):
        self.layers = layers
        self.pictures: dict[int, QPicture] = {}
        self.rings: dict[int, QPicture] = {}
        for i, layer in enumerate(layers):
            if layer.gerber is not None:
                self.pictures[i] = record_gerber(layer.gerber)
            elif layer.drill is not None:
                self.pictures[i] = record_drill(layer)
                self.rings[i] = record_drill(layer, rings=True)
        self.board = board_shape(layers)
        self.board_picture = QPicture()
        p = QPainter(self.board_picture)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(WHITE)
        p.drawPath(self.board)
        p.end()

    def bounds(self):
        b = union_bounds(self.layers)
        if not self.board.isEmpty():
            r = self.board.boundingRect()
            bb = (r.left(), r.top(), r.right(), r.bottom())
            if b is None:
                return bb
            return min(b[0], bb[0]), min(b[1], bb[1]), max(b[2], bb[2]), max(b[3], bb[3])
        return b

    def indices(self, *kinds: str) -> list[int]:
        return [i for i, lay in enumerate(self.layers) if lay.kind in kinds and lay.visible and i in self.pictures]


def _blank(w: int, h: int) -> QImage:
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    return img


def _play(pics: list[QPicture], w: int, h: int, tr: QTransform) -> QImage:
    img = _blank(w, h)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setTransform(tr)
    for pic in pics:
        p.drawPicture(0, 0, pic)
    p.end()
    return img


def _tint(img: QImage, color: QColor) -> QImage:
    p = QPainter(img)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(img.rect(), color)
    p.end()
    return img


def _combine(dst: QImage, src: QImage, mode: QPainter.CompositionMode) -> QImage:
    p = QPainter(dst)
    p.setCompositionMode(mode)
    p.drawImage(0, 0, src)
    p.end()
    return dst


def compose_layers(scene: Scene, w: int, h: int, tr: QTransform, bottom: bool) -> QImage:
    """Renkli katman görünümü."""
    acc = _blank(w, h)
    order = list(LAYER_ORDER)
    if bottom:
        order = ["silk_top", "paste_top", "mask_top", "cu_top", "cu_in", "cu_bot",
                 "mask_bot", "paste_bot", "silk_bot", "outline", "drill", "other"]
    p = QPainter(acc)
    for kind in order:
        for i in scene.indices(kind):
            layer = scene.layers[i]
            if kind == "drill":
                p.end()
                holes = _play([scene.pictures[i]], w, h, tr)
                _combine(acc, holes, QPainter.CompositionMode.CompositionMode_DestinationOut)
                ring = _tint(_play([scene.rings[i]], w, h, tr), QColor(layer.color))
                p = QPainter(acc)
                p.setOpacity(layer.opacity)
                p.drawImage(0, 0, ring)
                continue
            img = _tint(_play([scene.pictures[i]], w, h, tr), QColor(layer.color))
            p.setOpacity(layer.opacity)
            p.drawImage(0, 0, img)
    p.end()
    return acc


def compose_board(scene: Scene, w: int, h: int, tr: QTransform, bottom: bool) -> QImage:
    """Gerçekçi görünüm: yeşil maske, altın kaplı açık bakır, beyaz serigrafi."""
    side = "bot" if bottom else "top"
    board_img = _play([scene.board_picture], w, h, tr)
    acc = _tint(board_img.copy(), MASK_GREEN)

    cu_idx = scene.indices(f"cu_{side}")
    mask_idx = scene.indices(f"mask_{side}")
    silk_idx = scene.indices(f"silk_{side}")
    drill_idx = scene.indices("drill")

    copper = _play([scene.pictures[i] for i in cu_idx], w, h, tr) if cu_idx else None
    if mask_idx:
        openings = _play([scene.pictures[i] for i in mask_idx], w, h, tr)
    elif copper is not None:
        openings = board_img.copy()  # maske yoksa çıplak kart
    else:
        openings = None

    if copper is not None:
        under = _tint(copper.copy(), COPPER_UNDER_MASK)
        p = QPainter(acc)
        p.setOpacity(0.9)
        p.drawImage(0, 0, under)
        p.end()
    if openings is not None:
        bare = _combine(_tint(openings.copy(), FR4), board_img, QPainter.CompositionMode.CompositionMode_DestinationIn)
        _combine(acc, bare, QPainter.CompositionMode.CompositionMode_SourceOver)
        if copper is not None:
            gold = _combine(copper.copy(), openings, QPainter.CompositionMode.CompositionMode_DestinationIn)
            _tint(gold, GOLD)
            _combine(acc, gold, QPainter.CompositionMode.CompositionMode_SourceOver)
    if silk_idx:
        silk = _play([scene.pictures[i] for i in silk_idx], w, h, tr)
        if openings is not None and mask_idx:
            _combine(silk, openings, QPainter.CompositionMode.CompositionMode_DestinationOut)
        _tint(silk, SILK)
        _combine(acc, silk, QPainter.CompositionMode.CompositionMode_SourceOver)

    # hafif ışık: sol üstten yumuşak parlaklık, kenarda gölge
    p = QPainter(acc)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceAtop)
    g = QRadialGradient(QPointF(w * 0.3, h * 0.25), max(w, h) * 0.9)
    g.setColorAt(0.0, QColor(255, 255, 255, 26))
    g.setColorAt(0.6, QColor(255, 255, 255, 0))
    g.setColorAt(1.0, QColor(0, 0, 0, 40))
    p.fillRect(acc.rect(), QBrush(g))
    p.end()

    _combine(acc, board_img, QPainter.CompositionMode.CompositionMode_DestinationIn)
    if drill_idx:
        holes = _play([scene.pictures[i] for i in drill_idx], w, h, tr)
        _combine(acc, holes, QPainter.CompositionMode.CompositionMode_DestinationOut)

    # kart kenarı çizgisi
    p = QPainter(acc)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setTransform(tr)
    pen = QPen(EDGE, 1.5)
    pen.setCosmetic(True)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(scene.board)
    p.end()
    return acc


def nice_step(px_per_mm: float, min_px: float = 22.0) -> float:
    """Ekranda en az min_px piksel aralıklı 1-2-5 dizisinden ızgara adımı (mm)."""
    raw = min_px / max(px_per_mm, 1e-9)
    e = math.floor(math.log10(raw))
    for m in (1, 2, 5, 10):
        step = m * 10 ** e
        if step >= raw:
            return step
    return 10 ** (e + 1)
