"""Uygulama exe dosyalarının boyutu ve SHA-256 özeti -> src/data/uygulama-dosyalari.json

python scripts/uygulama_bilgi.py
Site indirme kartları bu sayıları kullanır (elle yazılmaz).
"""
import hashlib
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
APPS = [('gerber-goruntuleyici', 'GerberGoruntuleyici.exe'), ('tolerans-zinciri', 'ToleransZinciri.exe'),
        ('modbus-saha-paneli', 'ModbusSahaPaneli.exe'), ('reduktor-hesap', 'ReduktorHesap.exe')]


def main():
    out = {}
    for d, exe in APPS:
        p = os.path.join(ROOT, 'apps', d, 'dist', exe)
        h = hashlib.sha256()
        with open(p, 'rb') as f:
            for c in iter(lambda: f.read(1 << 20), b''):
                h.update(c)
        n = os.path.getsize(p)
        ekran = sorted(x[:-4] for x in os.listdir(os.path.join(ROOT, 'apps', d, 'ekran')) if x.endswith('.png'))
        out[d] = dict(dosya=exe, bayt=n, mb=round(n / 1e6, 1), sha256=h.hexdigest(), ekran=ekran)
        print('%-22s %-26s %6.1f MB  %s' % (d, exe, n / 1e6, h.hexdigest()[:16]))
    with open(os.path.join(ROOT, 'src', 'data', 'uygulama-dosyalari.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
