"""KiCad kütüphanelerinden sembol okuma: türetilmiş (extends) sembolleri düzleştirir, pin listesini verir."""
import copy
import os
from sexpr import parse, find, first, Sym

KICAD = r'C:/Users/kaenn/AppData/Local/Programs/KiCad/10.0/share/kicad'
_LIB = {}


def _lib(name):
    if name not in _LIB:
        with open(os.path.join(KICAD, 'symbols', name + '.kicad_sym'), encoding='utf-8') as f:
            tree = parse(f.read())
        _LIB[name] = {s[1]: s for s in find(tree, 'symbol')}
    return _LIB[name]


def _rename_units(sym, old, new):
    for u in find(sym, 'symbol'):
        if isinstance(u[1], str) and u[1].startswith(old + '_'):
            u[1] = new + u[1][len(old):]


def symbol(lib_id):
    """'Lib:Ad' için düzleştirilmiş sembol ağacını döndürür (ad 'Lib:Ad' olur)."""
    lib, name = lib_id.split(':', 1)
    syms = _lib(lib)
    s = copy.deepcopy(syms[name])
    ext = first(s, 'extends')
    if ext:
        base = copy.deepcopy(syms[ext[1]])
        while first(base, 'extends'):
            base = copy.deepcopy(syms[first(base, 'extends')[1]])
        _rename_units(base, base[1], name)
        props = {p[1]: p for p in find(s, 'property')}
        out = [Sym('symbol'), name]
        for x in base[2:]:
            if isinstance(x, list) and x and x[0] == 'property' and x[1] in props:
                out.append(props.pop(x[1]))
            else:
                out.append(x)
        # tabanda olmayan ek özellikler
        idx = max(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == 'property') + 1
        for p in props.values():
            out.insert(idx, p)
            idx += 1
        s = out
    s[1] = lib_id
    return s


def pins(sym):
    """[(numara, ad, tür, x, y, açı, birim)] — koordinatlar sembol uzayında (y yukarı)."""
    out = []
    for u in find(sym, 'symbol'):
        parts = str(u[1]).rsplit('_', 2)
        unit, style = int(parts[-2]), int(parts[-1])
        if style > 1:
            continue
        for p in find(u, 'pin'):
            at = first(p, 'at')
            nm = first(p, 'name')[1]
            num = first(p, 'number')[1]
            out.append((num, nm, str(p[1]), float(at[1]), float(at[2]), float(at[3]) if len(at) > 3 else 0.0, unit))
    return out


def prop(sym, key):
    for p in find(sym, 'property'):
        if p[1] == key:
            return p[2]
    return None


def footprint_exists(fp):
    lib, name = fp.split(':', 1)
    return os.path.exists(os.path.join(KICAD, 'footprints', lib + '.pretty', name + '.kicad_mod'))


if __name__ == '__main__':
    import sys
    for lid in sys.argv[1:]:
        s = symbol(lid)
        print('==', lid, '| fp:', prop(s, 'Footprint'))
        for p in sorted(pins(s), key=lambda t: (t[6], t[3], -t[4])):
            print('   %s:%s:%s @%g,%g r%g u%d' % p)
