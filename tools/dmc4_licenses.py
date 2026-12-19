#!/usr/bin/env python3
"""dmc4_licenses.py (2026-12-19): writes the package's LICENSES.txt from the one the installer template came with (Beautiful
Katamari's): its head and source addresses become this port's, what this NRO does not have goes (Expat, libopus, the
FFmpeg 7.1 of nxvideo: no symbol of theirs in the build), and what the old list left out comes in (the game menu's fonts,
SMAA, FidelityFX Super Resolution, lsfg-deko3d, CLI11, the SDK's small cryptography sources, RenderDoc's header, stb).
The licence texts are read from the sources in this repository; the Open Font License's from a file with its full text.

  python tools/dmc4_licenses.py <old LICENSES.txt> <a file with the OFL 1.1's text> <new LICENSES.txt>
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
BAR = '=' * 116
SOURCE = 'https://github.com/jetstrike94/devilmc-nx'

HEAD = f'''DEVILMC-NX - licenses of the software in this package
=====================================================

devilmc-nx.nro (Devil May Cry 4 on the Nintendo Switch) is free software under the GNU General Public License, version 3
(full text below).
Source code: {SOURCE}

It contains code from these projects and libraries, under their own licenses (full texts below):

'''

ITEMS = [
    ('devilmc-nx, by jetstrike94', 'GPL-3.0'),
    ('renut_nx_ultimate_base, by ChanseyIsTheBest, and the ports whose\nfixes it carries (the list: THIRD_PARTY_NOTICES.md and\ndocs/ultimate-fixes.md in the source)', 'GPL-3.0'),
    ('renut-nx (banjo-nx), by ChanseyIsTheBest (the renderer\'s\nadaptation, plume\'s deko3d back end, the shader passes)', 'GPL-3.0'),
    ('katamari-nx, futari-nx, sa2-nx, rr6-nx, sasrt-nx and culdcept-nx,\nby ChanseyIsTheBest', 'GPL-3.0'),
    ('masseffect-nx, by NebadasSwifty (the native renderer it grew from)', 'GPL-3.0'),
    ('nfsmw-nx, by StevensND (the Horizon layer of the SDK and tools)', 'GPL-3.0, BSD-3-Clause (SDK parts)'),
    ('NFSMW Recompiled, by madelrandel-blip', 'GPL-3.0'),
    ('ReXGlue SDK, by Tom Clay, with portions from Xenia (Ben Vanik and\nthe Xenia project contributors)', 'BSD-3-Clause'),
    ('Ridge Racer 6 Recomp, by Sirhalo23 (the sound loops\' fields)', 'BSD-3-Clause'),
    ('reNut, by reNut and masterspike52 (the Direct3D-level renderer),\nthrough banjo-nx\'s adaptation', 'used with its author\'s permission'),
    ('blacklight_reswitch and celosia-nx, by lemasterxar5 (the frame\ngeneration\'s hooks)', 'GPL-3.0'),
    ('lsfg-deko3d, by PalindromicBreadLoaf (the frame generation), from\nNaGaa95\'s Cemu-nx', 'GPL-3.0-or-later'),
    ('plume, by renderbag and contributors', 'MIT'),
    ('deko3d, by fincs (devkitPro)', 'zlib License'),
    ('uam, by fincs, with SwitchWakerHD\'s patches', 'zlib License, MPL-2.0 (the patches)'),
    ('Mesa (the GLSL compiler parts uam imports)', 'MIT'),
    ('SMAA, by Jorge Jimenez, Jose I. Echevarria, Belen Masia, Fernando\nNavarro and Diego Gutierrez', 'MIT-style'),
    ('FidelityFX Super Resolution 1, by Advanced Micro Devices', 'MIT'),
    ('smol-v, by Aras Pranckevicius', 'MIT'),
    ('FFmpeg (libavcodec, libavutil)', 'LGPL-2.1-or-later'),
    ('LZ4, by Yann Collet', 'BSD-2-Clause'),
    ('ZXC, by Bertrand Lebonnois, with rapidhash by Nicolas De Carli', 'BSD-3-Clause; MIT'),
    ('libmspack, by Stuart Caie', 'LGPL-2.1'),
    ('glslang', 'BSD-3-Clause and others'),
    ('SPIRV-Headers', 'MIT (Khronos)'),
    ('Vulkan-Headers', 'Apache-2.0 or MIT (MIT used here)'),
    ('fmt', 'MIT'),
    ('spdlog', 'MIT'),
    ('Dear ImGui, with stb by Sean Barrett', 'MIT'),
    ('Vulkan Memory Allocator', 'MIT'),
    ('SIMDe', 'MIT'),
    ('toml++', 'MIT'),
    ('CLI11, by Henry Schreiner (University of Cincinnati)', 'BSD-3-Clause'),
    ('o1heap', 'MIT'),
    ('AES-128, by LuoPeng', 'MIT'),
    ('TinySHA1, by Saurav Mohapatra', 'ISC-style'),
    ('SHA-256, by Stephan Brumme (changed for Xenia)', 'zlib License'),
    ('RC4, by Whistle Communications', 'its own notice'),
    ('DES, by Faraz Fallahi', 'MIT'),
    ('Rijndael (AES), by Vincent Rijmen, Antoon Bosselaers and\nPaulo Barreto', 'public domain'),
    ('RenderDoc\'s application header, by Baldur Karlsson', 'MIT'),
    ('xxHash', 'BSD-2-Clause'),
    ('utfcpp', 'BSL-1.0'),
    ('libnx', 'ISC'),
    ('zlib, by Jean-loup Gailly and Mark Adler', 'zlib License'),
    ('Zstandard', 'BSD-3-Clause'),
    ('The game menu\'s fonts:', None),
    ('  Karla, by Jonathan Pinhorn', 'SIL Open Font License 1.1'),
    ('  Cousine, by Steve Matteson', 'SIL Open Font License 1.1'),
    ('  Roboto, by Christian Robertson', 'Apache-2.0'),
    ('  ProggyTiny, by Tristan Grimmer', 'MIT'),
]

AFTER = f'''
FFmpeg and libmspack are covered by the GNU Lesser General Public License, version 2.1. Their source code, including
the files changed for this port, and everything needed to rebuild devilmc-nx.nro and relink it with modified versions of
those libraries, are available at {SOURCE} (see THIRD_PARTY_NOTICES.md and
docs/building.md there). FFmpeg is https://ffmpeg.org; libmspack is https://www.cabextract.org.uk/libmspack/.

The frame generation's shaders are Lossless Scaling's (Lossless.dll). They are not part of this software: the installer
makes them only from a copy the player has, and they must not be shared.

The folders game_root/ and dlc/ and the files deko3d_glsl.bin and deko3d_shaders.bin (the game's shaders, made by the
installer and by the console) are made from your own copy of the game. They are not covered by these licenses and
must not be shared.

Devil May Cry is a trademark of CAPCOM CO., LTD. The program's icon is the game's cover artwork, (c) CAPCOM, and is not
covered by these licenses. Nintendo Switch is a trademark of Nintendo. This project is not affiliated with or endorsed
by either of them.
'''


def items():
    out = []
    for name, licence in ITEMS:
        lines = name.split('\n')
        for i, l in enumerate(lines):
            l = ('  ' if i == 0 else '    ') + l
            if i == len(lines) - 1 and licence:
                l = f'{l} {"." * max(3, 70 - len(l))} {licence}'
            out.append(l)
    return '\n'.join(out) + '\n'


def read(p):
    return (ROOT / p).read_text(encoding='utf-8').replace('\r\n', '\n')


def comment(p, start, end):
    """The lines of a source file's comment from the one with `start` to the one with `end`, without the comment marks."""
    ls = read(p).split('\n')
    a = next(i for i, l in enumerate(ls) if start in l)
    b = next(i for i in range(a, len(ls)) if end in ls[i])
    return '\n'.join(re.sub(r'^\s*(//|\*(?!/))? ?', '', l).rstrip() for l in ls[a:b + 1])


def main():
    old, ofl, new = map(pathlib.Path, sys.argv[1:4])
    text = old.read_text(encoding='utf-8').replace('\r\n', '\n')
    parts = re.split(r'(?m)^={100,}\n(.+)\n={100,}\n', text)
    sections = [[parts[i], parts[i + 1].strip('\n')] for i in range(1, len(parts), 2)]
    names = [n for n, _ in sections]
    for gone in ('Expat (MIT)', 'BSD 3-Clause License (libopus)'):
        assert names.count(gone) == 1, gone
    sections = [s for s in sections if s[0] not in ('Expat (MIT)', 'BSD 3-Clause License (libopus)')]
    assert sections[0][0].startswith('GNU General Public License, version 3 (')
    sections[0][0] = 'GNU General Public License, version 3 (devilmc-nx and the GPL-3.0 projects above)'
    for s in sections[1:]:
        s[1] = s[1].replace('ChanseyIsTheBest/katamari-nx', 'jetstrike94/devilmc-nx').replace("part of katamari-nx's source", "part of devilmc-nx's source")

    apache = next(b for n, b in sections if n == 'glslang')
    assert 'TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION' in apache  # the full Apache-2.0, for Roboto
    o = ofl.read_text(encoding='utf-8').replace('\r\n', '\n')
    o = o[o.index('SIL OPEN FONT LICENSE Version 1.1'):]
    end = 'OTHER DEALINGS IN THE FONT SOFTWARE.'
    o = o[:o.index(end) + len(end)].replace('-' * 59 + '\n', '')
    assert 'PERMISSION & CONDITIONS' in o and 'TERMINATION' in o

    mit = read('sdk/thirdparty/crypto/des/LICENSE').strip('\n')
    mit = mit[mit.index('Permission is hereby granted'):]
    cli = read('sdk/thirdparty/cli11/LICENSE').strip('\n')
    sections += [
        ['Karla and Cousine (SIL Open Font License 1.1)',
         'Karla: Copyright (c) 2011, Jonathan Pinhorn (pinhorn.typedesign@gmail.com), with Reserved Font Names "Karla" and\n"Karla Tamil".\n\n'
         'Cousine: Digitized data copyright (c) 2010 Google Corporation. Designed by Steve Matteson.\n'
         'Cousine is a trademark of Google and may be registered in certain jurisdictions.\n\n'
         'Both are unchanged, and licensed under the SIL Open Font License, Version 1.1, which follows and is also at\nhttps://openfontlicense.org.\n\n' + o],
        ['Roboto (Apache License 2.0)',
         'Copyright 2011 Google Inc. All Rights Reserved. Roboto is a trademark of Google.\n'
         'Licensed under the Apache License, Version 2.0: its full text is in the glslang section above, and at\n'
         'https://www.apache.org/licenses/LICENSE-2.0. The font is unchanged.'],
        ['ProggyTiny (MIT)', 'MIT License\n\nCopyright (c) 2004 Tristan Grimmer\n\n' + mit],
        ['SMAA', read('app/thirdparty/smaa/LICENSE.txt').strip('\n')],
        ['FidelityFX Super Resolution 1 (MIT)',
         comment('app/src/renut_engine/gpu/shaders/host/ffx/ffx_fsr1.h', 'Copyright (c) 2021 Advanced Micro', 'THE SOFTWARE.')],
        ['CLI11 (BSD-3-Clause)', cli],
        ['Ridge Racer 6 Recomp (BSD-3-Clause)', read('docs/licenses/RidgeRacer6-Recompilation-BSD-3-Clause.txt').strip('\n')],
        ['TinySHA1', comment('sdk/thirdparty/crypto/TinySHA1.hpp', 'Copyright (c) 2012', 'Modified for use by Xenia')],
        ['SHA-256, by Stephan Brumme (zlib License)',
         'Copyright (c) 2014,2015 Stephan Brumme. All rights reserved. Altered for use in Xenia.\n\n'
         + next(b for n, b in sections if n == 'deko3d (zlib License)').split('fincs\n', 1)[1].strip('\n')],
        ['RC4, by Whistle Communications', comment('sdk/thirdparty/crypto/rc4.c', 'Copyright (c) 1996-2000', 'OF SUCH DAMAGE.')],
        ['DES (MIT)', read('sdk/thirdparty/crypto/des/LICENSE').strip('\n')],
        ['RenderDoc\'s application header (MIT)',
         comment('sdk/thirdparty/renderdoc/renderdoc_app.h', 'The MIT License', 'THE SOFTWARE.')],
    ]
    out = HEAD + items() + AFTER + ''.join(f'\n{BAR}\n{n}\n{BAR}\n\n{b}\n' for n, b in sections)
    left = [l for l in out.split('\n') if re.search('katamari', l, re.I)]
    print(len(sections), 'sections,', len(out.encode('utf-8')), 'bytes; lines that name Katamari:', left)
    new.write_bytes(out.encode('utf-8'))


if __name__ == '__main__':
    main()
