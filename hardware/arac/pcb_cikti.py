"""Üretim ve sunum çıktıları: Gerber + delik (zip), BOM, dizgi, PCB PDF, STEP, GLB, 3B görüntüler.

python pcb_cikti.py
"""
import os
import shutil
import subprocess
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', 'sensor-dugumu'))
CLI = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'
PCB = os.path.join(D, 'sensor-dugumu.kicad_pcb')
SCH = os.path.join(D, 'sensor-dugumu.kicad_sch')
OUT = os.path.join(D, 'uretim')


def run(*a):
    r = subprocess.run([CLI] + list(a), capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print(r.stdout, r.stderr)
        raise SystemExit('başarısız: ' + ' '.join(a[:3]))


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    g = os.path.join(OUT, 'gerber')
    os.makedirs(g)
    layers = 'F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'
    run('pcb', 'export', 'gerbers', '--layers', layers, '--subtract-soldermask', '--use-drill-file-origin', '-o', g + os.sep, PCB)
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-separate-th', '--generate-map', '--map-format', 'pdf',
        '-o', g + os.sep, PCB)
    zpath = os.path.join(OUT, 'sensor-dugumu-gerber.zip')
    with zipfile.ZipFile(zpath, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            z.write(os.path.join(g, f), f)
    run('pcb', 'export', 'pos', '--format', 'csv', '--units', 'mm', '--side', 'front', '-o', os.path.join(OUT, 'dizgi-ust.csv'), PCB)
    run('sch', 'export', 'bom', '--fields', 'Reference,Value,Footprint,${QUANTITY}', '--labels', 'Referans,Değer,Ayak izi,Adet',
        '--group-by', 'Value,Footprint', '--exclude-dnp', '-o', os.path.join(OUT, 'malzeme-listesi.csv'), SCH)
    run('pcb', 'export', 'pdf', '--layers', 'F.Cu,F.Silkscreen,F.Mask,Edge.Cuts', '--include-border-title', '--mode-multipage',
        '-o', os.path.join(OUT, 'sensor-dugumu-pcb.pdf'), PCB)
    run('pcb', 'export', 'svg', '--layers', 'F.Cu,B.Cu,F.Silkscreen,Edge.Cuts', '--mode-single', '--exclude-drawing-sheet',
        '--fit-page-to-board', '-o', os.path.join(OUT, 'sensor-dugumu-pcb.svg'), PCB)
    run('pcb', 'export', 'step', '--subst-models', '--force', '-o', os.path.join(OUT, 'sensor-dugumu.step'), PCB)
    run('pcb', 'export', 'glb', '--subst-models', '--force', '--include-tracks', '--include-pads', '--include-zones',
        '--include-silkscreen', '--include-soldermask', '-o', os.path.join(OUT, 'sensor-dugumu.glb'), PCB)
    for name, rot in [('ust', ''), ('izometrik', '-40,0,25'), ('alt', None)]:
        args = ['pcb', 'render', '--quality', 'high', '--use-board-stackup-colors', '-w', '2000', '-h', '1400',
                '-o', os.path.join(OUT, 'render-%s.png' % name)]
        if rot is None:
            args += ['--side', 'bottom']
        elif rot:
            args += ['--perspective', '--rotate', rot, '--zoom', '1.05']
        run(*(args + [PCB]))
    for f in sorted(os.listdir(OUT)):
        p = os.path.join(OUT, f)
        if os.path.isfile(p):
            print('%-32s %8.1f kB' % (f, os.path.getsize(p) / 1024))
    print('gerber klasörü:', len(os.listdir(g)), 'dosya')


if __name__ == '__main__':
    main()
