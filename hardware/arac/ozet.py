"""Sensör düğümü özet sayıları (site için): kart, ağ, iz, via, ERC/DRC, BOM.

"C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/bin/python.exe" ozet.py
-> ../sensor-dugumu/ozet.json
"""
import csv
import json
import os
import re

import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.normpath(os.path.join(HERE, '..', 'sensor-dugumu'))


def main():
    b = pcbnew.LoadBoard(os.path.join(D, 'sensor-dugumu.kicad_pcb'))
    bb = b.GetBoardEdgesBoundingBox()
    tracks = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    fps = list(b.GetFootprints())
    smd = sum(1 for f in fps if f.GetAttributes() & pcbnew.FP_SMD)
    tht = sum(1 for f in fps if f.GetAttributes() & pcbnew.FP_THROUGH_HOLE)
    pads = sum(len(list(f.Pads())) for f in fps)
    nets = [n for n in b.GetNetsByName().keys() if str(n) and not str(n).startswith('unconnected-')]
    erc = open(os.path.join(D, 'erc.rpt'), encoding='utf-8').read()
    m = re.search(r'ERC messages:\s*(\d+)\s+Errors\s+(\d+)\s+Warnings\s+(\d+)', erc)
    drc = json.load(open(os.path.join(D, 'drc.json'), encoding='utf-8'))
    bom = list(csv.reader(open(os.path.join(D, 'uretim', 'malzeme-listesi.csv'), encoding='utf-8')))[1:]
    toplam_adet = sum(int(r[3]) for r in bom)
    ozet = dict(
        kart_mm=[round(bb.GetWidth() / 1e6 - 0.1, 2), round(bb.GetHeight() / 1e6 - 0.1, 2)],  # kenar çizgi kalınlığı 0,1 mm
        katman=b.GetCopperLayerCount(),
        kalinlik_mm=round(b.GetDesignSettings().GetBoardThickness() / 1e6, 2),
        footprint=len(fps), smd=smd, tht=tht, ped=pads,
        ag=len(nets),
        iz=len(tracks), iz_mm=round(sum(t.GetLength() for t in tracks) / 1e6),
        via=len(vias),
        erc=dict(ihlal=int(m.group(1)), hata=int(m.group(2)), uyari=int(m.group(3))) if m else None,
        drc=dict(ihlal=len(drc.get('violations', [])), baglanmamis=len(drc.get('unconnected_items', []))),
        bom_kalem=len(bom), bom_adet=toplam_adet,
    )
    with open(os.path.join(D, 'ozet.json'), 'w', encoding='utf-8') as f:
        json.dump(ozet, f, ensure_ascii=False, indent=1)
    print(json.dumps(ozet, ensure_ascii=False))


if __name__ == '__main__':
    main()
