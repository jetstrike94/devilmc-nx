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
