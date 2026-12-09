"""GLB dosyasının düğüm/mesh özetini ve dünya sınır kutusunu yazar (bağımlılıksız).

python glb_bilgi.py dosya.glb
"""
import json
import struct
import sys


def oku(path):
    b = open(path, 'rb').read()
    magic, ver, total = struct.unpack_from('<III', b, 0)
    assert magic == 0x46546C67, 'GLB değil'
    ln, typ = struct.unpack_from('<II', b, 12)
    js = json.loads(b[20:20 + ln].decode('utf-8'))
    return js, len(b)


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def node_mat(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = n.get('translation', [0, 0, 0])
    q = n.get('rotation', [0, 0, 0, 1])
    s = n.get('scale', [1, 1, 1])
    x, y, z, w = q
    R = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[R[i][0] * s[0], R[i][1] * s[1], R[i][2] * s[2], t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def main():
    js, size = oku(sys.argv[1])
    acc = js.get('accessors', [])
    lo, hi = [1e9] * 3, [-1e9] * 3
    tris = 0

    def walk(i, M):
        nonlocal tris
        n = js['nodes'][i]
        W = mat_mul(M, node_mat(n))
        if 'mesh' in n:
            for pr in js['meshes'][n['mesh']]['primitives']:
                a = acc[pr['attributes']['POSITION']]
                if 'indices' in pr:
                    tris += acc[pr['indices']]['count'] // 3
                for cx in (a['min'][0], a['max'][0]):
                    for cy in (a['min'][1], a['max'][1]):
                        for cz in (a['min'][2], a['max'][2]):
                            p = [sum(W[r][c] * v for c, v in enumerate((cx, cy, cz, 1))) for r in range(3)]
                            for k in range(3):
                                lo[k] = min(lo[k], p[k])
                                hi[k] = max(hi[k], p[k])
        for c in n.get('children', []):
            walk(c, W)
    I = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
    for r in js['scenes'][js.get('scene', 0)]['nodes']:
        walk(r, I)
    print('boyut %.1f kB | düğüm %d | mesh %d | malzeme %d | üçgen %d' % (size / 1024, len(js['nodes']), len(js.get('meshes', [])),
                                                                     len(js.get('materials', [])), tris))
    print('sınır kutusu min', [round(v, 4) for v in lo], 'max', [round(v, 4) for v in hi])
    print('uzantılar', js.get('extensionsUsed', []))


if __name__ == '__main__':
    main()
