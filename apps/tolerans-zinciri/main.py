"""Tolerans zinciri analizi: başlatıcı.

Kullanım:
    python main.py [zincir.json]
    python main.py --screenshot ekran/zincir.png --tab zincir --ornek dislikutu
    python main.py --lang en
"""
from __future__ import annotations

import argparse
import os
import sys

TABS = ("zincir", "katki", "dagilim", "karsilastirma")
EXAMPLE_KEYS = ("dislikutu", "pcb")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Tek boyutlu tolerans zinciri analizi")
    ap.add_argument("path", nargs="?", help="Zincir dosyası (.json)")
    ap.add_argument("--screenshot", metavar="PNG", help="1600x1000 ekran görüntüsü kaydet ve çık")
    ap.add_argument("--tab", choices=TABS, default="zincir", help="Ekran görüntüsünde açık grafik sekmesi")
    ap.add_argument("--ornek", choices=EXAMPLE_KEYS, default="dislikutu", help="Açılışta yüklenecek örnek")
    ap.add_argument("--lang", choices=("tr", "en"), default="tr")
    args = ap.parse_args(argv)

    if args.screenshot:
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QApplication

    from tolerans_zinciri import dil, tema
    from tolerans_zinciri.arayuz import MainWindow

    dil.set_language(args.lang)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Tolerans Zinciri")
    tema.apply(app)

    win = MainWindow()
    win.resize(1600, 1000)
    if not (args.path and win.open_path(args.path)):
        win.load_example(args.ornek)

    if args.screenshot:
        win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        win.show()
        app.processEvents()

        def setup():
            win.tabs.setCurrentIndex(TABS.index(args.tab))
            win.table.clearSelection()
            win.table.setCurrentCell(-1, -1)
            QTimer.singleShot(250, shoot)

        def shoot():
            app.processEvents()
            img = win.grab()
            out = os.path.abspath(args.screenshot)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            ok = img.save(out, "PNG")
            print(("kaydedildi: " if ok else "kaydedilemedi: ") + out)
            app.exit(0 if ok else 1)

        QTimer.singleShot(150, setup)
        return app.exec()

    win.show()
    tema.dark_title_bar(win)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
