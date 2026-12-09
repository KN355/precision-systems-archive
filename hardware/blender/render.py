"""Ürün görselleri: FreeCAD/KiCad GLB'lerinden Cycles ile stüdyo render (Blender 5.x).

blender -b -P render.py -- <sahne> <çıktı.png> [patlat_katsayısı] [genişlik] [yükseklik] [örnek]
sahne: reduktor-tek | reduktor-iki | muhafaza
"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..'))
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SAHNE = ARGS[0] if ARGS else 'reduktor-tek'
OUT = ARGS[1] if len(ARGS) > 1 else os.path.join(HERE, 'cikti', SAHNE + '.png')
PATLAT = float(ARGS[2]) if len(ARGS) > 2 else 0.0
W = int(ARGS[3]) if len(ARGS) > 3 else 1800
H = int(ARGS[4]) if len(ARGS) > 4 else 1200
SAMPLES = int(ARGS[5]) if len(ARGS) > 5 else 160
KIL = len(ARGS) > 6 and ARGS[6] == 'kil'  # ışık denemesi: tüm malzemeler mat gri

GLB = {
    'reduktor-tek': os.path.join(ROOT, 'freecad', 'cikti', 'reduktor-tek', 'reduktor-tek.glb'),
    'reduktor-iki': os.path.join(ROOT, 'freecad', 'cikti', 'reduktor-iki', 'reduktor-iki.glb'),
    'muhafaza': os.path.join(ROOT, 'freecad', 'cikti', 'muhafaza', 'muhafaza.glb'),
}
KART = os.path.join(ROOT, 'sensor-dugumu', 'uretim', 'sensor-dugumu.glb')
# kamera yönü (Blender, Z yukarı): nesneye bakış açısı
KAMERA = {
    'reduktor-tek': (1.0, -1.35, 0.62),
    'reduktor-iki': (1.05, -1.25, 0.85),
    'muhafaza': (0.9, -1.3, 1.05),
}


def temizle():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def gltf_yukle(path):
    once = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path, merge_vertices=False)
    return [o for o in bpy.data.objects if o not in once]


def patlat(objs, k):
    for o in objs:
        p = o.get('patlat')
        if p is None:
            continue
        v = Vector((p[0], -p[2], p[1]))  # glTF Y-yukarı -> Blender Z-yukarı
        o.location += v * k


DONDUR = {'reduktor-tek': ('Y', 90.0), 'reduktor-iki': ('X', 90.0)}


def yatir(objs):
    '''FreeCAD ekseni Blender'da korunur; ürünü doğal duruşuna çevirir ve zemine oturtur.'''
    kokler = [o for o in objs if o.parent is None]
    bpy.ops.object.empty_add(location=(0, 0, 0))
    e = bpy.context.active_object
    e.name = 'urun'
    for o in kokler:
        o.parent = e
    if SAHNE in DONDUR:
        eks, aci = DONDUR[SAHNE]
        e.rotation_euler['XYZ'.index(eks)] = math.radians(aci)
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ Vector(c)).z for o in objs if o.type == 'MESH' for c in o.bound_box)
    e.location.z -= zmin
    bpy.context.view_layer.update()


def malzeme_iyilestir():
    if KIL:
        for m in bpy.data.materials:
            b = m.node_tree.nodes.get('Principled BSDF') if m.use_nodes else None
            if b:
                b.inputs['Base Color'].default_value = (0.55, 0.55, 0.55, 1)
                b.inputs['Metallic'].default_value = 0.0
                b.inputs['Roughness'].default_value = 0.65
        return
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        bsdf = m.node_tree.nodes.get('Principled BSDF')
        if not bsdf:
            continue
        ad = m.name.lower()
        if 'aluminyum' in ad and 'koyu' not in ad:
            bsdf.inputs['Base Color'].default_value = (0.62, 0.63, 0.65, 1)
            bsdf.inputs['Roughness'].default_value = 0.27
            if 'Anisotropic' in bsdf.inputs:
                bsdf.inputs['Anisotropic'].default_value = 0.35
        if ad.startswith('celik'):
            bsdf.inputs['Base Color'].default_value = (0.42, 0.43, 0.45, 1)
            bsdf.inputs['Roughness'].default_value = 0.2
        if 'plastik' in ad:
            if 'Coat Weight' in bsdf.inputs:
                bsdf.inputs['Coat Weight'].default_value = 0.1
            bsdf.inputs['Roughness'].default_value = 0.48


def kenar_yumusat(objs):
    """Keskin CAD kenarlarına çok ince ışık yakalayan pah: Bevel shader düğümü (geometriye dokunmaz)."""
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        bsdf = nt.nodes.get('Principled BSDF')
        if not bsdf or 'Bevel' in [n.type for n in nt.nodes]:
            continue
        bev = nt.nodes.new('ShaderNodeBevel')
        bev.inputs['Radius'].default_value = 0.0004
        bev.samples = 6
        nt.links.new(bev.outputs['Normal'], bsdf.inputs['Normal'])


def sahne_kur(objs):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    prefs = bpy.context.preferences.addons['cycles'].preferences
    dev = 'CPU'
    for t in ('CUDA', 'HIP', 'ONEAPI'):  # OptiX bu sürücüde çekirdek derleyemiyor
        try:
            prefs.compute_device_type = t
            prefs.get_devices()
            if any(d.type == t for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == t
                dev = 'GPU'
                break
        except Exception:
            continue
    sc.cycles.device = dev
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    print('cihaz:', dev)

    # sınır kutusu
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        if o.type != 'MESH':
            continue
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector((min(lo[i], w[i]) for i in range(3)))
            hi = Vector((max(hi[i], w[i]) for i in range(3)))
    merkez = (lo + hi) / 2
    boyut = (hi - lo).length

    # zemin: kavisli siyah fon (sonsuz stüdyo)
    bpy.ops.mesh.primitive_plane_add(size=boyut * 30, location=(merkez.x, merkez.y, lo.z))
    zemin = bpy.context.active_object
    zm = bpy.data.materials.new('zemin')
    zm.use_nodes = True
    b = zm.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.004, 0.004, 0.0045, 1)
    b.inputs['Roughness'].default_value = 0.38
    b.inputs['Specular IOR Level'].default_value = 0.25
    zemin.data.materials.append(zm)

    # dünya: çok koyu
    w = bpy.data.worlds.new('dunya')
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.006, 0.006, 0.007, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
    sc.world = w

    # ışıklar: büyük yumuşak üst ışık, anahtar, arka kenar ışıkları
    def isik(ad, konum, guc, boy, renk=(1, 1, 1)):
        bpy.ops.object.light_add(type='AREA', location=konum)
        L = bpy.context.active_object
        L.name = ad
        L.data.energy = guc
        L.data.size = boy
        L.data.color = renk
        d = merkez - Vector(konum)
        L.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        return L
    s = boyut
    isik('ust', merkez + Vector((0, 0, s * 1.6)), 70 * s * s, s * 1.6)
    isik('anahtar', merkez + Vector((s * 1.2, -s * 1.0, s * 0.7)), 110 * s * s, s * 0.6)
    isik('dolgu', merkez + Vector((-s * 1.4, -s * 0.6, s * 0.3)), 25 * s * s, s * 0.9, (0.85, 0.9, 1.0))
    isik('kenar1', merkez + Vector((-s * 0.9, s * 1.3, s * 0.5)), 140 * s * s, s * 0.25)
    isik('kenar2', merkez + Vector((s * 1.1, s * 1.1, s * 0.25)), 80 * s * s, s * 0.25)

    # kamera
    yon = Vector(KAMERA.get(SAHNE, (1, -1.3, 0.7))).normalized()
    bpy.ops.object.camera_add()
    cam = bpy.context.active_object
    cam.data.lens = 85
    cam.data.sensor_width = 36
    sc.camera = cam
    fov = 2 * math.atan(36 / 2 / 85)
    asp = W / H
    r = boyut / 2
    dist = r / math.sin(min(fov, fov / asp if asp < 1 else fov) / 2) * (1.12 if PATLAT else 1.25)
    cam.location = merkez + yon * dist
    cam.rotation_euler = (merkez - cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = dist
    cam.data.dof.aperture_fstop = 11.0
    cam.data.clip_end = dist * 10


def main():
    temizle()
    objs = gltf_yukle(GLB[SAHNE])
    if SAHNE == 'muhafaza':
        kart = gltf_yukle(KART)
        kok = [o for o in kart if o.parent is None]
        bpy.ops.object.empty_add(location=(0, 0, 0))
        e = bpy.context.active_object
        e.name = 'kart'
        for o in kok:
            o.parent = e
        e.location = Vector((-0.150, 0.135, 0.0))
        if PATLAT:
            e.location.z += 0.032 * PATLAT
        objs += kart + [e]
    patlat(objs, PATLAT)
    yatir(objs)
    malzeme_iyilestir()
    kenar_yumusat(objs)
    bpy.context.view_layer.update()
    sahne_kur(objs)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    bpy.context.scene.render.filepath = OUT
    bpy.ops.render.render(write_still=True)
    print('yazıldı:', OUT)


main()
