#!/usr/bin/env python3
"""Site varlıklarını hazırla: GLB sıkıştır, görselleri WebP'ye çevir, PDF önizleme üret, kopyala, zip'le, manifest yaz."""
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import zipfile
from pathlib import Path

from PIL import Image
import fitz  # PyMuPDF

ROOT = Path(__file__).resolve().parents[2]
HW = ROOT / 'hardware'
PUBLIC = ROOT / 'public'

GLB_SRC = [
    (HW / 'freecad/cikti/reduktor-tek/reduktor-tek.glb', PUBLIC / 'models/reduktor-tek.glb', False),
    (HW / 'freecad/cikti/reduktor-iki/reduktor-iki.glb', PUBLIC / 'models/reduktor-iki.glb', False),
    (HW / 'freecad/cikti/muhafaza/muhafaza.glb', PUBLIC / 'models/muhafaza.glb', False),
    (HW / 'sensor-dugumu/uretim/sensor-dugumu.glb', PUBLIC / 'models/sensor-kart.glb', 'aggressive'),
]

IMG_SRC = [
    (HW / 'sensor-dugumu/uretim/render-ust.png', PUBLIC / 'kicad/pcb-ust.webp'),
    (HW / 'sensor-dugumu/uretim/render-alt.png', PUBLIC / 'kicad/pcb-alt.webp'),
    (HW / 'sensor-dugumu/uretim/render-izometrik.png', PUBLIC / 'kicad/pcb-iso.webp'),
]

APPS = ['gerber-goruntuleyici', 'tolerans-zinciri', 'modbus-saha-paneli', 'reduktor-hesap']

PDF_SRC = [
    (HW / 'freecad/cikti/reduktor-tek/reduktor-tek-teknik-resim.pdf', PUBLIC / 'cizim/reduktor-tek.pdf', 2000),
    (HW / 'freecad/cikti/reduktor-iki/reduktor-iki-teknik-resim.pdf', PUBLIC / 'cizim/reduktor-iki.pdf', 2000),
    (HW / 'freecad/cikti/muhafaza/muhafaza-teknik-resim.pdf', PUBLIC / 'cizim/muhafaza.pdf', 2000),
    (HW / 'sensor-dugumu/sensor-dugumu-sema.pdf', PUBLIC / 'kicad/sema.pdf', 2400),
    (HW / 'sensor-dugumu/uretim/sensor-dugumu-pcb.pdf', PUBLIC / 'kicad/pcb.pdf', 2000),
]

COPY_SRC = [
    (HW / 'sensor-dugumu/svg/sensor-dugumu.svg', PUBLIC / 'kicad/sema.svg'),
    (HW / 'sensor-dugumu/uretim/sensor-dugumu-pcb.svg', PUBLIC / 'kicad/pcb.svg'),
    (HW / 'sensor-dugumu/uretim/sensor-dugumu-gerber.zip', PUBLIC / 'kicad/gerber.zip'),
    (HW / 'sensor-dugumu/uretim/malzeme-listesi.csv', PUBLIC / 'kicad/malzeme-listesi.csv'),
]

STEP_SRC = [
    (HW / 'freecad/cikti/reduktor-tek/reduktor-tek.step', PUBLIC / 'step/reduktor-tek.step.zip'),
    (HW / 'freecad/cikti/reduktor-iki/reduktor-iki.step', PUBLIC / 'step/reduktor-iki.step.zip'),
    (HW / 'freecad/cikti/muhafaza/muhafaza.step', PUBLIC / 'step/muhafaza.step.zip'),
    (HW / 'sensor-dugumu/uretim/sensor-dugumu.step', PUBLIC / 'step/sensor-kart.step.zip'),
]

MANIFEST = PUBLIC / 'varliklar.json'


def sha256_12(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()[:12]


NODE_DIR = Path(r'C:\Program Files\nodejs')

def run(cmd: list[str], cwd=None) -> subprocess.CompletedProcess:
    if cmd[0] in ('npx', 'npm', 'node'):
        cmd[0] = str(NODE_DIR / f'{cmd[0]}.cmd')
    print('>', ' '.join(cmd))
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def glb_read(path: Path):
    with open(path, 'rb') as f:
        b = f.read()
    magic, ver, total = struct.unpack_from('<III', b, 0)
    assert magic == 0x46546C67, 'GLB değil'
    ln, typ = struct.unpack_from('<II', b, 12)
    js = json.loads(b[20:20 + ln].decode('utf-8'))
    return js, len(b)


def glb_stats(path: Path) -> tuple[int, int, bool]:
    js, _ = glb_read(path)
    nodes = js.get('nodes', [])
    node_count = len(nodes)
    acc = js.get('accessors', [])
    tris = 0
    for mesh in js.get('meshes', []):
        for pr in mesh.get('primitives', []):
            if 'indices' in pr:
                tris += acc[pr['indices']]['count'] // 3
    has_patlat = any(n.get('extras', {}).get('patlat') for n in nodes)
    return node_count, tris, has_patlat


def compress_glb(src: Path, dst: Path, simplify):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if simplify == 'aggressive':
        # KiCad kartı: düğüm extras'ı yok; birleştirme serbest, sadeleştirme YOK (ayrıntı korunur).
        # meshopt tek başına 11,5 MB -> ~1 MB yapar.
        cmd = ['npx', '--yes', '@gltf-transform/cli', 'optimize', str(src), str(dst),
               '--compress', 'meshopt', '--texture-compress', 'false', '--simplify', 'false']
        res = run(cmd)
        if res.returncode != 0:
            print('GLB sıkıştırma hatası:', res.stderr)
            sys.exit(1)
    else:
        cmd = [
            'npx', '--yes', '@gltf-transform/cli', 'optimize',
            str(src), str(dst),
            '--compress', 'meshopt',
            '--flatten', 'false',
            '--instance', 'false',
            '--join', 'false',
            '--prune', 'false',
            '--texture-compress', 'false',
        ]
        if simplify is True:
            cmd += ['--simplify', 'true', '--simplify-ratio', '0.5']
        else:
            cmd += ['--simplify', 'false']
        res = run(cmd)
        if res.returncode != 0:
            print('GLB sıkıştırma hatası:', res.stderr)
            sys.exit(1)
    print(f'  OK {dst.name} ({dst.stat().st_size / 1024:.0f} kB)')


def process_image(src: Path, dst: Path, max_dim: int = 1600):
    dst.parent.mkdir(parents=True, exist_ok=True)
    img = Image.open(src)
    if img.mode not in ('RGB', 'RGBA'):
        img = img.convert('RGBA' if 'A' in img.mode else 'RGB')
    w, h = img.size
    if max(w, h) > max_dim:
        scale = max_dim / max(w, h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    img.save(dst, 'WEBP', quality=82, method=6)
    sm = dst.with_name(dst.stem + '-sm.webp')
    if max(w, h) > 640:
        scale = 640 / max(w, h)
        img_sm = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
    else:
        img_sm = img
    img_sm.save(sm, 'WEBP', quality=82, method=6)
    print(f'  OK {dst.name} ({dst.stat().st_size / 1024:.0f} kB) + {sm.name} ({sm.stat().st_size / 1024:.0f} kB)')


def process_pdf(src: Path, dst: Path, preview_w: int):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    doc = fitz.open(src)
    page = doc[0]
    zoom = preview_w / page.rect.width
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    png_path = dst.with_suffix('.png')
    pix.save(str(png_path))
    img = Image.open(png_path)
    webp = dst.with_suffix('.webp')
    img.save(webp, 'WEBP', quality=82, method=6)
    sm = dst.with_name(dst.stem + '-sm.webp')
    if img.width > 640:
        scale = 640 / img.width
        img_sm = img.resize((int(img.width * scale), int(img.height * scale)), Image.LANCZOS)
    else:
        img_sm = img
    img_sm.save(sm, 'WEBP', quality=82, method=6)
    png_path.unlink(missing_ok=True)
    doc.close()
    print(f'  OK {dst.name} ({dst.stat().st_size / 1024:.0f} kB) + {webp.name} ({webp.stat().st_size / 1024:.0f} kB) + {sm.name} ({sm.stat().st_size / 1024:.0f} kB)')


def copy_file(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    print(f'  OK {dst.name} ({dst.stat().st_size / 1024:.0f} kB)')


def zip_step(src: Path, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(src, arcname=src.name)
    print(f'  OK {dst.name} ({dst.stat().st_size / 1024:.0f} kB)')


def write_manifest():
    entries = []
    for root, _, files in os.walk(PUBLIC):
        for f in files:
            p = Path(root) / f
            rel = p.relative_to(PUBLIC).as_posix()
            stat = p.stat()
            entry = {'yol': rel, 'bayt': stat.st_size, 'sha256': sha256_12(p)}
            if rel.startswith('models/') and rel.endswith('.glb'):
                nc, tris, has_patlat = glb_stats(p)
                entry['dugum'] = nc
                entry['ucgen'] = tris
                entry['patlat_var'] = has_patlat
            entries.append(entry)
    MANIFEST.write_text(json.dumps(entries, ensure_ascii=False, indent=2))
    print(f'  Manifest yazıldı: {len(entries)} dosya')


def main():
    PUBLIC.mkdir(parents=True, exist_ok=True)

    print('\n=== GLB sıkıştırma ===')
    for src, dst, simplify in GLB_SRC:
        compress_glb(src, dst, simplify)

    print('\n=== Görseller (PCB render) ===')
    for src, dst in IMG_SRC:
        process_image(src, dst)

    print('\n=== Uygulama ekran görüntüleri ===')
    for app in APPS:
        src_dir = ROOT / f'apps/{app}/ekran'
        dst_dir = PUBLIC / f'apps/{app}'
        if src_dir.exists():
            for img in sorted(src_dir.glob('*.png')):
                process_image(img, dst_dir / f'{img.stem}.webp')

    print('\n=== PDF kopyala + önizleme ===')
    for src, dst, w in PDF_SRC:
        process_pdf(src, dst, w)

    print('\n=== Dosya kopyala ===')
    for src, dst in COPY_SRC:
        copy_file(src, dst)

    print('\n=== STEP zip ===')
    for src, dst in STEP_SRC:
        zip_step(src, dst)

    print('\n=== Manifest ===')
    write_manifest()

    print('\n=== Doğrulama ===')
    for root, _, files in os.walk(PUBLIC):
        for f in files:
            p = Path(root) / f
            rel = p.relative_to(PUBLIC).as_posix()
            print(f'  {rel}: {p.stat().st_size / 1024:.1f} kB')

    print('\n=== GLB extras kontrol ===')
    for _, dst, _ in GLB_SRC:
        if dst.exists():
            nc, tris, has_patlat = glb_stats(dst)
            print(f'  {dst.name}: düğüm={nc} üçgen={tris} patlat_var={has_patlat}')


if __name__ == '__main__':
    main()