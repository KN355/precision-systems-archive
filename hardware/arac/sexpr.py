"""Küçük S-ifadesi okuyucu/yazıcı (KiCad dosyaları için)."""
import re

_TOK = re.compile(r'\s*(?:(\()|(\))|("(?:[^"\\]|\\.)*")|([^\s()"]+))')
BS = chr(92)


class Sym(str):
    """Tırnaksız simge (anahtar sözcük)."""


def _unq(s):
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch == BS and i + 1 < len(s):
            nx = s[i + 1]
            out.append({'n': '\n', 't': '\t'}.get(nx, nx))
            i += 2
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def parse(text):
    stack, cur = [], []
    pos = 0
    n = len(text)
    while pos < n:
        m = _TOK.match(text, pos)
        if not m:
            if text[pos:].strip() == '':
                break
            raise ValueError('ayrıştırma hatası: %r' % text[pos:pos + 40])
        pos = m.end()
        o, c, s, a = m.groups()
        if o:
            stack.append(cur)
            cur = []
        elif c:
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif s is not None:
            cur.append(_unq(s[1:-1]))
        elif a is not None:
            cur.append(Sym(a))
    return cur[0] if len(cur) == 1 else cur


def q(s):
    s = str(s).replace(BS, BS + BS).replace('"', BS + '"').replace('\n', BS + 'n')
    return '"' + s + '"'


def dump(e, ind=0):
    if isinstance(e, list):
        if not e:
            return '()'
        if all(not isinstance(x, list) for x in e):
            return '(' + ' '.join(dump(x) for x in e) + ')'
        head, rest = [], []
        for i, x in enumerate(e):
            if isinstance(x, list):
                rest = e[i:]
                break
            head.append(dump(x))
        pad = '\t' * (ind + 1)
        return '(' + ' '.join(head) + ''.join('\n' + pad + dump(x, ind + 1) for x in rest) + ')'
    if isinstance(e, Sym):
        return str(e)
    if isinstance(e, bool):
        return 'yes' if e else 'no'
    if isinstance(e, int):
        return str(e)
    if isinstance(e, float):
        s = ('%.4f' % e).rstrip('0').rstrip('.')
        return '0' if s in ('-0', '') else s
    return q(e)


def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]


def first(e, key):
    r = find(e, key)
    return r[0] if r else None
