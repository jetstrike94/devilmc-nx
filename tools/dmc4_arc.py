#!/usr/bin/env python3
"""dmc4-nx (2026-12-17): Devil May Cry 4's MT Framework archives (.arc): list, extract, and scan for shader containers.

The Xbox 360 form, big-endian (read from the game's own files; nothing of the game is in this repository):

    header   4 bytes  "\\0CRA"
             u16      version (17 on this disc)
             u16      entry count
    entry    char[64] name (backslash paths, no extension: the type hash says the kind), zero padded
             u32      type hash
             u32      compressed size
             u32      decompressed size in the low 29 bits (the top bits are flags)
             u32      offset of the zlib stream in the archive

    python tools/dmc4_arc.py list   <file.arc> ...
    python tools/dmc4_arc.py extract <file.arc> --out DIR
    python tools/dmc4_arc.py shaders <game folder> --out out/renut_shader_dump [--known DIR] [--census FILE]

`shaders` looks inside every entry of every archive (and every loose file) for Xenos shader containers (the first word
0x102A11xx, the form tools/renut_shader_dump.py reads from the image) and writes each unique one the way that tool
names them, so out/renut_shader_dump is one folder for the shader package. Game data: never committed or distributed.

The effect files (nativeXenon/system/xfshader/*.bfx, magic "\\0XFB", version 0x2003) hold every shader the game draws
with (2,140 containers). They are NOT whole containers: each section of the file is its virtual part (the container
headers, packed one after another with the effect's tables) followed by its physical part (the microcode blocks). The
game's loader (sub_828776A0) hands XGRegisterVertexShader / XGRegisterPixelShader the header and its block separately,
and Renut keys a shader by XXH3 of header + block (hooks/shader.cpp RegisterGuestShader). The first dump took the
bytes after each header as its block (renut_shader_dump.extract_containers): 2,195 of 2,199 "shaders" were headers of
the next shaders read as microcode, which also crashed XenosRecomp (2026-12-17, docs/dmc4-notes.md 2.1). The layout:

    u32 "\\0XFB"   u16 version 0x2003   u16 sections   u32 n   u32 ?   n x 8 bytes (an id and a name hash)
    section 0: u32 virtual size, u32 physical size, u32 (a pointer the loader fills)
    sections 1..: u32 hash, u32 virtual size, u32 physical size, u32 (pointer)
    then for each section: its virtual part, then its physical part

Within a section the blocks follow in the order of their headers, each at a multiple of 32 bytes from the physical
part's start, as long as its header's physicalSize. Every one of the 2,140 starts with a whole control-flow program
(xfb_microcode_ok below), which is checked as the shaders are written.
"""
import argparse
import os
import struct
import sys
import zlib

MAGIC = b"\0CRA"


def read_entries(data):
    if data[:4] != MAGIC:
        raise ValueError("not an MT Framework archive (magic %r)" % data[:4])
    version, count = struct.unpack_from(">HH", data, 4)
    entries = []
    for i in range(count):
        off = 8 + i * 80
        name = data[off:off + 64].split(b"\0")[0].decode("latin-1")
        typ, csize, dsize, doff = struct.unpack_from(">IIII", data, off + 64)
        entries.append((name, typ, csize, dsize & 0x1FFFFFFF, dsize >> 29, doff))
    return version, entries


def entry_bytes(data, e):
    name, typ, csize, dsize, flags, doff = e
    raw = data[doff:doff + csize]
    if csize == dsize:
        return raw
    try:
        return zlib.decompress(raw)
    except zlib.error:
        return zlib.decompressobj(-15).decompress(raw)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import renut_shader_dump  # noqa: E402  the base's container reader: the same bounds checks and file names


def cmd_list(a):
    for p in a.files:
        data = open(p, "rb").read()
        version, entries = read_entries(data)
        print("%s: version %d, %d entries" % (p, version, len(entries)))
        for e in entries:
            print("  %08X %9d %9d %d  %s" % (e[1], e[2], e[3], e[4], e[0]))


def cmd_extract(a):
    data = open(a.file, "rb").read()
    version, entries = read_entries(data)
    for e in entries:
        out = os.path.join(a.out, e[0].replace("\\", os.sep) + ".%08X" % e[1])
        os.makedirs(os.path.dirname(out), exist_ok=True)
        open(out, "wb").write(entry_bytes(data, e))
    print("%d entries to %s" % (len(entries), a.out))


def xfb_sections(d):
    """[(virtual start, virtual size, physical start, physical size)] of an XFB effect file."""
    nsec = struct.unpack_from(">H", d, 6)[0]
    n = struct.unpack_from(">I", d, 8)[0]
    o = 0x10 + n * 8
    desc = [struct.unpack_from(">II", d, o)]
    o += 12
    for _ in range(nsec - 1):
        desc.append(struct.unpack_from(">II", d, o + 4))
        o += 16
    out = []
    for v, p in desc:
        out.append((o, v, o + v, p))
        o += v + p
    if o != len(d):
        raise ValueError("XFB sections end at 0x%X, the file at 0x%X" % (o, len(d)))
    return out


def xfb_containers(d):
    """[(header offset, the container as the loader registers it: its header, then its microcode block)]."""
    out = []
    headers = renut_shader_dump.find_shader_headers(d)
    for vs, vsz, ps, psz in xfb_sections(d):
        o = 0
        for h in headers:
            if not (vs <= h < vs + vsz):
                continue
            v, p = struct.unpack_from(">II", d, h + 4)
            o = (o + 31) // 32 * 32
            if o + p > psz:
                raise ValueError("the block of the header at 0x%X runs past its section" % h)
            out.append((h, d[h:h + v] + d[ps + o:ps + o + p]))
            o += p
    return out


def xfb_microcode_ok(container):
    """True when the container's microcode starts with a whole control-flow program: an *_end exec, every exec inside
    the code, and nothing but zeros after the furthest one (383 of 400 shadow-nx shaders pass; the rest use loops)."""
    v = struct.unpack_from(">I", container, 4)[0]
    so = struct.unpack_from(">I", container, 0x18)[0]
    po, ps = struct.unpack_from(">II", container, so)
    code = container[v + po:v + po + ps]
    n = len(code) // 12
    if n == 0 or len(code) % 12:
        return False
    limit, far, i = n, 0, 0
    while i < limit:
        w0, w1, w2 = struct.unpack_from(">III", code, i * 12)
        for ins in (w0 | ((w1 & 0xFFFF) << 32), (w1 >> 16) | (w2 << 16)):
            op = (ins >> 44) & 0xF
            if op in (1, 2, 3, 4, 5, 6, 13, 14):  # the exec forms
                addr, cnt = ins & 0xFFF, (ins >> 12) & 7
                if addr == 0 or addr + cnt > n:
                    return False
                limit = min(limit, addr)
                far = max(far, addr + cnt)
                if op in (2, 4, 6, 14):  # *_end
                    return far <= n and not any(code[far * 12:])
        i += 1
    return False


def write_container(blob, out_dir, found):
    kind = "vs" if struct.unpack_from(">I", blob, 0)[0] & 1 else "ps"
    path = os.path.join(out_dir, "%s_%s.bin" % (kind, renut_shader_dump.xxhash.xxh3_64_hexdigest(blob)))
    if not os.path.exists(path):
        with open(path, "wb") as fh:
            fh.write(blob)
    found[kind] += 1


def cmd_shaders(a):
    os.makedirs(a.out, exist_ok=True)
    census = []
    files = 0
    total = {"vs": 0, "ps": 0}
    for dp, dn, fn in os.walk(a.game):
        for f in sorted(fn):
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, a.game)
            if f.lower().endswith((".xma", ".wmv", ".xex")) or rel.startswith("$"):
                continue  # the movies and music hold no shader; default.xex is the image (renut_shader_dump --image)
            data = open(p, "rb").read()
            files += 1
            bufs = []
            if data[:4] == MAGIC:
                try:
                    version, entries = read_entries(data)
                    for e in entries:
                        try:
                            bufs.append((rel + ":" + e[0], entry_bytes(data, e)))
                        except Exception as ex:  # noqa: BLE001
                            census.append("ERROR %s:%s %s" % (rel, e[0], ex))
                except ValueError as ex:
                    census.append("ERROR %s %s" % (rel, ex))
            else:
                bufs.append((rel, data))
            for where, buf in bufs:
                found = {"vs": 0, "ps": 0}
                if buf[:4] == b"\0XFB":
                    bad = 0
                    for h, blob in xfb_containers(buf):
                        if not xfb_microcode_ok(blob):
                            bad += 1
                            census.append("BAD MICROCODE %s @0x%X" % (where, h))
                            continue
                        write_container(blob, a.out, found)
                    if bad:
                        print("%s: %d containers whose microcode did not check out (not written)" % (where, bad))
                else:
                    renut_shader_dump.extract_containers(buf, a.out, False, found)
                if found["vs"] or found["ps"]:
                    census.append("%6d vs %6d ps  %s" % (found["vs"], found["ps"], where))
                    total["vs"] += found["vs"]; total["ps"] += found["ps"]
    unique = len([n for n in os.listdir(a.out) if n.endswith(".bin")])
    print("%d files read; %d vertex and %d pixel containers found; %d unique in %s"
          % (files, total["vs"], total["ps"], unique, a.out))
    if a.census:
        with open(a.census, "w") as fh:
            fh.write("\n".join(census) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("files", nargs="+"); p.set_defaults(fn=cmd_list)
    p = sub.add_parser("extract"); p.add_argument("file"); p.add_argument("--out", required=True)
    p.set_defaults(fn=cmd_extract)
    p = sub.add_parser("shaders"); p.add_argument("game"); p.add_argument("--out", required=True)
    p.add_argument("--known"); p.add_argument("--census"); p.set_defaults(fn=cmd_shaders)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
