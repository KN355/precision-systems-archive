"""Tek dosyalık Windows exe'si üretir: dist/ToleransZinciri.exe

Kullanım (uygulama klasöründen):
    ../.venv-py/Scripts/python.exe paketle.py

PDF raporu için QtPrintSupport pakette kalır; kullanılmayan Qt modülleri, eklentileri ve yazılım OpenGL kitaplığı pakete alınmaz.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
NAME = "ToleransZinciri"
ICON = os.path.join(ROOT, "tolerans_zinciri", "uygulama.ico")

EXCLUDE_MODULES = [
    "tkinter", "pydoc", "PySide6.QtNetwork", "PySide6.QtQml", "PySide6.QtQuick", "PySide6.QtQuickWidgets",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebChannel", "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets", "PySide6.QtPdf", "PySide6.QtPdfWidgets", "PySide6.QtSql", "PySide6.QtOpenGL",
    "PySide6.QtOpenGLWidgets", "PySide6.QtSvg", "PySide6.QtSvgWidgets",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtBluetooth", "PySide6.QtPositioning", "PySide6.QtSerialPort", "PySide6.QtTest", "PySide6.QtXml",
    "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtUiTools",
]
# Paketten çıkarılacak ikili dosyalar (küçük harfle, ad parçası)
DROP_BINARIES = [
    "opengl32sw", "qt6quick", "qt6qml", "qt6pdf", "qt6network", "qt6opengl", "qt6svg", "qt6virtualkeyboard",
    "libcrypto", "libssl", "qdirect2d", "qminimal", "qoffscreen", "qtiff", "qwebp", "qgif", "qpdf", "qsvg",
    "qicns", "qtga", "qwbmp", "qcertonly", "qschannel", "qopensslbackend", "qnetworklistmanager",
]

SPEC = r'''
# -*- mode: python -*-
a = Analysis([{main!r}], pathex=[{root!r}], excludes={excludes!r}, noarchive=False)
drop = {drop!r}
def keep(entry):
    low = entry[0].replace("\\", "/").lower()
    base = low.rsplit("/", 1)[-1]
    if "/translations/" in low or low.startswith("pyside6/translations"):
        return False
    return not any(d in base for d in drop)
a.binaries = [b for b in a.binaries if keep(b)]
a.datas = [d for d in a.datas if keep(d)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [], name={name!r}, debug=False, strip=False, upx=False,
          console=False, icon=[{icon!r}])
'''


def main() -> int:
    if not os.path.exists(ICON):
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        sys.path.insert(0, ROOT)
        from PySide6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication([])
        from tolerans_zinciri import ikon
        ikon.write_ico(ICON)
        del app
    build = os.path.join(ROOT, "build")
    os.makedirs(build, exist_ok=True)
    spec = os.path.join(build, NAME + ".spec")
    with open(spec, "w", encoding="utf-8") as f:
        f.write(SPEC.format(main=os.path.join(ROOT, "main.py"), root=ROOT, excludes=EXCLUDE_MODULES,
                            drop=DROP_BINARIES, name=NAME, icon=ICON))
    import PyInstaller.__main__
    PyInstaller.__main__.run([spec, "--noconfirm", "--distpath", os.path.join(ROOT, "dist"),
                              "--workpath", build, "--log-level", "WARN"])
    exe = os.path.join(ROOT, "dist", NAME + ".exe")
    print(f"{exe}  {os.path.getsize(exe) / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
