#!/usr/bin/env python3
"""dmc4-nx (2026-12-18): which variants of a pipeline list a DKSH cache lacks (their draws start with the generic variant,
banjo_deko3d_async_variants). Compiles nothing.

    python tools/dksh_cache_missing.py --list LIST --cache deko3d_shaders.bin [--ps HASH,...] [--vs HASH,...]
        [--glsl out/deko3d_shaders/glsl_opt]

Each record's own pipeline only. One line a missing variant, then the counts.
"""
import argparse
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import deko3d_variant_cache as V  # noqa: E402


def keys_of(path):
    """The cache's keys without unpacking its records."""
    data = open(path, 'rb').read()
    version = struct.unpack_from('<I', data, 4)[0]
    at = 24 + (4 + struct.unpack_from('<I', data, 24)[0] if version == 2 else 0)
    keys = set()
    while at + 12 <= len(data):
        key, size = struct.unpack_from('<QI', data, at)
        keys.add(key)
        at += 12 + size
    return keys


ap = argparse.ArgumentParser()
ap.add_argument('--list', required=True)
ap.add_argument('--cache', required=True)
ap.add_argument('--ps', default='')
ap.add_argument('--vs', default='')
ap.add_argument('--glsl', default=os.path.join(V.ROOT, 'out', 'deko3d_shaders', 'glsl_opt'))
a = ap.parse_args()
want = {'ps': {h.upper() for h in a.ps.split(',') if h}, 'vs': {h.upper() for h in a.vs.split(',') if h}}
keys = keys_of(a.cache)
raw = V.read_raw_inputs(a.list, a.glsl) if hasattr(V, 'read_raw_inputs') else {}
texts = {}


def text(prefix, h):
    if (prefix, h) not in texts:
        p = os.path.join(a.glsl, f'{prefix}_{h}.glsl')
        texts[prefix, h] = open(p, encoding='utf-8', newline='').read() if os.path.isfile(p) else None
    return texts[prefix, h]


seen, have, miss = set(), 0, 0
for (vs, ps), spec in V.read_list(a.list, False, primary_only=True):
    if (want['ps'] and ps not in want['ps']) or (want['vs'] and vs not in want['vs']):
        continue
    vt, pt = text('vs', vs), text('ps', ps) if int(ps, 16) else None
    for prefix, h, t in (('vs', vs, vt), ('ps', ps, pt)):
        if t is None:
            continue
        s = V.stage_spec(prefix, spec, vt, pt, int(ps, 16) != 0)
        options = [s]
        if prefix == 'vs':  # the raw inputs' constants of the shader's layouts: every one, not the variant without them
            r = raw.get(h) or raw.get(int(h, 16)) if raw else None
            full = [{**s, **w} for w in (r if isinstance(r, (list, tuple, set)) else [r] if r else []) if isinstance(w, dict)]
            options = full or options
        defs = [V.variant_defines(V.spec_defaults(t), o) for o in options]
        k = [V.fnv1a64(V.variant_text(t, d).encode('utf-8')) for d in defs]
        if (prefix, h, k[-1]) in seen:
            continue
        seen.add((prefix, h, k[-1]))
        if all(x in keys for x in k):
            have += 1
        else:
            miss += 1
            print(f'missing {prefix}_{h}', ' '.join(l.split('_ID_')[1] for l in defs[-1].splitlines())[:300])
print(f'{have} variants in the cache, {miss} missing ({len(keys)} in {a.cache})')
