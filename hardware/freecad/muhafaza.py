"""Sensör düğümü muhafazası (freecadcmd muhafaza.py).

Ölçüler KiCad kartından alınır: 100 × 70 × 1,6 mm kart, M3 delikler kart köşesinden 4 mm içeride,
J2 saha klemensi alt kenarda (en yüksek parça, kart altından 15,4 mm), J1 USB-C sol kenarda.
Koordinatlar: kart merkezi (0, 0), kart alt yüzü z = 0. KiCad kartı (x, y) -> (x - 50, 35 - y).
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402
from FreeCAD import Vector as V  # noqa: E402

import ortak as O  # noqa: E402

OUT = os.path.join(HERE, 'cikti', 'muhafaza')
os.makedirs(OUT, exist_ok=True)
PCB_STEP = os.path.normpath(os.path.join(HERE, '..', 'sensor-dugumu', 'uretim', 'sensor-dugumu.step'))

PCB_W, PCB_H, PCB_T = 100.0, 70.0, 1.6
GAP = 2.0                     # kart ile iç duvar arası
WALL = 2.5
R_OUT = 6.0
IN_W, IN_H = PCB_W + 2 * GAP, PCB_H + 2 * GAP
OUT_W, OUT_H = IN_W + 2 * WALL, IN_H + 2 * WALL
Z_FLOOR_TOP = -6.0            # dikme yüksekliği 6 mm
Z_BOT = Z_FLOOR_TOP - WALL
Z_SPLIT = 5.0
Z_ROOF_IN = 17.5              # J2 üstü 15,4 mm + 2,1 mm boşluk
Z_TOP = Z_ROOF_IN + WALL
HOLES = [(-46.0, 31.0), (46.0, 31.0), (-46.0, -31.0), (46.0, -31.0)]


def kart(px, py):
    return px - PCB_W / 2, PCB_H / 2 - py


J1 = kart(3.67, 34.0)                 # USB-C ağzı (sol kenar)
J2_X = (kart(39.4, 0)[0], kart(81.1, 0)[0])
LED = [kart(95.5, 20.0), kart(67.0, 9.0)]
BTN = [kart(67.5, 21.0), kart(30.5, 15.0)]


def kabuk():
    dis = O.rounded_box(OUT_W, OUT_H, Z_TOP - Z_BOT, R_OUT, V(0, 0, Z_BOT))
    ic = O.rounded_box(IN_W, IN_H, Z_ROOF_IN - Z_FLOOR_TOP, R_OUT - WALL, V(0, 0, Z_FLOOR_TOP))
    k = dis.cut(ic)
    # dış kenarlara pah
    e = [x for x in k.Edges if abs(x.BoundBox.ZMax - Z_TOP) < 1e-6 and abs(x.BoundBox.ZMin - Z_TOP) < 1e-6]
    try:
        k = k.makeFillet(1.2, e)
    except Exception:
        pass
    return k


def acikliklar(k):
    # USB-C ağzı (sol duvar)
    usb = O.rounded_box(10, 12.5, 6.8, 0.1, V(0, 0, 0))
    usb.translate(V(-OUT_W / 2 - 1 + 5, J1[1], PCB_T + 3.16 / 2 - 3.4))
    k = k.cut(usb)
    # saha klemensi penceresi (alt duvar, -Y)
    x0, x1 = J2_X
    k = k.cut(Part.makeBox(x1 - x0 + 1.0, 10, 15.4 - PCB_T + 1.0, V(x0 - 0.5, -OUT_H / 2 - 5, PCB_T - 0.3)))
    # LED ışık delikleri ve düğme erişim delikleri (kapak)
    for x, y in LED:
        k = k.cut(Part.makeCylinder(1.3, 10, V(x, y, Z_ROOF_IN - 1)))
    for x, y in BTN:
        k = k.cut(Part.makeCylinder(1.6, 10, V(x, y, Z_ROOF_IN - 1)))
    return k


def dikmeler():
    """Taban dikmeleri (z_floor..0) ve kapak dikmeleri (kart üstü..tavan); M3 kendinden kılavuzlu."""
    alt, ust = [], []
    for x, y in HOLES:
        a = Part.makeCylinder(3.0, 0 - Z_FLOOR_TOP + 0.5, V(x, y, Z_FLOOR_TOP - 0.5))
        a = a.cut(Part.makeCylinder(1.7, 30, V(x, y, Z_BOT - 1)))
        alt.append(a)
        u = Part.makeCylinder(3.0, Z_ROOF_IN - PCB_T + 0.5, V(x, y, PCB_T))
        u = u.cut(Part.makeCylinder(1.25, Z_ROOF_IN - PCB_T - 2, V(x, y, PCB_T - 0.1)))
        ust.append(u)
    return alt, ust


def kulak():
    """Taban yanlarında duvar montaj kulakları (Ø4,5)."""
    out = []
    for sx in (-1, 1):
        t = O.rounded_box(14, 24, 3, 4, V(sx * (OUT_W / 2 + 5), 0, Z_BOT))
        t = t.cut(Part.makeCylinder(2.25, 10, V(sx * (OUT_W / 2 + 6.5), 0, Z_BOT - 1)))
        out.append(t)
    return out


def yazi(sh):
    """Kapak üstüne 0,4 mm derin yazı."""
    font = r'C:\Windows\Fonts\arialbd.ttf'
    if not os.path.exists(font):
        return sh
    try:
        for txt, size, y in (('SENSÖR DÜĞÜMÜ', 5.0, 4.0), ('ESP32-S3 · 2×4-20 mA · RS-485', 2.6, -3.0)):
            ws = Part.makeWireString(txt, font, size, 0)
            faces = []
            for ch in ws:
                for w in ch:
                    pass
            comp = []
            for ch in ws:
                if ch:
                    try:
                        f = Part.makeFace(ch, 'Part::FaceMakerBullseye')
                        comp.append(f)
                    except Exception:
                        pass
            if not comp:
                continue
            c = Part.makeCompound(comp)
            bb = c.BoundBox
            c.translate(V(-bb.Center.x - 8, y - bb.Center.y, Z_TOP - 0.4))
            sh = sh.cut(c.extrude(V(0, 0, 1)))
    except Exception as e:
        print('yazı atlandı:', e)
    return sh


def build():
    m = O.Montaj('muhafaza', 'Sensör düğümü muhafazası')
    k = acikliklar(kabuk())
    big = 1000
    ust = k.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, Z_SPLIT)))
    alt = k.common(Part.makeBox(big, big, big, V(-big / 2, -big / 2, Z_SPLIT - big)))
    # birleşim dili: tabandan 2 mm yükselen iç dudak, kapakta karşılık oluk
    dil_dis = O.rounded_box(IN_W + 1.4, IN_H + 1.4, 2.0, R_OUT - WALL + 0.7, V(0, 0, Z_SPLIT))
    dil_ic = O.rounded_box(IN_W, IN_H, 2.2, R_OUT - WALL, V(0, 0, Z_SPLIT - 0.1))
    dil = dil_dis.cut(dil_ic)
    x0, x1 = J2_X
    pencere = Part.makeBox(x1 - x0 + 1.0, 12, 20, V(x0 - 0.5, -OUT_H / 2 - 5, PCB_T - 0.3))
    usb = Part.makeBox(12, 14, 8, V(-OUT_W / 2 - 2, J1[1] - 7, 0))
    dil = dil.cut(pencere).cut(usb)
    alt = alt.fuse(dil)
    oluk = O.rounded_box(IN_W + 1.8, IN_H + 1.8, 2.3, R_OUT - WALL + 0.9, V(0, 0, Z_SPLIT - 0.1)).cut(
        O.rounded_box(IN_W - 0.4, IN_H - 0.4, 2.5, R_OUT - WALL - 0.2, V(0, 0, Z_SPLIT - 0.2)))
    ust = ust.cut(oluk)
    a_d, u_d = dikmeler()
    for d in a_d:
        alt = alt.fuse(d)
    for d in u_d:
        ust = ust.fuse(d)
    for t in kulak():
        alt = alt.fuse(t)
    # taban altından vida havşaları (M3 başı Ø6)
    for x, y in HOLES:
        alt = alt.cut(Part.makeCylinder(1.7, 30, V(x, y, Z_BOT - 1)))
        alt = alt.cut(Part.makeCylinder(3.1, 3.2, V(x, y, Z_BOT - 0.1)))
    ust = yazi(ust).removeSplitter()
    alt = alt.removeSplitter()

    m.ekle('kapak', 1, 'Üst kapak', 'PC/ABS, V-0', 'plastik_acik', ust, (0, 0, 70))
    if os.path.exists(PCB_STEP):
        s = Part.Shape()
        s.read(PCB_STEP)
        s.translate(V(-150.0, 135.0, 0.0))
        m.ekle('kart', 2, 'Sensör düğümü kartı (KiCad)', 'FR-4 1,6 mm', 'pcb', s, (0, 0, 32))
    m.ekle('taban', 3, 'Taban', 'PC/ABS, V-0', 'plastik_koyu', alt, (0, 0, 0))
    for i, (x, y) in enumerate(HOLES):
        sc = O.socket_screw(3, 20, V(x, y, Z_BOT + 3.0), V(0, 0, 1))
        m.ekle('vida-%d' % (i + 1), 4, 'Vida ISO 4762 M3×20 (kart ve kapağı birlikte sıkar)', 'A2', 'krom', sc, (0, 0, -40))
    return m


def resim(m):
    s = O.Sayfa('Sensör düğümü muhafazası', 'Montaj resmi · üst görünüş, ön görünüş, yan kesit, patlatılmış görünüş',
                'PSA-MUH-01', '1:1 · 1:1,8', 'PC/ABS UL94 V-0')
    asm = Part.makeCompound([p['shape'] for p in m.parcalar])
    dis = Part.makeCompound([p['shape'] for p in m.parcalar if p['id'] in ('kapak', 'taban')])
    k = 1.0
    tv, _ = O.project(dis, V(0, 0, -1), V(0, 1, 0), hidden=False)
    T = s.gorunus(tv, [], 95, 75, k, ad='ÜST GÖRÜNÜŞ  (1:1)', merkez=(0, 0))
    s.eksen(T(-OUT_W / 2 - 18, 0), T(OUT_W / 2 + 18, 0))
    s.eksen(T(0, -OUT_H / 2 - 5), T(0, OUT_H / 2 + 5))
    s.olcu(T(-OUT_W / 2, -OUT_H / 2), T(OUT_W / 2, -OUT_H / 2), '%s' % O.tr(OUT_W), T(0, -OUT_H / 2)[1] + 7)
    s.olcu(T(-OUT_W / 2 - 12, 0), T(OUT_W / 2 + 12, 0), '%s' % O.tr(OUT_W + 24), T(0, -OUT_H / 2)[1] + 14)
    s.olcu(T(OUT_W / 2, OUT_H / 2), T(OUT_W / 2, -OUT_H / 2), '%s' % O.tr(OUT_H), T(OUT_W / 2 + 16, 0)[0] + 6, yon='x')
    s.yazi('LED ışık delikleri Ø2,6 · düğme erişimi Ø3,2 (RESET, BOOT)', T(0, 0)[0], T(0, -OUT_H / 2)[1] + 21, 2.6, 'middle', 'dt')

    # ön görünüş (-Y'den): klemens penceresi
    fv, _ = O.project(asm, V(0, 1, 0), V(0, 0, 1), hidden=False)
    T2 = s.gorunus(fv, [], 95, 168, k, ad='ÖN GÖRÜNÜŞ, saha klemensi tarafı  (1:1)', merkez=(0, (Z_TOP + Z_BOT) / 2))
    s.olcu(T2(OUT_W / 2 + 12, Z_TOP), T2(OUT_W / 2 + 12, Z_BOT), O.tr(Z_TOP - Z_BOT), T2(OUT_W / 2 + 12, 0)[0] + 8, yon='x')
    x0, x1 = J2_X
    s.olcu(T2(x0 - 0.5, PCB_T - 0.3), T2(x1 + 0.5, PCB_T - 0.3), O.tr(x1 - x0 + 1.0), T2(0, Z_BOT)[1] + 7)

    # yan kesit (x = 10 düzlemi), +X'ten bakış
    kut = Part.makeBox(500, 500, 500, V(10, -250, -250))
    kes = Part.makeCompound([p['shape'].common(kut) for p in m.parcalar if p['shape'].BoundBox.XMax > 10])
    sv, _ = O.project(kes, V(1, 0, 0), V(0, 0, 1), hidden=False)
    T3 = s.gorunus(sv, [], 95, 240, k, ad='KESİT C–C  (1:1)', merkez=(0, (Z_TOP + Z_BOT) / 2))
    s.olcu(T3(OUT_H / 2, Z_FLOOR_TOP), T3(OUT_H / 2, 0), '6', T3(OUT_H / 2, 0)[0] + 8, yon='x')
    s.olcu(T3(OUT_H / 2, PCB_T), T3(OUT_H / 2, Z_ROOF_IN), O.tr(Z_ROOF_IN - PCB_T), T3(OUT_H / 2, 0)[0] + 14, yon='x')

    O.patlatilmis_gorunus(s, m, 1.0, 305, 100, 0.55, V(-1, 1, -0.9), V(0, 0, 1), ad='PATLATILMIŞ GÖRÜNÜŞ  (1:1,8)',
                          balon_ust=28, balon_alt=180, x_aralik=(230, 390))
    rows = [(r['no'], r['ad'], r['malzeme'], r['adet']) for r in m.bom()]
    y = s.tablo(232, 200, rows, ['No', 'Parça', 'Malzeme', 'Adet'], [9, 98, 30, 10])
    s.yazi('Kart: 100 × 70 × 1,6 mm, 2 katman, ENIG · kart dört M3 vida ile kapak ve taban arasında sıkışır', 232, y + 5, 2.5)
    s.yazi('Dikme 6 mm · kart üstü ile tavan arası %s mm (J2 üstü 15,4 mm) · cidar %s mm' % (O.tr(Z_ROOF_IN - PCB_T), O.tr(WALL)),
           232, y + 9.5, 2.5)
    svg = os.path.join(OUT, 'muhafaza-teknik-resim.svg')
    s.kaydet(svg)
    return svg


def main():
    m = build()
    ids = [p['id'] for p in m.parcalar]
    ciftler = [('kapak', 'kart'), ('taban', 'kart'), ('kapak', 'taban')] + [('taban', 'vida-%d' % i) for i in range(1, 5)]
    ciftler = [c for c in ciftler if c[0] in ids and c[1] in ids]
    gir = m.denetle(ciftler, tol=1.0)
    for a, b_, v in gir:
        sa = [p['shape'] for p in m.parcalar if p['id'] == a][0]
        sb = [p['shape'] for p in m.parcalar if p['id'] == b_][0]
        print('  girişim', a, b_, round(v, 1), sa.common(sb).BoundBox)
    print('dış ölçü: %s × %s × %s mm (kulaklar hariç)' % (O.tr(OUT_W), O.tr(OUT_H), O.tr(Z_TOP - Z_BOT)))
    print('girişim:', 'yok' if not gir else len(gir))
    kart = [p for p in m.parcalar if p['id'] == 'kart']
    if kart:
        print('kart STEP sınırı:', kart[0]['shape'].BoundBox)
    # site için GLB: kart KiCad GLB'si olarak ayrı yüklenir, burada yer almaz
    site = O.Montaj('muhafaza', m.baslik)
    site.parcalar = [p for p in m.parcalar if p['id'] != 'kart']
    tris = O.write_glb(site, os.path.join(OUT, 'muhafaza.glb'), tol=0.05)
    print('GLB üçgen:', tris)
    O.write_step(m, os.path.join(OUT, 'muhafaza.step'))
    O.kayit_json(m, os.path.join(OUT, 'muhafaza.json'), dict(dis_olcu_mm=[OUT_W, OUT_H, Z_TOP - Z_BOT], girisim=gir,
                                                              kart_glb_ofset_m=[-0.150, 0.0, -0.135], kart_patlat_m=[0, 0.032, 0]))
    print('resim:', resim(m))


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    raise
