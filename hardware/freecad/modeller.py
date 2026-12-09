"""Tüm FreeCAD modellerini üretir ve teknik resimleri PDF'e çevirir.

python modeller.py [reduktor_tek muhafaza ...]
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FC = r'C:\yka-tools\freecad\FreeCAD_26.3-Windows-x86_64\bin\freecadcmd.exe'
MODELLER = {
    'reduktor_tek': 'cikti/reduktor-tek/reduktor-tek-teknik-resim.svg',
    'reduktor_iki': 'cikti/reduktor-iki/reduktor-iki-teknik-resim.svg',
    'muhafaza': 'cikti/muhafaza/muhafaza-teknik-resim.svg',
}
GIZLE = ('FreeCAD ', '(C)', 'LGPL', 'OCCT', '****', 'Transfer', 'Step File', 'WorkSession', 'ents)', 'records', 'Objects analysed',
         'STEP Loading', 'Parameters prepared')


def main():
    secim = sys.argv[1:] or list(MODELLER)
    hata = False
    for ad in secim:
        print('==', ad)
        r = subprocess.run([FC, ad + '.py'], cwd=HERE, capture_output=True, text=True, encoding='utf-8', errors='replace')
        for line in (r.stdout + r.stderr).splitlines():
            if line.strip() and not any(g in line for g in GIZLE):
                print('  ', line)
        if 'Traceback' in r.stdout + r.stderr:
            hata = True
            continue
        subprocess.run([sys.executable, 'svg_pdf.py', MODELLER[ad]], cwd=HERE, check=True)
    sys.exit(1 if hata else 0)


if __name__ == '__main__':
    main()
