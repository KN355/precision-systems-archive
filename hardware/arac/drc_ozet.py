"""kicad-cli ile DRC çalıştırır ve ihlalleri türüne göre sayar.

python drc_ozet.py [--parity] [--detay tur1,tur2]
"""
import json
import os
import subprocess
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, '..', 'sensor-dugumu')
CLI = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/kicad-cli.exe'


def main():
    out = os.path.join(D, 'drc.json')
    args = [CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '-o', out]
    if '--parity' in sys.argv:
        args.append('--schematic-parity')
    args.append(os.path.join(D, 'sensor-dugumu.kicad_pcb'))
    subprocess.run(args, capture_output=True)
    r = json.load(open(out, encoding='utf-8'))
    groups = [('ihlal', r.get('violations', [])), ('bağlanmamış', r.get('unconnected_items', [])),
              ('şema eşleşmesi', r.get('schematic_parity', []))]
    detail = []
    if '--detay' in sys.argv:
        detail = sys.argv[sys.argv.index('--detay') + 1].split(',')
    total = 0
    for name, items in groups:
        c = Counter((v['type'], v['severity']) for v in items)
        total += len(items)
        print('%s: %d' % (name, len(items)), dict(c) if c else '')
        for v in items:
            if v['type'] in detail or 'hepsi' in detail:
                print('   ', v['type'], '|', ' ; '.join(i['description'] for i in v['items']))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
