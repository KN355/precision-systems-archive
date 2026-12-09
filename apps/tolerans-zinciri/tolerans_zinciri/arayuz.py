"""Ana pencere: halka tablosu, gereksinim, Monte Carlo ayarları, sonuç kartları ve grafik sekmeleri."""
from __future__ import annotations

import dataclasses
import os
import time

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QBrush, QColor, QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView, QButtonGroup, QCheckBox, QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton, QSpinBox, QSplitter,
    QStatusBar, QTableWidget, QTableWidgetItem, QTabWidget, QToolButton, QVBoxLayout, QWidget,
)

from . import dil, dosya, grafik, ikon, tema
from .dil import count, link_name, num, parse, t
from .hesap import DISTRIBUTIONS, EXAMPLES, Link, MethodResult, Requirement, StackResult, analyze, example

SAMPLE_COUNTS = (100_000, 200_000, 500_000, 1_000_000)
TAB_KEYS = ("chain", "pareto", "hist", "compare")

# tablo sütunları
C_NAME, C_NOM, C_UP, C_LO, C_DIR, C_DIST, C_CP, C_CPK, C_SIG, C_CON = range(10)
NUM_FIELDS = {C_NOM: "nominal", C_UP: "upper", C_LO: "lower", C_CP: "cp", C_CPK: "cpk"}

BADGE = {
    "ok": f"background:#12261A; color:{tema.OK}; border:1px solid #1F4A2C;",
    "error": f"background:#2A1213; color:{tema.ERROR}; border:1px solid #5A2224;",
    "none": f"background:{tema.SURFACE_3}; color:{tema.TEXT_2}; border:1px solid {tema.BORDER};",
}


def fmt_in(v: float) -> str:
    """Tablo girişi için: en az iki, en çok dört ondalık."""
    s = f"{v:.4f}".rstrip("0")
    head, _, dec = s.partition(".")
    s = f"{head}.{dec.ljust(2, '0')}"
    if dil.language() == "tr":
        s = s.replace(".", ",")
    return s.replace("-", "−")


def _label(text: str = "", name: str | None = None) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    return lb


# ---------------------------------------------------------------------------
# Sonuç kartı
# ---------------------------------------------------------------------------
class ResultCard(QFrame):
    def __init__(self, key: str, parent=None):
        super().__init__(parent)
        self.key = key
        self.setObjectName("card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(4)
        self.title = _label("", None)
        self.title.setFont(tema.heading_font(14))
        self.sub = _label("", "dim")
        self.range = _label("—", None)
        self.range.setFont(tema.mono_font(14, True))
        self.range.setStyleSheet(f"color:{tema.TEXT}; padding-top:6px; padding-bottom:4px;")
        lay.addWidget(self.title)
        lay.addWidget(self.sub)
        lay.addWidget(self.range)
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(3)
        self.k_out, self.k_ppm, self.k_cpk = _label("", "dim"), _label("", "dim"), _label("", "dim")
        self.v_out, self.v_ppm, self.v_cpk = _label("—", "mono"), _label("—", "mono"), _label("—", "mono")
        for i, (k, v) in enumerate(((self.k_out, self.v_out), (self.k_ppm, self.v_ppm), (self.k_cpk, self.v_cpk))):
            v.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            grid.addWidget(k, i, 0)
            grid.addWidget(v, i, 1)
        lay.addLayout(grid)
        lay.addSpacing(6)
        self.badge = QLabel("")
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        row = QHBoxLayout()
        row.addWidget(self.badge)
        row.addStretch(1)
        lay.addLayout(row)
        lay.addStretch(1)
        self.retranslate()

    def retranslate(self) -> None:
        self.title.setText(t("m_" + self.key))
        self.k_out.setText(t("out_spec"))
        self.k_ppm.setText(t("ppm"))
        self.k_cpk.setText(t("cpk"))

    def set_result(self, m: MethodResult | None, req: Requirement, res: StackResult | None) -> None:
        if self.key == "mc" and res is not None and res.monte is not None:
            self.sub.setText(t("m_mc_sub", n=count(res.monte.n)))
        else:
            self.sub.setText(t("m_" + self.key + "_sub"))
        if m is None:
            self.range.setText("—")
            for v in (self.v_out, self.v_ppm, self.v_cpk):
                v.setText("—")
            self._badge("none", t("na"))
            return
        self.range.setText(f"{num(m.lo, 3)} … {num(m.hi, 3)}")
        has_req = req.min is not None or req.max is not None
        if m.out_fraction is None or not has_req:
            self.v_out.setText("—")
            self.v_ppm.setText("—")
        else:
            self.v_out.setText(num(100 * m.out_fraction, 3) + " %")
            self.v_ppm.setText(count(int(round(m.ppm))))
        self.v_cpk.setText(num(m.cpk, 2) if m.cpk is not None else "—")
        if not has_req:
            self._badge("none", t("no_req"))
        elif m.passed:
            self._badge("ok", t("pass"))
        else:
            self._badge("error", t("fail"))

    def _badge(self, kind: str, text: str) -> None:
        self.badge.setText(text)
        self.badge.setStyleSheet(BADGE[kind] + "border-radius:4px; padding:3px 8px; font-size:11px; font-weight:600;")
        accent = {"ok": tema.OK, "error": tema.ERROR}.get(kind, tema.BORDER)
        self.setStyleSheet(f"QFrame#card {{ border-top: 2px solid {accent}; }}")


# ---------------------------------------------------------------------------
# Ana pencere
# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.links: list[Link] = []
        self.req = Requirement()
        self.res: StackResult | None = None
        self.path: str | None = None
        self.title_key: str | None = None  # örnek açıldıysa başlık anahtarı
        self._filling = False
        self.setWindowIcon(ikon.icon())
        self.resize(1600, 1000)
        self.setMinimumSize(1200, 760)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(250)
        self._timer.timeout.connect(self.recalculate)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        v = QVBoxLayout(root)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._build_header())

        body = QSplitter(Qt.Orientation.Horizontal)
        body.setHandleWidth(10)
        body.setChildrenCollapsible(False)
        body.addWidget(self._build_left())
        body.addWidget(self._build_right())
        body.setStretchFactor(0, 0)
        body.setStretchFactor(1, 1)
        body.setSizes([900, 700])
        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(14, 14, 14, 12)
        wl.addWidget(body)
        v.addWidget(wrap, 1)

        sb = QStatusBar()
        self.setStatusBar(sb)
        self.status = QLabel("")
        self.status_right = QLabel("")
        sb.addWidget(self.status, 1)
        sb.addPermanentWidget(self.status_right)

        self._shortcuts()
        self.retranslate()

    # ------------------------------------------------------------------ kurulum
    def _build_header(self) -> QFrame:
        h = QFrame()
        h.setObjectName("header")
        h.setFixedHeight(64)
        lay = QHBoxLayout(h)
        lay.setContentsMargins(18, 8, 18, 8)
        lay.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(ikon.icon().pixmap(34, 34))
        lay.addWidget(logo)
        col = QVBoxLayout()
        col.setSpacing(0)
        self.h_title = _label("", "title")
        self.h_sub = _label("", "subtitle")
        col.addWidget(self.h_title)
        col.addWidget(self.h_sub)
        lay.addLayout(col)
        lay.addStretch(1)

        self.l_example = _label("", "muted")
        lay.addWidget(self.l_example)
        self.cb_example = QComboBox()
        self.cb_example.setMinimumWidth(280)
        self.cb_example.activated.connect(lambda i: self.load_example(EXAMPLES[i]))
        lay.addWidget(self.cb_example)
        sep = QFrame()
        sep.setObjectName("sep")
        sep.setFixedHeight(26)
        lay.addWidget(sep)

        self.b_new = QPushButton()
        self.b_new.clicked.connect(self.new_project)
        self.b_open = QPushButton()
        self.b_open.clicked.connect(self.open_dialog)
        self.b_save = QPushButton()
        self.b_save.clicked.connect(self.save_dialog)
        self.b_export = QToolButton()
        self.b_export.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.m_export = QMenu(self.b_export)
        self.a_csv = self.m_export.addAction("", self.export_csv)
        self.a_pdf = self.m_export.addAction("", self.export_pdf)
        self.a_png = self.m_export.addAction("", self.export_png)
        self.b_export.setMenu(self.m_export)
        for b in (self.b_new, self.b_open, self.b_save, self.b_export):
            lay.addWidget(b)
        sep2 = QFrame()
        sep2.setObjectName("sep")
        sep2.setFixedHeight(26)
        lay.addWidget(sep2)

        self.b_tr, self.b_en = QToolButton(), QToolButton()
        self.b_tr.setText("TR")
        self.b_en.setText("EN")
        self.b_tr.setObjectName("segFirst")
        self.b_en.setObjectName("segLast")
        grp = QButtonGroup(self)
        grp.setExclusive(True)
        langs = QHBoxLayout()
        langs.setSpacing(0)
        for b, code in ((self.b_tr, "tr"), (self.b_en, "en")):
            b.setCheckable(True)
            b.setChecked(dil.language() == code)
            grp.addButton(b)
            b.clicked.connect(lambda _=False, c=code: self.set_language(c))
            langs.addWidget(b)
        lay.addLayout(langs)
        return h

    def _build_left(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setMinimumWidth(820)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(16, 14, 16, 16)
        lay.setSpacing(10)

        trow = QHBoxLayout()
        self.l_title = _label("", "section")
        self.e_title = QLineEdit()
        self.e_title.textEdited.connect(self._title_edited)
        trow.addWidget(self.l_title)
        trow.addWidget(self.e_title, 1)
        lay.addLayout(trow)

        brow = QHBoxLayout()
        self.l_links = _label("", "section")
        brow.addWidget(self.l_links)
        brow.addStretch(1)
        self.b_add = QPushButton()
        self.b_add.clicked.connect(self.add_link)
        self.b_up = QPushButton()
        self.b_up.clicked.connect(lambda: self.move_link(-1))
        self.b_down = QPushButton()
        self.b_down.clicked.connect(lambda: self.move_link(1))
        self.b_del = QPushButton()
        self.b_del.clicked.connect(self.remove_link)
        for b in (self.b_add, self.b_up, self.b_down, self.b_del):
            brow.addWidget(b)
        lay.addLayout(brow)

        self.table = QTableWidget(0, 10)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(36)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked
                                   | QAbstractItemView.EditTrigger.EditKeyPressed
                                   | QAbstractItemView.EditTrigger.AnyKeyPressed)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        hh = self.table.horizontalHeader()
        hh.setHighlightSections(False)
        hh.setSectionResizeMode(C_NAME, QHeaderView.ResizeMode.Stretch)
        widths = {C_NOM: 78, C_UP: 60, C_LO: 60, C_DIR: 50, C_DIST: 122, C_CP: 50, C_CPK: 50, C_SIG: 70, C_CON: 80}
        for c, w in widths.items():
            hh.setSectionResizeMode(c, QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(c, w)
        self.table.itemChanged.connect(self._item_changed)
        self.table.itemSelectionChanged.connect(self._update_buttons)
        lay.addWidget(self.table, 1)

        # gereksinim ve Monte Carlo kartları
        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        req = QFrame()
        req.setObjectName("card")
        rl = QGridLayout(req)
        rl.setContentsMargins(14, 12, 14, 12)
        rl.setHorizontalSpacing(10)
        rl.setVerticalSpacing(8)
        self.l_req = _label("", "section")
        rl.addWidget(self.l_req, 0, 0, 1, 3)
        self.c_min, self.c_max = QCheckBox(), QCheckBox()
        self.e_min, self.e_max = QLineEdit(), QLineEdit()
        for i, (c, e) in enumerate(((self.c_min, self.e_min), (self.c_max, self.e_max)), start=1):
            e.setFixedWidth(110)
            e.setAlignment(Qt.AlignmentFlag.AlignRight)
            e.setFont(tema.mono_font(13))
            c.toggled.connect(self._req_changed)
            e.textEdited.connect(self._req_changed)
            rl.addWidget(c, i, 0)
            rl.addWidget(e, i, 1)
            rl.addWidget(_label("mm", "dim"), i, 2)
        rl.setColumnStretch(0, 1)
        bottom.addWidget(req, 1)

        mc = QFrame()
        mc.setObjectName("card")
        ml = QGridLayout(mc)
        ml.setContentsMargins(14, 12, 14, 12)
        ml.setHorizontalSpacing(10)
        ml.setVerticalSpacing(8)
        self.l_mc = _label("", "section")
        ml.addWidget(self.l_mc, 0, 0, 1, 2)
        self.l_samples, self.l_seed = _label("", "muted"), _label("", "muted")
        self.cb_samples = QComboBox()
        self.cb_samples.setFixedWidth(130)
        self.cb_samples.currentIndexChanged.connect(lambda _i: self.schedule())
        self.sp_seed = QSpinBox()
        self.sp_seed.setRange(0, 2_147_483_647)
        self.sp_seed.setFixedWidth(130)
        self.sp_seed.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.sp_seed.valueChanged.connect(lambda _v: self.schedule())
        ml.addWidget(self.l_samples, 1, 0)
        ml.addWidget(self.cb_samples, 1, 1)
        ml.addWidget(self.l_seed, 2, 0)
        ml.addWidget(self.sp_seed, 2, 1)
        ml.setColumnStretch(0, 1)
        bottom.addWidget(mc, 1)
        lay.addLayout(bottom)

        self.b_calc = QPushButton()
        self.b_calc.setObjectName("primary")
        self.b_calc.setMinimumHeight(36)
        self.b_calc.clicked.connect(self.recalculate)
        lay.addWidget(self.b_calc)
        return panel

    def _build_right(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        cards = QHBoxLayout()
        cards.setSpacing(10)
        self.cards = {k: ResultCard(k) for k in ("wc", "rss", "mrss", "mc")}
        for c in self.cards.values():
            cards.addWidget(c, 1)
        lay.addLayout(cards)

        summ = QFrame()
        summ.setObjectName("card")
        sl = QGridLayout(summ)
        sl.setContentsMargins(14, 8, 14, 8)
        sl.setHorizontalSpacing(16)
        sl.setVerticalSpacing(2)
        self.summary: dict[str, tuple[QLabel, QLabel]] = {}
        for i, key in enumerate(("nominal_gap", "mid_gap", "mean_gap", "sigma_gap", "requirement")):
            k, v = _label("", "dim"), _label("—", "mono")
            v.setFont(tema.mono_font(13, True))
            sl.addWidget(k, 0, i)
            sl.addWidget(v, 1, i)
            sl.setColumnStretch(i, 1)
            self.summary[key] = (k, v)
        lay.addWidget(summ)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(False)
        self.charts = {k: grafik.ChartWidget(k) for k in TAB_KEYS}
        for k in TAB_KEYS:
            self.tabs.addTab(self.charts[k], "")
        lay.addWidget(self.tabs, 1)
        return w

    def _shortcuts(self) -> None:
        for seq, fn in ((QKeySequence.StandardKey.New, self.new_project), (QKeySequence.StandardKey.Open, self.open_dialog),
                        (QKeySequence.StandardKey.Save, self.save_dialog), ("F5", self.recalculate)):
            a = QAction(self)
            a.setShortcut(QKeySequence(seq))
            a.triggered.connect(fn)
            self.addAction(a)

    # ------------------------------------------------------------------ dil
    def set_language(self, code: str) -> None:
        dil.set_language(code)
        self.b_tr.setChecked(code == "tr")
        self.b_en.setChecked(code == "en")
        if self.title_key:
            self.e_title.setText(t(self.title_key))
        self.retranslate()
        self._fill_table()
        self._show_results()

    def retranslate(self) -> None:
        self.setWindowTitle(t("app_title"))
        self.h_title.setText(t("app_title"))
        self.h_sub.setText(t("app_sub"))
        self.l_example.setText(t("example"))
        idx = self.cb_example.currentIndex()
        self.cb_example.blockSignals(True)
        self.cb_example.clear()
        for k in EXAMPLES:
            self.cb_example.addItem(t(example(k)[0]))
        self.cb_example.setCurrentIndex(max(0, idx))
        self.cb_example.blockSignals(False)
        self.b_new.setText(t("new"))
        self.b_open.setText(t("open"))
        self.b_save.setText(t("save"))
        self.b_export.setText(t("export") + "  ▾")
        self.a_csv.setText(t("export_csv"))
        self.a_pdf.setText(t("export_pdf"))
        self.a_png.setText(t("export_png"))
        self.b_tr.setToolTip(t("tip_lang"))
        self.b_en.setToolTip(t("tip_lang"))
        self.l_title.setText(t("title").upper())
        self.e_title.setPlaceholderText(t("untitled"))
        self.l_links.setText(t("links"))
        self.b_add.setText("+  " + t("add_link"))
        self.b_up.setText("↑  " + t("move_up"))
        self.b_down.setText("↓  " + t("move_down"))
        self.b_del.setText(t("remove_link"))
        heads = [t("col_name"), t("col_nominal"), t("col_upper"), t("col_lower"), t("col_dir"), t("col_dist"),
                 "Cp", "Cpk", t("col_sigma"), t("col_contrib")]
        self.table.setHorizontalHeaderLabels(heads)
        tips = {C_DIR: "tip_dir", C_CP: "tip_cp", C_CPK: "tip_cpk", C_SIG: "tip_sigma"}
        for c, k in tips.items():
            self.table.horizontalHeaderItem(c).setToolTip(t(k))
        for c in range(1, 10):
            self.table.horizontalHeaderItem(c).setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        for c in (C_DIR, C_DIST):
            self.table.horizontalHeaderItem(c).setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.horizontalHeaderItem(C_NAME).setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self.l_req.setText(t("requirement"))
        self.c_min.setText(t("req_min"))
        self.c_max.setText(t("req_max"))
        self.l_mc.setText(t("mc_settings"))
        self.l_samples.setText(t("samples"))
        self.l_seed.setText(t("seed"))
        self.sp_seed.setToolTip(t("tip_seed"))
        si = self.cb_samples.currentIndex()
        self.cb_samples.blockSignals(True)
        self.cb_samples.clear()
        for n in SAMPLE_COUNTS:
            self.cb_samples.addItem(count(n))
        self.cb_samples.setCurrentIndex(si if si >= 0 else 1)
        self.cb_samples.blockSignals(False)
        self.b_calc.setText(t("calculate") + "   F5")
        for c in self.cards.values():
            c.retranslate()
        for key, (k, _v) in self.summary.items():
            k.setText(t(key).capitalize() if key == "requirement" else t(key))
        for i, k in enumerate(TAB_KEYS):
            self.tabs.setTabText(i, t("tab_" + k))
        # gereksinim kutuları dil değişince yeni ondalık ayırıcıyla
        self._fill_requirement()

    # ------------------------------------------------------------------ proje
    def project(self) -> dosya.Project:
        return dosya.Project(self.e_title.text().strip(), [dataclasses.replace(lk) for lk in self.links],
                             Requirement(self.req.min, self.req.max), self.samples(), self.sp_seed.value())

    def samples(self) -> int:
        i = self.cb_samples.currentIndex()
        return SAMPLE_COUNTS[i] if 0 <= i < len(SAMPLE_COUNTS) else 200_000

    def set_project(self, pr: dosya.Project, title_key: str | None = None) -> None:
        self.links = [dataclasses.replace(lk) for lk in pr.links]
        self.req = Requirement(pr.req.min, pr.req.max)
        self.title_key = title_key
        self.e_title.setText(t(title_key) if title_key else pr.title)
        self.cb_samples.blockSignals(True)
        best = min(range(len(SAMPLE_COUNTS)), key=lambda i: abs(SAMPLE_COUNTS[i] - pr.samples))
        self.cb_samples.setCurrentIndex(best)
        self.cb_samples.blockSignals(False)
        self.sp_seed.blockSignals(True)
        self.sp_seed.setValue(max(0, int(pr.seed)))
        self.sp_seed.blockSignals(False)
        self._fill_requirement()
        self._fill_table()
        self.recalculate()

    def load_example(self, key: str) -> None:
        title_key, links, req = example(key)
        self.cb_example.setCurrentIndex(EXAMPLES.index(key))
        self.path = None
        self.set_project(dosya.Project("", links, req, 200_000, 1), title_key)

    def new_project(self) -> None:
        self.path = None
        links = [Link(t("new_link") + " 1", 10.0, 0.1, 0.1, 1), Link(t("new_link") + " 2", 9.5, 0.1, 0.1, -1)]
        self.set_project(dosya.Project("", links, Requirement(0.1, None), 200_000, 1))

    def _title_edited(self, _text: str) -> None:
        self.title_key = None

    # ------------------------------------------------------------------ tablo
    def _fill_requirement(self) -> None:
        if not hasattr(self, "e_min"):
            return
        for c, e, v in ((self.c_min, self.e_min, self.req.min), (self.c_max, self.e_max, self.req.max)):
            c.blockSignals(True)
            c.setChecked(v is not None)
            c.blockSignals(False)
            e.setEnabled(v is not None)
            if v is not None:
                e.setText(fmt_in(v))
            elif not e.text():
                e.setText(fmt_in(0.0))
            e.setStyleSheet("")

    def _num_item(self, text: str, editable: bool = True, dim: bool = False) -> QTableWidgetItem:
        it = QTableWidgetItem(text)
        it.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        it.setFont(tema.mono_font(13))
        flags = Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable
        if editable:
            flags |= Qt.ItemFlag.ItemIsEditable
        it.setFlags(flags)
        if dim:
            it.setForeground(QBrush(QColor(tema.TEXT_DIM)))
        return it

    def _fill_table(self) -> None:
        self._filling = True
        sel = self.table.currentRow()
        self.table.setRowCount(len(self.links))
        for r, lk in enumerate(self.links):
            name = QTableWidgetItem(link_name(lk.name))
            name.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(r, C_NAME, name)
            self.table.setItem(r, C_NOM, self._num_item(fmt_in(lk.nominal)))
            self.table.setItem(r, C_UP, self._num_item(fmt_in(lk.upper)))
            self.table.setItem(r, C_LO, self._num_item(fmt_in(lk.lower)))
            normal = lk.dist == "normal"
            self.table.setItem(r, C_CP, self._num_item(fmt_in(lk.cp) if normal else "—", normal, not normal))
            cpk_txt = (fmt_in(lk.cpk) if lk.cpk is not None else fmt_in(lk.cp)) if normal else "—"
            self.table.setItem(r, C_CPK, self._num_item(cpk_txt, normal, not normal or lk.cpk is None))
            self.table.setItem(r, C_SIG, self._num_item(num(lk.sigma, 4), False, True))
            self.table.setItem(r, C_CON, self._num_item("—", False))

            b_dir = QPushButton("+" if lk.direction > 0 else "−")
            b_dir.setFixedSize(34, 26)
            b_dir.setFont(tema.mono_font(15, True))
            b_dir.setToolTip(t("tip_dir"))
            b_dir.setStyleSheet(self._dir_style(lk.direction))
            b_dir.clicked.connect(lambda _=False, row=r: self._toggle_dir(row))
            self.table.setCellWidget(r, C_DIR, self._cell(b_dir, center=True))
            cb_dist = QComboBox()
            cb_dist.addItems([t("dist_" + d) for d in DISTRIBUTIONS])
            cb_dist.setCurrentIndex(DISTRIBUTIONS.index(lk.dist))
            cb_dist.currentIndexChanged.connect(lambda i, row=r: self._set_field(row, "dist", DISTRIBUTIONS[i]))
            self.table.setCellWidget(r, C_DIST, self._cell(cb_dist))
        if self.links:
            self.table.selectRow(min(max(sel, 0), len(self.links) - 1))
        self._filling = False
        self._update_contrib()
        self._update_buttons()

    @staticmethod
    def _cell(w: QWidget, center: bool = False) -> QWidget:
        holder = QWidget()
        lay = QHBoxLayout(holder)
        lay.setContentsMargins(3, 2, 3, 2)
        if isinstance(w, QComboBox):
            w.setStyleSheet("QComboBox { padding: 2px 4px 2px 8px; min-height: 18px; }")
        if center:
            lay.addStretch(1)
        lay.addWidget(w)
        if center:
            lay.addStretch(1)
        return holder

    @staticmethod
    def _dir_style(d: int) -> str:
        if d > 0:
            return (f"QPushButton {{ color:{tema.LIME}; background:#1A2209; border:1px solid #3B4D14; padding:0; "
                    f"border-radius:4px; }} QPushButton:hover {{ border-color:{tema.LIME}; }}")
        return (f"QPushButton {{ color:{tema.TEXT}; background:{tema.SURFACE_3}; border:1px solid {tema.BORDER_STRONG}; "
                f"padding:0; border-radius:4px; }} QPushButton:hover {{ border-color:{tema.TEXT_2}; }}")

    def _toggle_dir(self, row: int) -> None:
        if not (0 <= row < len(self.links)):
            return
        d = -self.links[row].direction
        self._set_field(row, "direction", d)
        holder = self.table.cellWidget(row, C_DIR)
        b = holder.findChild(QPushButton) if holder else None
        if b:
            b.setText("+" if d > 0 else "−")
            b.setStyleSheet(self._dir_style(d))

    def _set_field(self, row: int, field: str, value) -> bool:
        if not (0 <= row < len(self.links)):
            return False
        cand = dataclasses.replace(self.links[row], **{field: value})
        if field == "cp" and cand.cpk is not None and cand.cpk > cand.cp:
            cand.cpk = cand.cp
        if cand.validate():
            return False
        self.links[row] = cand
        if field == "dist":
            self._fill_table()
        else:
            self._refresh_row(row)
        self.schedule()
        return True

    def _refresh_row(self, row: int) -> None:
        lk = self.links[row]
        self._filling = True
        it = self.table.item(row, C_SIG)
        if it:
            it.setText(num(lk.sigma, 4))
        it = self.table.item(row, C_CPK)
        if it and lk.dist == "normal":
            it.setText(fmt_in(lk.cpk if lk.cpk is not None else lk.cp))
            it.setForeground(QBrush(QColor(tema.TEXT_DIM if lk.cpk is None else tema.TEXT)))
        self._filling = False

    def _item_changed(self, item: QTableWidgetItem) -> None:
        if self._filling:
            return
        r, c = item.row(), item.column()
        if not (0 <= r < len(self.links)):
            return
        lk = self.links[r]
        text = item.text().strip()
        ok = True
        if c == C_NAME:
            if text != link_name(lk.name):
                self.links[r] = dataclasses.replace(lk, name=text)
                self.schedule()
        elif c in NUM_FIELDS:
            field = NUM_FIELDS[c]
            try:
                if field == "cpk" and text == "":
                    value = None
                else:
                    value = parse(text)
                    if field in ("upper", "lower"):
                        value = abs(value) if text.startswith(("-", "−")) and field == "lower" else value
                ok = self._set_field(r, field, value)
            except ValueError:
                ok = False
            self._filling = True
            if ok:
                v = getattr(self.links[r], field)
                item.setText(fmt_in(v if v is not None else self.links[r].cp))
                item.setBackground(QBrush())
            else:
                item.setBackground(QBrush(QColor("#3A1517")))
                head = self.table.horizontalHeaderItem(c).text()
                self.status.setText(t("invalid", row=r + 1, col=head))
            self._filling = False

    def _update_contrib(self) -> None:
        if self.res is None:
            return
        pct = {c.index: c.variance_pct for c in self.res.contributions}
        top = max(pct.values()) if pct else 0
        self._filling = True
        for r in range(self.table.rowCount()):
            it = self.table.item(r, C_CON)
            if it is None:
                continue
            v = pct.get(r)
            it.setText(num(v, 1) if v is not None else "—")
            it.setForeground(QBrush(QColor(tema.LIME if v is not None and v == top and top > 0 else tema.TEXT)))
        self._filling = False

    def _update_buttons(self) -> None:
        r = self.table.currentRow()
        n = len(self.links)
        self.b_up.setEnabled(0 < r < n)
        self.b_down.setEnabled(0 <= r < n - 1)
        self.b_del.setEnabled(0 <= r < n and n > 1)

    def add_link(self) -> None:
        r = self.table.currentRow()
        lk = Link(f"{t('new_link')} {len(self.links) + 1}", 1.0, 0.05, 0.05, -1)
        pos = r + 1 if 0 <= r < len(self.links) else len(self.links)
        self.links.insert(pos, lk)
        self._fill_table()
        self.table.selectRow(pos)
        self.schedule()

    def remove_link(self) -> None:
        r = self.table.currentRow()
        if 0 <= r < len(self.links) and len(self.links) > 1:
            del self.links[r]
            self._fill_table()
            self.schedule()

    def move_link(self, d: int) -> None:
        r = self.table.currentRow()
        j = r + d
        if 0 <= r < len(self.links) and 0 <= j < len(self.links):
            self.links[r], self.links[j] = self.links[j], self.links[r]
            self._fill_table()
            self.table.selectRow(j)
            self.schedule()

    def _req_changed(self, *_a) -> None:
        vals = []
        bad = False
        for c, e in ((self.c_min, self.e_min), (self.c_max, self.e_max)):
            e.setEnabled(c.isChecked())
            if not c.isChecked():
                vals.append(None)
                e.setStyleSheet("")
                continue
            try:
                vals.append(parse(e.text()))
                e.setStyleSheet("")
            except ValueError:
                vals.append(None)
                e.setStyleSheet(f"border-color:{tema.ERROR};")
                bad = True
        if not bad and vals[0] is not None and vals[1] is not None and vals[0] > vals[1]:
            self.e_max.setStyleSheet(f"border-color:{tema.ERROR};")
            return
        if bad:
            return
        self.req = Requirement(vals[0], vals[1])
        self.schedule()

    # ------------------------------------------------------------------ hesap
    def schedule(self) -> None:
        if not self._filling:
            self._timer.start()

    def recalculate(self) -> None:
        self._timer.stop()
        t0 = time.perf_counter()
        self.res = analyze(self.links, self.req, self.samples(), self.sp_seed.value()) if self.links else None
        ms = (time.perf_counter() - t0) * 1000
        self.status.setText(t("status_ready", n=len(self.links), ms=f"{ms:.0f}"))
        self._show_results()

    def _show_results(self) -> None:
        res = self.res
        for k, card in self.cards.items():
            m = getattr(res, k) if res is not None else None
            card.set_result(m, self.req, res)
        vals = {
            "nominal_gap": num(res.nominal_gap, 4) if res else "—",
            "mid_gap": num(res.mid_gap, 4) if res else "—",
            "mean_gap": num(res.mean_gap, 4) if res else "—",
            "sigma_gap": num(res.sigma_gap, 4) if res else "—",
            "requirement": f"{num(self.req.min, 3) if self.req.min is not None else '−∞'} … "
                           f"{num(self.req.max, 3) if self.req.max is not None else '+∞'}",
        }
        for key, (_k, v) in self.summary.items():
            v.setText(vals[key])
        for ch in self.charts.values():
            ch.set_data(self.links, res, self.req)
        self._update_contrib()
        self.status_right.setText(os.path.basename(self.path) if self.path else "")

    # ------------------------------------------------------------------ dosya
    def _err(self, text: str) -> None:
        QMessageBox.warning(self, t("app_title"), text)

    def open_path(self, path: str) -> bool:
        try:
            pr = dosya.load_json(path)
        except ValueError:
            self._err(t("err_format"))
            return False
        except Exception as e:  # noqa: BLE001
            self._err(t("err_open", e=e))
            return False
        self.path = path
        self.set_project(pr)
        self.status.setText(t("loaded", p=path))
        return True

    def open_dialog(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, t("open_title"), self._dir(), t("json_filter"))
        if p:
            self.open_path(p)

    def _dir(self) -> str:
        return os.path.dirname(self.path) if self.path else os.path.expanduser("~")

    def _suggest(self, ext: str) -> str:
        base = self.e_title.text().strip() or t("untitled")
        safe = "".join(ch if ch.isalnum() or ch in " -_" else "_" for ch in base).strip() or "zincir"
        return os.path.join(self._dir(), safe + ext)

    def save_dialog(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, t("save_title"), self.path or self._suggest(".json"), t("json_filter"))
        if p:
            self.save_path(p)

    def save_path(self, p: str) -> bool:
        try:
            dosya.save_json(p, self.project())
        except Exception as e:  # noqa: BLE001
            self._err(t("err_save", e=e))
            return False
        self.path = p
        self.status.setText(t("saved", p=p))
        self.status_right.setText(os.path.basename(p))
        return True

    def csv_headers(self) -> dict[str, str]:
        keys = ("title", "req_min", "req_max", "col_name", "col_nominal", "col_upper", "col_lower", "col_dir",
                "col_dist", "col_contrib", "col_method", "col_min", "col_max", "col_out", "col_pass", "m_wc", "m_rss",
                "m_mrss", "m_mc", "yes", "no", "mc_info", "seed")
        return {k: t(k) for k in keys}

    def export_csv(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, t("export_csv"), self._suggest(".csv"), t("csv_filter"))
        if not p:
            return
        try:
            dosya.save_csv(p, dosya.to_csv(self.project(), self.res, self.csv_headers()))
        except Exception as e:  # noqa: BLE001
            self._err(t("err_save", e=e))
            return
        self.status.setText(t("saved", p=p))

    def export_pdf(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, t("export_pdf"), self._suggest(".pdf"), t("pdf_filter"))
        if p:
            self._export_report(p, "pdf")

    def export_png(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, t("export_png"), self._suggest(".png"), t("png_filter"))
        if p:
            self._export_report(p, "png")

    def _export_report(self, p: str, kind: str) -> bool:
        from . import rapor

        if self.res is None:
            self.recalculate()
        try:
            ok = (rapor.save_pdf if kind == "pdf" else rapor.save_png)(p, self.project(), self.res)
        except Exception as e:  # noqa: BLE001
            self._err(t("err_save", e=e))
            return False
        if not ok:
            self._err(t("err_save", e=p))
            return False
        self.status.setText(t("saved", p=p))
        return True
