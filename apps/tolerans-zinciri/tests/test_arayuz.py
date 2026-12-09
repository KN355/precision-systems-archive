"""Arayüz, rapor ve dışa aktarma duman testleri."""
import csv
import io
import os

import pytest

PySide6 = pytest.importorskip("PySide6")
from PySide6.QtCore import QSize  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(scope="module")
def app():
    a = QApplication.instance() or QApplication([])
    from tolerans_zinciri import tema
    tema.apply(a)
    yield a


@pytest.fixture()
def win(app):
    from tolerans_zinciri import dil
    from tolerans_zinciri.arayuz import MainWindow
    dil.set_language("tr")
    w = MainWindow()
    w.resize(1600, 1000)
    w.load_example("dislikutu")
    w.recalculate()
    yield w
    dil.set_language("tr")
    w.close()
    w.deleteLater()


def test_window_builds_and_computes(win):
    assert win.table.rowCount() == 5
    assert win.res is not None
    assert win.res.wc.lo == pytest.approx(0.0, abs=1e-9)
    assert win.res.wc.hi == pytest.approx(0.5, abs=1e-9)
    # dört grafik sekmesi de boş olmayan bir görüntü üretir
    for i in range(win.tabs.count()):
        win.tabs.setCurrentIndex(i)
        assert not win.grab().isNull()


def test_direction_toggle_and_table_edit(win):
    before = win.res.nominal_gap
    win._toggle_dir(4)  # segman yönü − → +
    win.recalculate()
    assert win.links[4].direction == 1
    assert win.res.nominal_gap == pytest.approx(before + 2 * 1.75, abs=1e-9)
    # geçersiz değer reddedilir, model değişmez
    from tolerans_zinciri.arayuz import C_UP
    nominal = win.links[0].upper
    win.table.item(0, C_UP).setText("abc")
    assert win.links[0].upper == nominal


def test_language_switch(win):
    from tolerans_zinciri import dil
    win.set_language("en")
    assert dil.language() == "en"
    assert win.b_calc.text().startswith("Recalculate")
    assert win.table.item(0, 0).text() == "Housing bore depth"
    win.set_language("tr")
    assert win.b_calc.text().startswith("Yeniden hesapla")
    assert win.table.item(0, 0).text() == "Gövde yuva derinliği"


def test_save_open_roundtrip(win, tmp_path):
    p = str(tmp_path / "zincir.json")
    assert win.save_path(p)
    win.new_project()
    assert win.open_path(p)
    assert len(win.links) == 5
    assert win.req.min == pytest.approx(0.05)


def test_csv_export(win):
    from tolerans_zinciri import dosya
    text = dosya.to_csv(win.project(), win.res, win.csv_headers())
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    flat = [c for r in rows for c in r]
    assert "Gövde yuva derinliği" in flat
    assert "En kötü durum" in flat


def test_report_png_and_pdf(win, tmp_path):
    png = str(tmp_path / "rapor.png")
    pdf = str(tmp_path / "rapor.pdf")
    assert win._export_report(png, "png")
    assert win._export_report(pdf, "pdf")
    from PySide6.QtGui import QImage
    img = QImage(png)
    assert (img.width(), img.height()) == (2000, 2828)
    with open(pdf, "rb") as f:
        assert f.read(5) == b"%PDF-"
    assert os.path.getsize(pdf) > 10_000
    try:
        from PySide6.QtPdf import QPdfDocument
    except ImportError:
        return
    doc = QPdfDocument()
    doc.load(pdf)
    assert doc.pageCount() == 1
    size = doc.pagePointSize(0)
    assert size.width() == pytest.approx(595, abs=2) and size.height() == pytest.approx(842, abs=2)
    assert "Tolerans zinciri raporu" in doc.getAllText(0).text()
    assert not doc.render(0, QSize(500, 707)).isNull()
