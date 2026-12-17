#!/usr/bin/env python3
"""dmc4-nx (2026-12-17): the game's movies and streamed sounds, from their headers alone (no decoding, no FFmpeg).

Movies: nativeXenon/movie/**/*.wmv, ASF. From the header object: the file properties (play duration, preroll, packet
size, max bitrate) and each stream's type and format (video: the BITMAPINFOHEADER's size and FourCC; audio: the
WAVEFORMATEX's tag, channels, rate and byte rate).

Sounds: nativeXenon/sound/**/*.xma, RIFF WAVE. The fmt chunk's tag (0x165 XMA1, 0x166 XMA2), channels (XMA1: per
stream), rate; the data chunk's size (2048-byte packets); the seek and loop chunks' presence.

Writes a table per file and a summary to stdout.

  python -I tools/dmc4_media_census.py [--game D:/360ports/X360-Games/DMC4/game] > out/dmc4_media_census.txt
"""
import argparse
import collections
import os
import struct
import uuid

HEADER = uuid.UUID('75B22630-668E-11CF-A6D9-00AA0062CE6C').bytes_le
FILEPROPS = uuid.UUID('8CABDCA1-A947-11CF-8EE4-00C00C205365').bytes_le
STREAMPROPS = uuid.UUID('B7DC0791-A9B7-11CF-8EE6-00C00C205365').bytes_le
VIDEO = uuid.UUID('BC19EFC0-5B4D-11CF-A8FD-00805F5C442B').bytes_le
AUDIO = uuid.UUID('F8699E40-5B4D-11CF-A8FD-00805F5C442B').bytes_le
EXT_STREAM = uuid.UUID('14E6A5CB-C672-4332-8399-A96952065B5A').bytes_le
HDR_EXT = uuid.UUID('5FBF03B5-A92E-11CF-8EE3-00C00C205365').bytes_le


def asf_info(path):
    with open(path, 'rb') as f:
        head = f.read(16 + 8 + 6)
        if head[:16] != HEADER:
            return None
        size = struct.unpack_from('<Q', head, 16)[0]
        n = struct.unpack_from('<I', head, 24)[0]
        body = f.read(size - 30)
    info = {'streams': [], 'fps': None}
    off = 0
    for _ in range(n):
        guid = body[off:off + 16]
        osz = struct.unpack_from('<Q', body, off + 16)[0]
        data = body[off + 24:off + osz]
        if guid == FILEPROPS:
            play, send, preroll, flags, minp, maxp, maxbr = struct.unpack_from('<QQQIIII', data, 40)
            info['duration'] = play / 1e7 - preroll / 1e3
            info['packet'] = minp
            info['maxbr'] = maxbr
        elif guid == STREAMPROPS:
            stype = data[:16]
            tsd_len = struct.unpack_from('<I', data, 40)[0]
            num = struct.unpack_from('<H', data, 48)[0] & 0x7F
            tsd = data[54:54 + tsd_len]
            if stype == VIDEO:
                w, h = struct.unpack_from('<II', tsd, 0)
                four = tsd[11 + 16:11 + 20].decode('latin-1')
                info['streams'].append(('video', num, '%s %dx%d' % (four, w, h)))
            elif stype == AUDIO:
                tag, ch, rate, bps = struct.unpack_from('<HHII', tsd, 0)
                names = {0x160: 'WMA1', 0x161: 'WMA2', 0x162: 'WMAPro', 0x163: 'WMALossless', 0x1: 'PCM'}
                info['streams'].append(('audio', num, '%s %d ch %d Hz %d kbit/s' % (
                    names.get(tag, '0x%X' % tag), ch, rate, bps * 8 // 1000)))
            else:
                info['streams'].append(('other', num, ''))
        elif guid == HDR_EXT:
            ext = data[22:]
            eo = 0
            while eo + 24 <= len(ext):
                eg = ext[eo:eo + 16]
                es = struct.unpack_from('<Q', ext, eo + 16)[0]
                if es < 24:
                    break
                if eg == EXT_STREAM:
                    avg_tpf = struct.unpack_from('<Q', ext, eo + 24 + 56)[0]
                    if avg_tpf:
                        info['fps'] = 1e7 / avg_tpf
                eo += es
        off += osz
    return info


def riff_xma(path):
    with open(path, 'rb') as f:
        d = f.read()
        total = len(d)
    if d[:4] != b'RIFF' or d[8:12] != b'WAVE':
        return None
    off = 12
    info = {'chunks': []}
    while off + 8 <= len(d):
        cid = d[off:off + 4]
        csz = struct.unpack_from('<I', d, off + 4)[0]
        info['chunks'].append(cid.decode('latin-1'))
        c = d[off + 8:off + 8 + csz]
        if cid == b'fmt ':
            tag = struct.unpack_from('<H', c, 0)[0]
            info['tag'] = tag
            if tag == 0x165:  # XMAWAVEFORMAT: tag, bits, encode opts, largest skip, num streams, loop, streams[]
                nst = struct.unpack_from('<H', c, 8)[0]
                chans = 0
                rate = 0
                for i in range(nst):
                    so = 12 + i * 20
                    psb, rate, ls, le, sub, ch, cmask = struct.unpack_from('<IIIIBBH', c, so)
                    chans += ch
                info['ch'] = chans
                info['rate'] = rate
                info['streams'] = nst
            else:
                tag, ch, rate = struct.unpack_from('<HHI', c, 0)
                info['ch'] = ch
                info['rate'] = rate
        elif cid == b'data':
            info['data'] = csz
        elif cid == b'XMA2':
            # the XDK's own big-endian XMA2WAVEFORMAT (xma2encode): version, streams, reserved, loop count, loop
            # begin / end, rate, encode options, bytes a second, block size, samples encoded / in source, blocks,
            # then per stream channels, reserved, channel mask
            ver, nst, _r, loops, lb, le, rate, eo, bps, bsz, enc, src, nblk = struct.unpack_from('>BBBBIIIIIIIII', c, 0)
            info['tag'] = 0x10000
            info['rate'] = rate
            info['ch'] = sum(c[40 + 4 * k] for k in range(nst))
            info['samples'] = src
            info['loop'] = loops != 0 or le > 0
        off += 8 + csz + (csz & 1)
    info['size'] = total
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', default='D:/360ports/X360-Games/DMC4/game')
    a = ap.parse_args()
    root = os.path.join(a.game, 'nativeXenon')
    movies = []
    sounds = []
    for dp, dn, fn in os.walk(root):
        for n in fn:
            p = os.path.join(dp, n)
            if n.lower().endswith('.wmv'):
                movies.append(p)
            elif n.lower().endswith('.xma'):
                sounds.append(p)
    movies.sort()
    sounds.sort()
    print('# Movies (%d)' % len(movies))
    kinds = collections.Counter()
    tot_size = tot_dur = 0
    for p in movies:
        i = asf_info(p)
        sz = os.path.getsize(p)
        tot_size += sz
        if not i:
            print('%-60s not ASF' % os.path.relpath(p, root))
            continue
        tot_dur += i.get('duration', 0)
        st = '; '.join(s[2] for s in i['streams'])
        kinds[st] += 1
        print('%-58s %8.1f s %7.2f MB %5.1f Mbit/s %s fps  %s' % (
            os.path.relpath(p, root).replace('\\', '/'), i.get('duration', 0), sz / 1e6,
            sz * 8 / max(i.get('duration', 1), 0.01) / 1e6, '%.3f' % i['fps'] if i['fps'] else '?', st))
    print('# %d movies, %.1f MB, %.1f minutes' % (len(movies), tot_size / 1e6, tot_dur / 60))
    for k, v in kinds.most_common():
        print('#   %4d  %s' % (v, k))
    print()
    print('# Sounds (%d)' % len(sounds))
    skinds = collections.Counter()
    ssize = 0
    sdur = 0.0
    for p in sounds:
        i = riff_xma(p)
        if not i:
            print('%-60s not RIFF' % os.path.relpath(p, root))
            continue
        ssize += i['size']
        tagname = {0x165: 'XMA1', 0x166: 'XMA2', 0x10000: 'XMA2 chunk'}.get(i.get('tag'), '0x%X' % i.get('tag', 0))
        key = '%s %d ch %d Hz' % (tagname, i.get('ch', 0), i.get('rate', 0))
        skinds[key] += 1
        dur = i.get('samples', 0) / max(i.get('rate', 1), 1)
        sdur += dur
        print('%-58s %8.2f MB %7.1f s  %s%s  chunks %s' % (os.path.relpath(p, root).replace('\\', '/'), i['size'] / 1e6,
                                                         dur, key, ' loop' if i.get('loop') else '', ','.join(i['chunks'])))
    print('# %d sounds, %.1f MB, %.1f minutes' % (len(sounds), ssize / 1e6, sdur / 60))
    folders = collections.defaultdict(lambda: [0, 0, 0.0])
    for p in sounds:
        k = os.path.relpath(p, root).replace('\\', '/').split('/')
        k = '/'.join(k[:3])
        folders[k][0] += 1
        folders[k][1] += os.path.getsize(p)
    for k, v in sorted(folders.items()):
        print('#   %-30s %4d files %7.1f MB' % (k, v[0], v[1] / 1e6))
    for k, v in skinds.most_common():
        print('#   %4d  %s' % (v, k))


if __name__ == '__main__':
    main()
