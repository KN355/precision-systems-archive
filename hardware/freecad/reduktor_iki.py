"""İki kademe düz dişli redüktör, i = 68/17 · 50/16 = 12,5 (freecadcmd reduktor_iki.py).

Parça listesi site demosu src/demos/Vis02.tsx ile aynı (12 kalem).
Eksen düzeni: miller Z ekseninde, X yönünde dizili (giriş x=0, ara x=85, çıkış x=184), gövde Y=0 düzleminde bölünür.
1. kademe m = 2: z17/z68 -> a1 = 85 mm · 2. kademe m = 3: z16/z50 -> a2 = 99 mm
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

OUT = os.path.join(HERE, 'cikti', 'reduktor-iki')
os.makedirs(OUT, exist_ok=True)

M1, Z1, Z2 = 2.0, 17, 68
M2, Z3, Z4 = 3.0, 16, 50
A1 = M1 * (Z1 + Z2) / 2       # 85
A2 = M2 * (Z3 + Z4) / 2       # 99
X_IN, X_MID, X_OUT = 0.0, A1, A1 + A2
ORAN = (Z2 / Z1) * (Z4 / Z3)
B1, B2 = 25.0, 35.0
ZK1 = (-38.0, -13.0)          # 1. kademe çark genişliği (z)
ZK2 = (2.0, 37.0)             # 2. kademe çark genişliği (z)

# gövde
CAV_X = (-40.0, 272.0)
CAV_Y = 88.0
CAV_Z = 50.0
WALL = 12.0
OUT_Z = CAV_Z + WALL          # 62
BOSS_Z = OUT_Z + 10           # 72
TOP_Y = CAV_Y + 10            # 98
BOT_Y = -(CAV_Y + 12)         # -100

BRG = {'in': (30, 62, 16), 'mid': (40, 80, 18), 'out': (40, 80, 19.75)}


def govde_kaba():
    x0, x1 = CAV_X[0] - WALL, CAV_X[1] + WALL
    dis = Part.makeBox(x1 - x0, TOP_Y - BOT_Y, 2 * OUT_Z, V(x0, BOT_Y, -OUT_Z))
    dis = dis.makeFillet(10.0, [e for e in dis.Edges if abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) > 1])
    # birleşim flanşı
    fl = Part.makeBox(x1 - x0 + 24, 20, 2 * OUT_Z + 24, V(x0 - 12, -10, -OUT_Z - 12))
    fl = fl.makeFillet(8.0, [e for e in fl.Edges if abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) > 1])
    g = dis.fuse(fl)
    # rulman göbekleri
    for x, k in ((X_IN, 'in'), (X_MID, 'mid'), (X_OUT, 'out')):
        D = BRG[k][1]
        for z0 in (-BOSS_Z, OUT_Z):
            g = g.fuse(Part.makeCylinder(D / 2 + 12, BOSS_Z - OUT_Z, V(x, 0, z0)))
    # taban ayakları
    taban = Part.makeBox(x1 - x0 + 30, 12, 2 * OUT_Z + 50, V(x0 - 15, BOT_Y - 12, -OUT_Z - 25))
    g = g.fuse(taban)
    # iç boşluk
    g = g.cut(Part.makeBox(CAV_X[1] - CAV_X[0], 2 * CAV_Y, 2 * CAV_Z, V(CAV_X[0], -CAV_Y, -CAV_Z)))
    # rulman delikleri: giriş -Z'de, çıkış +Z'de açık; diğer uçlar kör
    for x, k, acik in ((X_IN, 'in', -1), (X_MID, 'mid', 0), (X_OUT, 'out', 1)):
        d, D, B = BRG[k]
        for sgn in (-1, 1):
            if acik == sgn:
                g = g.cut(Part.makeCylinder(D / 2, BOSS_Z - CAV_Z + 10, V(x, 0, CAV_Z - 1 if sgn > 0 else -BOSS_Z - 9)))
            else:
                dep = max(B, 18) + 3
                z0 = CAV_Z - 1 if sgn > 0 else -CAV_Z - dep + 1
                g = g.cut(Part.makeCylinder(D / 2, dep, V(x, 0, z0)))
    # muayene açıklığı (üst)
    g = g.cut(Part.makeBox(120, 30, 60, V(55, CAV_Y - 5, -30)))
    # birleşim cıvata delikleri M12 (Ø13), 8 adet
    for x in (-58, 60, 150, 288):
        for z in (-OUT_Z - 6, OUT_Z + 6):
            g = g.cut(Part.makeCylinder(6.5, 40, V(x, -20, z), V(0, 1, 0)))
    # taban delikleri Ø14
    for x in (-50, 280):
        for z in (-OUT_Z - 16, OUT_Z + 16):
            g = g.cut(Part.makeCylinder(7, 30, V(x, BOT_Y - 20, z), V(0, 1, 0)))
    # muayene kapağı cıvata delikleri M6 (Ø5)
    for x in (62, 168):
        for z in (-25, 25):
            g = g.cut(Part.makeCylinder(2.5, 15, V(x, TOP_Y - 14, z), V(0, 1, 0)))
    # yan kapak cıvata delikleri M8 (Ø6,8)
    for x, k, sgn in ((X_IN, 'in', -1), (X_OUT, 'out', 1)):
        D = BRG[k][1]
        for i in range(4):
            th = math.radians(45 + 90 * i)
            r = D / 2 + 7
            z0 = BOSS_Z - 16 if sgn > 0 else -BOSS_Z
            g = g.cut(Part.makeCylinder(3.4, 16.5, V(x + r * math.cos(th), r * math.sin(th), z0)))
    return g.removeSplitter()


def ust_alt(g):
    big = 1000
    ust = g.common(Part.makeBox(big, big, big, V(-big / 2, 0, -big / 2))).removeSplitter()
    alt = g.common(Part.makeBox(big, big, big, V(-big / 2, -big, -big / 2))).removeSplitter()
    return ust, alt


def cark(m, z, b, bore, z0, rot, hub_d, hub_l, web=True):
    """Göbekli, hafifletme delikli çark."""
    g = O.gear_solid(m, z, b, z0=z0, rot=rot)
    rf = m * z / 2 - 1.25 * m
    if web:
        t = b * 0.35
        rim_in = rf - 2.2 * m
        cep = Part.makeCylinder(rim_in, (b - t) / 2, V(0, 0, z0)).cut(Part.makeCylinder(hub_d / 2, b, V(0, 0, z0 - 1)))
        cep2 = cep.copy()
        cep2.translate(V(0, 0, (b + t) / 2))
        g = g.cut(cep).cut(cep2)
        rm = (rim_in + hub_d / 2) / 2
        rh = (rim_in - hub_d / 2) * 0.3
        for i in range(6):
            th = 2 * math.pi * i / 6 + math.pi / 6
            g = g.cut(Part.makeCylinder(rh, b + 2, V(rm * math.cos(th), rm * math.sin(th), z0 - 1)))
    g = g.fuse(Part.makeCylinder(hub_d / 2, hub_l, V(0, 0, z0 + b / 2 - hub_l / 2)))
    g = g.cut(Part.makeCylinder(bore / 2, max(b, hub_l) + 2, V(0, 0, z0 + b / 2 - max(b, hub_l) / 2 - 1)))
    # kama yuvası
    g = g.cut(Part.makeBox(bore / 2 + 4.0 - bore / 2 + bore * 0.1, 12, max(b, hub_l) + 4, V(bore / 2 - 1, -6, z0 + b / 2 - max(b, hub_l) / 2 - 2)))
    return g.removeSplitter()


def mil(kesitler, x):
    """kesitler: [(çap, z0, z1)] -> eksen boyunca kademeli mil."""
    s = None
    for d, a, b in kesitler:
        c = Part.makeCylinder(d / 2, b - a, V(x, 0, a))
        s = c if s is None else s.fuse(c)
    return s.removeSplitter()


def kapak_kece(x, D, d_mil, sgn):
    """Yan kapak + keçe (sgn: -1 -> -Z tarafı)."""
    t = 8.0
    z0 = -BOSS_Z - t if sgn < 0 else BOSS_Z
    r = D / 2 + 12
    k = Part.makeCylinder(r, t, V(x, 0, z0)).fuse(Part.makeCylinder(D / 2 - 0.2, 6, V(x, 0, z0 + t if sgn < 0 else z0 - 6)))
    k = k.cut(Part.makeCylinder(d_mil / 2 + 9, t + 20, V(x, 0, z0 - 10)))
    for i in range(4):
        th = math.radians(45 + 90 * i)
        rr = D / 2 + 7
        k = k.cut(Part.makeCylinder(4.5, t + 2, V(x + rr * math.cos(th), rr * math.sin(th), z0 - 1)))
    kece = Part.makeCylinder(d_mil / 2 + 9, 8, V(x, 0, z0)).cut(Part.makeCylinder(d_mil / 2, 10, V(x, 0, z0 - 1)))
    return k.removeSplitter(), kece


def build():
    m = O.Montaj('reduktor-iki', 'İki kademe düz dişli redüktör · i = 12,5')
    g = govde_kaba()
    ust, alt = ust_alt(g)
    m.ekle('ust-govde', 1, 'Üst gövde', 'EN-GJL-250', 'dokum_boya', ust, (0, 240, 0))
    m.ekle('alt-govde', 2, 'Alt gövde', 'EN-GJL-250', 'dokum_boya', alt, (0, 0, 0))
    kapak = Part.makeBox(140, 6, 80, V(45, TOP_Y + 2, -40))
    kapak = kapak.makeFillet(6, [e for e in kapak.Edges if abs(e.Vertexes[0].Point.y - e.Vertexes[1].Point.y) > 1])
    conta = Part.makeBox(140, 2, 80, V(45, TOP_Y, -40)).cut(Part.makeBox(120, 4, 60, V(55, TOP_Y - 1, -30)))
    for x in (62, 168):
        for z in (-25, 25):
            kapak = kapak.cut(Part.makeCylinder(3.3, 10, V(x, TOP_Y, z), V(0, 1, 0)))
            conta = conta.cut(Part.makeCylinder(3.3, 10, V(x, TOP_Y - 2, z), V(0, 1, 0)))
    m.ekle('muayene-kapagi', 3, 'Muayene kapağı ve conta', 'S235 / NBR', 'aluminyum_koyu', kapak.removeSplitter(), (0, 345, 0))
    m.ekle('conta', 3, 'Muayene kapağı ve conta', 'S235 / NBR', 'kaucuk', conta.removeSplitter(), (0, 300, 0), adet=0)

    rot17 = 0.0
    rot68 = O.mesh_rot_pair(0.0, rot17, Z1, Z2)
    rot16 = 0.0
    rot50 = O.mesh_rot_pair(0.0, rot16, Z3, Z4)

    # 4 giriş mili + pinyon z17
    gm = mil([(24, -132, -BOSS_Z), (30, -BOSS_Z, -CAV_Z), (34, -CAV_Z, ZK1[0] - 1.5), (30, ZK1[1] + 1.5, CAV_Z), (30, CAV_Z, CAV_Z + 18)], X_IN)
    p17 = O.gear_solid(M1, Z1, B1 + 3, z0=ZK1[0] - 1.5, rot=rot17)
    p17.translate(V(X_IN, 0, 0))
    gm = gm.fuse(p17).cut(O.key(8, 7, 40, V(X_IN + 12 - 4, 0, -126))).removeSplitter()
    m.ekle('giris-mili', 4, 'Giriş mili, pinyon z17', '16MnCr5', 'celik_islenmis', gm, (0, 110, -40))
    # 5 1. kademe çarkı z68 (ara mil üzerinde)
    c68 = cark(M1, Z2, B1, 45, ZK1[0], rot68, 70, 32)
    c68.translate(V(X_MID, 0, 0))
    m.ekle('cark-68', 5, '1. kademe çarkı z68', '16MnCr5', 'celik', c68, (0, 110, -75))
    # 6 ara mil + pinyon z16
    am = mil([(40, -CAV_Z - 18, -CAV_Z), (45, -CAV_Z, ZK2[0] - 1.5), (40, ZK2[1] + 1.5, CAV_Z), (40, CAV_Z, CAV_Z + 18)], X_MID)
    p16 = O.gear_solid(M2, Z3, B2 + 3, z0=ZK2[0] - 1.5, rot=rot16)
    p16.translate(V(X_MID, 0, 0))
    am = am.fuse(p16).removeSplitter()
    m.ekle('ara-mil', 6, 'Ara mil, pinyon z16', '16MnCr5', 'celik_islenmis', am, (0, 110, 25))
    # 7 2. kademe çarkı z50 (çıkış mili üzerinde)
    c50 = cark(M2, Z4, B2, 55, ZK2[0], rot50, 80, 40)
    c50.translate(V(X_OUT, 0, 0))
    m.ekle('cark-50', 7, '2. kademe çarkı z50', '42CrMo4', 'celik', c50, (0, 110, -30))
    # 8 çıkış mili
    cm = mil([(40, -CAV_Z - 20, -CAV_Z), (50, -CAV_Z, ZK2[0] - 2), (55, ZK2[0] - 2, ZK2[1] + 3), (50, ZK2[1] + 3, CAV_Z),
              (40, CAV_Z, BOSS_Z), (38, BOSS_Z, BOSS_Z + 80)], X_OUT)
    cm = cm.cut(O.key(10, 8, 63, V(X_OUT + 19 - 5, 0, BOSS_Z + 10))).removeSplitter()
    m.ekle('cikis-mili', 8, 'Çıkış mili', '42CrMo4', 'celik_islenmis', cm, (0, 110, 60))
    # 9-11 rulmanlar
    for k, x, no, ad, dz in (('in', X_IN, 9, 'Rulman 6206', 60), ('mid', X_MID, 10, 'Rulman 6208 (ara mil)', 70)):
        d, D, B = BRG[k]
        for sgn in (-1, 1):
            z0 = CAV_Z if sgn > 0 else -CAV_Z - B
            if k == 'in' and sgn < 0:
                z0 = -BOSS_Z + 2
            r = O.bearing(d, D, B, z0)
            r.translate(V(x, 0, 0))
            m.ekle('rulman-%s-%s' % (k, 'a' if sgn < 0 else 'b'), no, ad, '100Cr6', 'krom', r, (0, 110, sgn * dz - (40 if k == 'in' else 0)))
    d, D, T = BRG['out']
    for sgn in (-1, 1):
        z0 = CAV_Z if sgn > 0 else -CAV_Z - T
        if sgn > 0:
            z0 = BOSS_Z - T - 2
        r = O.taper_bearing(d, D, T, z0)
        if sgn < 0:
            r.rotate(V(0, 0, z0 + T / 2), V(1, 0, 0), 180)
        r.translate(V(X_OUT, 0, 0))
        m.ekle('rulman-out-%s' % ('a' if sgn < 0 else 'b'), 11, 'Konik makaralı rulman 30208', '100Cr6', 'krom', r, (0, 110, sgn * 70 + 60))
    # 12 keçe ve yan kapak
    for x, k, dm, sgn, ek in ((X_IN, 'in', 24, -1, (0, 110, -160)), (X_OUT, 'out', 38, 1, (0, 110, 170))):
        kp, kc = kapak_kece(x, BRG[k][1], dm, sgn)
        m.ekle('yan-kapak-%s' % k, 12, 'Keçe ve yan kapak', 'FKM / S235', 'aluminyum_koyu', kp, ek)
        m.ekle('kece-%s' % k, 12, 'Keçe ve yan kapak', 'FKM / S235', 'kaucuk', kc, (ek[0], ek[1], ek[2] * 0.85), adet=0)
    # bağlantı elemanları (numarasız, parça listesine girmez)
    i = 0
    for x in (-58, 60, 150, 288):
        for z in (-OUT_Z - 6, OUT_Z + 6):
            i += 1
            m.ekle('civata-%d' % i, 0, 'Altıgen cıvata M12×45', '8.8', 'siyah_oksit',
                   O.hex_bolt(12, 45, V(x, 10, z), V(0, -1, 0)), (0, 285, 0), bom=False)
    for x in (62, 168):
        for z in (-25, 25):
            i += 1
            m.ekle('civata-%d' % i, 0, 'Altıgen cıvata M6×16', '8.8', 'siyah_oksit',
                   O.hex_bolt(6, 16, V(x, TOP_Y + 8, z), V(0, -1, 0)), (0, 390, 0), bom=False)
    return m


def resim(m):
    asm = m.birlesik()
    s = O.Sayfa('İki kademe redüktör · i = 12,5', 'Montaj resmi · ön görünüş, bölüm düzlemi kesiti, patlatılmış görünüş ve parça listesi',
                'PSA-RED-02', '1:3 · 1:6', 'bkz. parça listesi')
    k = 1 / 3
    bb = asm.BoundBox
    # 1) ön görünüş: +Z'den bakış (miller ekrana dik), dış hatlar
    fv, _ = O.project(asm, V(0, 0, -1), V(0, 1, 0), hidden=False)
    T = s.gorunus(fv, [], 105, 78, k, ad='ÖN GÖRÜNÜŞ  (1:3)')
    for x in (X_IN, X_MID, X_OUT):
        s.eksen(T(x, -30), T(x, 30))
    s.eksen(T(bb.XMin - 5, 0), T(bb.XMax + 5, 0))
    yb = T(0, bb.YMin)[1]
    s.olcu(T(X_IN, 0), T(X_MID, 0), 'a₁ = %g' % A1, yb + 8)
    s.olcu(T(X_MID, 0), T(X_OUT, 0), 'a₂ = %g' % A2, yb + 8)
    s.olcu(T(bb.XMin, bb.YMin), T(bb.XMax, bb.YMin), '%g' % round(bb.XLength), yb + 16)
    s.olcu(T(bb.XMax, bb.YMax), T(bb.XMax, bb.YMin), '%g' % round(bb.YLength), T(bb.XMax, 0)[0] + 8, yon='x')
    s.olcu(T(bb.XMin, 0), T(bb.XMin, bb.YMin), '%g' % round(-bb.YMin), T(bb.XMin, 0)[0] - 7, yon='x')

    # 2) bölüm düzlemi kesiti: üst gövde, kapak ve cıvatalar çıkarılmış, yukarıdan bakış (ekran y = -Z)
    kutu = Part.makeBox(1000, 500, 1000, V(-500, -500, -500))
    alt = Part.makeCompound([p['shape'].common(kutu) for p in m.parcalar
                             if p['id'] not in ('ust-govde', 'muayene-kapagi', 'conta') and not p['id'].startswith('civata')])
    tv, _ = O.project(alt, V(0, -1, 0), V(0, 0, -1), hidden=False)
    T2 = s.gorunus(tv, [], 105, 200, k, ad='KESİT A–A · bölüm düzlemi  (1:3)')
    for x in (X_IN, X_MID, X_OUT):
        s.eksen(T2(x, 140), T2(x, -160))
    xr = T2(bb.XMax, 0)[0]
    s.olcu(T2(X_OUT, -BOSS_Z), T2(X_OUT, -(BOSS_Z + 80)), '80', xr + 6, yon='x')
    s.olcu(T2(X_IN, 132), T2(X_IN, BOSS_Z), '%g' % (132 - BOSS_Z), T2(bb.XMin, 0)[0] - 7, yon='x')
    s.yazi('Çıkış Ø38 k6 × 80 · giriş Ø24 j6 × 60', 105, T2(0, -160)[1] + 9, 2.6, 'middle', 'dt')

    O.patlatilmis_gorunus(s, m, 1.0, 305, 92, 0.165, V(-1, -1, -1), V(0, 1, 0), ad='PATLATILMIŞ GÖRÜNÜŞ  (1:6)',
                          balon_ust=24, balon_alt=152, x_aralik=(212, 400))
    rows = [(r['no'], r['ad'], r['malzeme'], r['adet']) for r in m.bom()]
    y = s.tablo(238, 168, rows, ['No', 'Parça', 'Malzeme', 'Adet'], [9, 82, 34, 10])
    s.yazi('i = (68/17) · (50/16) = %s · 1. kademe m = 2, 2. kademe m = 3, α = 20°' % O.tr(ORAN, 2), 238, y + 5, 2.6)
    s.yazi('Bağlantı elemanları (M12 × 8, M6 × 4) listede yoktur · genel toleranslar ISO 2768-mK', 238, y + 9.5, 2.6)
    svg = os.path.join(OUT, 'reduktor-iki-teknik-resim.svg')
    s.kaydet(svg)
    return svg

def main():
    m = build()
    ciftler = [('giris-mili', 'cark-68'), ('ara-mil', 'cark-50'), ('cark-68', 'cikis-mili'), ('cark-50', 'giris-mili'),
               ('ara-mil', 'cark-68'), ('cikis-mili', 'cark-50'), ('alt-govde', 'cark-50'), ('alt-govde', 'cark-68'),
               ('ust-govde', 'cark-50'), ('alt-govde', 'giris-mili'), ('alt-govde', 'ara-mil'), ('alt-govde', 'cikis-mili')]
    gir = m.denetle(ciftler, tol=1.0)
    for a, b_, v in gir:
        sa = [p['shape'] for p in m.parcalar if p['id'] == a][0]
        sb = [p['shape'] for p in m.parcalar if p['id'] == b_][0]
        print('  girişim', a, b_, round(v, 1), sa.common(sb).BoundBox)
    yog = {'dokum_boya': 7.2, 'celik': 7.85, 'celik_islenmis': 7.85, 'krom': 7.81, 'kaucuk': 1.3, 'siyah_oksit': 7.85, 'aluminyum_koyu': 7.85}
    kutle = sum(p['shape'].Volume / 1000.0 * yog[p['mat']] for p in m.parcalar) / 1000.0
    bb = m.birlesik().BoundBox
    print('oran i = %.4f | a1 = %g | a2 = %g' % (ORAN, A1, A2))
    print('girişim:', 'yok' if not gir else len(gir))
    print('dış ölçü: %.0f × %.0f × %.0f mm' % (bb.XLength, bb.YLength, bb.ZLength))
    print('kütle (hesap): %.1f kg' % kutle)
    print('parça listesi kalemi:', len(m.bom()))
    tris = O.write_glb(m, os.path.join(OUT, 'reduktor-iki.glb'), tol=0.25)
    print('GLB üçgen:', tris)
    O.write_step(m, os.path.join(OUT, 'reduktor-iki.step'))
    O.kayit_json(m, os.path.join(OUT, 'reduktor-iki.json'), dict(oran=round(ORAN, 4), kutle_kg=round(kutle, 1),
                                                                 dis_olcu_mm=[round(bb.XLength), round(bb.YLength), round(bb.ZLength)],
                                                                 girisim=gir))
    print('resim:', resim(m))


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    raise
