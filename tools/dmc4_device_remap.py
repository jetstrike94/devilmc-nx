#!/usr/bin/env python3
"""dmc4-nx (2026-12-17; shadow-nx's tools/shadow_device_remap.py, credit it): moves Renut's device offsets and D3D data
addresses from Beautiful Katamari's (XDK 2.0.5632, the base) to Devil May Cry 4's (2.0.6274).

DMC4's device is Katamari's up to the tiling block (every public and private offset up to 0x33A4 that Renut uses is
read or written at the same place by DMC4's D3D code: docs/dmc4-notes.md, "The device layout"); from Katamari's
0x3474 to 0x56E8 everything sits 8 bytes later, from 0x56F8 (BehaviorFlags) 16 bytes later, and the allocation is
0x5780 bytes (Katamari's 0x5700). The rules are shadow-nx's sites with this game's values, plus the four sites its list
does not have. Every rule must match exactly once in the ORIGINAL text (they are applied together, so a rule whose
new value is another rule's old value cannot match twice), or nothing is written.

    python tools/dmc4_device_remap.py [--apply]
"""
import re
import sys
from pathlib import Path

TAG = "dmc4-nx"


def const(path, name, old, new):
    """constexpr u32 NAME = OLD; -> NEW, with the old value kept in a comment."""
    return (Path(path), "constexpr u32 %s = %s;" % (name, old), "constexpr u32 %s = %s;  // %s: %s->%s" % (name, new, TAG, old, new))


def lit(path, old, new):
    return (Path(path), old, new)


RULES = [
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceAllocSize', '0x5700', '0x5780'),
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceOffsetBehaviorFlags', '22264', '22280'),
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceOffsetCommandBuffer', '13492', '13500'),
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceOffsetVerticesRingEnd', '0x3474', '0x347C'),
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceOffsetSwapCount', '0x4098', '0x40A0'),
    const('app/src/renut_engine/gpu/d3d/d3d.h', 'kDeviceOffsetPresentFenceTag', '0x3A44', '0x3A4C'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'FenceNoWrite', '0x5404', '0x540C'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'FenceRingBits', '0x3A30', '0x3A38'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'CommandBuffer', '0x34B4', '0x34BC'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'SideBuffer', '0x4140', '0x4148'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'AutoDepthStencil', '0x39D0', '0x39D8'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'AutoFrontBuffer', '0x39D4', '0x39DC'),
    const('app/src/renut_engine/gpu/d3d/d3d_native.h', 'AutoBackBuffer', '0x39D8', '0x39E0'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kPresentInterval', '0x3504', '0x350C'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kRenderStateTable', '0x82AD8E48', '0x82987118'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kSamplerStateTable', '0x82AD9308', '0x829875D8'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kFormatTable', '0x820FA9D0', '0x82005460'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetSideBuffer', '16704', '16712'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kGlobalQwordVa', '0x82AD93F8', '0x829877D8'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetCriticalSection0', '14920', '14928'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetCriticalSection1', '14948', '14956'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetPerfFrequency', '21560', '21568'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetTitleMinusOne', '21672', '21680'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kVdGlobalDeviceImportSlot', '0x82000750', '0x82000814'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetGammaRamp', '0x3A84', '0x3A8C'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetScalerParameters', '0x3584', '0x358C'),
    const('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'kDeviceOffsetGammaUpdateFlags', '0x412C', '0x4134'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'constexpr u32 kDeviceOffsetsMinusOne[] = {21532, 21536, 14912};', 'constexpr u32 kDeviceOffsetsMinusOne[] = {21540, 21544, 14920};'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'present_interval = d.W(0x3504);  // katamari-nx: 0x351C->0x3504', 'present_interval = d.W(0x350C);  // katamari-nx: 0x351C->0x3504'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'behavior_flags2 = d.W(0x56F8);  // katamari-nx: 0x5DAC->0x56F8', 'behavior_flags2 = d.W(0x5708);  // katamari-nx: 0x5DAC->0x56F8'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'mode[0] = d.W(0x34D0);', 'mode[0] = d.W(0x34D8);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'mode[1] = d.W(0x34D4);', 'mode[1] = d.W(0x34DC);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'mode[2] = d.W(0x5418);', 'mode[2] = d.W(0x5420);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'mode[3] = d.W(0x34D8);', 'mode[3] = d.W(0x34E0);'),
    const('app/src/renut_engine/gpu/d3d/hooks/draw.cpp', 'kFullViewport', '0x820FAEB4', '0x8200565C'),
    lit('app/src/renut_engine/gpu/d3d/hooks/draw.cpp', 'device + 0x3530);', 'device + 0x3538);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x3504, present_interval);', 'd.SetW(0x350C, present_interval);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'const u32 flags2 = d.W(0x56F8);', 'const u32 flags2 = d.W(0x5708);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x56F8, (behavior_flags2', 'd.SetW(0x5708, (behavior_flags2'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x540C, u32(mode.display_width));', 'd.SetW(0x5414, u32(mode.display_width));'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x5414, u32(mode.display_width));', 'd.SetW(0x541C, u32(mode.display_width));'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x5418, u32(i64(', 'd.SetW(0x5420, u32(i64('),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x5410, u32(mode.display_height));', 'd.SetW(0x5418, u32(mode.display_height));'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x34D0 + i * 4, p[i]);', 'd.SetW(0x34D8 + i * 4, p[i]);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x3510, (front_format', 'd.SetW(0x3518, (front_format'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x3A38, 8);', 'd.SetW(0x3A40, 8);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x3A2C, 0);', 'd.SetW(0x3A34, 0);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x3A28, bw(kBufferAllocatorSize));', 'd.SetW(0x3A30, bw(kBufferAllocatorSize));'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'for (u32 offset = 0x34B8; offset <= 0x34CC; offset += 4)', 'for (u32 offset = 0x34C0; offset <= 0x34D4; offset += 4)'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'const u32 pending = d.W(0x56E4);', 'const u32 pending = d.W(0x56EC);'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'if (pending && !(d.W(0x56E8) & 0x80000000u))', 'if (pending && !(d.W(0x56F0) & 0x80000000u))'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(0x56E8, d.W(0x56E8) | 0x80000000u);', 'd.SetW(0x56F0, d.W(0x56F0) | 0x80000000u);'),
    const('app/src/renut_engine/gpu/d3d/hooks/resource.cpp', 'kFormatTable', '0x820FA9D0', '0x82005460'),
    # Not in shadow-nx's list (Shadow's tool covered them elsewhere or not at all); same zone rule, DMC4 evidence in the notes:
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kExportCount', '0x34A8', '0x34B0'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kExportNanVertexDone', '0x34AC', '0x34B4'),
    const('app/src/renut_engine/gpu/d3d/d3d_native_state.cpp', 'kExportFlags', '0x34B0', '0x34B8'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', 'd.SetW(16688, 0);', 'd.SetW(16696, 0);  // dmc4-nx: 16688->16696 (the engine-init wrapper 0x8217CD90 stores 0x4138)'),
    lit('app/src/renut_engine/gpu/d3d/hooks/device.cpp', '(0x3584 here, the base', '(0x358C here (dmc4-nx), the base'),
]


def main():
    apply = "--apply" in sys.argv
    spans = {}
    failed = 0
    for path, old, new in RULES:
        text = path.read_bytes().decode("utf-8")
        n = text.count(old)
        if n != 1:
            print(f"{path}: {old!r}: {n} matches")
            failed += 1
            continue
        at = text.index(old)
        spans.setdefault(path, []).append((at, at + len(old), new))
    for path, s in spans.items():
        s.sort()
        for (a0, a1, _), (b0, b1, _) in zip(s, s[1:]):
            if b0 < a1:
                print(f"{path}: overlapping rules at {a0} and {b0}")
                failed += 1
    if failed:
        print(f"{failed} rules failed; nothing written")
        return 1
    print(f"{len(RULES)} rules matched in {len(spans)} files")
    if apply:
        for path, s in spans.items():
            text = path.read_bytes().decode("utf-8")
            out, at = [], 0
            for b0, b1, new in s:
                out.append(text[at:b0])
                out.append(new)
                at = b1
            out.append(text[at:])
            path.write_bytes("".join(out).encode("utf-8"))  # byte-exact: the file's own line endings stay
        print("written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
