"""PDF sayfasını PNG'ye çevirir; isteğe bağlı olarak 2x2 parçaya böler (gözle denetim için).

python pdf_png.py girdi.pdf cikti.png [dpi] [parca]
"""
import sys

import pymupdf
from PIL import Image


def main():
    src, dst = sys.argv[1], sys.argv[2]
    dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 150
    tiles = len(sys.argv) > 4 and sys.argv[4] == 'parca'
    doc = pymupdf.open(src)
    pix = doc[0].get_pixmap(dpi=dpi)
    pix.save(dst)
    if tiles:
        im = Image.open(dst)
        w, h = im.size
        for i in range(2):
            for j in range(2):
                im.crop((j * w // 2, i * h // 2, (j + 1) * w // 2, (i + 1) * h // 2)).save(dst.replace('.png', '_%d%d.png' % (i, j)))
    print(dst, pix.width, pix.height)


if __name__ == '__main__':
    main()
