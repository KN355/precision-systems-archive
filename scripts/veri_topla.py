"""Donanım çıktılarındaki ölçü ve parça listelerini site verisine toplar -> src/data/donanim.json

python scripts/veri_topla.py
Kaynaklar: hardware/freecad/cikti/*/*.json (FreeCAD betiklerinin hesapladığı değerler),
hardware/sensor-dugumu/ozet.json (KiCad kartı ve ERC/DRC sonuçları). Sitede sayı elle yazılmaz.
"""
import json
import os

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def oku(*p):
    return json.load(open(os.path.join(ROOT, *p), encoding='utf-8'))


def model(ad):
    d = oku('hardware', 'freecad', 'cikti', ad, ad + '.json')
    return dict(baslik=d['baslik'], bom=d['bom'],
                parca=[dict(id=p['id'], no=p['no'], ad=p['ad']) for p in d['parcalar']],
                **{k: v for k, v in d.items() if k not in ('ad', 'baslik', 'bom', 'parcalar', 'girisim')},
                girisim_yok=not d.get('girisim'))


def main():
    out = dict(reduktorTek=model('reduktor-tek'), reduktorIki=model('reduktor-iki'), muhafaza=model('muhafaza'),
               kart=oku('hardware', 'sensor-dugumu', 'ozet.json'))
    p = os.path.join(ROOT, 'src', 'data', 'donanim.json')
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(p, os.path.getsize(p), 'bayt')
    for k in ('reduktorTek', 'reduktorIki', 'muhafaza'):
        v = out[k]
        print(k, '| kalem', len(v['bom']), '| parça', len(v['parca']), '| girişim yok:', v['girisim_yok'],
              '|', {x: v[x] for x in v if x in ('oran', 'kutle_kg', 'uzunluk_mm', 'dis_olcu_mm')})


if __name__ == '__main__':
    main()
