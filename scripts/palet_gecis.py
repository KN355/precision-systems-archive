"""Eski mavi-lacivert paleti Komuta koyu paletine çevirir (src/ altındaki .ts/.tsx).

python scripts/palet_gecis.py [--uygula]   (varsayılan: yalnız rapor)
Kural: yalnız tasarım belirteci olan renkler değişir; veri görselleştirme renkleri (kategori renkleri,
bakır/PCB renkleri) korunur. Vurgu mavi -> limon; limon üstüne beyaz yazı -> koyu yazı.
"""
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'src')
HEX = {
    '#007CF0': '#C6F135',   # vurgu
    '#0B0F17': '#0A0A0A',   # zemin
    '#111827': '#141414',   # kart
    '#0F172A': '#0F0F0F',
    '#1F2937': '#262626',   # kenar
    '#2A3546': '#3A3A3A',   # güçlü kenar
    '#334155': '#3A3A3A',
    '#475569': '#6B6B6B',
    '#64748B': '#6B6B6B',   # sönük yazı
    '#94A3B8': '#9A9A9A',   # ikincil yazı
    '#CBD5E1': '#C9C9C9',
    '#E2E8F0': '#E5E5E5',
    '#F8FAFC': '#F5F5F5',   # yazı
    '#F59E0B': '#D29922',   # uyarı
    '#FF6347': '#F85149',   # hata
    '#22C55E': '#3FB950',   # başarı
    '#3B82F6': '#58A6FF',   # bilgi
    '#60A5FA': '#58A6FF',
}
CLASS = [
    ('bg-accent text-white', 'bg-accent text-on-accent'),
    ('bg-accent px-3 py-1.5 text-xs font-medium text-white', 'bg-accent px-3 py-1.5 text-xs font-medium text-on-accent'),
    ('hover:bg-accent/90', 'hover:bg-accent-hi'),
    ("'border-accent bg-accent text-white'", "'border-accent bg-accent text-on-accent'"),
    ("text-white/80' : 'text-dim'", "text-on-accent/70' : 'text-dim'"),
    ('scale-125 border-white bg-accent text-white', 'scale-125 border-accent-hi bg-accent text-on-accent'),
]


def main():
    uygula = '--uygula' in sys.argv
    toplam = 0
    for dp, _, fs in os.walk(ROOT):
        for f in fs:
            if not f.endswith(('.ts', '.tsx')):
                continue
            p = os.path.join(dp, f)
            s = open(p, encoding='utf-8').read()
            n = s
            for a, b in CLASS:
                n = n.replace(a, b)
            n = re.sub(r'#[0-9A-Fa-f]{6}\b', lambda m: HEX.get(m.group(0).upper(), m.group(0)), n)
            if n != s:
                d = sum(1 for x, y in zip(s.splitlines(), n.splitlines()) if x != y)
                toplam += d
                print('%-28s %3d satır' % (f, d))
                if uygula:
                    open(p, 'w', encoding='utf-8', newline='').write(n)
    print('toplam değişen satır:', toplam, '(uygulandı)' if uygula else '(rapor)')


if __name__ == '__main__':
    main()
