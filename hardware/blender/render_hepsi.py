"""Tüm ürün görsellerini Blender (Cycles) ile üretir, siteye WebP olarak kopyalar.

python render_hepsi.py [genişlik yükseklik örnek]
"""
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BLENDER = r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe'
PUB = os.path.normpath(os.path.join(HERE, '..', '..', 'public', 'render'))
W, H, S = (sys.argv[1:4] if len(sys.argv) > 3 else ('1800', '1200', '128'))
ISLER = [(s, k, '') for s in ('reduktor-tek', 'reduktor-iki', 'muhafaza') for k in (0, 1)] + [('reduktor-iki', 0, 'kil')]


def main():
    os.makedirs(os.path.join(HERE, 'cikti'), exist_ok=True)
    os.makedirs(PUB, exist_ok=True)
    for s, k, kip in ISLER:
        ad = '%s-%s' % (s, 'kil' if kip else ('patlatilmis' if k else 'urun'))
        png = os.path.join(HERE, 'cikti', ad + '.png')
        r = subprocess.run([BLENDER, '-b', '-P', os.path.join(HERE, 'render.py'), '--', s, png, str(k), W, H, S] + ([kip] if kip else []),
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        if not os.path.exists(png) or 'Traceback' in r.stdout + r.stderr:
            print(r.stdout[-2000:], r.stderr[-2000:])
            raise SystemExit('render başarısız: ' + ad)
        im = Image.open(png).convert('RGB')
        im.save(os.path.join(PUB, ad + '.webp'), 'WEBP', quality=84, method=6)
        sm = im.resize((800, round(800 * im.height / im.width)), Image.LANCZOS)
        sm.save(os.path.join(PUB, ad + '-sm.webp'), 'WEBP', quality=80, method=6)
        print('%-28s %5.0f kB  (sm %3.0f kB)' % (ad, os.path.getsize(os.path.join(PUB, ad + '.webp')) / 1024,
                                                  os.path.getsize(os.path.join(PUB, ad + '-sm.webp')) / 1024))


if __name__ == '__main__':
    main()
