"""Kodla üretilen uygulama simgesi: siyah zemin üzerinde açık yeşil ped, hat ve delik."""
from __future__ import annotations

import struct

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap

LIME = QColor("#C6F135")
BLACK = QColor("#0A0A0A")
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
    # hat: sol alttan sağ üste 45° kırılımlı iz
    pen = QPen(LIME, max(1.0, s * 0.085))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    path = QPainterPath(QPointF(s * 0.28, s * 0.72))
    path.lineTo(s * 0.28, s * 0.52)
    path.lineTo(s * 0.50, s * 0.30)
    path.lineTo(s * 0.62, s * 0.30)
    p.drawPath(path)
    # ped (halka) ve delik
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(LIME)
    p.drawEllipse(QPointF(s * 0.68, s * 0.32), s * 0.16, s * 0.16)
    p.setBrush(BLACK)
    p.drawEllipse(QPointF(s * 0.68, s * 0.32), s * 0.065, s * 0.065)
    # kare ped
    p.setBrush(LIME)
    p.drawRect(QRectF(s * 0.18, s * 0.66, s * 0.2, s * 0.16))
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
