"""raw/<ad>.jpeg -> public/media/<ad>.webp (en çok 1920 px genişlik) ve 640 px küçük sürüm.
Kullanım: python scripts/webp.py cad-01 [cad-02 ...]
Ayrıca ölçü raporu yazar: patlak beyaz / ezik siyah oranı, ortalama parlaklık."""
import sys
from pathlib import Path
from PIL import Image, ImageStat

kok = Path(__file__).resolve().parent.parent
for ad in sys.argv[1:]:
    kaynak = next((kok / 'raw').glob(ad + '.*'))
    im = Image.open(kaynak).convert('RGB')
    w, h = im.size
    for genislik, ek in ((1920, ''), (640, '-sm')):
        k = min(1, genislik / w)
        out = im.resize((round(w * k), round(h * k)), Image.LANCZOS) if k < 1 else im
        out.save(kok / 'public' / 'media' / f'{ad}{ek}.webp', 'WEBP', quality=82 if ek == '' else 76, method=6)
    g = im.convert('L')
    hist = g.histogram(); n = w * h
    patlak = sum(hist[250:]) / n; ezik = sum(hist[:4]) / n
    print(f'{ad}: {w}x{h} ort={ImageStat.Stat(g).mean[0]:.1f} patlak={patlak*100:.2f}% ezik={ezik*100:.2f}% '
          f'boyut={(kok/"public"/"media"/f"{ad}.webp").stat().st_size//1024} KB')
