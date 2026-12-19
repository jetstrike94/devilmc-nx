#!/usr/bin/env python3
"""devilmc-nx (2026-12-20): keeps the renderer's own shaders compiled (app/config/host_shaders), for a Switch build without
DXC, SPIRV-Cross and the host uam (make_nro.bat: the player's PC has none of them). No shader of the game is among them:
they are app/src/renut_engine/gpu/shaders/host/*.hlsl, the renderer's own (resolves, copies, the upscaler, the menu...).

  python tools/host_shaders_made.py [<a Switch build's folder>]     copy them from a build that compiled them
  python tools/host_shaders_made.py --check                         are they this source's? (app/cmake/banjo_renut_gpu.cmake
                                                                    checks the same and stops)

sources.sha256 names every file they were made from with its SHA-256: after a change to one, build with the tools and run
this again."""
import hashlib
import os
import shutil
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
MADE = os.path.join(ROOT, 'app', 'config', 'host_shaders')
HOST = os.path.join(ROOT, 'app', 'src', 'renut_engine', 'gpu', 'shaders', 'host')
TOOLS = ('deko3d_host_shader.py', 'deko3d_glsl.py')


def sources():
    paths = [os.path.join(HOST, n) for n in sorted(os.listdir(HOST)) if n.endswith(('.hlsl', '.hlsli', '.glsl'))]
    paths += [os.path.join(ROOT, 'tools', n) for n in TOOLS]
    out = []
    for p in paths:
        with open(p, 'rb') as f:
            out.append(f'{hashlib.sha256(f.read()).hexdigest()} {os.path.relpath(p, ROOT).replace(os.sep, "/")}\n')
    return ''.join(out)


def main():
    listing = os.path.join(MADE, 'sources.sha256')
    if '--check' in sys.argv:
        same = os.path.exists(listing) and open(listing, encoding='ascii').read() == sources()
        print('host_shaders_made: ' + ('made from this source' if same else 'NOT made from this source'))
        return 0 if same else 1
    build = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'app', 'out', 'switch-pgo-use')
    made = os.path.join(build, 'renut_gpu', 'host_shaders')
    names = sorted(n for n in os.listdir(made) if n.endswith(('.spirv.h', '.deko3d.h')))
    newest = max(os.path.getmtime(os.path.join(HOST, n)) for n in os.listdir(HOST))
    if min(os.path.getmtime(os.path.join(made, n)) for n in names) < newest:
        print('host_shaders_made: a shader source is newer than the build: build first')
        return 1
    os.makedirs(MADE, exist_ok=True)
    for n in os.listdir(MADE):
        os.remove(os.path.join(MADE, n))
    for n in names:
        shutil.copyfile(os.path.join(made, n), os.path.join(MADE, n))
    with open(listing, 'w', encoding='ascii', newline='\n') as f:
        f.write(sources())
    print(f'host_shaders_made: {len(names)} headers from {made}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
