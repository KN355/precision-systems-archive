"""Şemayı üretir, ERC çalıştırır, ağ listesini doğrular, PDF/SVG dışa aktarır.

python sema_kontrol.py [--png yol.png]
Çıkış kodu 0 değilse ERC ihlali ya da ağ uyuşmazlığı vardır.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'sensor-dugumu')
CLI = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
SCH = os.path.join(D, 'sensor-dugumu.kicad_sch')


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode not in (0, 5):  # erc ihlalde 5 döner (--exit-code-violations ile)
        print(r.stdout, r.stderr)
        raise SystemExit('komut başarısız: %s' % ' '.join(a[:3]))
    return r


def main():
    sys.path.insert(0, HERE)
    import sema_uret
    sema_uret.build()
    rpt = os.path.join(D, 'erc.rpt')
    run(CLI, 'sch', 'erc', '--severity-all', '-o', rpt, SCH)
    txt = open(rpt, encoding='utf-8').read()
    m = re.search(r'ERC messages:\s*(\d+)\s+Errors\s+(\d+)\s+Warnings\s+(\d+)', txt)
    print('ERC ->', m.group(0) if m else 'rapor okunamadı')
    run(CLI, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', os.path.join(D, 'sensor-dugumu.net'), SCH)
    import ag_dogrula
    ag_dogrula.main()
    pdf = os.path.join(D, 'sensor-dugumu-sema.pdf')
    run(CLI, 'sch', 'export', 'pdf', '-o', pdf, SCH)
    run(CLI, 'sch', 'export', 'svg', '-o', os.path.join(D, 'svg'), SCH)
    if '--png' in sys.argv:
        import pdf_png
        sys.argv = ['', pdf, sys.argv[sys.argv.index('--png') + 1], '200', 'parca']
        pdf_png.main()
    if not m or m.group(1) != '0':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
