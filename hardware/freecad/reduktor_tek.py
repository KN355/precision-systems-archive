"""Tek kademe hassas planet redüktör, i = 5 (freecadcmd reduktor_tek.py).

Ölçüler (site veri sayfası, src/demos/Vis03.tsx ile aynı):
  □90 flanş · gövde 118 · Ø70 h7 pilot · Ø22 k6 × 36 çıkış mili · Ø14 giriş · 4 × M8 (Ø9) Ø100 bölüm dairesi
Dişli: m = 1, güneş z18, gezegen z27 (3 adet), halka z72 -> i = 1 + 72/18 = 5
Eksen Z; z = 0 arka (giriş) yüz, çıkış +Z yönünde.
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

OUT = os.path.join(HERE, 'cikti', 'reduktor-tek')
os.makedirs(OUT, exist_ok=True)

M, ZS, ZP, ZR, B = 1.0, 18, 27, 72, 18.0
A = M * (ZS + ZP) / 2          # merkez mesafesi 22,5
OD = 86.0                      # gövde dış çapı
FL, FL_T, FL_R = 90.0, 12.0, 8.0
L_GOVDE = 118.0                # arka yüz -> flanş ön yüzü
PILOT_D, PILOT_H = 70.0, 4.0
CIKIS_D, CIKIS_L = 22.0, 36.0
GIRIS_D, GIRIS_L = 14.0, 30.0
PCD, DELIK = 100.0, 9.0
Z_GEAR = 21.0                  # dişli bloğu başlangıcı
R_CIVATA = 39.5

assert abs(ZR - (ZS + 2 * ZP)) < 1e-9, 'halka = güneş + 2·gezegen olmalı'
assert (ZS + ZR) % 3 == 0, 'eşit aralıklı 3 gezegen için montaj koşulu'
ORAN = 1 + ZR / ZS


def arka_kapak():
    s = Part.makeCylinder(OD / 2, 16, V(0, 0, 0))
    s = s.makeChamfer(1.0, [x for x in s.Edges if isinstance(x.Curve, Part.Circle) and abs(x.Curve.Center.z) < 0.01])
    s = s.cut(Part.makeCylinder(12, 5.2, V(0, 0, -0.1)))          # keçe yuvası Ø24
    s = s.cut(Part.makeCylinder(17.5, 11.2, V(0, 0, 5)))          # rulman yuvası Ø35
    s = s.cut(Part.makeCylinder(9, 20, V(0, 0, -1)))              # mil geçişi Ø18
    for i in range(6):
        th = math.radians(30 + 60 * i)
        c = V(R_CIVATA * math.cos(th), R_CIVATA * math.sin(th), -1)
        s = s.cut(Part.makeCylinder(1.7, 20, c))
        s = s.cut(Part.makeCylinder(3.0, 4.5, c))                 # havşa (baş yuvası) Ø6
    return s.removeSplitter()


def halka_govde(rot):
    s = O.ring_gear(M, ZR, 46.0, OD, z0=16.0, rot=rot)
    for i in range(6):
        th = math.radians(30 + 60 * i)
        s = s.cut(Part.makeCylinder(1.7, 50, V(R_CIVATA * math.cos(th), R_CIVATA * math.sin(th), 14)))
    return s.removeSplitter()


def cikis_govde():
    s = Part.makeCylinder(OD / 2, 106 - 62, V(0, 0, 62))
    fl = O.rounded_box(FL, FL, FL_T, FL_R, V(0, 0, 106))
    s = s.fuse(fl).fuse(Part.makeCylinder(PILOT_D / 2, PILOT_H, V(0, 0, L_GOVDE)))
    s = s.cut(Part.makeCylinder(32, 8.2, V(0, 0, 61.9)))             # taşıyıcı boşluğu
    s = s.cut(Part.makeCylinder(23.5, 12.1, V(0, 0, 70)))          # 6005 yuvası Ø47
    s = s.cut(Part.makeCylinder(20, 18.2, V(0, 0, 81.9)))          # ara boşluk Ø40
    s = s.cut(Part.makeCylinder(23.5, 12.1, V(0, 0, 100)))         # 6005 yuvası Ø47
    s = s.cut(Part.makeCylinder(16, 3.2, V(0, 0, 111.9)))          # ara Ø32
    s = s.cut(Part.makeCylinder(20, 7.2, V(0, 0, 115)))            # keçe yuvası Ø40
    for i in range(4):
        th = math.radians(45 + 90 * i)
        s = s.cut(Part.makeCylinder(DELIK / 2, 20, V(PCD / 2 * math.cos(th), PCD / 2 * math.sin(th), 100)))
    for i in range(6):
        th = math.radians(30 + 60 * i)
        s = s.cut(Part.makeCylinder(1.25, 14, V(R_CIVATA * math.cos(th), R_CIVATA * math.sin(th), 61.9)))
    return s.removeSplitter()


def giris_mili(rot):
    s = Part.makeCylinder(GIRIS_D / 2, GIRIS_L, V(0, 0, -GIRIS_L))
    s = s.fuse(Part.makeCylinder(7.5, 16, V(0, 0, 0)))
    s = s.fuse(Part.makeCylinder(8.5, 3, V(0, 0, 16)))
    s = s.fuse(Part.makeCylinder(7, 2.2, V(0, 0, 18.9)))
    s = s.fuse(O.gear_solid(M, ZS, B, z0=Z_GEAR, rot=rot))
    s = s.cut(O.key(5, 5, 20, V(4.0, 0, -26)))                     # kama yuvası 5×5
    e = [x for x in s.Edges if isinstance(x.Curve, Part.Circle) and abs(x.Curve.Radius - GIRIS_D / 2) < 0.01
         and abs(x.Curve.Center.z + GIRIS_L) < 0.01]
    return s.makeChamfer(0.8, e).removeSplitter()


def tasiyici_mil():
    s = Part.makeCylinder(29, 8, V(0, 0, 41))
    s = s.fuse(Part.makeCylinder(15, 70 - 49, V(0, 0, 49)))
    s = s.fuse(Part.makeCylinder(12.5, 122 - 70, V(0, 0, 70)))
    s = s.fuse(Part.makeCylinder(CIKIS_D / 2, CIKIS_L, V(0, 0, 122)))
    for k in range(3):
        th = 2 * math.pi * k / 3
        s = s.cut(Part.makeCylinder(4, 10, V(A * math.cos(th), A * math.sin(th), 40)))
    s = s.cut(O.key(6, 6, 28, V(7.5, 0, 126)))                     # kama yuvası 6×6
    e = [x for x in s.Edges if isinstance(x.Curve, Part.Circle) and abs(x.Curve.Radius - CIKIS_D / 2) < 0.01
         and abs(x.Curve.Center.z - (122 + CIKIS_L)) < 0.01]
    return s.makeChamfer(1.0, e).removeSplitter()


def kece(d, D, b, z0):
    s = Part.makeCylinder(D / 2, b, V(0, 0, z0)).cut(Part.makeCylinder(D / 2 - 1.2, b - 1.2, V(0, 0, z0 + 1.2)))
    s = s.fuse(Part.makeCone(D / 2 - 1.2, d / 2, b - 1.2, V(0, 0, z0 + 1.2)).cut(
        Part.makeCone(D / 2 - 2.4, d / 2 + 0.6, b - 1.2, V(0, 0, z0 + 1.2))))
    return s.cut(Part.makeCylinder(d / 2, b + 2, V(0, 0, z0 - 1))).removeSplitter()


def build():
    m = O.Montaj('reduktor-tek', 'Tek kademe planet redüktör · i = 5')
    rot_s = 0.0
    rots_p = [O.mesh_rot_planet(2 * math.pi * k / 3, rot_s, ZS, ZP) for k in range(3)]
    rot_r = O.mesh_rot_ring(0.0, rots_p[0], ZP, ZR)

    m.ekle('cikis-govde', 1, 'Çıkış gövdesi, □90 flanş, Ø70 h7 pilot', 'EN AW-6082 T6', 'aluminyum', cikis_govde(), (0, 0, 0))
    m.ekle('halka-govde', 2, 'Halka dişli gövdesi z72', '42CrMo4 V', 'celik', halka_govde(rot_r), (0, 0, -110))
    m.ekle('arka-kapak', 3, 'Arka kapak', 'EN AW-6082 T6', 'aluminyum', arka_kapak(), (0, 0, -170))
    m.ekle('giris-mili', 4, 'Giriş mili Ø14, güneş dişli z18', '18CrNiMo7-6', 'celik_islenmis', giris_mili(rot_s), (0, 0, -245))
    for k in range(3):
        th = 2 * math.pi * k / 3
        c = V(A * math.cos(th), A * math.sin(th), 0)
        g = O.gear_solid(M, ZP, B, bore=8.0, z0=Z_GEAR, rot=0.0)
        g.rotate(V(0, 0, 0), V(0, 0, 1), math.degrees(rots_p[k]))
        g.translate(c)
        r = V(math.cos(th), math.sin(th), 0) * 38
        m.ekle('gezegen-%d' % (k + 1), 5, 'Gezegen dişli z27', '18CrNiMo7-6', 'celik_islenmis', g, (r.x, r.y, -110), adet=1)
        pim = Part.makeCylinder(4, 29, V(c.x, c.y, 20))
        r2 = V(math.cos(th), math.sin(th), 0) * 14
        m.ekle('pim-%d' % (k + 1), 6, 'Gezegen pimi Ø8 m6', '100Cr6', 'krom', pim, (r2.x, r2.y, -62))
    m.ekle('tasiyici', 7, 'Taşıyıcı ve çıkış mili Ø22 k6', '42CrMo4 V', 'celik_islenmis', tasiyici_mil(), (0, 0, -62))
    m.ekle('rulman-giris', 8, 'Rulman 6202 (15×35×11)', '100Cr6', 'krom', O.bearing(15, 35, 11, 5), (0, 0, -205))
    m.ekle('rulman-cikis-1', 9, 'Rulman 6005 (25×47×12)', '100Cr6', 'krom', O.bearing(25, 47, 12, 70), (0, 0, -40))
    m.ekle('rulman-cikis-2', 9, 'Rulman 6005 (25×47×12)', '100Cr6', 'krom', O.bearing(25, 47, 12, 100), (0, 0, -18))
    m.ekle('kece-giris', 10, 'Keçe 15×24×5', 'FKM', 'kaucuk', kece(15, 24, 5, 0), (0, 0, -222))
    m.ekle('kece-cikis', 10, 'Keçe 25×40×7', 'FKM', 'kaucuk', kece(25, 40, 7, 115), (0, 0, 70))
    m.ekle('kama', 11, 'Kama DIN 6885 A 6×6×28', 'C45', 'celik', O.key(6, 6, 28, V(7.5, 0, 126)), (22, 0, 60))
    for i in range(6):
        th = math.radians(30 + 60 * i)
        base = V(R_CIVATA * math.cos(th), R_CIVATA * math.sin(th), 3.5)
        sc = O.socket_screw(3, 70, base, V(0, 0, 1))
        m.ekle('civata-%d' % (i + 1), 12, 'İmbus cıvata ISO 4762 M3×70', '12.9', 'siyah_oksit', sc, (0, 0, -300))
    return m


def resim(m):
    asm = m.birlesik()
    # 1) yarım kesit: y >= 0 yarısı kalır, -Y yönünden bakılır (eksen yatay, çıkış sağda)
    kes = Part.makeBox(400, 200, 400, V(-200, 0, -200))
    yarim = Part.makeCompound([p['shape'].common(kes) for p in m.parcalar if p['shape'].common(kes).Volume > 1e-3])
    fv, fh = O.project(yarim, V(0, 1, 0), V(-1, 0, 0), hidden=False)
    # 2) çıkış tarafı görünüşü (+Z'den -Z'ye bakış)
    ev, eh = O.project(asm, V(0, 0, -1), V(0, 1, 0), hidden=False)
    s = O.Sayfa('Tek kademe planet redüktör · i = 5', 'Montaj resmi · yarım kesit, çıkış görünüşü, patlatılmış görünüş ve parça listesi',
                'PSA-RED-01', '1:1 · 1:2,5', 'bkz. parça listesi')
    k1 = 1.0
    T = s.gorunus(fv, [], 120, 82, k1, ad='KESİT A–A  (1:1)', merkez=(60, 0))
    # model -> kesit görünüşü: ekran x = model Z, ekran y = -model X (up = -X)
    def P(z, x):
        return T(z, -x)
    s.eksen(P(-38, 0), P(165, 0))
    yy = 82 + 47 + 8
    s.olcu(P(0, -OD / 2), P(L_GOVDE, -FL / 2), '%g' % L_GOVDE, yy + 6)
    s.olcu(P(L_GOVDE + PILOT_H, -CIKIS_D / 2), P(L_GOVDE + PILOT_H + CIKIS_L, -CIKIS_D / 2), '%g' % CIKIS_L, yy - 2)
    s.olcu(P(-GIRIS_L, -GIRIS_D / 2), P(0, -GIRIS_D / 2), '%g' % GIRIS_L, yy - 2)
    s.olcu(P(L_GOVDE + PILOT_H + CIKIS_L, CIKIS_D / 2), P(L_GOVDE + PILOT_H + CIKIS_L, -CIKIS_D / 2), 'Ø%g k6' % CIKIS_D,
           P(L_GOVDE + PILOT_H + CIKIS_L, 0)[0] + 12, yon='x')
    s.olcu(P(L_GOVDE + PILOT_H, PILOT_D / 2), P(L_GOVDE + PILOT_H, -PILOT_D / 2), 'Ø%g h7' % PILOT_D,
           P(L_GOVDE + PILOT_H, 0)[0] + 6, yon='x')
    s.olcu(P(-GIRIS_L, GIRIS_D / 2), P(-GIRIS_L, -GIRIS_D / 2), 'Ø%g' % GIRIS_D, P(-GIRIS_L, 0)[0] - 6, yon='x')
    s.olcu(P(0, OD / 2), P(0, -OD / 2), 'Ø%g' % OD, P(0, 0)[0] - 14, yon='x')

    T2 = s.gorunus(ev, [], 330, 82, k1, ad='GÖRÜNÜŞ B  (1:1)', merkez=(0, 0))
    s.eksen(T2(-55, 0), T2(55, 0))
    s.eksen(T2(0, -55), T2(0, 55))
    cx2, cy2 = T2(0, 0)
    s.el.append('<circle class="e" fill="none" cx="%.2f" cy="%.2f" r="%.2f"/>' % (cx2, cy2, PCD / 2 * k1))
    s.olcu(T2(-FL / 2, -FL / 2), T2(FL / 2, -FL / 2), '□%g' % FL, T2(0, -FL / 2)[1] + 9)
    s.olcu(T2(-FL / 2, FL / 2), T2(-FL / 2, -FL / 2), '□%g' % FL, T2(-FL / 2, 0)[0] - 8, yon='x')
    s.yazi('4 × Ø%g eşit aralıklı, Ø%g bölüm dairesi (M8)' % (DELIK, PCD), cx2, T2(0, -FL / 2)[1] + 16, 2.8, 'middle', 'dt')

    O.patlatilmis_gorunus(s, m, 0.62, 122, 205, 0.40, V(-1, 1, -1), V(0, 0, 1), eksen_rot=(V(0, 1, 0), 90),
                          ad='PATLATILMIŞ GÖRÜNÜŞ  (1:2,5)', balon_ust=163, balon_alt=243, x_aralik=(28, 216))
    rows = [(r['no'], r['ad'], r['malzeme'], r['adet']) for r in m.bom()]
    s.tablo(238, 150, rows, ['No', 'Parça', 'Malzeme', 'Adet'], [9, 82, 34, 10])
    s.yazi('Dişli: m = %g mm, α = 20°; güneş z%d, gezegen z%d × 3, halka z%d → i = 1 + %d/%d = %g' % (M, ZS, ZP, ZR, ZR, ZS, ORAN),
           238, 150 + 5 * (len(rows) + 1) + 6, 2.6)
    s.yazi('Merkez mesafesi a = m·(z_s + z_g)/2 = %s mm · genel toleranslar ISO 2768-mK' % O.tr(A), 238, 150 + 5 * (len(rows) + 1) + 10.5, 2.6)
    svg = os.path.join(OUT, 'reduktor-tek-teknik-resim.svg')
    s.kaydet(svg)
    return svg


def main():
    m = build()
    # doğrulama: dişliler ve parçalar arası girişim
    ciftler = [('giris-mili', 'gezegen-%d' % k) for k in (1, 2, 3)] + [('halka-govde', 'gezegen-%d' % k) for k in (1, 2, 3)] + \
              [('gezegen-%d' % k, 'tasiyici') for k in (1, 2, 3)] + [('halka-govde', 'tasiyici'), ('cikis-govde', 'tasiyici'),
                                                                   ('arka-kapak', 'giris-mili'), ('halka-govde', 'giris-mili')]
    gir = m.denetle(ciftler, tol=0.5)
    for a, b_, v in gir:
        sa = [p['shape'] for p in m.parcalar if p['id'] == a][0]
        sb = [p['shape'] for p in m.parcalar if p['id'] == b_][0]
        print('  girişim kutusu', a, b_, sa.common(sb).BoundBox)
    kutle = 0.0
    yog = {'aluminyum': 2.70, 'celik': 7.85, 'celik_islenmis': 7.85, 'krom': 7.81, 'kaucuk': 1.9, 'siyah_oksit': 7.85}
    for p in m.parcalar:
        kutle += p['shape'].Volume / 1000.0 * yog[p['mat']]
    bb = m.birlesik().BoundBox
    print('oran i =', ORAN, '| merkez mesafesi =', A, 'mm')
    print('girişim (>0,5 mm³):', gir or 'yok')
    print('toplam uzunluk (giriş mili ucu -> çıkış mili ucu): %.1f mm' % bb.ZLength)
    print('flanş: %.1f × %.1f mm' % (bb.XLength, bb.YLength))
    print('kütle (hesap): %.2f kg' % (kutle / 1000.0))
    tris = O.write_glb(m, os.path.join(OUT, 'reduktor-tek.glb'), tol=0.12)
    print('GLB üçgen:', tris)
    O.write_step(m, os.path.join(OUT, 'reduktor-tek.step'))
    O.kayit_json(m, os.path.join(OUT, 'reduktor-tek.json'), dict(oran=ORAN, kutle_kg=round(kutle / 1000.0, 2),
                                                                 uzunluk_mm=round(bb.ZLength, 1), girisim=gir))
    print('resim:', resim(m))


try:
    main()
except Exception:
    import traceback
    traceback.print_exc()
    raise
