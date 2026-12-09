"""Ana pencere: katman listesi, kart görünümü, istatistik paneli."""
from __future__ import annotations

import os

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import (QColor, QFont, QImage, QKeySequence, QPainter, QPen, QPixmap, QShortcut,
                           QTransform)
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QCheckBox, QColorDialog, QFileDialog,
                               QFrame, QGraphicsScene, QGraphicsView, QGridLayout, QHBoxLayout,
                               QHeaderView, QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea,
                               QSizePolicy, QTableWidget, QTableWidgetItem, QToolButton, QVBoxLayout,
                               QWidget)

from . import dil, ikon, istatistik, render, tema
from .dil import num, t
from .katmanlar import LoadedLayer, load_files, load_folder

ZOOM_MIN, ZOOM_MAX = 1.0, 4000.0  # piksel / mm


# ---------------------------------------------------------------------------
# Kart görünümü
# ---------------------------------------------------------------------------
class BoardView(QGraphicsView):
    cursorMoved = Signal(float, float)
    zoomChanged = Signal(float)
    measured = Signal(object)  # istatistik.Measurement ya da None
    filesDropped = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.RenderHint.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setCacheMode(QGraphicsView.CacheModeFlag.CacheNone)
        self.layers: list[LoadedLayer] = []
        self.board_scene: render.Scene | None = None
        self.mode = "board"
        self.bottom = False
        self.version = 0
        self._cache_key = None
        self._cache_img: QImage | None = None
        self.measuring = False
        self.points: list[tuple[float, float]] = []
        self.hover: tuple[float, float] | None = None
        self.snaps = istatistik.snap_points([])
        self._pan_from = None
        self._drop_active = False
        self.setMinimumSize(320, 240)

    # --- veri --------------------------------------------------------------
    def set_layers(self, layers: list[LoadedLayer]) -> None:
        self.layers = layers
        self.board_scene = render.Scene(layers) if layers else None
        self.snaps = istatistik.snap_points(layers)
        self.points = []
        self.hover = None
        b = self.board_scene.bounds() if self.board_scene else None
        if b:
            w, h = b[2] - b[0], b[3] - b[1]
            m = max(w, h) * 2 + 20
            self.scene().setSceneRect(QRectF(b[0] - m, b[1] - m, w + 2 * m, h + 2 * m))
        else:
            self.scene().setSceneRect(QRectF(-100, -100, 200, 200))
        self.invalidate()
        self.fit()
        self.measured.emit(None)

    def invalidate(self) -> None:
        self.version += 1
        self.viewport().update()

    def set_mode(self, mode: str) -> None:
        self.mode = mode
        self.invalidate()

    def set_bottom(self, bottom: bool) -> None:
        if bottom == self.bottom:
            return
        centre = self.mapToScene(self.viewport().rect().center())
        self.bottom = bottom
        s = self.scale_factor()
        self._apply_scale(s)
        self.centerOn(centre)
        self.invalidate()

    # --- dönüşüm -----------------------------------------------------------
    def scale_factor(self) -> float:
        return abs(self.transform().m22()) or 1.0

    def _apply_scale(self, s: float) -> None:
        s = max(ZOOM_MIN, min(ZOOM_MAX, s))
        self.setTransform(QTransform.fromScale(-s if self.bottom else s, -s))
        self.zoomChanged.emit(s)

    def fit(self) -> None:
        b = self.board_scene.bounds() if self.board_scene else None
        if not b:
            self._apply_scale(10.0)
            self.centerOn(0, 0)
            return
        vw, vh = max(self.viewport().width(), 50), max(self.viewport().height(), 50)
        w, h = max(b[2] - b[0], 1e-3), max(b[3] - b[1], 1e-3)
        s = min((vw - 80) / w, (vh - 80) / h)
        self._apply_scale(s)
        self.centerOn((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        self.viewport().update()

    def zoom_to(self, x0, y0, x1, y1) -> None:
        vw, vh = self.viewport().width(), self.viewport().height()
        s = min(vw / (x1 - x0), vh / (y1 - y0))
        self._apply_scale(s)
        self.centerOn((x0 + x1) / 2, (y0 + y1) / 2)

    def wheelEvent(self, e) -> None:
        delta = e.angleDelta().y()
        if not delta:
            return
        factor = 1.0015 ** delta
        s = self.scale_factor()
        target = max(ZOOM_MIN, min(ZOOM_MAX, s * factor))
        k = target / s
        self.scale(k, k)
        self.zoomChanged.emit(self.scale_factor())

    # --- fare --------------------------------------------------------------
    def _scene_xy(self, pos) -> tuple[float, float]:
        p = self.mapToScene(pos)
        return p.x(), p.y()

    def _snapped(self, pos) -> tuple[float, float]:
        x, y = self._scene_xy(pos)
        hit = istatistik.nearest(self.snaps, x, y, 12.0 / self.scale_factor())
        return hit if hit else (x, y)

    def set_measuring(self, on: bool) -> None:
        self.measuring = on
        self.setDragMode(QGraphicsView.DragMode.NoDrag if on else QGraphicsView.DragMode.ScrollHandDrag)
        self.viewport().setCursor(Qt.CursorShape.CrossCursor if on else Qt.CursorShape.OpenHandCursor)
        if not on:
            self.hover = None
        self.viewport().update()

    def set_measurement(self, a, b) -> None:
        self.points = [a, b]
        self.measured.emit(istatistik.measure(a, b))
        self.viewport().update()

    def clear_measurement(self) -> None:
        self.points = []
        self.measured.emit(None)
        self.viewport().update()

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.MiddleButton or (self.measuring and e.button() == Qt.MouseButton.RightButton):
            if e.button() == Qt.MouseButton.RightButton:
                self.clear_measurement()
                return
            self._pan_from = e.position().toPoint()
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        if self.measuring and e.button() == Qt.MouseButton.LeftButton:
            p = self._snapped(e.position().toPoint())
            if len(self.points) != 1:
                self.points = [p]
                self.measured.emit(None)
            else:
                self.set_measurement(self.points[0], p)
            self.viewport().update()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e) -> None:
        pos = e.position().toPoint()
        if self._pan_from is not None:
            d = pos - self._pan_from
            self._pan_from = pos
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - d.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - d.y())
            return
        x, y = self._scene_xy(pos)
        self.cursorMoved.emit(x, y)
        if self.measuring:
            self.hover = self._snapped(pos)
            self.viewport().update()
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e) -> None:
        if self._pan_from is not None and e.button() == Qt.MouseButton.MiddleButton:
            self._pan_from = None
            self.viewport().setCursor(Qt.CursorShape.CrossCursor if self.measuring else Qt.CursorShape.OpenHandCursor)
            return
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e) -> None:
        if not self.measuring and e.button() == Qt.MouseButton.LeftButton:
            self.fit()
            return
        super().mouseDoubleClickEvent(e)

    # --- sürükle bırak -----------------------------------------------------
    def dragEnterEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._drop_active = True
            self.viewport().update()

    def dragMoveEvent(self, e) -> None:
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dragLeaveEvent(self, e) -> None:
        self._drop_active = False
        self.viewport().update()

    def dropEvent(self, e) -> None:
        self._drop_active = False
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            e.acceptProposedAction()
            self.filesDropped.emit(paths)
        self.viewport().update()

    # --- çizim -------------------------------------------------------------
    def _composite(self, w: int, h: int, dpr: float) -> QImage | None:
        if self.board_scene is None:
            return None
        vt = self.viewportTransform()
        key = (tuple(round(v, 6) for v in (vt.m11(), vt.m12(), vt.m21(), vt.m22(), vt.dx(), vt.dy())),
               w, h, dpr, self.mode, self.bottom, self.version)
        if key != self._cache_key:
            tr = vt * QTransform.fromScale(dpr, dpr)
            iw, ih = int(round(w * dpr)), int(round(h * dpr))
            fn = render.compose_board if self.mode == "board" else render.compose_layers
            img = fn(self.board_scene, iw, ih, tr, self.bottom)
            img.setDevicePixelRatio(dpr)
            self._cache_key, self._cache_img = key, img
        return self._cache_img

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        vp = self.viewport()
        w, h = vp.width(), vp.height()
        painter.save()
        painter.resetTransform()
        painter.fillRect(0, 0, w, h, QColor(tema.BG))
        # ızgara: 1-2-5 adımlı noktalar, her 5. çizgi daha belirgin
        s = self.scale_factor()
        step = render.nice_step(s, 24.0)
        tl = self.mapToScene(0, 0)
        br = self.mapToScene(w, h)
        x0, x1 = sorted((tl.x(), br.x()))
        y0, y1 = sorted((tl.y(), br.y()))
        import math
        i0, i1 = math.floor(x0 / step), math.ceil(x1 / step)
        j0, j1 = math.floor(y0 / step), math.ceil(y1 / step)
        if (i1 - i0) * (j1 - j0) < 40000:
            minor = QPen(QColor(255, 255, 255, 22), 1.6)
            major = QPen(QColor(255, 255, 255, 48), 2.2)
            minor.setCapStyle(Qt.PenCapStyle.RoundCap)
            major.setCapStyle(Qt.PenCapStyle.RoundCap)
            vt = self.viewportTransform()
            pts_minor, pts_major = [], []
            for i in range(i0, i1 + 1):
                for j in range(j0, j1 + 1):
                    p = vt.map(QPointF(i * step, j * step))
                    (pts_major if (i % 5 == 0 and j % 5 == 0) else pts_minor).append(p)
            painter.setPen(minor)
            painter.drawPoints(pts_minor)
            painter.setPen(major)
            painter.drawPoints(pts_major)
        # orijin artısı
        o = self.mapFromScene(QPointF(0, 0))
        painter.setPen(QPen(QColor(tema.LIME), 1))
        painter.drawLine(o.x() - 6, o.y(), o.x() + 6, o.y())
        painter.drawLine(o.x(), o.y() - 6, o.x(), o.y() + 6)
        img = self._composite(w, h, vp.devicePixelRatioF())
        if img is not None:
            painter.drawImage(0, 0, img)
        painter.restore()

    def drawForeground(self, painter: QPainter, rect: QRectF) -> None:
        vp = self.viewport()
        w, h = vp.width(), vp.height()
        painter.save()
        painter.resetTransform()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.board_scene is None:
            self._draw_empty(painter, w, h)
        pts = list(self.points)
        if self.measuring and len(pts) == 1 and self.hover:
            pts.append(self.hover)
        if pts:
            self._draw_measure(painter, pts)
        if self.measuring and self.hover and len(self.points) != 1:
            p = self.mapFromScene(QPointF(*self.hover))
            painter.setPen(QPen(QColor(tema.LIME), 1.5))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawEllipse(QPointF(p), 6, 6)
        if self._drop_active:
            painter.setPen(QPen(QColor(tema.LIME), 2, Qt.PenStyle.DashLine))
            painter.setBrush(QColor(198, 241, 53, 18))
            painter.drawRoundedRect(QRectF(8, 8, w - 16, h - 16), 10, 10)
            painter.setPen(QColor(tema.LIME))
            painter.setFont(tema.heading_font(16))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignmentFlag.AlignCenter, t("drop_hint"))
        painter.restore()

    def _draw_empty(self, p: QPainter, w: int, h: int) -> None:
        p.setPen(QColor(tema.TEXT))
        p.setFont(tema.heading_font(18))
        p.drawText(QRectF(0, h / 2 - 34, w, 30), Qt.AlignmentFlag.AlignCenter, t("empty_title"))
        f = QFont(tema.ui_font_family())
        f.setPixelSize(13)
        p.setFont(f)
        p.setPen(QColor(tema.TEXT_2))
        p.drawText(QRectF(0, h / 2, w, 24), Qt.AlignmentFlag.AlignCenter, t("empty_body"))

    def _draw_measure(self, p: QPainter, pts) -> None:
        a = QPointF(self.mapFromScene(QPointF(*pts[0])))
        lime = QColor(tema.LIME)
        if len(pts) == 2:
            b = QPointF(self.mapFromScene(QPointF(*pts[1])))
            # dx / dy kılavuz çizgileri
            corner = QPointF(b.x(), a.y())
            p.setPen(QPen(QColor(198, 241, 53, 110), 1, Qt.PenStyle.DashLine))
            p.drawLine(a, corner)
            p.drawLine(corner, b)
            halo = QPen(QColor(0, 0, 0, 170), 5)
            halo.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(halo)
            p.drawLine(a, b)
            p.setPen(QPen(lime, 2))
            p.drawLine(a, b)
            m = istatistik.measure(pts[0], pts[1])
            label = f"{num(m.distance, 3)} mm  ·  {num(m.distance_mil, 1)} mil"
            f = tema.mono_font(13, bold=True)
            p.setFont(f)
            fm = p.fontMetrics()
            tw = fm.horizontalAdvance(label) + 20
            mid = (a + b) / 2
            box = QRectF(mid.x() - tw / 2, mid.y() - 34, tw, 26)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(lime)
            p.drawRoundedRect(box, 6, 6)
            p.setPen(QColor(tema.ON_LIME))
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, label)
            ends = (a, b)
        else:
            ends = (a,)
        for q in ends:
            p.setPen(QPen(QColor(0, 0, 0, 200), 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(q, 6, 6)
            p.setPen(QPen(lime, 2))
            p.drawEllipse(q, 6, 6)
            p.drawLine(q + QPointF(-10, 0), q + QPointF(-4, 0))
            p.drawLine(q + QPointF(4, 0), q + QPointF(10, 0))
            p.drawLine(q + QPointF(0, -10), q + QPointF(0, -4))
            p.drawLine(q + QPointF(0, 4), q + QPointF(0, 10))

    def resizeEvent(self, e) -> None:
        super().resizeEvent(e)
        self.viewport().update()


# ---------------------------------------------------------------------------
# Yardımcı parçalar
# ---------------------------------------------------------------------------
def _label(text: str = "", name: str | None = None) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    return lb


class LayerRow(QFrame):
    changed = Signal()

    def __init__(self, layer: LoadedLayer, parent=None):
        super().__init__(parent)
        self.layer = layer
        self.setObjectName("row")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(10)
        self.check = QCheckBox()
        self.check.setChecked(layer.visible)
        self.check.toggled.connect(self._toggled)
        self.swatch = QToolButton()
        self.swatch.setObjectName("swatch")
        self.swatch.setFixedSize(18, 18)
        self.swatch.setCursor(Qt.CursorShape.PointingHandCursor)
        self.swatch.clicked.connect(self._pick)
        text = QVBoxLayout()
        text.setSpacing(1)
        self.name = _label("", None)
        self.name.setStyleSheet(f"color: {tema.TEXT}; font-weight: 600;")
        self.file = _label(layer.filename, "dim")
        self.file.setToolTip(layer.path)
        text.addWidget(self.name)
        text.addWidget(self.file)
        lay.addWidget(self.check)
        lay.addWidget(self.swatch)
        lay.addLayout(text, 1)
        self.badge = _label("", "warn")
        lay.addWidget(self.badge)
        self._paint_swatch()
        self.retranslate()

    def retranslate(self) -> None:
        key = self.layer.kind
        if key == "drill" and self.layer.drill is not None and self.layer.drill.plated is not None:
            key = "drill_pth" if self.layer.drill.plated else "drill_npth"
        self.name.setText(t(key))
        n = len(self.layer.errors)
        if self.layer.gerber:
            n += len(self.layer.gerber.warnings)
        if self.layer.drill:
            n += len(self.layer.drill.warnings)
        self.badge.setText("!" if n else "")
        self.badge.setToolTip(t("warnings", n=n) if n else "")

    def _paint_swatch(self) -> None:
        c = self.layer.color
        self.swatch.setStyleSheet(
            f"QToolButton#swatch {{ background: {c}; border: 1px solid {tema.BORDER_STRONG}; border-radius: 4px; }}"
            f"QToolButton#swatch:hover {{ border: 1px solid {tema.LIME}; }}")
        self.swatch.setToolTip(t("choose_color"))

    def _toggled(self, on: bool) -> None:
        self.layer.visible = on
        self.setObjectName("row" if on else "rowOff")
        self.style().unpolish(self)
        self.style().polish(self)
        self.changed.emit()

    def _pick(self) -> None:
        dlg = QColorDialog(QColor(self.layer.color), self)
        dlg.setWindowTitle(t("choose_color"))
        dlg.setOption(QColorDialog.ColorDialogOption.DontUseNativeDialog, True)
        if dlg.exec():
            self.layer.color = dlg.currentColor().name()
            self._paint_swatch()
            self.changed.emit()


class StatCard(QFrame):
    def __init__(self, key: str, accent: bool = False, parent=None):
        super().__init__(parent)
        self.key = key
        self.setObjectName("cardAccent" if accent else "card")
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 10, 12, 10)
        v.setSpacing(2)
        self.title = _label("", "dim")
        self.value = _label("–", "bigValue" if accent else "value")
        self.unit = _label("", "dim")
        v.addWidget(self.title)
        v.addWidget(self.value)
        v.addWidget(self.unit)

    def set(self, value: str, unit: str = "") -> None:
        self.value.setText(value)
        self.unit.setText(unit)
        self.unit.setVisible(bool(unit))

    def retranslate(self) -> None:
        self.title.setText(t(self.key))


def _segment(texts_keys: list[str], parent) -> tuple[QWidget, QButtonGroup, list[QToolButton]]:
    w = QWidget(parent)
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(0)
    group = QButtonGroup(w)
    group.setExclusive(True)
    buttons = []
    for i, key in enumerate(texts_keys):
        b = QToolButton(w)
        b.setCheckable(True)
        b.setObjectName("segFirst" if i == 0 else ("segLast" if i == len(texts_keys) - 1 else "seg"))
        b.setProperty("key", key)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        group.addButton(b, i)
        h.addWidget(b)
        buttons.append(b)
    buttons[0].setChecked(True)
    return w, group, buttons


def _vsep() -> QFrame:
    f = QFrame()
    f.setObjectName("sep")
    f.setFixedHeight(24)
    return f


# ---------------------------------------------------------------------------
# Ana pencere
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.layers: list[LoadedLayer] = []
        self.rows: list[LayerRow] = []
        self.source_note = ""
        self.setWindowIcon(ikon.icon())
        self.resize(1600, 1000)
        self.setMinimumSize(1100, 700)

        root = QWidget()
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_header())

        body = QHBoxLayout()
        body.setContentsMargins(14, 14, 14, 14)
        body.setSpacing(14)
        outer.addLayout(body, 1)
        body.addWidget(self._build_left())
        self.view = BoardView()
        frame = QFrame()
        frame.setObjectName("view")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(1, 1, 1, 1)
        fl.addWidget(self.view)
        body.addWidget(frame, 1)
        body.addWidget(self._build_right())

        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        self.lbl_cursor = QLabel()
        self.lbl_cursor.setFont(tema.mono_font(12))
        self.lbl_zoom = QLabel()
        self.lbl_zoom.setFont(tema.mono_font(12))
        self.lbl_source = QLabel()
        sb.addWidget(self.lbl_cursor)
        sb.addWidget(self.lbl_zoom)
        sb.addPermanentWidget(self.lbl_source)

        self.view.cursorMoved.connect(self._on_cursor)
        self.view.zoomChanged.connect(self._on_zoom)
        self.view.measured.connect(self._on_measured)
        self.view.filesDropped.connect(self.open_paths)

        QShortcut(QKeySequence("F"), self, activated=self.view.fit)
        QShortcut(QKeySequence("M"), self, activated=self.btn_measure.toggle)
        QShortcut(QKeySequence("Esc"), self, activated=self.view.clear_measurement)
        QShortcut(QKeySequence.StandardKey.Open, self, activated=self.choose_folder)

        self._cursor = (0.0, 0.0)
        self.retranslate()

    # --- kurulum -----------------------------------------------------------
    def _build_header(self) -> QFrame:
        hdr = QFrame()
        hdr.setObjectName("header")
        hdr.setFixedHeight(64)
        h = QHBoxLayout(hdr)
        h.setContentsMargins(18, 10, 18, 10)
        h.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(QPixmap.fromImage(ikon.render(64)).scaled(
            34, 34, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        h.addWidget(logo)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        self.lbl_title = _label("", "title")
        self.lbl_title.setFont(tema.heading_font(16))
        self.lbl_sub = _label("", "subtitle")
        titles.addWidget(self.lbl_title)
        titles.addWidget(self.lbl_sub)
        h.addLayout(titles)
        h.addSpacing(18)

        self.btn_open = QPushButton()
        self.btn_open.setObjectName("primary")
        self.btn_open.clicked.connect(self.choose_folder)
        self.btn_add = QPushButton()
        self.btn_add.clicked.connect(self.choose_files)
        h.addWidget(self.btn_open)
        h.addWidget(self.btn_add)
        h.addStretch(1)

        self.btn_fit = QPushButton()
        self.btn_fit.clicked.connect(lambda: self.view.fit())
        self.btn_measure = QPushButton()
        self.btn_measure.setCheckable(True)
        self.btn_measure.toggled.connect(self._on_measure_toggled)
        h.addWidget(self.btn_fit)
        h.addWidget(self.btn_measure)
        h.addWidget(_vsep())
        seg, self.grp_mode, self.btn_modes = _segment(["mode_board", "mode_layers"], hdr)
        self.grp_mode.idToggled.connect(self._on_mode)
        h.addWidget(seg)
        seg2, self.grp_side, self.btn_sides = _segment(["side_top", "side_bottom"], hdr)
        self.grp_side.idToggled.connect(self._on_side)
        h.addWidget(seg2)
        h.addWidget(_vsep())
        self.btn_lang = QPushButton()
        self.btn_lang.setFixedWidth(52)
        self.btn_lang.clicked.connect(self.toggle_language)
        h.addWidget(self.btn_lang)
        for b in [self.btn_open, self.btn_add, self.btn_fit, self.btn_measure, self.btn_lang]:
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        return hdr

    def _build_left(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(300)
        v = QVBoxLayout(panel)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(10)
        top = QHBoxLayout()
        self.lbl_layers = _label("", "section")
        self.lbl_layer_count = _label("", "dim")
        top.addWidget(self.lbl_layers)
        top.addStretch(1)
        top.addWidget(self.lbl_layer_count)
        v.addLayout(top)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        holder = QWidget()
        self.rows_box = QVBoxLayout(holder)
        self.rows_box.setContentsMargins(0, 0, 4, 0)
        self.rows_box.setSpacing(6)
        self.rows_box.addStretch(1)
        scroll.setWidget(holder)
        v.addWidget(scroll, 1)
        self.lbl_note = _label("", "dim")
        self.lbl_note.setWordWrap(True)
        v.addWidget(self.lbl_note)
        return panel

    def _build_right(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setFixedWidth(340)
        v = QVBoxLayout(panel)
        v.setContentsMargins(14, 14, 14, 14)
        v.setSpacing(10)
        self.lbl_stats = _label("", "section")
        v.addWidget(self.lbl_stats)
        self.card_size = StatCard("board_size", accent=True)
        v.addWidget(self.card_size)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.cards = {}
        for i, key in enumerate(["pads", "tracks", "min_track", "total_holes", "copper_layers", "board_area"]):
            c = StatCard(key)
            self.cards[key] = c
            grid.addWidget(c, i // 2, i % 2)
        v.addLayout(grid)

        self.lbl_drills = _label("", "section")
        v.addSpacing(4)
        v.addWidget(self.lbl_drills)
        self.tbl = QTableWidget(0, 4)
        self.tbl.verticalHeader().setVisible(False)
        self.tbl.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tbl.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.tbl.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.tbl.setShowGrid(False)
        self.tbl.setAlternatingRowColors(True)
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tbl.verticalHeader().setDefaultSectionSize(28)
        self.tbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        v.addWidget(self.tbl, 1)

        self.lbl_measure = _label("", "section")
        v.addSpacing(4)
        v.addWidget(self.lbl_measure)
        card = QFrame()
        card.setObjectName("card")
        g = QGridLayout(card)
        g.setContentsMargins(12, 10, 12, 10)
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(4)
        self.m_dist = _label("–", "bigValue")
        self.m_mil = _label("", "dim")
        self.m_dx_t, self.m_dx = _label("ΔX", "dim"), _label("–", "mono")
        self.m_dy_t, self.m_dy = _label("ΔY", "dim"), _label("–", "mono")
        self.m_ang_t, self.m_ang = _label("", "dim"), _label("–", "mono")
        self.m_hint = _label("", "dim")
        self.m_hint.setWordWrap(True)
        g.addWidget(self.m_dist, 0, 0, 1, 3)
        g.addWidget(self.m_mil, 1, 0, 1, 3)
        g.addWidget(self.m_dx_t, 2, 0)
        g.addWidget(self.m_dy_t, 2, 1)
        g.addWidget(self.m_ang_t, 2, 2)
        g.addWidget(self.m_dx, 3, 0)
        g.addWidget(self.m_dy, 3, 1)
        g.addWidget(self.m_ang, 3, 2)
        g.addWidget(self.m_hint, 4, 0, 1, 3)
        v.addWidget(card)
        return panel

    # --- yükleme -----------------------------------------------------------
    def set_layers(self, layers: list[LoadedLayer], note: str = "") -> None:
        self.layers = layers
        self.source_note = note
        for r in self.rows:
            r.setParent(None)
            r.deleteLater()
        self.rows = []
        for i, layer in enumerate(layers):
            row = LayerRow(layer)
            row.changed.connect(self._on_layer_changed)
            self.rows_box.insertWidget(i, row)
            self.rows.append(row)
        self.view.set_layers(layers)
        self._update_stats()
        self.retranslate()

    def open_paths(self, paths: list[str]) -> None:
        files: list[str] = []
        folder_note = ""
        for p in paths:
            if os.path.isdir(p):
                layers = load_folder(p)
                files += [lay.path for lay in layers]
                folder_note = p
            elif os.path.isfile(p):
                files.append(p)
        layers = load_files(sorted(set(files)))
        if not layers:
            QMessageBox.warning(self, t("app_title"), t("no_valid"))
            return
        self.set_layers(layers, folder_note or os.path.dirname(layers[0].path))

    def choose_folder(self) -> None:
        d = QFileDialog.getExistingDirectory(self, t("open_folder_title"))
        if d:
            self.open_paths([d])

    def choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, t("add_files_title"), "", t("file_filter"))
        if files:
            existing = [lay.path for lay in self.layers if os.path.isfile(lay.path)]
            self.open_paths(existing + files)

    # --- olaylar -----------------------------------------------------------
    def _on_layer_changed(self) -> None:
        self.view.invalidate()

    def _on_measure_toggled(self, on: bool) -> None:
        self.view.set_measuring(on)
        self.view.setFocus()

    def _on_mode(self, idx: int, checked: bool) -> None:
        if checked:
            self.view.set_mode("board" if idx == 0 else "layers")

    def _on_side(self, idx: int, checked: bool) -> None:
        if checked:
            self.view.set_bottom(idx == 1)

    def _on_cursor(self, x: float, y: float) -> None:
        self._cursor = (x, y)
        self.lbl_cursor.setText(t("cursor", x=num(x, 3), y=num(y, 3)))

    def _on_zoom(self, s: float) -> None:
        self.lbl_zoom.setText(t("zoom", z=f"{num(s, 1)} px/mm"))

    def _on_measured(self, m) -> None:
        if m is None:
            self.m_dist.setText("–")
            self.m_mil.setText(t("measure_none"))
            for lb in (self.m_dx, self.m_dy, self.m_ang):
                lb.setText("–")
            return
        self.m_dist.setText(f"{num(m.distance, 3)} mm")
        self.m_mil.setText(f"{num(m.distance_mil, 1)} mil")
        self.m_dx.setText(num(m.dx, 3))
        self.m_dy.setText(num(m.dy, 3))
        self.m_ang.setText(f"{num(m.angle, 1)}°")

    def toggle_language(self) -> None:
        dil.set_language("en" if dil.language() == "tr" else "tr")
        self.retranslate()

    # --- metinler ----------------------------------------------------------
    def _update_stats(self) -> None:
        sc = self.view.board_scene
        loops = []
        for lay in self.layers:
            if lay.kind == "outline" and lay.gerber is not None:
                loops += render.outline_loops(lay.gerber)
        rect = None
        area = None
        if loops:
            xs = [x for lp in loops for x, _ in lp]
            ys = [y for lp in loops for _, y in lp]
            rect = (min(xs), min(ys), max(xs), max(ys))
            area = istatistik.outline_area(loops)
        self.stats = istatistik.compute(self.layers, rect, area)
        _ = sc

    def retranslate(self) -> None:
        self.setWindowTitle(t("app_title"))
        self.lbl_title.setText(t("app_title"))
        self.lbl_sub.setText(t("app_sub"))
        self.btn_open.setText(t("open_folder"))
        self.btn_add.setText(t("add_files"))
        self.btn_fit.setText(t("fit"))
        self.btn_fit.setToolTip(t("tip_fit"))
        self.btn_measure.setText(t("measure"))
        self.btn_measure.setToolTip(t("tip_measure"))
        for b in self.btn_modes:
            b.setText(t(b.property("key")))
            b.setToolTip(t("tip_mode"))
        for b in self.btn_sides:
            b.setText(t(b.property("key")))
            b.setToolTip(t("tip_side"))
        self.btn_lang.setText(t("lang"))
        self.btn_lang.setToolTip(t("tip_lang"))
        self.lbl_layers.setText(t("layers"))
        self.lbl_layer_count.setText(str(len(self.layers)) if self.layers else "")
        self.lbl_stats.setText(t("stats"))
        self.lbl_drills.setText(t("drill_table"))
        self.lbl_measure.setText(t("measurement"))
        self.m_ang_t.setText(t("angle"))
        self.m_hint.setText(t("measure_hint"))
        for r in self.rows:
            r.retranslate()
            r._paint_swatch()
        self.card_size.retranslate()
        for c in self.cards.values():
            c.retranslate()
        note = ""
        if self.source_note == "sample":
            note = t("sample_note")
        elif self.source_note:
            note = t("folder_note", p=self.source_note)
        self.lbl_note.setText(note)
        self.lbl_source.setText(t("loaded", n=len(self.layers)) if self.layers else "")
        self._on_cursor(*self._cursor)
        self._on_zoom(self.view.scale_factor())
        self._fill_stats()
        self.view.viewport().update()

    def _fill_stats(self) -> None:
        st = getattr(self, "stats", None)
        if st is None or not self.layers:
            self.card_size.set("–")
            for c in self.cards.values():
                c.set("–")
            self.tbl.setRowCount(0)
            self._on_measured(None)
            return
        self.card_size.set(f"{num(st.width, 2)} × {num(st.height, 2)}", "mm")
        self.cards["board_area"].set(num(st.area / 100.0, 2), "cm²")
        self.cards["pads"].set(str(st.pads))
        self.cards["tracks"].set(str(st.tracks))
        if st.min_track is not None:
            self.cards["min_track"].set(num(st.min_track, 3), f"mm · {num(st.min_track * istatistik.MIL_PER_MM, 1)} mil")
        else:
            self.cards["min_track"].set("–")
        self.cards["total_holes"].set(str(st.total_holes))
        self.cards["copper_layers"].set(str(st.copper_layers))
        heads = [t("dia") + " (mm)", t("count"), t("slots"), t("hole_kind")]
        self.tbl.setHorizontalHeaderLabels(heads)
        self.tbl.setRowCount(len(st.drills))
        mono = tema.mono_font(12)
        for r, row in enumerate(st.drills):
            kind = t("plated") if row.plated else (t("nonplated") if row.plated is False else "–")
            vals = [num(row.diameter, 3), str(row.count), str(row.slots) if row.slots else "–", kind]
            for c, val in enumerate(vals):
                it = QTableWidgetItem(val)
                it.setTextAlignment(Qt.AlignmentFlag.AlignVCenter | (Qt.AlignmentFlag.AlignLeft if c in (0, 3) else Qt.AlignmentFlag.AlignRight))
                if c < 3:
                    it.setFont(mono)
                if c == 3:
                    it.setForeground(QColor(tema.LIME if row.plated else tema.TEXT_2))
                self.tbl.setItem(r, c, it)
        hh = self.tbl.horizontalHeader()
        hh.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        if not self.view.points or len(self.view.points) < 2:
            self._on_measured(None)
