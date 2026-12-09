"""Kartı döküm olmadan PNG'ye çizer (izler, vialar, pedler, kenar) — yerleşim/iz denetimi için.

"...KiCad/bin/python.exe" pcb_onizle.py cikti.png
"""
import os
import sys

import pcbnew
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, '..', 'sensor-dugumu', 'sensor-dugumu.kicad_pcb')
S = 12  # piksel / mm


def main():
    b = pcbnew.LoadBoard(PCB)
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = bb.GetLeft() / 1e6 - 2, bb.GetTop() / 1e6 - 2
    w, h = bb.GetWidth() / 1e6 + 4, bb.GetHeight() / 1e6 + 4
    im = Image.new('RGB', (int(w * S), int(h * S)), (16, 16, 16))
    d = ImageDraw.Draw(im, 'RGBA')

    def P(v):
        return ((v.x / 1e6 - x0) * S, (v.y / 1e6 - y0) * S)

    for fp in b.GetFootprints():
        c = fp.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount():
            o = c.Outline(0)
            pts = [P(o.CPoint(i)) for i in range(o.PointCount())]
            d.polygon(pts, outline=(90, 90, 90))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_TRACK':
            col = (220, 60, 60, 200) if t.GetLayer() == pcbnew.F_Cu else (60, 120, 230, 200)
            d.line([P(t.GetStart()), P(t.GetEnd())], fill=col, width=max(1, int(t.GetWidth() / 1e6 * S)))
    for fp in b.GetFootprints():
        for p in fp.Pads():
            bx = p.GetBoundingBox()
            d.rectangle([P(pcbnew.VECTOR2I(bx.GetLeft(), bx.GetTop())), P(pcbnew.VECTOR2I(bx.GetRight(), bx.GetBottom()))],
                        fill=(200, 170, 60, 160))
        pos = P(fp.GetPosition())
        d.text((pos[0] + 2, pos[1] + 2), fp.GetReference(), fill=(255, 255, 255))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            c = P(t.GetPosition())
            r = t.GetWidth(pcbnew.F_Cu) / 2e6 * S
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(230, 230, 230))
    for g in b.GetDrawings():
        if g.GetLayer() == pcbnew.Edge_Cuts:
            d.line([P(g.GetStart()), P(g.GetEnd())], fill=(255, 255, 0), width=2)
    im.save(sys.argv[1])
    print(sys.argv[1], im.size)


if __name__ == '__main__':
    main()
