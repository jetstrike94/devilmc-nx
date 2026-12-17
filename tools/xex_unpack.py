#!/usr/bin/env python3
"""shadow-nx (2026-12-12): unpacks an XEX2's loaded image (decrypted, decompressed) in pure Python 3.8+.

The image the code generator writes to out/renut_image.bin (REXGLUE_DUMP_IMAGE), made without the C++ toolchain:
the base's Python tools that read only the image (the shader container scans, the .pdata function list, the import
list, signature searches) can run before rexglue.exe is built. No dependencies: AES-128 and LZX are written here.

    python tools/xex_unpack.py <default.xex> [-o out/renut_image.bin] [--selftest]

What it does, as the SDK's XexModule does (Xenia's xex_module.cc, ReadImage*):
  1. The session key: the security info's AES key (offset 0x150) decrypted with the retail XEX2 key (AES-ECB); the
     development key (zero) is tried when the retail one gives no PE image.
  2. The data at the PE offset decrypted with AES-128-CBC (IV 0) when encryption_type is 1.
  3. compression 1 (basic): runs of data and zeros; compression 2 (normal): the blocks' 2-byte-sized chunks
     joined and LZX-decoded with the header's window into image_size bytes.
Only reads the game's file; writes the image where it is told (never committed: out/ is in .gitignore).
"""
import argparse
import hashlib
import os
import struct
import sys
import time

# ----------------------------------------------------------------------------------------------------------------
# AES-128 (decryption, T-table form of rijndael-alg-fst)
# ----------------------------------------------------------------------------------------------------------------

def _xtime(a):
    a <<= 1
    return (a ^ 0x11B) & 0xFF if a & 0x100 else a


def _mul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a = _xtime(a)
        b >>= 1
    return r


def _make_sbox():
    """The multiplicative inverse in GF(2^8), then the affine map."""
    sbox = []
    for x in range(256):
        inv = 0
        if x:
            for y in range(1, 256):
                if _mul(x, y) == 1:
                    inv = y
                    break
        s = inv
        for k in range(1, 5):
            s ^= ((inv << k) | (inv >> (8 - k))) & 0xFF
        sbox.append(s ^ 0x63)
    return sbox


SBOX = _make_sbox()
INV_SBOX = [0] * 256
for _i, _v in enumerate(SBOX):
    INV_SBOX[_v] = _i


def _ror(w, n):
    return ((w >> n) | (w << (32 - n))) & 0xFFFFFFFF


TD0 = []
for _x in range(256):
    _s = INV_SBOX[_x]
    TD0.append((_mul(_s, 14) << 24) | (_mul(_s, 9) << 16) | (_mul(_s, 13) << 8) | _mul(_s, 11))
TD1 = [_ror(w, 8) for w in TD0]
TD2 = [_ror(w, 16) for w in TD0]
TD3 = [_ror(w, 24) for w in TD0]
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _expand_key(key):
    w = list(struct.unpack('>4I', key))
    for i in range(4, 44):
        t = w[i - 1]
        if i % 4 == 0:
            t = ((t << 8) | (t >> 24)) & 0xFFFFFFFF
            t = (SBOX[t >> 24] << 24) | (SBOX[(t >> 16) & 255] << 16) | (SBOX[(t >> 8) & 255] << 8) | SBOX[t & 255]
            t ^= RCON[i // 4 - 1] << 24
        w.append(w[i - 4] ^ t)
    return w


def _inv_mix(w):
    return TD0[SBOX[w >> 24]] ^ TD1[SBOX[(w >> 16) & 255]] ^ TD2[SBOX[(w >> 8) & 255]] ^ TD3[SBOX[w & 255]]


class Aes128Dec:
    def __init__(self, key):
        ek = _expand_key(key)
        dk = list(ek[40:44])
        for r in range(1, 10):
            dk += [_inv_mix(x) for x in ek[40 - 4 * r:44 - 4 * r]]
        dk += ek[0:4]
        self.dk = dk

    def decrypt_cbc(self, data, iv=b'\0' * 16):
        dk = self.dk
        td0, td1, td2, td3, si = TD0, TD1, TD2, TD3, INV_SBOX
        n = len(data) // 16
        words = struct.unpack('>%dI' % (n * 4), data[:n * 16])
        p0, p1, p2, p3 = struct.unpack('>4I', iv)
        out = [0] * (n * 4)
        k0, k1, k2, k3 = dk[0:4]
        f0, f1, f2, f3 = dk[40:44]
        mid = [tuple(dk[4 * r:4 * r + 4]) for r in range(1, 10)]
        for b in range(n):
            j = b * 4
            c0, c1, c2, c3 = words[j], words[j + 1], words[j + 2], words[j + 3]
            s0, s1, s2, s3 = c0 ^ k0, c1 ^ k1, c2 ^ k2, c3 ^ k3
            for r0, r1, r2, r3 in mid:
                t0 = td0[s0 >> 24] ^ td1[(s3 >> 16) & 255] ^ td2[(s2 >> 8) & 255] ^ td3[s1 & 255] ^ r0
                t1 = td0[s1 >> 24] ^ td1[(s0 >> 16) & 255] ^ td2[(s3 >> 8) & 255] ^ td3[s2 & 255] ^ r1
                t2 = td0[s2 >> 24] ^ td1[(s1 >> 16) & 255] ^ td2[(s0 >> 8) & 255] ^ td3[s3 & 255] ^ r2
                t3 = td0[s3 >> 24] ^ td1[(s2 >> 16) & 255] ^ td2[(s1 >> 8) & 255] ^ td3[s0 & 255] ^ r3
                s0, s1, s2, s3 = t0, t1, t2, t3
            o0 = ((si[s0 >> 24] << 24) | (si[(s3 >> 16) & 255] << 16) | (si[(s2 >> 8) & 255] << 8) | si[s1 & 255]) ^ f0
            o1 = ((si[s1 >> 24] << 24) | (si[(s0 >> 16) & 255] << 16) | (si[(s3 >> 8) & 255] << 8) | si[s2 & 255]) ^ f1
            o2 = ((si[s2 >> 24] << 24) | (si[(s1 >> 16) & 255] << 16) | (si[(s0 >> 8) & 255] << 8) | si[s3 & 255]) ^ f2
            o3 = ((si[s3 >> 24] << 24) | (si[(s2 >> 16) & 255] << 16) | (si[(s1 >> 8) & 255] << 8) | si[s0 & 255]) ^ f3
            out[j], out[j + 1], out[j + 2], out[j + 3] = o0 ^ p0, o1 ^ p1, o2 ^ p2, o3 ^ p3
            p0, p1, p2, p3 = c0, c1, c2, c3
        return struct.pack('>%dI' % (n * 4), *out) + data[n * 16:]

    def decrypt_ecb_block(self, block):
        return self.decrypt_cbc(block)


# ----------------------------------------------------------------------------------------------------------------
# LZX (libmspack lzxd's format: 32 KB frames, verbatim / aligned / uncompressed blocks, 16-bit LE words MSB first)
# ----------------------------------------------------------------------------------------------------------------

MIN_MATCH = 2
NUM_CHARS = 256
PRETREE_NUM = 20
ALIGNED_NUM = 8
NUM_PRIMARY_LENGTHS = 7
NUM_SECONDARY_LENGTHS = 249
FRAME = 32768
TABLEBITS = 16

EXTRA_BITS = []
_j = 0
for _i in range(0, 52, 2):
    EXTRA_BITS += [_j, _j]
    if _i != 0 and _j < 17:
        _j += 1
POSITION_BASE = [0]
for _i in range(51):
    POSITION_BASE.append(POSITION_BASE[-1] + (1 << EXTRA_BITS[_i]))
POSITION_SLOTS = {15: 30, 16: 32, 17: 34, 18: 36, 19: 38, 20: 42, 21: 50, 22: 66, 23: 98, 24: 162, 25: 290}


class LzxError(Exception):
    pass


def _build_table(lens):
    """A full 16-bit lookup: entry = (symbol << 5) | length; 0 for codes the tree does not have."""
    table = [0] * (1 << TABLEBITS)
    syms = sorted((l, s) for s, l in enumerate(lens) if l)
    if not syms:
        return None
    code = 0
    prev_len = syms[0][0]
    for l, s in syms:
        code <<= (l - prev_len)
        prev_len = l
        span = 1 << (TABLEBITS - l)
        start = code << (TABLEBITS - l)
        if start + span > (1 << TABLEBITS):
            raise LzxError('over-subscribed Huffman tree')
        entry = (s << 5) | l
        table[start:start + span] = [entry] * span
        code += 1
    return table


class _Bits:
    __slots__ = ('d', 'pos', 'buf', 'left', 'n')

    def __init__(self, data):
        self.d = data
        self.n = len(data)
        self.pos = 0
        self.buf = 0
        self.left = 0

    def ensure(self, k):
        while self.left < k:
            p = self.pos
            if p + 1 < self.n:
                w = self.d[p] | (self.d[p + 1] << 8)
            elif p < self.n:
                w = self.d[p]
            else:
                w = 0
            self.pos = p + 2
            self.buf = ((self.buf << 16) | w) & 0xFFFFFFFFFFFF
            self.left += 16

    def read(self, k):
        if k == 0:
            return 0
        if self.left < k:
            self.ensure(k)
        self.left -= k
        return (self.buf >> self.left) & ((1 << k) - 1)

    def sym(self, table):
        if self.left < 16:
            self.ensure(16)
        e = table[(self.buf >> (self.left - 16)) & 0xFFFF]
        if not e:
            raise LzxError('bad Huffman code')
        self.left -= e & 31
        return e >> 5


def lzx_decompress(src, out_size, window_size, trace=None, odd_pad=False):
    """LZX as XMemCompress writes it (the XEX's and Shadow of Mordor's archives'). odd_pad: skip a byte after an
    uncompressed block of odd length, as CAB's LZX (libmspack) does; XMemCompress writes none (Shadow of Mordor's
    intro_blackgates.embb decodes only without it: its chunk 191 opens with an uncompressed block of 0x5193 bytes).
    trace: a list to append (output position, block type, block length, input position, bits left) per block."""
    window_bits = window_size.bit_length() - 1
    if (1 << window_bits) != window_size or window_bits not in POSITION_SLOTS:
        raise LzxError('window size %#x' % window_size)
    main_elements = NUM_CHARS + POSITION_SLOTS[window_bits] * 8
    main_lens = [0] * main_elements
    length_lens = [0] * NUM_SECONDARY_LENGTHS
    bits = _Bits(src)
    out = bytearray()
    r0 = r1 = r2 = 1
    intel = bits.read(1)
    if intel:
        bits.read(16)
        bits.read(16)
    block_type = 0
    block_remaining = 0
    block_length = 0
    main_table = length_table = aligned_table = None
    eb, pb = EXTRA_BITS, POSITION_BASE

    def read_lens(lens, first, last):
        pre = [bits.read(4) for _ in range(PRETREE_NUM)]
        pt = _build_table(pre)
        x = first
        while x < last:
            z = bits.sym(pt)
            if z == 17:
                y = bits.read(4) + 4
                lens[x:x + y] = [0] * y
                x += y
            elif z == 18:
                y = bits.read(5) + 20
                lens[x:x + y] = [0] * y
                x += y
            elif z == 19:
                y = bits.read(1) + 4
                z = bits.sym(pt)
                z = lens[x] - z
                if z < 0:
                    z += 17
                lens[x:x + y] = [z] * y
                x += y
            else:
                z = lens[x] - z
                if z < 0:
                    z += 17
                lens[x] = z
                x += 1
        if x > last:
            raise LzxError('tree lengths run past their tree')

    while len(out) < out_size:
        frame_end = min(len(out) + FRAME, out_size)
        while len(out) < frame_end:
            if block_remaining == 0:
                if odd_pad and block_type == 3 and (block_length & 1):
                    bits.pos += 1
                block_type = bits.read(3)
                hi = bits.read(16)
                lo = bits.read(8)
                block_remaining = block_length = (hi << 8) | lo
                if trace is not None:
                    trace.append((len(out), block_type, block_length, bits.pos, bits.left))
                if block_type == 2:
                    al = [bits.read(3) for _ in range(ALIGNED_NUM)]
                    aligned_table = _build_table(al)
                if block_type in (1, 2):
                    read_lens(main_lens, 0, NUM_CHARS)
                    read_lens(main_lens, NUM_CHARS, main_elements)
                    main_table = _build_table(main_lens)
                    read_lens(length_lens, 0, NUM_SECONDARY_LENGTHS)
                    length_table = _build_table(length_lens)
                elif block_type == 3:
                    bits.ensure(16)
                    if bits.left > 16:
                        bits.pos -= 2
                    bits.left = 0
                    bits.buf = 0
                    if bits.pos + 12 > bits.n:
                        raise LzxError('truncated uncompressed block header')
                    r0, r1, r2 = struct.unpack_from('<III', src, bits.pos)
                    bits.pos += 12
                else:
                    raise LzxError('block type %d at output %#x' % (block_type, len(out)))
            this_run = min(block_remaining, frame_end - len(out))
            start_len = len(out)
            if block_type == 3:
                p = bits.pos
                out += src[p:p + this_run]
                bits.pos = p + this_run
            else:
                aligned = block_type == 2
                target = start_len + this_run
                sym = bits.sym
                while len(out) < target:
                    m = sym(main_table)
                    if m < NUM_CHARS:
                        out.append(m)
                        continue
                    m -= NUM_CHARS
                    mlen = m & 7
                    if mlen == 7:
                        if length_table is None:
                            raise LzxError('length tree empty')
                        mlen += sym(length_table)
                    mlen += MIN_MATCH
                    slot = m >> 3
                    if slot > 2:
                        extra = eb[slot]
                        off = pb[slot] - 2
                        if aligned and extra >= 3:
                            if extra > 3:
                                off += bits.read(extra - 3) << 3
                            off += sym(aligned_table)
                        elif extra:
                            off += bits.read(extra)
                        r2, r1, r0 = r1, r0, off
                    elif slot == 0:
                        off = r0
                    elif slot == 1:
                        off = r1
                        r1, r0 = r0, off
                    else:
                        off = r2
                        r2, r0 = r0, off
                    pos = len(out)
                    if off > pos:
                        raise LzxError('match before the start (offset %d at %#x)' % (off, pos))
                    s = pos - off
                    if off >= mlen:
                        out += out[s:s + mlen]
                    else:
                        chunk = out[s:pos]
                        reps = -(-mlen // off)
                        out += (chunk * reps)[:mlen]
            done = len(out) - start_len
            block_remaining -= done
            if block_remaining < 0:
                raise LzxError('match past its block at %#x' % len(out))
        if len(out) > frame_end:
            # a match may run past the frame's end: libmspack keeps it in the window and the next frame starts after it
            pass
        # end of frame: realign the input to 16 bits
        if bits.left > 0:
            bits.ensure(16)
        if bits.left & 15:
            bits.left -= bits.left & 15
    if intel:
        raise LzxError('E8 translation is on in this stream: not written here')
    return bytes(out[:out_size])


# ----------------------------------------------------------------------------------------------------------------
# XEX2
# ----------------------------------------------------------------------------------------------------------------

XEX2_RETAIL_KEY = bytes.fromhex('20B185A59D28FDC340583FBB0896BF91')
XEX2_DEVKIT_KEY = bytes(16)


def read_headers(d):
    if d[:4] != b'XEX2':
        raise ValueError('not an XEX2 file')
    pe_off, sec_off, nhdr = struct.unpack_from('>I4xII', d, 8)
    hdrs = {}
    for i in range(nhdr):
        k, v = struct.unpack_from('>II', d, 0x18 + i * 8)
        hdrs[k] = v
    return pe_off, sec_off, hdrs


def unpack(path, verbose=True):
    d = open(path, 'rb').read()
    pe_off, sec_off, hdrs = read_headers(d)
    image_size, = struct.unpack_from('>I', d, sec_off + 4)
    load_address, = struct.unpack_from('>I', d, sec_off + 0x110)
    aes_key = d[sec_off + 0x150:sec_off + 0x160]
    ffi = hdrs[0x000003FF]
    info_size, enc, comp = struct.unpack_from('>IHH', d, ffi)
    if verbose:
        print('image size %#x, load address %#x, encryption %d, compression %d' % (image_size, load_address, enc, comp))
    raw = d[pe_off:]
    for name, key in (('retail', XEX2_RETAIL_KEY), ('development', XEX2_DEVKIT_KEY)):
        if enc == 1:
            session = Aes128Dec(key).decrypt_cbc(aes_key)
            t = time.time()
            data = Aes128Dec(session).decrypt_cbc(raw)
            if verbose:
                print('decrypted %d bytes with the %s key in %.1f s' % (len(data), name, time.time() - t))
        else:
            data = raw
        if comp == 1:
            image = bytearray()
            nblocks = (info_size - 8) // 8
            p = 0
            for i in range(nblocks):
                dsz, zsz = struct.unpack_from('>II', d, ffi + 8 + i * 8)
                image += data[p:p + dsz]
                p += dsz
                image += bytes(zsz)
            image = bytes(image[:image_size]).ljust(image_size, b'\0')
        elif comp == 2:
            window_size, first_size = struct.unpack_from('>II', d, ffi + 8)
            first_hash = d[ffi + 16:ffi + 36]
            comp_data = bytearray()
            p = 0
            block_size, block_hash = first_size, first_hash
            nblocks = 0
            while block_size:
                block = data[p:p + block_size]
                if hashlib.sha1(block).digest() != block_hash:
                    break
                nxt_size, = struct.unpack_from('>I', block, 0)
                nxt_hash = block[4:24]
                q = 24
                while True:
                    csz = (block[q] << 8) | block[q + 1]
                    q += 2
                    if not csz:
                        break
                    comp_data += block[q:q + csz]
                    q += csz
                p += block_size
                block_size, block_hash = nxt_size, nxt_hash
                nblocks += 1
            if block_size:
                if verbose:
                    print('  block hash mismatch with the %s key after %d blocks' % (name, nblocks))
                continue
            if verbose:
                print('%d compressed blocks, %d bytes of LZX, window %#x' % (nblocks, len(comp_data), window_size))
            t = time.time()
            image = lzx_decompress(bytes(comp_data), image_size, window_size)
            if verbose:
                print('LZX decoded in %.1f s' % (time.time() - t))
        else:
            image = data[:image_size]
        if image[:2] == b'MZ':
            return image, load_address
        if verbose:
            print('  no PE image with the %s key' % name)
    raise ValueError('could not unpack the image')


def selftest():
    # FIPS-197 appendix C.1
    k = bytes(range(16))
    ct = bytes.fromhex('69c4e0d86a7b0430d8cdb78070b4c55a')
    pt = Aes128Dec(k).decrypt_cbc(ct)
    assert pt == bytes.fromhex('00112233445566778899aabbccddeeff'), pt.hex()
    print('AES-128 self-test ok')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('xex', nargs='?')
    ap.add_argument('-o', '--out', default=os.path.join(os.path.dirname(__file__), '..', 'out', 'renut_image.bin'))
    ap.add_argument('--selftest', action='store_true')
    a = ap.parse_args()
    selftest()
    if a.selftest or not a.xex:
        return 0
    image, base = unpack(a.xex)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, 'wb') as f:
        f.write(image)
    print('wrote %s: %d bytes at %#x, sha1 %s' % (a.out, len(image), base, hashlib.sha1(image).hexdigest()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
