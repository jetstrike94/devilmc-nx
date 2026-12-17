# Devil May Cry 4 port: notes

This file records the port: what each step found, with its evidence. The project starts from the ultimate base
(`D:\renut-ultimate\base\renut_nx_ultimate_base`, commit 8f48c3d5, ports 904-905; read-only), which builds Beautiful
Katamari as checked in: its SDK fork, app, tools, Renut's renderer on deko3d and the post-codegen passes. The base's own
docs (`docs/`) are the method reference; `docs/katamari-notes.md` is the worked example.

The user's request (2026-12-17, 20:45 IST): port Devil May Cry 4 (Xbox 360, title 434307DF) to the PC and the Switch
with ReXGlue, the Switch the goal; work until 10:00 IST on 2026-12-18 without asking, writing decisions down here.

## 0. State and decisions of this session

- **The method docs are not on this PC.** `D:\Banjo kazooie port\banjo-nx\docs` does not exist (banjo-nx became
  Banjo's release package on 2026-12-12; shadow-nx's notes say the same). The prompt's reading list items 4-7 and 9
  are covered by the base's own docs, which win where docs differ anyway: building.md, off-by-default.md,
  optimising-functions.md, katamari-notes.md, xdk-notes.md, xdk-versions.md, media-compression.md,
  render-thread-turn-offs.md, porting-a-360-game-prompt.md.
- **No title update or DLC.** `434307DF\00000002` is an empty folder (made 2026-12-17 20:32). The port runs the disc's
  `default.xex` (version 0.0.0.3); `update\` and `dlc\` are not made. title-update-3.md does not apply.
- **The Ryujinx data folder.** The prompt names `ryu-data\katamari` as the source of the system folders; this PC has
  only `ryu-data\shadow` (itself made from katamari's: shadow-nx's notes). `ryu-data\dmc4` was made from shadow's
  `bis` (the installed firmware 20.1.0), `system`, `profiles`, `prod.keys`, `title.keys`, `Config.json` and
  `gamecontrollerdb.txt`; not its `sdcard`, `games` or the firmware zip (already installed in `bis`).
- **This PC's toolchain** is shadow-nx's (its notes, section 0): Visual Studio 18 Community with its clang / lld,
  devkitPro (devkitA64, libnx, deko3d, uam), Python 3.11 in the user's AppData. The base's scripts name the VS Build
  Tools and C:\Python314; the PC-specific scripts and helpers were taken from shadow-nx's setup commits (pc_env.bat,
  cfg_host.bat, build_host.bat, build_switch.bat, switch_shaders.ps1 -NoUam, run_ryujinx.ps1, tools/dxc_front, the PC
  uam build fixes, the xex tools). Its untracked helpers were copied: the DXC with the SPIR-V back end
  (app/thirdparty/reblue-XenosRecomp/thirdparty/dxc-bin: RenderDoc 1.46's dxcompiler.dll and the front end),
  out/glslang and out/deko3d_tools. Two of its patches were already in this base (port 901's zlib).
- **A trap of this PC** (shadow-nx's): in PowerShell `cmd` is devkitPro MSYS2's stub, which runs nothing; batch files
  run through `$env:ComSpec /d /c` (or `cmd.exe //d //c` from Git Bash).
- **Line endings.** Most of the base's text files are CRLF; Git Bash's `sed -i` writes LF. Files edited here are kept
  in their original endings (a Python write), so a diff shows only the change.

## 1. The game

- One disc, `434307DF\000D0000\Devil May Cry 4.iso` (XGD2, partition at 0x0FD90000), extracted with
  `tools/extract_iso.py` to `D:\360ports\X360-Games\DMC4\game` (2,110 files, 6.9 GB): `default.xex`,
  `nativeXenon\{movie, rom, rom_xbox, sound, system}`, `$SystemUpdate`. `app/assets` is a junction to `game`.
- `default.xex`: title **434307DF**, media 6729D527, version 0.0.0.3, disc 1 of 1, original PE name `Devil4.exe`
  (Capcom's MT Framework); base `0x82000000`, entry `0x822901D0`, image 0xC90000 (13,172,736 bytes); AES + LZX.
- XDK **2.0.6274** (static D3D9, XGRAPHC, XAUD, XMEDIA, XBOXKRNL, XONLINE 2.0.6274.0; XAPILIB and XHV 2.0.6274.3;
  LIBCMT 2.0.6274.0); kernel and XAM imports at 2.0.6683. The base has a hook signature table for this XDK
  (tools/xdk_2.0.6274_renut_sigs.json, N+'s), but N+ linked D3D9LTCG and this game the plain D3D9: its hits are leads
  to check, not placements.
- Image sections: `.text` 0x82100000 (0x929524 bytes) and eight `.embsec_` code sections up to 0x8297BD30; `.data`
  0x82980000; `.XBMOVIE`; `.idata` 0x82C00000. `.pdata`: 16,940 functions, all inside executable sections, 16,745
  beginning with `mflr r12` (tools/image_info.py).
- The unpacked image: `tools/xex_unpack.py` (shadow-nx's pure-Python unpacker) wrote out/renut_image.bin, sha1
  08597cc8f56297e2a5f6bbe3752ddcd4c9469ee5, before the generator was built.
- setjmp / longjmp: none linked (app/renut_config.toml has the evidence).

## 2. Shaders (2026-12-17)

- **Where they are.** `tools/dmc4_arc.py shaders` (this port's: MT Framework archives and loose files, with the base's
  `renut_shader_dump.extract_containers`) over every file but the movies and music: the 27 effect files
  `nativeXenon/system/xfshader/*.bfx` hold **2,140 containers (543 vertex, 1,597 pixel)**; `tools/renut_shader_dump.py
  --image` finds 68 in `default.xex` (65 vertex, 3 pixel). Together **2,199 unique** in `out/renut_shader_dump`, the
  folder the shader package is made from. The largest: XfMaterialStandard 749, XfFilter 373, XfMaterialShadowReceiver
  331, XfPrim 249, XfMaterialBase 125.
- **The archives (`.arc`, 1,615 files, 87 % of the disc) are encrypted.** Header (big-endian): `\0CRA`, version 17, an
  entry count, 80-byte entries (64-byte name, type hash, compressed size, size in the low 29 bits, offset). The entries'
  data does not start with a zlib header and inflates nowhere (58,481 of the entries fail), so they are encrypted before
  compression (the PC release's archives are Blowfish-encrypted; the key would be in the executable). MT Framework keeps
  shader microcode in the `.bfx` effect files and its models refer to shaders by name, so the archives are not expected
  to hold any; the PC run's capture of shaders the build lacks (Renut saves them to `shader_capture/`) is the check.
- The archives' encryption matters for step 8 too: encrypted, compressed data does not pack further.

## 3. Renut's state tables (2026-12-17)

- Render states: **0x82987118**, 101 records of {getter, setter, default}, 12 bytes each (defaults 0, 3, 1, 0, ...:
  Katamari's count and order). Sampler states: **0x829875D8**, 20 records, after a 4-byte pad at 0x829875D4. Found as the
  runs of records whose two words are code addresses (the getters and setters are leaves without `.pdata`, as in
  Shadow of Mordor). The base's tools/renut_state_tables.py needs N&B's image, which is not on this PC.
