"""Sensör düğümü PCB'sini KiCad ağ listesinden üretir (KiCad'in kendi Python'u ile çalışır).

"C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/python.exe" pcb_uret.py yerlesim
    -> footprintleri yerleştirir, ağları atar, kart kenarı / delik / GND dökümü ekler,
       ../sensor-dugumu/sensor-dugumu.kicad_pcb ve .dsn yazar
"...python.exe" pcb_uret.py ses
    -> Freerouting çıktısı (.ses) içe alınır, dökümler doldurulur, kart kaydedilir
"""
import json
import os
import sys

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sexpr import parse, find, first  # noqa: E402

D = os.path.normpath(os.path.join(HERE, '..', 'sensor-dugumu'))
NAME = 'sensor-dugumu'
PCB = os.path.join(D, NAME + '.kicad_pcb')
FPDIR = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/share/kicad/footprints'

W, H = 100.0, 70.0          # kart ölçüsü (mm)
OX, OY = 100.0, 100.0       # sayfadaki köşe
CORNER_R = 3.0
HOLES = [(4, 4), (96, 4), (4, 66), (96, 66)]

# ref: (x, y, açı) — kart köşesine göre mm, açı derece (saat yönü tersi)
PLACE = {
    # denetleyici: anten üst kenarda, gövde kart içinde
    'U2': (50, 13.25, 0),
    'C7': (35.5, 9.5, 90), 'C8': (38, 9.5, 90),
    'R7': (36, 14, 0), 'C6': (36, 16.5, 0), 'SW2': (30.5, 15, 90),
    'R8': (63, 23, 90), 'SW1': (67.5, 21, 90),
    'R9': (63.5, 9, 0), 'D5': (67, 9, 0),
    'J3': (9, 9, 0),
    # USB-C servis girişi (sol kenar)
    'J1': (3.67, 34, 270), 'U6': (12.5, 34, 90),
    'R1': (10, 28, 0), 'R2': (10, 40, 0), 'D3': (19, 28, 90),
    # saha girişi ve koruma (sağ alt)
    'J2': (78, 64.0, 180),
    'F1': (88, 55.5, 0), 'D1': (88, 50, 0), 'D2': (95, 49, 90), 'F2': (80, 55.5, 0),
    # 3,3 V regülatör (sağ orta)
    'U1': (87, 37, 0), 'C1': (94, 37, 90), 'C2': (90.5, 41, 0), 'R3': (84, 41, 0),
    'C3': (87, 32.5, 0), 'L1': (80, 35, 0), 'C4': (74.5, 31, 90), 'C5': (74.5, 37, 90),
    'R4': (80, 29.5, 0), 'R5': (84, 29.5, 0),
    'R6': (95.5, 25, 90), 'D4': (95.5, 20, 90),
    # ADC, sıcaklık, I2C (orta)
    'U3': (52, 41, 0), 'C13': (52, 36.5, 0), 'R17': (45, 36, 0), 'R18': (45, 38.5, 0), 'R19': (58.5, 36.5, 0),
    'U4': (38, 30.5, 0), 'C14': (35, 30.5, 90), 'R20': (41.5, 30.5, 90),
    'R12': (64, 31, 0), 'R15': (64, 33.5, 0), 'C12': (64, 36, 0),
    # 4-20 mA kanalları (J2 3 ve 5 numaralı uçların üstü)
    'R10': (68, 52, 90), 'R11': (64, 47, 0), 'C10': (60, 47, 90), 'D6': (64, 43, 0),
    'R13': (57.5, 52, 90), 'R14': (52, 47.5, 0), 'C11': (48.5, 46.5, 90), 'D7': (52, 51.5, 0),
    # RS-485 (sol alt)
    'U5': (31, 49, 0), 'C15': (31, 43.5, 0), 'R21': (24.5, 49, 90),
    'D8': (44, 55, 0), 'JP1': (37, 55.5, 0), 'R22': (31, 55.5, 0),
    # montaj delikleri
    'H1': (4, 4, 0), 'H2': (96, 4, 0), 'H3': (4, 66, 0), 'H4': (96, 66, 0),
}

POWER_NETS = ['GND', '+3V3', 'VSYS', 'VBUS', '/VIN_24V', '/VIN_F', '/LOOP_PWR', '/BUCK_SW']


def mm(v):
    return pcbnew.FromMM(v)


def pt(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def netlist():
    tree = parse(open(os.path.join(D, NAME + '.net'), encoding='utf-8').read())
    comps = {}
    for c in find(first(tree, 'components'), 'comp'):
        ref = first(c, 'ref')[1]
        fields = {}
        for f in find(first(c, 'fields') or [], 'field'):
            fields[first(f, 'name')[1]] = f[2] if len(f) > 2 else ''
        for pr in find(c, 'property'):
            if first(pr, 'name')[1] not in ('Sheetname', 'Sheetfile'):
                fields[first(pr, 'name')[1]] = first(pr, 'value')[1] if first(pr, 'value') else ''
        for k in ('Reference', 'Value', 'Footprint'):
            fields.pop(k, None)
        comps[ref] = dict(value=first(c, 'value')[1], fp=first(c, 'footprint')[1],
                          tstamp=first(c, 'tstamps')[1] if first(c, 'tstamps') else None,
                          fields=fields)
    nets = {}
    for n in find(first(tree, 'nets'), 'net'):
        name = first(n, 'name')[1]
        for node in find(n, 'node'):
            nets[(first(node, 'ref')[1], first(node, 'pin')[1])] = name
    return comps, nets


def write_project():
    pro = os.path.join(D, NAME + '.kicad_pro')
    data = json.load(open(pro, encoding='utf-8'))
    data['net_settings'] = {
        'classes': [
            {'name': 'Default', 'clearance': 0.15, 'track_width': 0.25, 'via_diameter': 0.6, 'via_drill': 0.3,
             'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_width': 0.2, 'diff_pair_gap': 0.25,
             'diff_pair_via_gap': 0.25, 'wire_width': 6, 'bus_width': 12, 'line_style': 0, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
             'schematic_color': 'rgba(0, 0, 0, 0.000)', 'priority': 2147483647},
            {'name': 'Guc', 'clearance': 0.15, 'track_width': 0.6, 'via_diameter': 0.8, 'via_drill': 0.4,
             'microvia_diameter': 0.3, 'microvia_drill': 0.1, 'diff_pair_width': 0.2, 'diff_pair_gap': 0.25,
             'diff_pair_via_gap': 0.25, 'wire_width': 6, 'bus_width': 12, 'line_style': 0, 'pcb_color': 'rgba(0, 0, 0, 0.000)',
             'schematic_color': 'rgba(0, 0, 0, 0.000)', 'priority': 0},
        ],
        'meta': {'version': 4},
        'netclass_assignments': None,
        'netclass_patterns': [{'netclass': 'Guc', 'pattern': n} for n in POWER_NETS],
    }
    with open(pro, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2)


def add_edge(board):
    r = CORNER_R
    segs = [((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))]
    for a, b in segs:
        s = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a))
        s.SetEnd(pt(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)
    k = r * (1 - 0.7071067811865476)
    for s_, m_, e_ in [((0, r), (k, k), (r, 0)), ((W - r, 0), (W - k, k), (W, r)),
                       ((W, H - r), (W - k, H - k), (W - r, H)), ((r, H), (k, H - k), (0, H - r))]:
        a = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        a.SetArcGeometry(pt(*s_), pt(*m_), pt(*e_))
        a.SetLayer(pcbnew.Edge_Cuts)
        a.SetWidth(mm(0.1))
        board.Add(a)


def add_zone(board, net, layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.SetAssignedPriority(prio)
    z.SetLocalClearance(mm(0.3))
    z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)  # SMD tam bağlı, THT ısıl köprülü
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    m = 0.4
    for x, y in [(m, m), (W - m, m), (W - m, H - m), (m, H - m)]:
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)
    return z


def add_text(board, s, x, y, size=1.2, layer=pcbnew.F_SilkS, bold=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)


STACKUP = '''(stackup
			(layer "F.SilkS" (type "Top Silk Screen") (color "White"))
			(layer "F.Paste" (type "Top Solder Paste"))
			(layer "F.Mask" (type "Top Solder Mask") (color "Black") (thickness 0.01))
			(layer "F.Cu" (type "copper") (thickness 0.035))
			(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
			(layer "B.Cu" (type "copper") (thickness 0.035))
			(layer "B.Mask" (type "Bottom Solder Mask") (color "Black") (thickness 0.01))
			(layer "B.Paste" (type "Bottom Solder Paste"))
			(layer "B.SilkS" (type "Bottom Silk Screen") (color "White"))
			(copper_finish "ENIG")
			(dielectric_constraints no)
		)
		'''


def add_stackup():
    """pcbnew Python'u katman yığınını açmıyor; dosyaya doğrudan yazılır (siyah maske, ENIG)."""
    s = open(PCB, encoding='utf-8').read()
    if '(stackup' not in s:
        i = s.index('(setup') + len('(setup')
        s = s[:i] + '\n\t\t' + STACKUP + s[i:]
        with open(PCB, 'w', encoding='utf-8', newline='\n') as f:
            f.write(s)


def place_refs(board):
    """Referans yazılarını pedlerle ve birbirleriyle çakışmayacak yere koyar (üst, alt, sol, sağ)."""
    boxes = []
    for fp in board.GetFootprints():
        for p in fp.Pads():
            b = p.GetBoundingBox()
            boxes.append((b.GetLeft() / 1e6 - 0.2, b.GetTop() / 1e6 - 0.2, b.GetRight() / 1e6 + 0.2, b.GetBottom() / 1e6 + 0.2))
        for g in fp.GraphicalItems():
            if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == 'PCB_SHAPE':
                b = g.GetBoundingBox()
                boxes.append((b.GetLeft() / 1e6 - 0.15, b.GetTop() / 1e6 - 0.15, b.GetRight() / 1e6 + 0.15, b.GetBottom() / 1e6 + 0.15))

    def free(r):
        if not (OX + 0.8 < r[0] and r[2] < OX + W - 0.8 and OY + 0.8 < r[1] and r[3] < OY + H - 0.8):
            return False
        return all(r[2] <= b[0] or r[0] >= b[2] or r[3] <= b[1] or r[1] >= b[3] for b in boxes)

    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        rt = fp.Reference()
        if fp.GetReference().startswith('H'):
            rt.SetVisible(False)
            continue
        rt.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
        tw = len(fp.GetReference()) * 0.8 * 0.85 + 0.2
        th = 0.8 + 0.2
        cy = fp.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
        l, t, r_, b = bb.GetLeft() / 1e6, bb.GetTop() / 1e6, bb.GetRight() / 1e6, bb.GetBottom() / 1e6
        cx, cy_ = (l + r_) / 2, (t + b) / 2
        cands = [(cx, t - th / 2 - 0.1), (cx, b + th / 2 + 0.1), (l - tw / 2 - 0.1, cy_), (r_ + tw / 2 + 0.1, cy_)]
        for dx in (1.0, -1.0, 2.0, -2.0):
            cands += [(cx + dx, t - th / 2 - 0.1), (cx + dx, b + th / 2 + 0.1)]
        for dy in (1.0, -1.0, 2.0, -2.0):
            cands += [(l - tw / 2 - 0.1, cy_ + dy), (r_ + tw / 2 + 0.1, cy_ + dy)]
        for x, y in cands:
            rect = (x - tw / 2, y - th / 2, x + tw / 2, y + th / 2)
            if free(rect):
                rt.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
                boxes.append(rect)
                break
        else:
            # yer yoksa montaj çizimine (F.Fab) taşı
            rt.SetLayer(pcbnew.F_Fab)
            print('  referans F.Fab katmanına:', fp.GetReference())


def gnd_fanout(board, gnd):
    """Her SMD GND pedinin yanına kısa iz + via koyar; dökümden bağımsız sağlam toprak bağlantısı."""
    VIA_D, VIA_DRILL, CLR = 0.6, 0.3, 0.2
    obstacles = []  # (x, y, yarıçap) mm — diğer ağların pedleri ve konulan vialar
    for fp in board.GetFootprints():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            obstacles.append((p.GetPosition().x / 1e6, p.GetPosition().y / 1e6,
                              max(bb.GetWidth(), bb.GetHeight()) / 2e6, p.GetNetCode()))
    count = 0
    for fp in board.GetFootprints():
        if fp.GetReference().startswith('H'):
            continue
        c = fp.GetPosition()
        for p in fp.Pads():
            if p.GetNetCode() != gnd.GetNetCode() or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
                continue
            px, py = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6
            bb = p.GetBoundingBox()
            hw, hh = bb.GetWidth() / 2e6, bb.GetHeight() / 2e6
            dx, dy = px - c.x / 1e6, py - c.y / 1e6
            dirs = []
            if abs(dx) >= abs(dy):
                dirs += [(1 if dx >= 0 else -1, 0), (0, 1), (0, -1), (-1 if dx >= 0 else 1, 0)]
            else:
                dirs += [(0, 1 if dy >= 0 else -1), (1, 0), (-1, 0), (0, -1 if dy >= 0 else 1)]
            for ux, uy in dirs:
                ext = (hw if ux else hh) + VIA_D / 2 + 0.35
                vx, vy = px + ux * ext, py + uy * ext
                # kart kenarı ve anten bölgesi
                if not (1.0 < vx - OX < W - 1.0 and 1.0 < vy - OY < H - 1.0):
                    continue
                if vy - OY < 7.0 and 25 < vx - OX < 75:
                    continue
                bad = False
                for ox, oy, r, net in obstacles:
                    dist = ((ox - vx) ** 2 + (oy - vy) ** 2) ** 0.5
                    need = r + VIA_D / 2 + (CLR if net != gnd.GetNetCode() else 0.05)
                    if dist < need and not (abs(ox - px) < 1e-6 and abs(oy - py) < 1e-6):
                        bad = True
                        break
                if bad:
                    continue
                v = pcbnew.PCB_VIA(board)
                v.SetPosition(pcbnew.VECTOR2I(mm(vx), mm(vy)))
                v.SetWidth(mm(VIA_D))
                v.SetDrill(mm(VIA_DRILL))
                v.SetNet(gnd)
                board.Add(v)
                t = pcbnew.PCB_TRACK(board)
                t.SetStart(p.GetPosition())
                t.SetEnd(v.GetPosition())
                t.SetWidth(mm(0.3))
                t.SetLayer(pcbnew.F_Cu)
                t.SetNet(gnd)
                board.Add(t)
                obstacles.append((vx, vy, VIA_D / 2, gnd.GetNetCode()))
                count += 1
                break
            else:
                print('  fanout yeri bulunamadı:', fp.GetReference(), p.GetNumber())
    return count


def build():
    comps, nets = netlist()
    write_project()
    board = pcbnew.NewBoard(PCB)
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_CopperEdgeClearance = mm(0.4)
    ds.m_HoleClearance = mm(0.15)
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_MinClearance = mm(0.15)
    tb = board.GetTitleBlock()
    tb.SetTitle('Endüstriyel sensör düğümü — ESP32-S3, 2×4-20 mA, RS-485 Modbus')
    tb.SetRevision('A')
    tb.SetDate('2026-12-09')
    tb.SetCompany('Precision Systems Archive')

    netobj = {}
    for name in sorted(set(nets.values())):
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        netobj[name] = n

    for ref, c in sorted(comps.items()):
        lib, fpname = c['fp'].split(':')
        fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + '.pretty'), fpname)
        fp.SetFPID(pcbnew.LIB_ID(lib, fpname))
        fp.SetReference(ref)
        fp.SetValue(c['value'])
        for k, v in c['fields'].items():
            if k == 'ki_fp_filters':
                fp.SetFilters(v)
                continue
            fp.SetField(k, v)
            fp.GetField(k).SetVisible(False)
        if c['tstamp']:
            fp.SetPath(pcbnew.KIID_PATH('/' + c['tstamp']))
            fp.SetSheetname('Root')
            fp.SetSheetfile(NAME + '.kicad_sch')
        x, y, a = PLACE[ref]
        board.Add(fp)
        fp.SetPosition(pt(x, y))
        fp.SetOrientationDegrees(a)
        rt = fp.Reference()
        rt.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        rt.SetTextThickness(mm(0.12))
        for pad in fp.Pads():
            num = pad.GetNumber()
            if not num:
                continue
            key = (ref, num)
            if key in nets:
                pad.SetNet(netobj[nets[key]])
    add_edge(board)
    place_refs(board)
    add_text(board, 'SENSÖR DÜĞÜMÜ  rev A', 20, 63.5, 1.3, bold=True)
    add_text(board, 'ESP32-S3 · 2×4-20 mA · RS-485', 20, 66, 0.9)
    add_text(board, 'precision-systems-archive', 22, 67, 1.0, pcbnew.B_SilkS)
    add_text(board, '+24V', 78, 57.5, 0.9)
    add_text(board, 'GND', 42.44, 57.5, 0.9)
    add_text(board, 'A', 52.6, 57.5, 0.9)
    add_text(board, 'B', 47.52, 57.5, 0.9)
    add_text(board, 'AI1', 67.84, 57.5, 0.9)
    add_text(board, 'AI2', 57.68, 57.5, 0.9)
    # GND dökümü her iki katmanda; Freerouting bunu düzlem olarak görür, GND'ye iz çekmez
    gnd = board.FindNet('GND')
    n = gnd_fanout(board, gnd)
    print('GND via (fanout):', n)
    add_zone(board, gnd, pcbnew.F_Cu)
    add_zone(board, gnd, pcbnew.B_Cu)
    board.BuildConnectivity()
    pcbnew.SaveBoard(PCB, board)
    add_stackup()
    board = pcbnew.LoadBoard(PCB)
    pcbnew.ExportSpecctraDSN(board, os.path.join(D, NAME + '.dsn'))
    print('kart yazıldı:', len(comps), 'footprint,', len(netobj), 'ağ')


def import_ses():
    board = pcbnew.LoadBoard(PCB)
    ok = pcbnew.ImportSpecctraSES(board, os.path.join(D, NAME + '.ses'))
    print('SES içe alındı:', ok)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    board.BuildConnectivity()
    pcbnew.SaveBoard(PCB, board)
    tracks = [t for t in board.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in board.GetTracks() if t.GetClass() == 'PCB_VIA']
    print('iz:', len(tracks), 'via:', len(vias), 'toplam iz boyu: %.0f mm' % (sum(t.GetLength() for t in tracks) / 1e6))


if __name__ == '__main__':
    {'yerlesim': build, 'ses': import_ses}[sys.argv[1]]()
