"""KiCad'in dışa aktardığı ağ listesini aglar.json (tasarım niyeti) ile karşılaştırır."""
import json
import os
import sys

from sexpr import parse, find, first

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sensor-dugumu')


def main():
    want = json.load(open(os.path.join(D, 'aglar.json'), encoding='utf-8'))
    tree = parse(open(os.path.join(D, 'sensor-dugumu.net'), encoding='utf-8').read())
    nets = first(tree, 'nets')
    got = {}
    for n in find(nets, 'net'):
        name = first(n, 'name')[1].lstrip('/')
        pins = sorted('%s.%s' % (first(x, 'ref')[1], first(x, 'pin')[1]) for x in find(n, 'node'))
        got[name] = pins
    # tasarımda aynı konumda üst üste binen pinler (ör. GND 1/40/41) yalnız birini listeler;
    # KiCad hepsini verir. Bu yüzden: tasarımdaki her pin doğru ağda mı + fazladan ağ var mı.
    pin_net = {}
    for p in want['parts']:
        for num, net in p['nets'].items():
            pin_net['%s.%s' % (p['ref'], num)] = net
    errors = []
    seen = set()
    for name, pins in got.items():
        for pin in pins:
            seen.add(pin)
            w = pin_net.get(pin, 'YOK')
            if name.startswith('unconnected-'):
                if w is not None:
                    errors.append('%s bağlantısız çıktı, beklenen %s' % (pin, w))
            elif w != name:
                errors.append('%s ağ %s, beklenen %s' % (pin, name, w))
    missing = [p for p, n in pin_net.items() if p not in seen]
    named = [n for n in got if not n.startswith('unconnected-')]
    print('KiCad ağ sayısı (adlı):', len(named), '| tasarım ağı:', len(want['nets']), '| pin:', len(seen), '/', len(pin_net))
    for e in errors + ['eksik pin ' + m for m in missing]:
        print('HATA', e)
    if errors or missing or len(named) != len(want['nets']):
        sys.exit(1)
    print('ağ listesi tasarımla birebir aynı')


if __name__ == '__main__':
    main()
