"""Tek sayfalık A4 rapor: PDF (QPrinter) ve PNG (QImage). Açık tema, sanal sayfa 1000 x 1414."""
from __future__ import annotations

import datetime

from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPageLayout, QPageSize, QPainter, QPen
from PySide6.QtPrintSupport import QPrinter

from . import grafik
from .dil import count, link_name, num, t
from .dosya import Project
from .hesap import StackResult

W, H = 1000, 1414
PAL = grafik.LIGHT
LIME_DARK = QColor("#5E7D0A")


def _text(p: QPainter, x: float, y: float, w: float, h: float, s: str, px: float, bold=False, color="#111111",
          align=Qt.AlignmentFlag.AlignLeft, mono=False) -> None:
    p.setFont(grafik.mono(px, bold) if mono else grafik.ui_font(px, bold))
    p.setPen(QColor(color))
    p.drawText(QRectF(x, y, w, h), int(align | Qt.AlignmentFlag.AlignVCenter), s)


def _section(p: QPainter, x: float, y: float, w: float, title: str) -> float:
    _text(p, x, y, w, 20, title.upper(), 11.5, True, "#555555")
    p.setPen(QPen(QColor("#DADADA"), 1))
    p.drawLine(int(x), int(y + 24), int(x + w), int(y + 24))
    return y + 30


def _table(p: QPainter, x: float, y: float, cols: list[tuple[str, float, Qt.AlignmentFlag]], rows: list[list[str]],
           row_h: float = 22, colors: list[list[str | None]] | None = None) -> float:
    R = Qt.AlignmentFlag.AlignRight
    p.setBrush(QColor("#F3F4F1"))
    p.setPen(Qt.PenStyle.NoPen)
    total = sum(c[1] for c in cols)
    p.drawRect(QRectF(x, y, total, row_h))
    cx = x
    for name, w, al in cols:
        pad = -8 if al == R else 8
        _text(p, cx + max(pad, 0), y, w - 8, row_h, name, 10.5, True, "#444444", al)
        cx += w
    y += row_h
    for i, row in enumerate(rows):
        if i % 2:
            p.setBrush(QColor("#FAFAF8"))
            p.setPen(Qt.PenStyle.NoPen)
            p.drawRect(QRectF(x, y, total, row_h))
        cx = x
        for j, (cell, (_n, w, al)) in enumerate(zip(row, cols)):
            col = (colors[i][j] if colors and colors[i][j] else "#111111")
            mono = j > 0
            _text(p, cx + (0 if al == R else 8), y, w - 8, row_h, cell, 11 if mono else 11.5, False, col, al, mono)
            cx += w
        y += row_h
    p.setPen(QPen(QColor("#DADADA"), 1))
    p.drawLine(int(x), int(y), int(x + total), int(y))
    return y


def paint(p: QPainter, pr: Project, res: StackResult | None) -> None:
    """Sanal 1000 x 1414 sayfaya raporu çizer."""
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
    p.fillRect(QRectF(0, 0, W, H), QColor("#FFFFFF"))
    M = 56
    CW = W - 2 * M
    L, R, C = Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignRight, Qt.AlignmentFlag.AlignCenter

    # başlık bandı
    p.fillRect(QRectF(0, 0, W, 8), QColor("#C6F135"))
    y = 34
    _text(p, M, y, CW, 34, t("report_title"), 24, True)
    _text(p, M, y, CW, 34, datetime.date.today().strftime("%d.%m.%Y"), 12, False, "#555555", R)
    y += 38
    _text(p, M, y, CW, 22, pr.title or t("untitled"), 14, False, "#333333")
    y += 28
    req_txt = (f"{num(pr.req.min, 3) if pr.req.min is not None else '−∞'} … "
               f"{num(pr.req.max, 3) if pr.req.max is not None else '+∞'} mm")
    meta = [(t("report_req"), req_txt), (t("nominal_gap"), num(res.nominal_gap, 4) + " mm" if res else "—"),
            (t("sigma_gap"), num(res.sigma_gap, 4) + " mm" if res else "—"),
            (t("mc_info"), f"{count(res.monte.n)} · {t('seed').lower()} {res.monte.seed}" if res and res.monte else "—")]
    bw = CW / 4
    for i, (k, v) in enumerate(meta):
        bx = M + i * bw
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#F6F8F1"))
        p.drawRoundedRect(QRectF(bx + (0 if i == 0 else 4), y, bw - 4, 52), 6, 6)
        _text(p, bx + 14, y + 6, bw - 24, 18, k, 10.5, False, "#666666")
        _text(p, bx + 14, y + 24, bw - 24, 22, v, 13, True, "#111111", L, True)
    y += 70

    # halkalar
    y = _section(p, M, y, CW, t("report_links"))
    contrib = {c.index: c.variance_pct for c in res.contributions} if res else {}
    cols = [(t("col_name"), 250, L), (t("col_nominal"), 96, R), (t("col_upper"), 72, R), (t("col_lower"), 72, R),
            (t("col_dir"), 50, C), (t("col_dist"), 96, C), ("Cp/Cpk", 90, R), ("σ", 80, R), (t("col_contrib"), 82, R)]
    rows = []
    for i, lk in enumerate(pr.links):
        cpk = f"{num(lk.cp, 2)}/{num(lk.cpk_eff, 2)}" if lk.dist == "normal" else "—"
        rows.append([link_name(lk.name), num(lk.nominal, 3), num(lk.upper, 3), num(lk.lower, 3),
                     "+" if lk.direction > 0 else "−", t("dist_" + lk.dist), cpk, num(lk.sigma, 4),
                     num(contrib.get(i), 1) if i in contrib else "—"])
    y = _table(p, M, y, cols, rows) + 22

    # sonuçlar
    y = _section(p, M, y, CW, t("report_results"))
    cols = [(t("col_method"), 250, L), (t("col_min"), 110, R), (t("col_max"), 110, R), (t("col_out"), 140, R),
            ("PPM", 110, R), ("Cpk", 80, R), (t("col_pass"), 88, C)]
    rows, colors = [], []
    has_req = pr.req.min is not None or pr.req.max is not None
    if res:
        for m in res.methods():
            out = "—" if m.out_fraction is None or not has_req else num(100 * m.out_fraction, 3)
            ppm = "—" if m.out_fraction is None or not has_req else count(int(round(m.ppm)))
            verdict = t("no_req") if not has_req else (t("pass") if m.passed else t("fail"))
            rows.append([t("m_" + m.key), num(m.lo, 4), num(m.hi, 4), out, ppm,
                         num(m.cpk, 2) if m.cpk is not None else "—", verdict])
            vc = "#555555" if not has_req else (PAL.ok if m.passed else PAL.error)
            colors.append([None] * 6 + [vc])
    y = _table(p, M, y, cols, rows, 24, colors) + 22

    # grafikler
    links = pr.links
    chain_h = 320
    grafik.draw("chain", p, QRectF(M, y, CW, chain_h), links, res, pr.req, PAL, 0.82)
    y += chain_h + 16
    half = (CW - 24) / 2
    gh = 400
    grafik.draw("hist", p, QRectF(M, y, half, gh), links, res, pr.req, PAL, 0.72)
    grafik.draw("pareto", p, QRectF(M + half + 24, y, half, gh), links, res, pr.req, PAL, 0.72)

    # alt bilgi
    p.setPen(QPen(QColor("#DADADA"), 1))
    p.drawLine(M, H - 46, W - M, H - 46)
    _text(p, M, H - 40, CW, 20, t("report_footer"), 10, False, "#888888")
    _text(p, M, H - 40, CW, 20, "WC · RSS · MRSS · Monte Carlo", 10, False, "#888888", R)


def save_pdf(path: str, pr: Project, res: StackResult | None) -> bool:
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(path)
    printer.setPageLayout(QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                                      QMarginsF(0, 0, 0, 0)))
    printer.setFullPage(True)
    p = QPainter()
    if not p.begin(printer):
        return False
    page = printer.pageRect(QPrinter.Unit.DevicePixel).toRect()
    p.setViewport(page)
    p.setWindow(0, 0, W, H)
    paint(p, pr, res)
    return p.end()


def save_png(path: str, pr: Project, res: StackResult | None, scale: float = 2.0) -> bool:
    img = QImage(int(W * scale), int(H * scale), QImage.Format.Format_ARGB32)
    img.fill(QColor("#FFFFFF"))
    p = QPainter(img)
    p.scale(scale, scale)
    paint(p, pr, res)
    p.end()
    return img.save(path, "PNG")
