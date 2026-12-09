"""Kodla üretilen uygulama simgesi: siyah zemin, açık yeşil çan eğrisi, iki sınır çizgisi ve zincir çubuğu."""
from __future__ import annotations

import math
import struct

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap

LIME = QColor("#C6F135")
BLACK = QColor("#0A0A0A")
WHITE = QColor("#F5F5F5")
SIZES = (16, 24, 32, 48, 64, 128, 256)


def render(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    s = float(size)
    bg = QPainterPath()
    bg.addRoundedRect(QRectF(0, 0, s, s), s * 0.2, s * 0.2)
    p.fillPath(bg, BLACK)
    # çan eğrisi (dolu, açık yeşil)
    base = s * 0.70
    x0, x1 = s * 0.12, s * 0.88
    curve = QPainterPath(QPointF(x0, base))
    steps = 48
    for i in range(steps + 1):
        u = i / steps
        z = (u - 0.5) * 6.0
        x = x0 + (x1 - x0) * u
        y = base - s * 0.50 * math.exp(-0.5 * z * z)
        curve.lineTo(x, y)
    curve.lineTo(x1, base)
    curve.closeSubpath()
    p.fillPath(curve, LIME)
    # sınır çizgileri
    pen = QPen(WHITE, max(1.0, s * 0.055))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    for x in (s * 0.27, s * 0.73):
        p.drawLine(QPointF(x, s * 0.16), QPointF(x, base))
    # zincir çubuğu: iki halka ve aradaki boşluk
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(WHITE)
    h = s * 0.075
    p.drawRoundedRect(QRectF(s * 0.12, s * 0.78, s * 0.42, h), h / 2, h / 2)
    p.setBrush(LIME)
    p.drawRoundedRect(QRectF(s * 0.62, s * 0.78, s * 0.26, h), h / 2, h / 2)
    p.end()
    return img


def icon() -> QIcon:
    ic = QIcon()
    for sz in SIZES:
        ic.addPixmap(QPixmap.fromImage(render(sz)))
    return ic


def write_ico(path: str) -> None:
    """PNG gömülü çok boyutlu .ico yazar."""
    blobs = []
    for sz in SIZES:
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        render(sz).save(buf, "PNG")
        buf.close()
        blobs.append((sz, bytes(ba.data())))
    header = struct.pack("<HHH", 0, 1, len(blobs))
    offset = 6 + 16 * len(blobs)
    entries = b""
    data = b""
    for sz, blob in blobs:
        dim = 0 if sz >= 256 else sz
        entries += struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(blob), offset + len(data))
        data += blob
    with open(path, "wb") as fh:
        fh.write(header + entries + data)
