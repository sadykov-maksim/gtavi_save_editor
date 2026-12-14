# Adapted from Save Garage, Copyright (C) 2026 NotHGM. GPL v3 + NOTICE.
# Modified 2026-12-14: only stat helpers retained for local editor.
import json, math, re
import money
M32=0xffffffff
joaat=money.joaat


class SaveError(money.SaveError):
    pass

STAT_PATH = ('$0x7a47cb05', '$0x0635cbd9')

GROUP_TYPES = {
    '$0x085ee24c': 'int32', '$0x0d49085d': 'float', '$0x77096582': 'bool', '$0x21b27639': 'bool',
    '$0x456ae73c': 'u8', '$0xa17a2c2b': 'int16', '$0x40ee3695': 'u32', '$0x97232209': 'int64', '$0x35e4daa8': 'int64',
}

TYPE_RANGE = {'int32': (0, 2**31 - 1), 'u32': (0, 2**32 - 1), 'int64': (0, 2**63 - 1), 'int16': (0, 2**15 - 1),
              'u8': (0, 127), 'float': (0.0, 1e12)}

MONEY_GROUP = '$0x97232209'

MONEY_BASES = (money.STAT_CHECKING, money.STAT_CASH_PLUS_CHECKING, money.STAT_SAVINGS, money.STAT_CASH, money.STAT_STASH)

VAL_RE = re.compile(rb'"\$0x450ce2f0":(?:\{"\$content":"[a-z0-9_]+","\$data":)?\[')

def _arr(x):
    if isinstance(x, dict):
        return x.get('$data') or []
    return x or []

def stat_rows(sec_txt):
    """-> (groups, tables). groups: {key: {type, base, qual, owner, value}}; tables: {base, qual, owner} hash lists."""
    root = json.loads(sec_txt)[STAT_PATH[0]][STAT_PATH[1]]
    groups = {}
    for g, t in GROUP_TYPES.items():
        v = root.get(g)
        if not isinstance(v, dict):
            continue
        cols = [_arr(v.get(k)) for k in (K_BASE, K_QUAL, K_OWNER, K_VAL)]
        if any(len(c) != len(cols[0]) for c in cols):
            raise SaveError('layout_changed')
        groups[g] = {'type': t, 'base': cols[0], 'qual': cols[1], 'owner': cols[2], 'value': cols[3]}
    tables = {k: [h & M32 for h in _arr(root.get(key))] for k, key in (('base', T_BASE), ('qual', T_QUAL), ('owner', T_OWNER))}
    return groups, tables

def money_bases(names=None):
    """The base indexes of the stats money.py keeps in step, in a save whose base-name table is names (tables['base']):
    found by name, as money.py finds them; MONEY_BASES without the table."""
    if names is None:
        return MONEY_BASES
    sb = money.stash_base(names)
    return tuple(i for i in (*money.money_bases(names).values(), sb) if i is not None)

def is_protected(group, base_index, bases=MONEY_BASES):
    """Whether a stats row is one of money.py's mirrors, which are never edited here. bases: money_bases() of the save."""
    return group == MONEY_GROUP and base_index in bases

def _fmt(t, v):
    if t == 'bool':
        return b'true' if v else b'false'
    if t == 'float':
        return b'%.6f' % v
    return b'%d' % v

def _parse_tok(t, tok):
    tok = tok.strip()
    if t == 'bool':
        if tok in (b'true', b'false'):
            return tok == b'true'
        raise SaveError('verify_failed')
    return float(tok) if t == 'float' else int(tok)

def _same(t, a, b):
    if t == 'bool':
        return bool(a) == bool(b)
    if t == 'float':
        return abs(float(a) - float(b)) <= max(1e-6, abs(float(b)) * 1e-6)
    return int(a) == int(b)

def coerce(t, v):
    """Check a new value against the stat's type and return it in the right Python type."""
    if t == 'bool':
        if isinstance(v, bool):
            return v
        if v in (0, 1):
            return bool(v)
        raise SaveError('bad_value')
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise SaveError('bad_value')
    lo, hi = TYPE_RANGE[t]
    if t == 'float':
        f = float(v)
        if not math.isfinite(f) or not lo <= f <= hi:
            raise SaveError('out_of_range')
        return f
    if isinstance(v, float) and not v.is_integer():
        raise SaveError('bad_value')
    i = int(v)
    if not lo <= i <= hi:
        raise SaveError('out_of_range')
    return i

def _val_span(txt, group, count):
    """(start, end) of the value array of one stats group inside the section text."""
    key = b'"%s":' % group.encode()
    g = txt.find(key)
    if g < 0 or txt.find(key, g + 1) >= 0:
        raise SaveError('layout_changed')
    k = txt.find(b'"$0x450ce2f0":', g)
    m = VAL_RE.match(txt, k) if k >= 0 else None
    if not m:
        raise SaveError('layout_changed')
    s = m.end()
    e = txt.index(b']', s)
    if (txt[s:e].count(b',') + 1 if e > s else 0) != count:
        raise SaveError('layout_changed')
    return s, e

LIFETIME_EARNED = 0xd5188146

EARN_SOURCES = {joaat(q) for q in ('tasks', 'robberies', 'safe', 'till', 'pickups')}

def _apply_stats(txt, changes):
    groups, tables = stat_rows(txt)
    prot = money_bases(tables['base'])
    final, explicit_total, log = {}, set(), []
    for ch in changes:
        g = ch.get('group')
        G = groups.get(g)
        r = int(ch['row'])
        if not G or not 0 <= r < len(G['value']):
            raise SaveError('stale_item')
        if (G['base'][r], G['qual'][r], G['owner'][r]) != (int(ch['base']), int(ch['qual']), int(ch['owner'])):
            raise SaveError('stale_item')
        if not _same(G['type'], G['value'][r], ch['value']):
            raise SaveError('stale_item')
        if is_protected(g, G['base'][r], prot):
            raise SaveError('protected_stat')
        nv = coerce(G['type'], ch['newValue'])
        if _same(G['type'], nv, G['value'][r]):
            continue
        final[(g, r)] = nv
        if G['owner'][r] == 0:
            explicit_total.add((g, r))
        log.append({'what': 'stat', 'group': g, 'row': r, 'label': ch.get('label') or '', 'from': G['value'][r], 'to': nv})

    # Keep the game-wide total (owner 0) equal to Lucia + Jason, but only where it was equal before the edit.
    where = {}
    for g, G in groups.items():
        for r in range(len(G['value'])):
            where[(g, G['base'][r], G['qual'][r], G['owner'][r])] = r
    for (g, r) in list(final):
        G = groups[g]
        if G['type'] == 'bool' or G['owner'][r] not in (1, 2):
            continue
        k = (g, G['base'][r], G['qual'][r])
        r0, r1, r2 = (where.get(k + (o,)) for o in (0, 1, 2))
        if None in (r0, r1, r2) or (g, r0) in explicit_total:
            continue
        v0, v1, v2 = (G['value'][x] for x in (r0, r1, r2))
        if not _same(G['type'], v0, v1 + v2):
            continue
        total = coerce(G['type'], final.get((g, r1), v1) + final.get((g, r2), v2))
        if not _same(G['type'], total, v0):
            final[(g, r0)] = total
            log.append({'what': 'stat_total', 'group': g, 'row': r0, 'from': v0, 'to': total})

    # keep the money-earned totals in step with the sources edited (unless a total was edited itself)
    A, Q = tables['base'], tables['qual']
    delta = {1: 0, 2: 0}
    for (g, r), nv in list(final.items()):
        G = groups[g]
        if A[G['base'][r]] == LIFETIME_EARNED and G['qual'][r] and Q[G['qual'][r]] in EARN_SOURCES and G['owner'][r] in (1, 2):
            delta[G['owner'][r]] += nv - G['value'][r]
    if delta[1] or delta[2]:
        for g, G in groups.items():
            for r in range(len(G['value'])):
                if A[G['base'][r]] != LIFETIME_EARNED or G['qual'][r] != 0 or (g, r) in final:
                    continue
                o = G['owner'][r]
                add = delta[1] + delta[2] if o == 0 else delta.get(o, 0)
                if add:
                    nv = coerce(G['type'], max(0, G['value'][r] + add))
                    final[(g, r)] = nv
                    log.append({'what': 'stat_total', 'group': g, 'row': r, 'from': G['value'][r], 'to': nv})

    for g in sorted({g for g, _ in final}):
        G = groups[g]
        s, e = _val_span(txt, g, len(G['value']))
        toks = txt[s:e].split(b',')
        for (gg, r), nv in final.items():
            if gg != g:
                continue
            if not _same(G['type'], _parse_tok(G['type'], toks[r]), G['value'][r]):
                raise SaveError('verify_failed')
            toks[r] = _fmt(G['type'], nv)
        txt = txt[:s] + b','.join(toks) + txt[e:]
    return txt, log
K_BASE, K_QUAL, K_OWNER, K_VAL = '$0x92f37a48', '$0x4d20ff5b', '$0x46be9d78', '$0x450ce2f0'
T_BASE, T_QUAL, T_OWNER = '$0x50983a95', '$0x592f1d24', '$0xe93457ea'
