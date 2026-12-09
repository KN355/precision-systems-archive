"""Gerber ve delik dosyası görüntüleyici: başlatıcı.

Kullanım:
    python main.py [dosya ya da klasör ...]
    python main.py --screenshot ekran/kart.png --tab kart
    python main.py --lang en
"""
from __future__ import annotations

import argparse
import os
import sys

TABS = ("kart", "katman", "olcum", "alt")


def _sample_folder() -> str | None:
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(base, "ornek")
    return p if os.path.isdir(p) else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Gerber ve Excellon görüntüleyici")
    ap.add_argument("paths", nargs="*", help="Gerber/delik dosyaları ya da klasör")
    ap.add_argument("--screenshot", metavar="PNG", help="1600x1000 ekran görüntüsü kaydet ve çık")
    ap.add_argument("--tab", choices=TABS, default="kart", help="Ekran görüntüsünde gösterilecek görünüm")
    ap.add_argument("--lang", choices=("tr", "en"), default="tr")
    args = ap.parse_args(argv)

    if args.screenshot:
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "0"

    from PySide6.QtCore import Qt, QTimer
    from PySide6.QtWidgets import QApplication

    from gerber_goruntuleyici import dil, katmanlar, ornek_uret, tema
    from gerber_goruntuleyici.arayuz import MainWindow

    dil.set_language(args.lang)
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Gerber Görüntüleyici")
    tema.apply(app)

    win = MainWindow()
    if args.paths:
        win.resize(1600, 1000)
        win.open_paths(args.paths)
    else:
        folder = _sample_folder()
        layers = katmanlar.load_folder(folder) if folder else []
        if layers:
            win.set_layers(layers, folder)
        else:
            layers = [katmanlar.load_text(n, txt) for n, txt in ornek_uret.generate().items()]
            layers = sorted([lay for lay in layers if lay], key=lambda lay: lay.sort_key)
            win.set_layers(layers, "sample")

    if args.screenshot:
        win.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen, True)
        win.resize(1600, 1000)
        win.show()
        app.processEvents()
        win.view.fit()

        def setup():
            if args.tab == "katman":
                win.btn_modes[1].setChecked(True)
            elif args.tab == "alt":
                win.btn_sides[1].setChecked(True)
            elif args.tab == "olcum":
                win.btn_modes[1].setChecked(True)
                win.btn_measure.setChecked(True)
                win.view.zoom_to(1.0, 9.0, 35.0, 31.0)
                a, b = (6.0, 13.19), (27.525, 18.095)
                win.view.hover = None
                win.view.set_measurement(a, b)
            win.view.viewport().update()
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
