"""A3 teknik resim SVG'sini Chrome (headless) ile vektörel PDF'e, isteğe bağlı PNG önizlemeye çevirir.

python svg_pdf.py dosya.svg [onizleme.png]
"""
import os
import subprocess
import sys
import tempfile

CHROME = r'C:\Program Files\Google\Chrome\Application\chrome.exe'


def main():
    svg = os.path.abspath(sys.argv[1])
    pdf = svg[:-4] + '.pdf'
    if os.path.exists(pdf):
        os.remove(pdf)
    body = open(svg, encoding='utf-8').read()
    html = ('<!doctype html><html><head><meta charset="utf-8"><style>@page{size:420mm 297mm;margin:0}'
            'html,body{margin:0;padding:0}svg{display:block;width:420mm;height:297mm}</style></head><body>'
            + body + '</body></html>')
    with tempfile.NamedTemporaryFile('w', suffix='.html', delete=False, encoding='utf-8') as f:
        f.write(html)
        tmp = f.name
    try:
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-pdf-header-footer', '--print-to-pdf=' + pdf,
                        'file:///' + tmp.replace(os.sep, '/')], check=True, capture_output=True)
    finally:
        os.unlink(tmp)
    import pymupdf
    d = pymupdf.open(pdf)
    print(pdf, 'sayfa', d.page_count, '%.0f×%.0f mm' % (d[0].rect.width / 72 * 25.4, d[0].rect.height / 72 * 25.4))
    if len(sys.argv) > 2:
        d[0].get_pixmap(dpi=int(sys.argv[3]) if len(sys.argv) > 3 else 110).save(sys.argv[2])


if __name__ == '__main__':
    main()
