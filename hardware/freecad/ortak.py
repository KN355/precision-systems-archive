"""FreeCAD modelleri için ortak yardımcılar (freecadcmd ile çalışır).

- Evolvent dişli profili (dış ve iç dişli), rulman, cıvata, kama
- Parça kaydı: ad, BOM numarası, malzeme, renk, patlatma vektörü
- GLB yazıcı (glTF 2.0, PBR malzeme, düğüm adları, patlatma bilgisi extras içinde)
- STEP dışa aktarımı
- Teknik resim: gizli çizgi kaldırmalı (HLR) izdüşümlerden A3 SVG + PDF
"""
import json
import math
import os
import struct

import FreeCAD as App
import Part
import TechDraw
from FreeCAD import Vector as V

# ----------------------------------------------------------------------------- malzemeler (PBR)
MAT = {
    'aluminyum': dict(color=(0.74, 0.75, 0.77), metallic=1.0, roughness=0.38),
    'aluminyum_koyu': dict(color=(0.06, 0.062, 0.068), metallic=0.85, roughness=0.4),
    'celik': dict(color=(0.56, 0.57, 0.59), metallic=1.0, roughness=0.32),
    'celik_islenmis': dict(color=(0.66, 0.67, 0.69), metallic=1.0, roughness=0.22),
    'krom': dict(color=(0.85, 0.86, 0.88), metallic=1.0, roughness=0.12),
    'siyah_oksit': dict(color=(0.08, 0.08, 0.09), metallic=0.7, roughness=0.45),
    'kaucuk': dict(color=(0.04, 0.04, 0.045), metallic=0.0, roughness=0.85),
    'dokum_boya': dict(color=(0.055, 0.065, 0.075), metallic=0.35, roughness=0.55),
    'pirinc': dict(color=(0.78, 0.62, 0.32), metallic=1.0, roughness=0.3),
    'plastik_koyu': dict(color=(0.022, 0.022, 0.024), metallic=0.0, roughness=0.5),
    'plastik_acik': dict(color=(0.42, 0.42, 0.41), metallic=0.0, roughness=0.45),
    'pcb': dict(color=(0.05, 0.05, 0.05), metallic=0.1, roughness=0.6),
}


# ----------------------------------------------------------------------------- dişli
def inv(a):
    return math.tan(a) - a


def gear_points(m, z, alpha_deg=20.0, add=1.0, ded=1.25, n_flank=7):
    """Dış dişli profilinin kapalı nokta listesi (mm). Diş 0 açısında ortalanır."""
    a = math.radians(alpha_deg)
    r = m * z / 2.0
    rb = r * math.cos(a)
    ra = r + add * m
    rf = r - ded * m
    psi = math.pi / (2 * z)  # yarım diş açısı (hatve dairesinde)

    def half(rr):
        if rr <= rb:
            return psi + inv(a)
        return psi + inv(a) - inv(math.acos(rb / rr))

    r0 = max(rf, rb)
    radii = [r0 + (ra - r0) * (i / n_flank) ** 0.8 for i in range(n_flank + 1)]
    pts = []
    pitch = 2 * math.pi / z
    for k in range(z):
        c = k * pitch
        # kök dairesinden (rf < rb ise) radyal çizgi
        right = []
        if rf < rb:
            right.append((rf, c - half(rb)))
        right += [(rr, c - half(rr)) for rr in radii]
        tip_a, tip_b = c - half(ra), c + half(ra)
        tip = [(ra, tip_a + (tip_b - tip_a) * t / 3) for t in (1, 2)]
        left = [(rr, c + half(rr)) for rr in reversed(radii)]
        if rf < rb:
            left.append((rf, c + half(rb)))
        root_a = c + half(rb if rf < rb else rf)
        root_b = c + pitch - half(rb if rf < rb else rf)
        root = [(rf, root_a + (root_b - root_a) * t / 4) for t in (1, 2, 3)]
        for rr, th in right + tip + left + root:
            pts.append((rr * math.cos(th), rr * math.sin(th)))
    return pts


def gear_solid(m, z, width, bore=0.0, alpha_deg=20.0, add=1.0, ded=1.25, z0=0.0, rot=0.0):
    pts = gear_points(m, z, alpha_deg, add, ded)
    c, s = math.cos(rot), math.sin(rot)
    vs = [V(x * c - y * s, x * s + y * c, z0) for x, y in pts]
    w = Part.makePolygon(vs + [vs[0]])
    f = Part.Face(w)
    sol = f.extrude(V(0, 0, width))
    if bore > 0:
        sol = sol.cut(Part.makeCylinder(bore / 2, width + 2, V(0, 0, z0 - 1)))
    return sol.removeSplitter()


def ring_gear(m, z, width, od, z0=0.0, rot=0.0):
    """İç dişli: dış silindirden diş boşluklarını (iç dişlinin tamamlayıcısı) çıkarır."""
    cutter = gear_solid(m, z, width + 2, add=1.25, ded=1.0, z0=z0 - 1, rot=rot)
    return Part.makeCylinder(od / 2, width, V(0, 0, z0)).cut(cutter).removeSplitter()


def mesh_rot_planet(theta, rot_sun, z_s, z_p):
    """Güneşle kavrayacak gezegen dönüş açısı (gezegen merkezi theta açısında)."""
    f = ((theta - rot_sun) * z_s / (2 * math.pi)) % 1.0
    return theta + math.pi + (f + 0.5) * 2 * math.pi / z_p


def mesh_rot_ring(theta, rot_p, z_p, z_r):
    g = ((theta - rot_p) * z_p / (2 * math.pi)) % 1.0
    return theta - g * 2 * math.pi / z_r


def mesh_rot_pair(theta, rot_a, z_a, z_b):
    """Paralel eksenli iki dış dişli: b dişlisinin a ile kavrayan dönüş açısı (b merkezi a'dan theta yönünde)."""
    return mesh_rot_planet(theta, rot_a, z_a, z_b)


# ----------------------------------------------------------------------------- standart parçalar
def bearing(d, D, B, z0=0.0, axis_pts=None, balls=True):
    """Sabit bilyalı rulman (iç bilezik, dış bilezik, bilyalar). Z ekseninde, z0'dan başlar."""
    t = (D - d) / 2
    ring_t = t * 0.32
    outer = Part.makeCylinder(D / 2, B, V(0, 0, z0)).cut(Part.makeCylinder(D / 2 - ring_t, B + 2, V(0, 0, z0 - 1)))
    inner = Part.makeCylinder(d / 2 + ring_t, B, V(0, 0, z0)).cut(Part.makeCylinder(d / 2, B + 2, V(0, 0, z0 - 1)))
    parts = [outer, inner]
    pm = (d + D) / 4
    if balls:
        rb_ = min(t * 0.3, B * 0.36)
        n = max(7, int(math.pi * 2 * pm / (rb_ * 2.6)))
        for i in range(n):
            th = 2 * math.pi * i / n
            parts.append(Part.makeSphere(rb_, V(pm * math.cos(th), pm * math.sin(th), z0 + B / 2)))
        # kafes (ince halka)
        cage = Part.makeCylinder(pm + rb_ * 0.35, B * 0.3, V(0, 0, z0 + B * 0.35)).cut(
            Part.makeCylinder(pm - rb_ * 0.35, B, V(0, 0, z0)))
        parts.append(cage)
    else:
        mid = Part.makeCylinder(D / 2 - ring_t, B * 0.8, V(0, 0, z0 + B * 0.1)).cut(
            Part.makeCylinder(d / 2 + ring_t, B, V(0, 0, z0)))
        parts.append(mid)
    return Part.makeCompound(parts)


def taper_bearing(d, D, T, z0=0.0):
    """Konik makaralı rulman (sadeleştirilmiş: koni + makaralar)."""
    cone = Part.makeCone(d / 2 + (D - d) * 0.2, d / 2 + (D - d) * 0.28, T, V(0, 0, z0)).cut(
        Part.makeCylinder(d / 2, T + 2, V(0, 0, z0 - 1)))
    cup = Part.makeCylinder(D / 2, T * 0.9, V(0, 0, z0 + T * 0.1)).cut(
        Part.makeCone(D / 2 - (D - d) * 0.22, D / 2 - (D - d) * 0.14, T + 2, V(0, 0, z0 - 1)))
    parts = [cone, cup]
    pm = (d + D) / 4
    rr = (D - d) * 0.1
    n = int(2 * math.pi * pm / (rr * 2.5))
    for i in range(n):
        th = 2 * math.pi * i / n
        c = Part.makeCone(rr * 0.9, rr * 1.1, T * 0.62, V(pm * math.cos(th), pm * math.sin(th), z0 + T * 0.2))
        parts.append(c)
    return Part.makeCompound(parts)


def hex_prism(s, h, base=V(0, 0, 0)):
    """Anahtar ağzı s olan altıgen prizma, +Z yönünde."""
    r = s / math.sqrt(3)
    pts = [V(base.x + r * math.cos(math.radians(30 + 60 * i)), base.y + r * math.sin(math.radians(30 + 60 * i)), base.z)
           for i in range(6)]
    return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, h))


def socket_screw(d, L, base=V(0, 0, 0), direction=V(0, 0, -1)):
    """İmbus başlı cıvata (ISO 4762). Baş base noktasında, gövde direction yönünde uzanır."""
    hd, hk = d * 1.5, d
    head = Part.makeCylinder(hd / 2, hk, V(0, 0, 0))
    head = head.cut(hex_prism(d * 0.75, hk * 0.6, V(0, 0, hk * 0.45)))
    shank = Part.makeCylinder(d / 2, L, V(0, 0, 0), V(0, 0, -1))
    s = head.fuse(shank).removeSplitter()
    return orient(s, base, direction)


def hex_bolt(d, L, base=V(0, 0, 0), direction=V(0, 0, -1)):
    """Altıgen başlı cıvata (ISO 4017)."""
    s_ = {4: 7, 5: 8, 6: 10, 8: 13, 10: 16, 12: 18}[d]
    head = hex_prism(s_, d * 0.7)
    head = head.common(Part.makeCylinder(s_ * 0.98 / 2 * 2 / math.sqrt(3) * 0.93, d, V(0, 0, 0)))
    shank = Part.makeCylinder(d / 2, L, V(0, 0, 0), V(0, 0, -1))
    return orient(head.fuse(shank).removeSplitter(), base, direction)


def orient(shape, base, direction):
    """+Z'de tanımlı şekli (gövde -Z yönünde) direction'a çevirip base'e taşır."""
    d = V(direction).normalize()
    s = shape.copy()
    rot = App.Rotation(V(0, 0, -1), d)
    s.Placement = App.Placement(base, rot)
    return s


def key(b, h, L, base, axis=V(0, 0, 1)):
    """Kama (DIN 6885 A, uçları yuvarlatılmış), eksen boyunca L, genişlik b (Y), yükseklik h (X)."""
    body = Part.makeBox(h, b, L - b, V(0, -b / 2, b / 2))
    e1 = Part.makeCylinder(b / 2, h, V(0, 0, b / 2), V(1, 0, 0))
    e2 = Part.makeCylinder(b / 2, h, V(0, 0, L - b / 2), V(1, 0, 0))
    k = body.fuse([e1, e2]).removeSplitter()
    k.translate(base)
    return k


def rounded_box(lx, ly, lz, r, base=V(0, 0, 0)):
    """Dikey kenarları r yarıçaplı kutu, XY'de ortalı, Z'de base.z'den yukarı."""
    b = Part.makeBox(lx, ly, lz, V(base.x - lx / 2, base.y - ly / 2, base.z))
    if r > 0:
        edges = [e for e in b.Edges if abs(e.Vertexes[0].Point.z - e.Vertexes[1].Point.z) > lz * 0.99]
        b = b.makeFillet(r, edges)
    return b


# ----------------------------------------------------------------------------- parça kaydı
class Montaj:
    def __init__(self, ad, baslik):
        self.ad = ad
        self.baslik = baslik
        self.parcalar = []  # dict(id, no, ad, malzeme, mat, shape, patlat, adet)

    def ekle(self, pid, no, ad, malzeme, mat, shape, patlat=(0, 0, 0), adet=1, bom=True):
        self.parcalar.append(dict(id=pid, no=no, ad=ad, malzeme=malzeme, mat=mat, shape=shape,
                                  patlat=tuple(patlat), adet=adet, bom=bom))

    def bom(self):
        rows = {}
        for p in self.parcalar:
            if not p['bom']:
                continue
            r = rows.setdefault(p['no'], dict(no=p['no'], ad=p['ad'], malzeme=p['malzeme'], adet=0))
            r['adet'] += p['adet']
        return [rows[k] for k in sorted(rows)]

    def birlesik(self, patlat=0.0):
        sh = []
        for p in self.parcalar:
            s = p['shape'].copy()
            if patlat:
                s.translate(V(*p['patlat']) * patlat)
            sh.append(s)
        return Part.makeCompound(sh)

    def denetle(self, ciftler=None, tol=1e-3):
        """Parça çiftlerinin girişim hacmi (mm³). ciftler None ise tüm çiftler (yavaş olabilir)."""
        out = []
        idx = {p['id']: p for p in self.parcalar}
        if ciftler is None:
            ids = [p['id'] for p in self.parcalar]
            ciftler = [(a, b) for i, a in enumerate(ids) for b in ids[i + 1:]]
        for a, b in ciftler:
            sa, sb = idx[a]['shape'], idx[b]['shape']
            if not sa.BoundBox.intersect(sb.BoundBox):
                continue
            v = sa.common(sb).Volume
            if v > tol:
                out.append((a, b, v))
        return out


# ----------------------------------------------------------------------------- GLB yazıcı
def _tess(shape, tol):
    """Yüz yüz üçgenleme: yüz içinde yumuşak, kenarlarda keskin normaller. Z-yukarı mm -> Y-yukarı m."""
    import MeshPart
    P, N, I = [], [], []
    for f in shape.Faces:
        try:
            mm_ = MeshPart.meshFromShape(Shape=f, LinearDeflection=tol, AngularDeflection=0.3, Relative=False)
            pts = [V(p.x, p.y, p.z) for p in mm_.Points]
            tris = [tuple(t.PointIndices) for t in mm_.Facets]
        except Exception:
            continue
        if not tris:
            continue
        base = len(P)
        surf = f.Surface
        planar = isinstance(surf, Part.Plane)
        if planar:
            n0 = f.normalAt(*f.Surface.parameter(pts[0]))
        for p in pts:
            if planar:
                n = n0
            else:
                try:
                    u, v = surf.parameter(p)
                    n = f.normalAt(u, v)
                except Exception:
                    n = V(0, 0, 1)
            P.append((p.x / 1000.0, p.z / 1000.0, -p.y / 1000.0))
            N.append((n.x, n.z, -n.y))
        for t in tris:
            I.append((base + t[0], base + t[1], base + t[2]))
    # yön denetimi: üçgen sargısı normalle uyumlu olsun
    out = []
    for a, b, c in I:
        pa, pb, pc = P[a], P[b], P[c]
        ux, uy, uz = pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2]
        vx, vy, vz = pc[0] - pa[0], pc[1] - pa[1], pc[2] - pa[2]
        cx, cy, cz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        na = N[a]
        if cx * na[0] + cy * na[1] + cz * na[2] < 0:
            out.append((a, c, b))
        else:
            out.append((a, b, c))
    return P, N, out


def write_glb(montaj, path, tol=0.08, scale_explode=1.0):
    """Her parça ayrı düğüm; extras: no, ad, malzeme, patlat (m, Y-yukarı)."""
    bin_ = bytearray()
    views, accessors, meshes, nodes, materials = [], [], [], [], []
    mat_idx = {}

    def add_view(data, target):
        while len(bin_) % 4:
            bin_.append(0)
        off = len(bin_)
        bin_.extend(data)
        views.append(dict(buffer=0, byteOffset=off, byteLength=len(data), target=target))
        return len(views) - 1

    total_tris = 0
    for p in montaj.parcalar:
        P, N, I = _tess(p['shape'], tol)
        if not I:
            continue
        total_tris += len(I)
        if os.environ.get('GLB_RAPOR'):
            print('   ', p['id'], len(I))
        # konumu düğüme taşı (parça merkezini köken yap): patlatma için düğüm çevirisi kullanılır
        cx = sum(q[0] for q in P) / len(P)
        cy = sum(q[1] for q in P) / len(P)
        cz = sum(q[2] for q in P) / len(P)
        P = [(q[0] - cx, q[1] - cy, q[2] - cz) for q in P]
        pos = struct.pack('<%df' % (len(P) * 3), *[c for q in P for c in q])
        nor = struct.pack('<%df' % (len(N) * 3), *[c for q in N for c in q])
        big = len(P) > 65535
        idx = struct.pack('<%d%s' % (len(I) * 3, 'I' if big else 'H'), *[c for t in I for c in t])
        vp = add_view(pos, 34962)
        vn = add_view(nor, 34962)
        vi = add_view(idx, 34963)
        mn = [min(q[i] for q in P) for i in range(3)]
        mx = [max(q[i] for q in P) for i in range(3)]
        accessors.append(dict(bufferView=vp, componentType=5126, count=len(P), type='VEC3', min=mn, max=mx))
        accessors.append(dict(bufferView=vn, componentType=5126, count=len(N), type='VEC3'))
        accessors.append(dict(bufferView=vi, componentType=5125 if big else 5123, count=len(I) * 3, type='SCALAR'))
        k = p['mat']
        if k not in mat_idx:
            m = MAT[k]
            mat_idx[k] = len(materials)
            materials.append(dict(name=k, pbrMetallicRoughness=dict(
                baseColorFactor=list(m['color']) + [1.0], metallicFactor=m['metallic'], roughnessFactor=m['roughness']),
                doubleSided=False))
        meshes.append(dict(name=p['id'], primitives=[dict(attributes=dict(POSITION=len(accessors) - 3, NORMAL=len(accessors) - 2),
                                                          indices=len(accessors) - 1, material=mat_idx[k])]))
        ex = p['patlat']
        nodes.append(dict(name=p['id'], mesh=len(meshes) - 1, translation=[cx, cy, cz],
                          extras=dict(no=p['no'], ad=p['ad'], malzeme=p['malzeme'],
                                      patlat=[ex[0] / 1000.0 * scale_explode, ex[2] / 1000.0 * scale_explode, -ex[1] / 1000.0 * scale_explode])))
    root = dict(name=montaj.ad, children=list(range(len(nodes))))
    nodes.append(root)
    gltf = dict(asset=dict(version='2.0', generator='precision-systems-archive/hardware/freecad'),
                scene=0, scenes=[dict(name=montaj.ad, nodes=[len(nodes) - 1])], nodes=nodes, meshes=meshes,
                materials=materials, accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(bin_))],
                extras=dict(baslik=montaj.baslik, bom=montaj.bom()))
    js = json.dumps(gltf, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    while len(js) % 4:
        js += b' '
    while len(bin_) % 4:
        bin_.append(0)
    total = 12 + 8 + len(js) + 8 + len(bin_)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack('<II', len(bin_), 0x004E4942))
        f.write(bin_)
    return total_tris


def write_step(montaj, path, patlat=0.0):
    doc = App.newDocument('step_' + montaj.ad.replace('-', '_'))
    objs = []
    for p in montaj.parcalar:
        o = doc.addObject('Part::Feature', p['id'].replace('-', '_'))
        s = p['shape'].copy()
        if patlat:
            s.translate(V(*p['patlat']) * patlat)
        o.Shape = s
        o.Label = '%s %s' % (p['no'], p['ad'])
        objs.append(o)
    doc.recompute()
    import Import
    Import.export(objs, path)
    App.closeDocument(doc.Name)


# ----------------------------------------------------------------------------- teknik resim
def view_matrix(direction, up):
    """Kamera direction yönüne bakar; ekran x = sağ, ekran y = yukarı."""
    d = V(direction).normalize()
    t = d * -1
    u = V(up).normalize()
    r = u.cross(t).normalize()
    u = t.cross(r).normalize()
    m = App.Matrix(r.x, r.y, r.z, 0, u.x, u.y, u.z, 0, t.x, t.y, t.z, 0, 0, 0, 0, 1)
    return m


def project(shape, direction, up, hidden=True):
    """HLR izdüşüm: (görünür kenarlar, gizli kenarlar) 2B nokta listeleri; koordinatlar mm (y yukarı)."""
    s = shape.copy()
    s.transformShape(view_matrix(direction, up))
    r = TechDraw.projectEx(s, V(0, 0, 1))
    vis = [r[0], r[1], r[3]]  # keskin, yumuşak (silüet) ve dış çizgi
    hid = [r[5], r[8]] if hidden else []

    def polys(comps):
        out = []
        for c in comps:
            for e in c.Edges:
                try:
                    pts = e.discretize(Deflection=0.05)
                except Exception:
                    continue
                if len(pts) >= 2:
                    out.append([(p.x, p.y) for p in pts])
        return out
    return polys(vis), polys(hid)


def bbox2(polys):
    xs = [p[0] for pl in polys for p in pl]
    ys = [p[1] for pl in polys for p in pl]
    return min(xs), min(ys), max(xs), max(ys)


class Sayfa:
    """A3 yatay teknik resim sayfası (SVG, mm birimi, y aşağı)."""

    def __init__(self, baslik, alt, no, olcek_metni, malzeme=''):
        self.W, self.H = 420.0, 297.0
        self.el = []
        self.baslik, self.alt, self.no, self.olcek_metni, self.malzeme = baslik, alt, no, olcek_metni, malzeme

    def gorunus(self, polys_vis, polys_hid, cx, cy, olcek, ad=None, merkez=None):
        """2B izdüşümü (cx, cy) sayfa noktasına ortalar. merkez verilmezse sınır kutusu ortası.
        Dönüş: model (x, y) -> sayfa (X, Y) dönüştürücüsü."""
        x0, y0, x1, y1 = bbox2(polys_vis)
        mx, my = merkez if merkez else ((x0 + x1) / 2, (y0 + y1) / 2)

        def T(x, y):
            return cx + (x - mx) * olcek, cy - (y - my) * olcek
        for pl in polys_hid:
            self.el.append('<polyline class="g" points="%s"/>' % ' '.join('%.2f,%.2f' % T(*p) for p in pl))
        for pl in polys_vis:
            self.el.append('<polyline class="v" points="%s"/>' % ' '.join('%.2f,%.2f' % T(*p) for p in pl))
        if ad:
            bx0, by0 = T(x0, y1)
            bx1, by1 = T(x1, y0)
            self.yazi(ad, (bx0 + bx1) / 2, by0 - 6, 3.2, anchor='middle', cls='vt')
        return T

    def eksen(self, a, b):
        self.el.append('<line class="e" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (a[0], a[1], b[0], b[1]))

    def yazi(self, s, x, y, h=2.5, anchor='start', cls='t'):
        s = s.replace('&', '&amp;').replace('<', '&lt;')
        self.el.append('<text class="%s" x="%.2f" y="%.2f" font-size="%.2f" text-anchor="%s">%s</text>' % (cls, x, y, h, anchor, s))

    def olcu(self, a, b, metin, ofset, yon='y'):
        """Doğrusal ölçü: a, b sayfa noktaları; yon='y' -> yatay ölçü çizgisi a/b'nin ofset kadar altında/üstünde."""
        ax, ay = a
        bx, by = b
        if yon == 'y':
            yy = ofset
            self.el.append('<line class="d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (ax, ay, ax, yy + (1.5 if yy > ay else -1.5)))
            self.el.append('<line class="d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (bx, by, bx, yy + (1.5 if yy > by else -1.5)))
            self.el.append('<line class="d" marker-start="url(#ok)" marker-end="url(#ok)" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (ax, yy, bx, yy))
            self.yazi(metin, (ax + bx) / 2, yy - 1.2, 3.0, 'middle', 'dt')
        else:
            xx = ofset
            self.el.append('<line class="d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (ax, ay, xx + (1.5 if xx > ax else -1.5), ay))
            self.el.append('<line class="d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (bx, by, xx + (1.5 if xx > bx else -1.5), by))
            self.el.append('<line class="d" marker-start="url(#ok)" marker-end="url(#ok)" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (xx, ay, xx, by))
            my = (ay + by) / 2
            self.el.append('<text class="dt" x="%.2f" y="%.2f" font-size="3.0" text-anchor="middle" transform="rotate(-90 %.2f %.2f)">%s</text>'
                           % (xx - 1.2, my, xx - 1.2, my, metin))

    def balon(self, no, hedef, konum):
        hx, hy = hedef
        kx, ky = konum
        self.el.append('<circle class="bn" cx="%.2f" cy="%.2f" r="0.7"/>' % (hx, hy))
        dx, dy = hx - kx, hy - ky
        dl = math.hypot(dx, dy) or 1
        self.el.append('<line class="d" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (hx, hy, kx + dx / dl * 4, ky + dy / dl * 4))
        self.el.append('<circle class="bo" cx="%.2f" cy="%.2f" r="4"/>' % (kx, ky))
        self.yazi(str(no), kx, ky + 1.2, 3.4, 'middle', 'bt')

    def tablo(self, x, y, satirlar, basliklar, genislik):
        h = 5.0
        cols = [sum(genislik[:i]) for i in range(len(genislik) + 1)]
        W = cols[-1]
        n = len(satirlar) + 1
        self.el.append('<rect class="c" x="%.2f" y="%.2f" width="%.2f" height="%.2f"/>' % (x, y, W, h * n))
        for i in range(1, n):
            self.el.append('<line class="c" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (x, y + h * i, x + W, y + h * i))
        for c in cols[1:-1]:
            self.el.append('<line class="c" x1="%.2f" y1="%.2f" x2="%.2f" y2="%.2f"/>' % (x + c, y, x + c, y + h * n))
        for j, s in enumerate(basliklar):
            self.yazi(s, x + cols[j] + 1.5, y + 3.5, 2.4, cls='th')
        for i, row in enumerate(satirlar):
            for j, s in enumerate(row):
                self.yazi(str(s), x + cols[j] + 1.5, y + h * (i + 1) + 3.5, 2.4)
        return y + h * n

    def svg(self):
        W, H = self.W, self.H
        tb = []
        # çerçeve ve antet
        tb.append('<rect class="f" x="10" y="10" width="%.1f" height="%.1f"/>' % (W - 20, H - 20))
        x0, y0 = W - 10 - 180, H - 10 - 32
        tb.append('<rect class="f" x="%.1f" y="%.1f" width="180" height="32"/>' % (x0, y0))
        for yy in (y0 + 12, y0 + 22):
            tb.append('<line class="c" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (x0, yy, x0 + 180, yy))
        for xx in (x0 + 60, x0 + 105, x0 + 140):
            tb.append('<line class="c" x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f"/>' % (xx, y0 + 12, xx, y0 + 22))
        cells = [('Malzeme', self.malzeme, x0), ('Ölçek', self.olcek_metni, x0 + 60), ('Birim', 'mm', x0 + 105), ('Resim no', self.no, x0 + 140)]
        s = []
        s.append('<text class="tt" x="%.1f" y="%.1f" font-size="5">%s</text>' % (x0 + 3, y0 + 7, self.baslik))
        s.append('<text class="t" x="%.1f" y="%.1f" font-size="2.4">%s</text>' % (x0 + 3, y0 + 10.6, self.alt))
        for k, v, xx in cells:
            s.append('<text class="th" x="%.1f" y="%.1f" font-size="2">%s</text>' % (xx + 2, y0 + 15.5, k))
            s.append('<text class="t" x="%.1f" y="%.1f" font-size="3">%s</text>' % (xx + 2, y0 + 20, v))
        s.append('<text class="t" x="%.1f" y="%.1f" font-size="2.4">Precision Systems Archive · rev A · 2026-12-09 · ISO 128 / ISO 129-1 · ilk açı izdüşümü</text>' % (x0 + 3, y0 + 28))
        style = ('<style>'
                 '.v{fill:none;stroke:#111;stroke-width:0.35;stroke-linecap:round;stroke-linejoin:round}'
                 '.g{fill:none;stroke:#555;stroke-width:0.18;stroke-dasharray:1.6 0.8}'
                 '.e{stroke:#555;stroke-width:0.18;stroke-dasharray:6 1 1 1}'
                 '.d{stroke:#1a1a1a;stroke-width:0.18;fill:none}'
                 '.c{stroke:#111;stroke-width:0.25;fill:none}'
                 '.f{stroke:#111;stroke-width:0.5;fill:none}'
                 '.bo{stroke:#111;stroke-width:0.25;fill:#fff}.bn{fill:#111}'
                 'text{font-family:"DejaVu Sans","Inter",Arial,sans-serif;fill:#111}'
                 '.tt{font-weight:700}.th{font-weight:700;fill:#333}.vt{font-weight:700}.bt{font-weight:700}.dt{fill:#111}'
                 '</style>')
        defs = ('<defs><marker id="ok" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="3" markerHeight="3" '
                'orient="auto-start-reverse" markerUnits="strokeWidth"><path d="M0,1 L10,5 L0,9 z" fill="#111"/></marker></defs>')
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%gmm" height="%gmm" viewBox="0 0 %g %g">' % (W, H, W, H)
                + style + defs + '<rect width="100%" height="100%" fill="#fff"/>' + ''.join(self.el) + ''.join(tb) + ''.join(s) + '</svg>')

    def kaydet(self, path_svg):
        with open(path_svg, 'w', encoding='utf-8') as f:
            f.write(self.svg())


def tr(v, d=1):
    """Türkçe ondalık: 22.5 -> '22,5'."""
    s = ('%.' + str(d) + 'f') % v
    if '.' in s:
        s = s.rstrip('0').rstrip('.')
    return s.replace('.', ',')


def patlatilmis_gorunus(sayfa, montaj, kat, cx, cy, olcek, yon, up, eksen_rot=None, ad='PATLATILMIŞ GÖRÜNÜŞ',
                        balon_ust=None, balon_alt=None, x_aralik=None):
    """Patlatılmış izdüşüm + parça balonları. Balonlar görünüşün üstüne ve altına eşit aralıkla dizilir."""
    shapes, merkezler = [], []
    for p in montaj.parcalar:
        s = p['shape'].copy()
        s.translate(V(*p['patlat']) * kat)
        c = s.BoundBox.Center
        if eksen_rot:
            s.rotate(V(0, 0, 0), eksen_rot[0], eksen_rot[1])
            c = App.Rotation(eksen_rot[0], eksen_rot[1]).multVec(c)
        shapes.append(s)
        merkezler.append((p['no'], c, p))
    comp = Part.makeCompound(shapes)
    vis, _ = project(comp, yon, up, hidden=False)
    T = sayfa.gorunus(vis, [], cx, cy, olcek)
    mat = view_matrix(yon, up)
    x0, y0, x1, y1 = bbox2(vis)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    hedef = {}
    for no, c, p in merkezler:
        if no in hedef or not p['bom'] or not no:
            continue
        # parçanın görünür bir noktası: merkeze en yakın köşe yerine merkezin izdüşümü
        q = mat.multiply(c)
        hedef[no] = (cx + (q.x - mx) * olcek, cy - (q.y - my) * olcek)
    top = cy - (y1 - y0) / 2 * olcek - 10 if balon_ust is None else balon_ust
    bot = cy + (y1 - y0) / 2 * olcek + 10 if balon_alt is None else balon_alt
    items = sorted(hedef.items(), key=lambda kv: kv[1][0])
    ust = items[0::2]
    alt = items[1::2]
    xa, xb = x_aralik if x_aralik else (cx - (x1 - x0) / 2 * olcek, cx + (x1 - x0) / 2 * olcek)
    for grup, yy in ((ust, top), (alt, bot)):
        n = len(grup)
        for i, (no, h) in enumerate(grup):
            bx = xa + (xb - xa) * (i + 0.5) / n if n > 1 else (xa + xb) / 2
            sayfa.balon(no, h, (bx, yy))
    sayfa.yazi(ad, cx, bot + 9, 3.2, 'middle', 'vt')
    return T


def kayit_json(montaj, path, ek=None):
    d = dict(ad=montaj.ad, baslik=montaj.baslik, bom=montaj.bom(),
             parcalar=[dict(id=p['id'], no=p['no'], ad=p['ad'], hacim_mm3=round(p['shape'].Volume, 1),
                            patlat=p['patlat']) for p in montaj.parcalar])
    if ek:
        d.update(ek)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
