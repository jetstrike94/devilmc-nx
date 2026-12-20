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

- **Where they are.** The 27 effect files `nativeXenon/system/xfshader/*.bfx` (magic `\0XFB`) hold **2,140 containers
  (543 vertex, 1,597 pixel)**, 2,002 of them unique; `default.xex` holds 68 (65 vertex, 3 pixel: Direct3D's own and the
  WMV decoder's). **2,070 unique** in `out/renut_shader_dump`, made by `tools/dmc4_arc.py shaders` and
  `tools/renut_shader_dump.py --image`. All are 0x102A1100 / 0x102A1101.
- **The effect files do not hold whole containers** (2026-12-18). Each section is all its headers, then all its
  microcode; blocks follow in header order at multiples of 32 bytes. The base's extractor takes the bytes after a header
  as its microcode, so the first dump (2,199 "shaders") was garbage but for 5, and the translator crashed on it at
  random. The layout is in dmc4_arc.py's docstring; every block is checked for a whole control-flow program. The game
  hands Direct3D the header and the block separately (sub_828776A0: XGRegisterVertexShader 82160D88,
  XGRegisterPixelShader 82160B90) and Renut hashes header + block, the same bytes as the dump.
- The translator itself: port 397's scan of exec blocks read ALU words with no bounds check; it stops at the code's end
  now (`shader_recompiler.cpp`), and `main.cpp` names the shader on a crash.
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

## 4. Code generation (2026-12-17)

- Host generator built from this repo (tools/cfg_host.bat, tools/build_host.bat rexglue; VS 18, 793 steps).
- First codegen (tools/codegen.ps1, 21 s, 325 files): one stop, "Unresolved conditional branch to 0x822D9BFC from
  0x822D9C64". Three leaf functions without .pdata between 0x822D9798's end and 0x822D9CC8, which the scanner split at
  their inner targets: declared whole in app/config/renut_funcs.toml (0x822D9BA0, 0x822D9BD0 the seek with its two
  halves sharing a tail, 0x822D9C98).
- tools/pointer_fixpoint.py: 136 functions reached only through pointers (stored in data or built with lis/addi),
  fixpoint after 2 passes, into app/overrides.toml; none of the "built at" ones is jump-table case code. tools/gap_sweep.py:
  0 (314 candidates, all "no code"). tools/built_ptr_scan.py after the codegen: **0 candidates** (29,851 functions
  registered, 16,940 in .pdata).
- tools/post_codegen.py in full: out/post_codegen.log.

## 5. The hook map (2026-12-17)

Method: Shadow of Mordor's (docs in shadow-nx), with this game's tools: `tools/renut_hook_map_dmc4.txt` (one line per
hook: D3D name, address or `-`, evidence) and `tools/renut_hook_remap_dmc4.py` (shadow-nx's tool at this game's state
tables) rewrite the five hook files. Result: **313 hooks placed, 0 duplicates, 11 not linked, 32 unhooked as in the
base.**

- `xdk_sigmatch.py find` with the XDK 2.0.6274 table (N+'s hooks, the same XDK): 272 of 306 found once, 0 ambiguous.
  The 2.0.5632 and 2.0.6534 tables give leads only (237 and 214).
- The 222 state setters/getters come from the state tables (render 0x82987118, 101 records; sampler 0x829875D8, 20
  records). Of them the 6274 table placed 220, **all 220 at the same function**: the tables and the table hits confirm
  each other.
- One 6274 hit was wrong: D3DSurface_GetDesc is 0x82163D38 (38 instructions, calls D3D_Get2DSurfaceDesc), not 0x82163DD0
  (D3DVolume_GetDesc, calls Get3DSurfaceDesc); the other two tables and the link order agree.
- The rest by hand, each with its shape (out/renut_map/interp.txt has Katamari's link order interpolated onto this
  game's): Direct3D_CreateDevice 0x821620C0 (the only caller of the device init 0x8217CE78), Swap 0x82164748 (the only
  VdSwap caller, 358 instructions, Shadow 357), Present 0x82164CE0 (Resolve, then Swap; Swap + Katamari's distance
  exactly), Resolve 0x821690F8 (914, Katamari's 913), the device init's chain (XenonGpu_Initialize 0x821A1540 after the
  two -1 words, InitializePresentationParameters 0x8217C9B0, InitializeApiState 0x8217C748, ResetAllState 0x8215F188),
  Uninitialize 0x8217D0D8 with UnsetAll 0x82161FB0 and BlockUntilIdle 0x82166CE0, SetShaderGPRAllocation 0x821611E0,
  the gamma setters 0x8215EF50 / 0x8215F018, SetPredication 0x82167998 (stores +12700 / +12704, Katamari's offsets),
  the raw tiling forms BeginTiling 0x82167B08 (TileCount +12740) and EndTiling 0x82167FA0.
- Not linked in this game: D3DSurface_UnlockRect, D3DSurface_LockRect, D3DVolume_LockBox, D3D_Lock3DSurface,
  D3DCubeTexture_GetCubeMapSurface, D3DVolumeTexture_GetVolumeLevel (each Katamari neighbour placed with nothing
  between), BeginVertices, DrawVerticesUP, DrawIndexedTessellatedVertices (the draw setups' callers are all placed),
  GetDeviceCaps (no 304-byte constant copy), SetTexture_Inline (no copy of SetTexture's body found).
- Guest functions Renut calls: GetCurrentThreadId sub_82290B48 (`lwz r11,256(r13); lwz r3,332(r11); blr`), XMemFree
  sub_828A9410 (the device init's `lis r4,0xB180; li r3,0; bl`).
- Data words: kGameNoLargePagesVa 0x82B84008 (the game's XPhysicalAlloc 0x82290D38 clears 0x20000000 from the
  protection while it is set), kHiZOwnerVa 0x82B72168 (CreateSurface sets it, D3DResource_Destroy clears it).
- Katamari / N&B address hooks elsewhere: renut_engine/hooks.cpp's tile-count hook (sub_821F99C0, mid-function here)
  gated off as in Shadow (DMC4_NB_ADDRESS_HOOKS); widescreen.cpp and me_ring_wait.cpp are already gated
  (KATAMARI_BANJO_ADDRESS_HOOKS 0); banjo_pool_lock.cpp, banjo_me_hooks.cpp and the other address-hook files are not
  in the build. katamari_keys.cpp stays: it only defines the keys of the files not built, off.

## 6. The device layout (2026-12-17)

DMC4 links plain D3D9 of XDK 2.0.6274 and its device is Katamari's (2.0.5632) almost everywhere. Evidence: every
device offset Renut uses up to the tiling block (public part, packets, render-state shadows, fences, tiling words
0x3370-0x3394, InKickOff 13216) appears in DMC4's D3D code at the same place, e.g. SetPredication stores +12700 /
+12704 and BeginTiling the TileCount at +12740, as in Katamari. Past it, the private tail moves:

| Katamari | DMC4 | evidence |
|---|---|---|
| 0x5700 bytes | 0x5780 | Direct3D_CreateDevice 0x821620C0: `li r3,22400; li r4,128` |
| 0x3474 .. 0x56E8 | +8 | CommandBuffer 0x34BC (the segment code), the exports 0x34B0.. (the draw setup), GetDisplayMode words 0x34D8.. (0x8217A050), PresentInterval 0x350C (InitializeApiState), Auto surfaces 0x39D8.. (InitializePresentationParameters), critical sections 0x3A50 / 0x3A6C (the device init's RtlInitializeCriticalSection), the no-hardware -1 word 0x3A48, GammaRamp 0x3A8C and pending 0x56EC / 0x56F0 (SetGammaRamp), SwapCount 0x40A0 (Swap), SideBuffer 0x4148 (0x8217CE08), FenceNoWrite 0x540C (Swap and the fence writers), display words 0x5414.., the -1 pair 21540 / 21544, PerfFrequency 21568 (stfs in the device init) |
| 0x56F8 on | +16 | BehaviorFlags 22280 (CreateDevice's store; InitializeApiState, Swap, render state 100 read it) |

Data: format table 0x82005460 (the layout functions read it), full viewport 0x8200565C (SetSurfaceInfo, the tiling
functions; {0, 0, 0xFFFF, 0xFFFF, 0.0, 1.0}), global qword 0x829877D8 (0x8217CE08: `ld` then `std r11,10880(r31)`),
VdGlobalDevice's import slot 0x82000814 (tools/import_census.py on the unpacked image), the state tables above.
`tools/dmc4_device_remap.py` (58 rules, applied together against the original text) made the change.
The shift's start between Katamari's 0x33A4 and 0x3474 has no evidence (nothing Renut uses lies there; VerticesRingEnd
0x3474 only matters to BeginVertices / EndIndexedVertices, which this game does not have).

## 7. The hooks' argument registers (2026-12-17)

tools/arg_regs_compare.py needs the base's Katamari tree, which this PC does not have (the base keeps no
app/generated). `tools/dmc4_hook_args.py` checks this game's side alone: for each registered hook, the argument
registers the guest function reads at entry (r3-r10, f1-f13, read before written, up to the first call other than the
prologue's register-save helpers) against the handler's parameters. Result (out/renut_map/hook_args.txt): **286 match**
(all 222 state hooks among them), **2 MORE**, 23 LESS.

- MORE: D3DDevice_SetTexture reads r6 and D3DDevice_SetStreamSource r8: both the `UINT64 PendingMask3` argument the
  handlers' comments name and derive from the sampler / stream number. Not a dropped argument.
- LESS: the function does not read the register before its first call: parameters passed on unread (pointers handed to
  a callee, `Flags` the gamma setters keep for later), none a sign of a different signature. Direct3D_CreateDevice
  reads r4 and r6-r8 only (Adapter in r3 and DeviceType in r5 unused, as in the XDK).

## 8. Media (2026-12-17; tools/dmc4_media_census.py, out/dmc4_media_census.txt)

Headers only: no FFmpeg on this PC and no downloads, so nothing was encoded or decoded tonight. Sizes "after" below are
**estimates** from bit rates the other ports used, not measurements.

| What | Files | Size | Length | Format |
|---|---|---|---|---|
| movie/id/{d_act,n_act,tuto} | 160 | 79.8 MB | 11.2 min | ASF, WMV3 256x144 (the move-list and tutorial clips), no audio stream |
| movie/rom_for/adv_for.wmv | 1 | 169.1 MB | 3:28 | ASF, **WVC1** (VC-1 advanced) 1280x720 + **WMA Pro 5.1** 48 kHz 384 kbit/s |
| sound/demo (cut scenes) | 91 | 444.6 MB | | XMA2, mostly 5.1 |
| sound/bgm (battle, stage, room, id, title) | 123 | 211.1 MB | | XMA2, stereo, looped |
| sound/sep_for | 1 | 4.7 MB | | XMA2 |
| all sounds by channels | 6 ch: 95 files 469.6 MB 118 min (530 kbit/s); 2 ch: 114 files 188.7 MB 122 min (206 kbit/s); 1 ch: 6 files 2.0 MB | | | |

- **The sound files are the XDK's own XMA2 RIFF**: `RIFF WAVE`, the `data` chunk first (2048-byte packets), then an
  `XMA2` chunk (the big-endian XMA2WAVEFORMAT: version 4, streams, loop count / begin / end, rate, block size, samples)
  and a `seek` chunk. **No `fmt ` chunk.** The base's `.xmo` route (docs/media-compression.md section 6) was written
  for files whose fmt is tag 0x165 / 0x166; this layout needs its reader taught (the packets and frames are the same
  XMA2 packets, so the tag scheme applies). The rate field holds measured rates (47,987-48,022 Hz) in 120 files:
  play at 48,000.
- **Estimates:** Opus at 128 kbit/s stereo, 256 kbit/s 5.1, 64 kbit/s mono: sounds 660 MB -> about 345 MB. Movies:
  the 720p VC-1 at about 2.5 Mbit/s H.265 + Opus 5.1: 169 MB -> about 70 MB; the 160 small clips at about
  250 kbit/s: 80 MB -> about 20 MB. In all about 909 MB -> about 435 MB.
- **Not done:** the movie player's hooks (VC-1 advanced is NiGHTS' case, docs/media-compression.md "ASF with VC-1
  advanced profile"; the WMV3 clips are the XMedia WMV9 wrapper's case), the installer's encoders, the decode cost on
  the console. Each needs FFmpeg on this PC (a download: the user's decision) and the game booting first.

### 8.1 The movie decoder (2026-12-17, not hooked)

DMC4 does not link the XMedia WMV9 wrapper the base's `*_wmv_ffmpeg.cpp` hooks (Culdcept, N&B, Viva, Katamari): no
function lies at the wrapper's distances from GetData (status -0xD8 ... filler +0x9A8), and no function stores five
code addresses at +4 / +8 / +12 / +16 / +40 of one object. The WMV9 "decoder_c9e" library (aug07 build) is linked
into the game's own movie classes (`rMovie`, `rMovieOnMemory`, `rMovieOnDisk`, `uDevil4Movie`, `uLbryMovie`), which
draw the frames with their own shader (`system\xfshader\XfYUVDecoder`, three planes). FourCC checks ('WMV3', 'WMVA',
'WMVP', 'WVP2', 'WMV1', 'WMV2') sit in sub_821DC328 (348 instructions), sub_82217C20 (1,254) and a table near 0x821E90D0 (see
out/dmc4_media_census.txt). So the movies decode in recompiled guest code on every platform: correct, at the cost of
the guest decoder's CPU time (Culdcept's took ~97 % of a console core for 720p; DMC4's 160 clips are 256x144 and cost
little; the one 720p trailer is attract-mode only). A host decoder needs these classes mapped first: next work.

### 8.2 The attract movie on the console (run 1, 2026-12-18): too slow, its picture freezes

- Console run 1 (handheld, CPU 1020 MHz) started, played the logos, then `adv_for.wmv`. The picture stood still from about 15 s into
  the film; the game went on at 60 fps. It was closed there: nothing past the film has been seen on the console.
- The decoder thread (XT@821A8F78) took 98-99 % of one core all the time. After 108 s the sound was at about 103 s of the film and
  the picture's reads at about 74 s: about two thirds of the needed speed. The player never shows a frame that is late, and
  the decoder never catches up.
- Reproduced on the PC (tools/pc_slow_thread.py, the thread held to 0.67 of its free use): frozen from 15 s to 70 s, in the same
  scene. Free, the film plays. START leaves the film in both runs, to the title. The console log does not record presses.
- The 160 other clips are 256x144 (a 25th of the pixels): not expected to be slow, not measured on the console.
- The fix to make: FFmpeg's VC-1 decoder (its sources are in sdk/thirdparty/FFmpeg; `ff_vc1_decoder` is to be switched on) hooked at
  this game's movie classes, which are not mapped yet (8.1). Exact pictures are the aim: compare with the game's decoder.

### 8.3 The attract movie by FFmpeg (2026-12-18)

- **The wrapper is Culdcept's after all** (8.1 looked for the wrong form): sub_821DC670 stores its functions into C at +4 / +8 /
  +12 / +16 / +40. GetData sub_821DBCC0, status sub_821DBBE8, flush sub_821DBF80, destroy sub_821DBFD8, decode sub_821DC088, get
  output sub_821DC0E8; the payload fetch sub_821AD238; V at C+32 with Culdcept's fields; statuses 0 / 9 / 10 as Culdcept's.
- **app/src/cpu/dmc4_wmv_ffmpeg.cpp**, key `dmc4_wmv_ffmpeg`: 0 the game's decoder, 1 FFmpeg for the VC-1 movie (default), 2 both,
  compared. The 256x144 WMV3 clips stay the game's: in time on the console, not compared.
- **Skipped frames (1-byte payloads) go to FFmpeg too:** they are P pictures the B pictures refer to. And Microsoft's decoder swaps
  its two references on one, where FFmpeg repeats the newer (patched in our libavcodec/vc1dec.c). Without it 78 pictures differed.
- **Checked:** 6,164 of 6,164 pictures of the whole film identical. On the PC, FFmpeg as plain C takes 42 % of the guest decoder's time:
  about 0.63 of a console core expected. Not measured on the console yet.

### 8.4 Console run 2 (2026-12-18, about 22 minutes, handheld): title to the end of Mission 1

- No crash, the only error `\Device`. Fights mostly 58-60 fps, cutscenes 37-55 (also without shader compiles: cause not checked).
- **Stutters:** shaders missing from the cache, compiled while playing. The run's list is out/pipeline_lists/console2.bin (991 records the
  emulator's lists lack); the cache made from all three has 3,208 variants, 952 of them new.
- **Open:** a square outline around the gunshots on the result screen. The Prologue's lessons run even with Tutorial Off, so a
  script does not get there on the PC; out/live.py drives the PC program by hand.

## 9. Direct3D functions the base leaves unhooked and this game calls (2026-12-18)

The base's unhooked list is Katamari's. Every function in 8215A000-82188000 that code outside calls was listed against
the hooks. The game draws through one dispatcher, sub_8246A5A0 (2,716 instructions, 11 unhooked callees):
- **bound now:** XGRegisterPixelShader 82160B90 (without it no pixel shader of the game is known to Renut),
  SetClipPlane 8215F0E0, SetVertexShaderConstantI 82160A90, SetPixelShaderConstantI 82160AE8, and BeginZPass 82168460 /
  EndZPass 821687A8 as no-ops (the original replays the recorded draws twice; Renut draws them once, in full);
- **left to the game's code:** 82160800 / 821608E8 (shader constants F) and 8215F130 (blend control, +0x2938) write the
  device fields Renut reads; 82161F28 (hi-Z flush) writes into Renut's ring sink; 8216xxxx header / offset helpers only
  touch guest memory; 82164740 and 8215FC70 branch to hooked functions.
Seen running on the PC since 2026-12-18 (section 10).

## 10. The first PC runs and their picture faults (2026-12-18)

The PC port (Renut, Vulkan) boots, plays the attract trailer, reaches the title and menu, and with New Game plays the
opening scenes and the tutorial fight in the church (out/pc_runs/play2: 225 s, no crash). A scripted run needs the A
presses that answer the sign-in and storage boxes after START.

| Fault | Cause | Fix |
|---|---|---|
| 52 vertex shaders did not compile | 8-bone skinning reads BLENDINDICES1, which had no input location | `RENUT_VERTEX_INPUT_BLENDINDICES1` (shader_common.h): location 26, COLOR2's, which no shader of this game reads |
| Lines from 384 down dark | the game resolves each tile itself, through a temporary surface at EDRAM base 0 with a tile-local rectangle; D3D adds the tile's origin only when BeginTiling's own targets are bound | `dmc4_renut_tile_local_resolves` (hooks/draw.cpp) adds it |
| Whole frames without the scene | the same EDRAM is drawn as 8_8_8_8 and read as 2_10_10_10_AS_16 | `asura_renut_view_sync_32bpp` on |
| The same, less often | that temporary surface sits in a reused heap slot and its header was read when the render thread got to it | `banjo_renut_all_surface_headers` on, with `banjo_renut_chain_reuse` and `banjo_deko3d_scanout_handover` off, as the key asks (both on again since 2026-12-19: 17 and 19) |
| A clear a frame dropped (size guard) | small textures are cleared through a 4x view at half size: 256x1 becomes 128x0, and 0 wraps in the header's size word, which the console's GPU does not read | `SurfaceWidth` / `SurfaceHeight` (d3d.h) read the wrap as 1 |

The runs behind rows 2-4 are one build with three settings (out/pc_runs/mA, mB, mC; matrix1.png).

The title's flat grey sky with the menu open: the last colour pass (a matrix, then the 256x1 table) takes the sky past 1.0
and the menu dims the picture by half. The matrix and the table were read from a capture and are sane; whether the
picture before them is as bright on the console was checked against the SDK's emulated GPU (`--banjo_renderer=emulated
--gpu_plugin=xenos`; `--gpu_plugin=xenos` alone still draws with Renut): the two title pictures match (own2 against ref1),
so the bright sky is the game's. Only the title was compared, not gameplay.

RenderDoc: its Vulkan layer has to be named for the game's process (tools/run_pc_rdc.ps1 does), and not for qrenderdoc.
`rdc_consts.py` prints the float constants of a Renut draw from a wrong place (the set's base is counted twice): read them
just below the shared constants' offset instead.

## 11. The Switch build (2026-12-18)

- **Shaders.** All 2,070 compile for deko3d (tools/switch_shaders.ps1; 564 vertex, 1,506 pixel, 0 failed).
- **No libopus on this PC.** `C:\devkitPro\portlibs\switch` does not exist here. The folder is configured with
  `-DREX_SWITCH_OPUS=OFF`: nothing this port ships is Opus. Opus re-encodes of the sounds (docs/media-compression.md) need
  devkitPro's `switch-libopus`, and H.265 clips its FFmpeg: downloads, so the user's decision.
- **The hooks in the generated code.** direct_calls.py (post_codegen) sends calls past functions no source hooks: a hook added
  afterwards is bypassed until post_codegen runs again in full. tools/hook_bypass_check.py after every change of the hooks.

- **First NRO** (2026-12-18 16:34, 70.7 MB; builds\2026-12-18_1635_first_untested): links without NVK (option off; what is
  left of Mesa is uam's shader parser, and two empty Vulkan stubs). It ran in the emulator the same day (below); no console run yet.
- **find_self_loops.py: one, sub_82477228, and it is the game's own.** It reads a DNS lookup's status once and loops on the
  register while it is 10036 (in progress). NetDll_XNetDnsLookup always gives status 1 (an error), so it is never entered.
- **Memory while building.** hooks/draw.cpp's and render/draw.cpp's compilers take 2.4 GB or more each: beside a running
  game, one job (out/lowmem_ninja.ps1).
- **The PC build can generate the code again by itself.** Its ninja file has a rule for it, and after a run of
  tools/codegen.ps1 outside ninja it held app/generated for out of date: the PC build of 16:38 ran the generator and all of
  post_codegen again (about 75 minutes). The result was the same: "341 of 341 generated files unchanged", so the first NRO's
  tree still stands, and the four checks (hook bypass, hook arguments, cc entry, cc exit) gave the same numbers. A dry run
  stops at "Re-running CMake"; take the RERUN_CMAKE statement out of a copy of build.ninja and run `ninja -f <copy> -n`.
- **PC after the rebuild (18:00):** out/pc_runs/play3, 225 s to the tutorial fight, no crash, the usual one error. From 60 s on it
  ran uncapped (300 to 1,480 frames a second). Not the new build: back to back for 100 s the new program held 165 throughout
  and the old one slipped to 258 once (pace_new, pace_old). The PC port is paced by the display only, so it runs free when
  the display does not hold it back; why that happened was not looked into. `frame_cap` is the way round it.
- **Before anything is published:** the NRO holds build paths (`D:/360ports/...`) and the source snapshot has this PC's user
  folder in some tools (tools/build_switch.bat among them). The package here is for the user's own console.

- **Stock Ryujinx 1.4.0 runs it (2026-12-18), with a build of its own.** The console's NRO ends at "Memory::Initialize: unable
  to allocate the start of the XEX range", 0xE401: without a loader the guest window used the pseudo-handle, and Ryujinx
  refuses it in svcMapProcessCodeMemory, svcSetProcessMemoryPermission and svcMapProcessMemory. `REX_GM_SELF_HANDLE=1` (base
  port 832) gets a real handle and all three work, with one backing in five views (tools/probes/gm_probe.c measured each).
  shadow-nx had the same error and noted the exchange as impossible there; it is not.
  - **tools/relink_emu.py** makes app/out/switch-emu/renut.nro from the Switch build's objects. The unit goes before the link
    flags: they hold --whole-archive with the library's copy, and the first definition wins (the first try linked the old one).
  - **The emulator's toml needs `renut_prefetch_selftest = false`**, at the top level and not after `[input_p1]`: the
    self-test reads an unmapped address on purpose, and Ryujinx hands no fault to the program.
  - tools/emu_crash.py names a Ryujinx crash's guest stack. out/emu_paused.ps1 freezes this port's own build for a run.
- **Run emu5 (430 s):** logos, title, New Game and the opening scenes, no crash, the only error `\Device` as on the PC.
- **The DKSH cache** comes from the run's pipeline_list.bin: tools/deko3d_variant_cache.py with `--glsl` at its default
  (glsl_opt). With out/deko3d_shaders/glsl none of the run's own shaders match. Draws that waited for a shader: 139 in emu5
  (no cache), 8 in emu6 (emu5's list), 0 in emu7 (emu5's and emu6's lists: 1,729 variants, 7.95 MB). The lists are kept in
  out/pipeline_lists; a later scene's list is added with another `--list`, the last cache with `--merge`.
- **Run emu6 (800 s):** the tutorial fight from 100 s on, 45 frames a second in this PC's emulator (no measure of a
  console), no crash. Run emu7 (270 s): the two threading options on, no error.

## 12. Hand-written natives the library offers (2026-12-18)

`natives_find.py out/renut_image.bin --xdk 6274`: 452 functions, 356 of them sure (the same instructions), 96 to check by
hand; nearly all XAudio and the C runtime, from PGR4 (XDK 6132) and PGR3. `tools/dmc4_library_natives.py` follows each sure
one through its helpers: **18 are self-contained** (maths, memcpy, memmove, a block copy, six of the LZX decoder's); 197 call
guest code and 100 name tables at their own game's addresses, which have to become this game's first; 41 are in the base's
header already or have no code in the library (memset, memcpy 8227EE00). The XAudio reverb (8216DDB8) is one of the 100.
None is in yet: they go in after the first start on the Switch build, each under the guard (natives/README.md, step 5).

## 13. The two picture faults of console run 3 (2026-12-18)

- **Blue in the cutscene after the rolling lesson (in play only).** The draw vs B984A3246BF22F95 / ps 27515A9AEB7A09D1 (depth
  test ALWAYS, depth written by the shader) gives the photo's picture when computed with GREATER_EQUAL against the old depth:
  93 % of its pixels fail. Why the console's GPU tests it that way is not known, and Ryujinx never shows it.
  `dmc4_depth_overwrite` (render/draw.cpp; 3 = both, the default): 1 sends the depth state again before such a draw, 2 clears
  the old depth to 0 where the draw is proven to cover it whole, 0 is off. The emulator can only show that nothing else
  changed; **the console has to confirm it.**
- **Squares round the gunshots on the result screen.** The last scene is a glass over the result picture, opaque, with holes.
  Its layer (1280x720, the 8:8:8:8 words) takes the scene with the destination's alpha kept, and the shots write alpha in
  64x64 squares. The game sets that alpha to 1 by clearing the same EDRAM through another layout, 640x360 (the quarter-size
  clear). The base noted such a clear (`vivapinata_edram_clear_overlap`) and gave it to a resolve only, so a draw found
  alpha 0 and only the squares were seen. `dmc4_edram_wipe_before_draw` (on) gives it to the next draw into that target,
  in the target's own format, when no other view of the EDRAM was written since. It is what the console does, so it is on.
- **Emulator run fix1 (986 s from boot to the result screen):** both at work in the log, no new error, the glass whole with round
  holes, then shattering; no fault seen in the rest of the run's pictures. The wipe acts about once a frame.
- **A trap:** a screenshot of the game's own (nfsmw_captura) saved within 0.05 s of a RenderDoc capture's end can be black or lose its
  background. Runs rdchh1 and fix1 both have them; the captures themselves are right.
- **Shader cache 3:** lists emu5, emu6, emu_fix1, console2 and console3 over the console's own cache: 4,485 variants, 17.5 MB, 0
  failed, 0 missing for console run 3. The cache played in run 3 lacked 255 of that run's 1,033.

## 14. The dark opening, and the game's display curve (2026-12-19)

The question: the blacks of a new game's opening (Nero running to the cathedral while Kyrie sings) look too deep on the console. Looked at in
the emulator, RenderDoc captures of the whole opening (out/emu_runs/open2, 40 captures; capture 1 the street, capture 7 Nero's face).

- The blacks are the game's own grading. The last colour step of the frame is a 3 x 4 colour matrix (constants c48-c50). In the street shot it is
  x * 1.0989 - 0.0989 (with a little mixing between the channels): black is put at 0.09, so everything under 23 of 255 becomes 0. Nero's
  close shot has x * 1.0309 - 0.0309 (black at 0.03). The values change with the shot.
- Street shot, share of the picture that is exactly 0: 0 % in every step before that matrix, 44.7 % after it, 44.7 % in the output. The formula with
  the game's constants gives the drawn picture to within 1 of 255. The detail is there before the step (out/street_step.png: left after, right before).
- No gamma conversion is missing in the steps read: the scene target is plain 2_10_10_10 (the shaders write half the colour), the tone step is
  2 * 0.9 * x, and neither it nor the colour steps has gamma code, in or out. The log names no gamma target format.
- NOT checked: a picture of a real Xbox 360 beside it.

The display curve. The game loads a curve into the 360's display (D3DDevice_SetGammaRamp); `banjo_renut_game_gamma` (off) leaves it out. Measured
with it on (emulator, run gamma1), 8 bits in -> out: 0 -> 0, 1 -> 2.5, 2 -> 3.5, 4 -> 5.2, 8 -> 9.2, 16 -> 17.4, 32 -> 32.9, 128 -> 127.1, 255 -> 251.3.
So near-blacks come out 1 to 1.5 steps brighter and 0 stays 0: a small true difference, not the cause of the look. Turning it on changes the picture
a little: the user's decision.

- The game's own brightness screen (uOptionBrightness, table 0x820A9888) is a test picture for the TV. Its functions (read) have no slider and
  do not touch the curve.
- The port's menu row Brightness (`ssasr_brightness`) works on that curve: with `banjo_renut_game_gamma` off it does NOTHING. It moves the midtones;
  what the matrix has cut to 0 stays 0.

## 15. Console run 4: where the GPU's time goes (2026-12-18, handheld, the GPU profiler on)

Both picture faults of section 13 are gone on the console (the user). 78 windows of 10 s: 46 at 58 fps or more (GPU 13.6 ms, render thread 7.8);
32 under (frame 21.1 ms, GPU 18.5, render thread 9.0, the game thread's own 8.0). In 27 of the 32 the GPU fills the frame. The worst: crowded fights,
23:49-23:52, GPU 23-27 ms, 37-48 fps. The 25 heavy profile blocks (17 ms or more), 20.4 ms a frame on average:

| ms | what |
|---|---|
| 10.85 | scene and full-screen draws at 1280x720 |
| 2.71 | depth resolves |
| 1.61 | colour resolves |
| 1.02 | SyncColorView |
| 1.00 | depth-only draws at 1280x720 |
| 1.50 | draws at 640x360 and 320x180 (post-processing) |
| 0.62 | shadow maps 2048x2048 |
| 0.46 | present |

5.3 ms of it is copying (the two resolves and SyncColorView). That is the first place to cut with the same pixels. In a late 10 s report about 3 depth
resolves a frame are drawn after all (2 because a draw writes depth, 1 "other") and 3 colour ones. Candidates: those, and
`sasrt_gpu_lazy_depth_resolve` (off). The single draw of PS 27515A9AEB7A09D1 costs 0.82 ms. 60 fps in the heavy blocks needs about 4 ms less on
average, and 7-10 ms less in the worst fights, so the copies alone do not give a locked 60 there.

## 16. Image copies taken out, and the display curve on (2026-12-19)

No picture change is meant by the copy keys; the display curve is the user's decision (section 14) and is on in the built-in settings.

How a resolve works here: it is not drawn. The texture samples the target's own image until something writes the target; then the copy is drawn
(`MaterialiseLocked`). When the target is about to be replaced WHOLE, the texture can take the image and the target gets another: no copy.

`dmc4_diag_handover_lines` (off) logs every 10 s which source line still draws a copy, from which target, and why an image was not taken.

| key | default | what |
|---|---|---|
| `dmc4_cover_takes` | on | A draw that replaces the whole target (a pass-through vertex shader of `Dmc4CoverVs`, no blending, every channel, no test that can drop a pixel, proven to cover it) gives the old image to its texture. Also the shadow map's clear, which the game draws with no pixel shader (vs EA09C80C19A0A46B). |
| `dmc4_cover_skips_sync` | on | The same proof: the EDRAM view's old contents are not copied in before such a draw (`SyncColorViewBeforeDrawLocked`). |
| `renut_resolve_clear_joins` | on here (base: off) | Base port 797. The game clears the scene in two halves, rows 0-384 and 384-720, back to back (guest loop sub_8246A5A0): neither was a whole clear, so scene colour and depth were both copied. Joined, they are one whole clear. |

The edges are now worked out in 1/256 of a pixel, as the rasterizer has them. The post passes' viewport starts at 0.50001526 at 1920x1080; without the
rounding the proof said row 0 was not covered. One picture seemed to say the same: on the console's result screen row 0 differs from row 1. It does so
in the emulator too and in the first COLUMN as well, and no other console picture shows it: it is the game's own edge.

Left over in play, a frame: 1 depth copy (B9AA0620 to B9AA04A0; a later draw writes that depth, so it is needed) and 1 colour copy into the displayed
image (`banjo_deko3d_scanout_handover` saves it since section 19). Before: shadow depth, scene depth twice,
scene colour, the post pass's colour and the displayed image. 3 view copies a frame are left out as well.

Checked in the emulator (run cover4, every key on, played by hand: tutorial on, from the title to Mission 1's result screen): the cutscene that was
once blue, the gun marks on the result screen, every lesson and the fight. No wrong picture seen, no "hand-over lost", no draw left unproven.
NOT checked: the time it saves (only the console can say), and the white flashes of the Devil Bringer cutscene against another build (they look
right; no earlier run had pictures of that scene).

Emulator tip: the screenshot feature stops after 1,000 pictures (about 19 minutes). out/winshot.ps1 photographs the emulator's window instead.

## 17. Console run 5, and the fast draw path on again (2026-12-19)

Console run 5 (the user's, handheld, the GPU profiler on, the build of section 16) against run 4 (the build before it). Not the same play: compare the
shape, not the last digit.

| | run 4 | run 5 |
|---|---|---|
| GPU ms a frame, profile blocks: median / 90th percentile / highest | 15.4 / 22.5 / 27.0 | 12.6 / 17.9 / 23.0 |
| 10 s windows at 58 fps or more | 46 of 78 | 59 of 90 |
| windows under 58: frame / GPU / render thread, ms | 21.1 / 18.5 / 9.0 | 19.1 / 16.1 / 11.6 |
| frames over 40 ms | 72 | 77 |

31 windows are still under 58 fps: 17 limited by the GPU (the worst 40 to 42 fps, GPU 22 to 24 ms), most of the other 14 by the render thread (750 to 838
draws a frame, render thread 17 to 19 ms, 50 to 55 fps). No draw waited for a shader. The user saw core 1 full in the fights and about 70 % on the
others: core 1 is the render thread's.

The cause: every draw took the long way ("0 fast, 416921 full"). `FastDrawLocked` needs four keys, and `banjo_renut_chain_reuse` was one this port had
turned off with `banjo_renut_all_surface_headers` on 2026-12-18 (port 174's advice: the kept targets were known by their header's address only, and this game
puts several surfaces at one address in a frame). Port 458 has since made the reuse read the captured headers.

`banjo_renut_chain_reuse` is on again, with one check more (`Dmc4HeadersMovedLocked`): a draw whose captured headers are not those the kept targets were
made from looks its targets up again, whether or not the game's destination packet changed.

Checked in the emulator (run fast1, `banjo_renut_fast_draw_verify` and `banjo_renut_chain_reuse_verify` on, played by hand, tutorial on, from the opening
into the sword lesson): 14,953,668 draws fast, 1 full; 14,478,630 kept targets compared with a fresh look-up since the start, 0 different;
3,962 times a header moved, never without the destination packet changing too (so the new check is a guard that has not yet been needed). The once-blue
cutscene is right. Six "pipeline differs, first byte 472 of 472" lines: the known harmless case (the same key, a pipeline object made anew).
Then the package itself (run ship5, its own dmc4.toml, 25 minutes, played by hand through the gun and jump lessons, then left standing): 23,314,106 draws
fast, 1 full, no error, every shader in cache 5, the pictures looked at are right.
NOT checked on the fast path: the High Roller and Buster lessons, the Dante fight and Mission 1's result screen (the gun marks of section 13). The clear
that fixed those marks (`ApplyEdramWipeBeforeDrawLocked`) is called by both draw paths before they bind, and ran as often as before (65,536 times by
frame 30,491; 31,802 in cover4).
NOT known: what it saves on the console. Only a run there can say.

### The four-core mode

`banjo_system_core = 1` is in the settings, but no run has had it: "process cores 0x7, system core -1 ... forwarder NPDM not written: running as
0100D0B01C4F4000, not the forwarder 0100434307DF0000". Started from the homebrew menu inside another title, the program has cores 0 to 2. It needs its own
forwarder (0100434307DF0000, or one Sphaira makes of this NRO, which the code knows): the first start writes the permission file, the next has core 3.
Then the port places its own threads: the render thread stays on core 1, its command-sending half (`banjo_deko3d_command_stage`), the cache-warming helper
and audio go to core 3; the game's threads stay on 0 to 2. Horizon uses part of core 3. Not measured for this game.

### The user's answers after run 5

The Brightness row works; the white flashes of the Devil Bringer cutscene are the game's own design, leave them; no stutter seen.

## 18. Console run 6: what the fast draw path saves (2026-12-19)

The user's run, handheld, the profiler on, 15 minutes, the build of section 17 (0d3bed90) against run 5 (the build of section 16). Not the same play, so the
cost per draw is the fair figure (out/per_draw.py):

| | run 5 | run 6 |
|---|---|---|
| draws the fast way / the long way | 0 / all | 17,247,306 / 1 |
| render thread, us a draw (reports of 100 draws a frame or more) | 29.0 | 21.3 |
| the same at 750 draws a frame or more | 22.3 (825 draws, 18.4 ms) | 16.0 (954 draws, 15.3 ms) |
| 10 s reports with the render thread over 16.7 ms | 7 | 0 |
| 10 s windows at 58 fps or more | 59 of 90 | 65 of 89 |
| windows under 58 by limit: GPU / render thread / loading and other | 17 / 6 / 8 | 15 / 0 / 9 |
| frames over 40 ms | 77 | 68 |

The render thread is no longer what holds a slow window. It is still close in the fullest scene (08:48, 1,037 to 1,075 draws a frame: render thread 15.8
to 16.6 ms, GPU 17.4 to 17.9, 55 fps): there both have to come down.

Left: the GPU, 16 to 20.7 ms in 15 windows (47.7 to 57.3 fps). In the 6 heaviest profile blocks (19.3 ms): the 1280x720 scene 12.3, depth-only at 1280x720
1.2, colour resolves 1.0, 640x360 post-processing 1.0, depth resolves 0.9, shadow maps 0.9. Copying is now 2.1 ms of it (run 4: 5.3), so the next cuts are
in the scene's own drawing. Most windows need 1 to 2 ms less, the worst about 4.

Long frames: the biggest are loads (1,163 and 835 ms at start-up, 461 ms twice). No draw waited for a shader; 6 variants not in the cache were compiled in
the background. No new error, no "hand-over lost".

The user turned `four_core_mode` off in the menu; no effect while the game starts from the homebrew menu (cores 0 to 2 either way).

## 19. GPU cuts for the heavy scenes: depth without stencil, and the display's picture (2026-12-19)

In console run 6 the GPU limited 15 of 24 slow windows, most by 1 to 2 ms. In the 12 windows of 17 ms and more the scene's cost is spread over many
materials (none over 0.91 ms a frame). Depth stood out: depth-only drawing 1.30 ms, depth resolves 1.28 (0.75 ms a megapixel, 2.5 times a blended colour
pass).

**Depth without its stencil plane (`dmc4_depth_lean`, on, A/B 256).** The game makes every depth buffer D24FS8. Here that is D32_FLOAT_S8_UINT, 8 bytes a
sample; D32_FLOAT holds the same 32-bit depth in 4. Stencil is used by 0 draws in 9 of 10 captures, but by 18 of 331 in the cutscene after the rolling
lesson, so the base's `renut_depth_float_no_stencil` would break that scene. This key leaves the plane out only while nothing uses it:

- a target starts without it; the first draw with the stencil on gets the target made again with it, the depth copied, the stencil 0 (what the last clear
  left: a clear to any other value brings the plane back too);
- it stays for 120 frames after the last such draw, and goes at the next whole clear of depth and stencil, where nothing has to be copied;
- the pipeline keys still say the format with stencil, as no deko3d pipeline depends on it: the recorded pipeline lists and the shader cache stay valid.

Only on deko3d, only single-sample. The log has "depth without stencil" every 10 s and the first 16 draws that brought the plane back. WWE 2K14's port
gained 1.5 to 2.5 ms from halving its depth format; what it gives here is NOT measured yet.

**The displayed picture read from its target (`banjo_deko3d_scanout_handover`, now on, A/B 74).** It saves the one colour copy a frame into the displayed
image. It was off because `banjo_renut_all_surface_headers` asks for that, but FrontBufferImageLocked reads only host images, no surface header.

**Dropped: handing the restore pass's images back.** The pass that draws the kept scene back was thought to copy depth unchanged. A dump shows the colour
identical (0 pixels differ) and the depth different in every pixel: x - x * 0.001, in every one of them. Only the colour could be handed back, and the
effects drawn after it then need the texture to have its own copy, which takes the saving.

**Checked in the emulator, played by hand.** Run lean1 (8 min): title, opening, sermon, the Move, Gun Attack, Jump and Side Roll lessons, and the cutscene
after the rolling lesson: 747 stencil draws in 10 s, the plane back at 2 draws, 0 failed. Run lean2 (5 min): the settings of renut_gpu_ab.toml with 6 s
halves through the title, the opening and the fight: all five targets switched. In both no wrong picture seen, 0 hand-overs lost, 0 shaders compiled, no
new error. The pictures were looked at, not compared pixel by pixel with the old build. The emulator says nothing about speed.

**The console comparison: renut_gpu_ab.toml** (configs/ in the package; copy it over dmc4.toml). 20 s halves: 256 and 74 as above, 257 Maxwell's tiled
caching and 258 lazy depth decompression (both off; their OFF half turns them on), 1 the control. One cycle is 200 s, so it wants a heavy scene held for
several minutes. The GPU time is in its "[renut A/B]" lines without `renut_gpu_profile`, which stays off as it adds GPU work.

## 20. Resolve destinations the game has freed are released (2026-12-19)

In console run 7 the host textures of resolve destinations went from 31 (74 MB) to 408 (515 MB) in 24 minutes and never down, until a 32 MB depth target
could not be made.

**Why they stayed.** The game builds its texture headers itself, in memory of its own heap, and frees them there. D3D is never told
(D3DResource_Destroy), no memory goes back to the system, and `banjo_renut_keep_gpu_written` keeps every GPU-written texture from the idle and cold
releases. So each scene's destinations stayed until the game ended.

**The fix (`dmc4_release_dead_resolves`, on).** A destination goes only when all of this holds:

- its guest header no longer describes it;
- nothing bound it or resolved into it for 600 frames (reads through another texture, its depth words or its stacked slices count as uses: they did not
  mark it before);
- its memory is another's: the CPU wrote an inner page of it since its header was last seen, or a newer destination lies over one.

The console's own memory no longer holds the old picture then, so no read can want it. At most 4 are looked at a frame, one round every 120 frames. The
log has "resolve destinations (dmc4_release_dead_resolves)" every 10 s and the first 24 releases one by one. It needs the store cards.

**Checked in the emulator, played by hand** (run dead1, 8 min, the route of lean1: title, opening, sermon, all four lessons, the cutscene after the
rolling lesson, the start of the melee lesson). Destinations: 36 with 88 MB at the end, against 98 with 305 MB in lean1; the cutscene's 82 MB went after
it. 52 released. No wrong picture seen, no new error. About 12 small ones (0.6 MB together) stay because nothing has come over them yet.

**Not shown by the emulator:** SASRT's port once hung the console's GPU with releases of idle textures, cause not found. This release is rarer and waits
600 frames, but a console run has to confirm it. `dmc4_release_dead_resolves = false` brings the old behaviour back.

## 21. The black flicker: a target built after the clear of its memory (2026-12-19)

In play, now and then, one frame had no 3D scene: black, with the HUD drawn as usual (console run 8: 4 of 588 frames of a video). The emulator does it
too, in the first plaza of Mission 2 and in the cutscene before it.

**How it was found.** A recorder (render/dmc4_black_trace.h, compiled in only with `DMC4_BLACK_TRACE 1`) keeps the last 16 frames' clears, resolves, view
copies, targets built and draws, and writes them out when the middle of a captured frame is black after one that was not. Seven lost frames in the first
run: in each the 1280x720 colour and depth targets had been built in that very frame.

**The cause.** The game draws its frame at 2x in two tiles of 1280x384 and clears colour and depth together through a 640x384 view at 4x: the same 768
EDRAM tiles with a quarter of the pixels. On the console that is one memory. The host keeps a target per view, and that clear reached

- colour targets of another layout, only if they were there already (vivapinata-nx's `edram_wiped`);
- depth targets never. They were right only because each frame ends by clearing its own depth.

The game changes between this layout and a 1280x720 one at 1x from scene to scene and in fights. A view unused for 250 ms is retired
(`banjo_renut_keep_unused_targets`) and built again when the game comes back to it: just after the clear. Its depth was then whatever the memory held, the
whole scene failed the depth test, and the next frame was right again.

**The fix (`dmc4_edram_wipe_late_targets`, on).** The last 32 clears are kept with the EDRAM tiles they filled. A target built over tiles a clear filled
starts with that clear, and a depth target takes one made through another view before its next draw or resolve; neither if anything was written there
since. The tiles are counted from the game's own surface size (1280x384), not from the host target's (1280x720): the first version used the host's and
the plaza still lost 9 frames. A target that holds that clear already is left alone, so an ordinary gameplay frame has no extra clear.

**Checked in the emulator, played by hand,** every picture the capture could take looked at by the recorder (about 25 a second):

| Run | Lost scene frames |
|---|---|
| black1, without the fix | 7 of 10 black pictures, then stopped |
| black2, first version (host's size) | 9 in the plaza, the recorder's limit |
| black3, the fix | 0 in about 4,000 pictures of the plaza, fighting and standing |

The black pictures left in black3 (2) are the game's own fades. NOT run on the console yet.

**Speed, from console run 8** (the same scene held still in Mission 2; 20 s halves; 09:54 to 10:00 partly left out for the screenshots):

| Switch | GPU ms on / off | Kept |
|---|---|---|
| 257 tiled caching | 18.8-19.05 / 16.6-16.85 | off |
| 74 the display's picture read from its target | 16.7-16.9 / 17.3-17.5 | on |
| 256 depth without a stencil plane | 16.75-16.84 / 16.9-17.2 | on |
| 258 lazy depth decompression | 16.79-17.05 / 16.68-16.97 | off |
| 1 nothing (control) | differs by 0-0.2 | |

These are the settings the build already has. The scene stands at about 58 fps, held by the GPU (16.8 ms) and the render thread (16.6 ms) alike.

## 22. What slows the boss room of Mission 2 (console run 10, the GPU profiler on)

Handheld, 1280x720, GPU 460.8 MHz, 109 windows of 10 s: 81 at 58 fps or more, 24 at 50 to 58, 4 below 50. out/run10_prof.py, run10_prof2.py and
run10_cpu2.py read the log. Everything slow from 11:49 on is in the room st009. Two limits, at different times:

**The cutscenes: the GPU** (11:49:23 to 11:49:43 and 11:52:14 to 11:52:54, 36 to 57 fps; the threads together use about 100 % of 300 %).

| pass, ms a frame | 11:49:37 (30.1) | 11:52:28 (22.5) | 11:52:38 (23.7) |
|---|---|---|---|
| soft particles, PS 0F0BDF2403BF5EA7, blended: 4 to 7 million pixels, 0.9 ns each | 4.8 | 4.1 | 6.1 |
| a noise over the whole screen, PS DCCB3B5221163BB2: eight reads of a 3D texture a pixel; cutscenes only in this run | 3.6 | 3.5 | 3.5 |
| a blur of some 17 reads along a direction, PS 7D5642A4EA58CE81 (motion blur by its form), in part of the frames | 2.4 | 0.3 | 1.1 |
| everything else | 19.2 | 14.7 | 13.0 |

Checked and NOT the cause: the blur's early alpha block, which would read every sample twice. Its pipelines have the alpha test at always (903 = 8), so
the block is off. Without the three passes the frame still takes 13 to 19 ms, so faster shaders alone cannot hold 60 there at 1280x720.

**A minute of the fight: the CPU** (11:51:13 to 11:52:04, 51 to 60 fps, GPU 11 to 14 ms, render thread 8 to 9 ms). The main game thread goes from 32 %
to 80 % of a core, the game's helper threads and the XMA decoder rise with it, all threads together 250 % of 300 %.

Hitches: the two of 0.46 s (11:40, 11:41) are at loads of room st004 from the card. Five shaders compiled, no draw waited for one.

## 23. The menu's resolution, dynamic resolution, upscaling and anti-aliasing rows (NOT exact; all off by default)

They did nothing here before: the base finds the draw that finishes the 3D image by its pixel shader (banjo_renut_smaa_after_ps, another game's), and
this game ends its frame with another shader in each room and cutscene. Now the renderer learns it (key `dmc4_learn_composite`, on;
render/dmc4_composite.h, `LearnedCompositeLocked` in render/draw.cpp):

- A pass counts when it is one rectangle (primitive 8, 3 vertices) into the one 8-bit 1280x720 single-sampled target, all channels, without blending or
  a depth test, and reads a 1280x720 texture the GPU resolved into (`HostTexture::render_target`). A film or a 2D menu has none, so it stays at the
  display's size.
- The last such pass of a frame (its shader, and which of that shader's draws) is kept for 30 frames. The first pass of a frame that is one of those kept
  is taken as the end of the 3D. Too early costs a little GPU time, the picture is the same; a miss draws one frame's HUD at the 3D's size.
- With the 3D at the display's size, dynamic resolution off and anti-aliasing off (the defaults), none of it runs.

First version's fault, found with a RenderDoc capture of the plaza: it tested `HostTexture::resolves`, which only counts depth resolves, so menus
and cutscenes worked and the rooms did not.

| Emulator run (Mission 2: menus, two cutscenes, the plaza, a fight, the pause menu) | Result |
|---|---|
| 540 lines fixed, bilinear | the 3D 960x540, the HUD 1280x720; the last pass known in time in 4,609 of 4,614 frames |
| dynamic, a step every 4 s, 540 to 720 | every step drawn; 2,836 of 2,840 |
| 540 lines, FSR 1 Lite and FXAA | right |
| the defaults (docked, 1920x1080) | right; 0 passes learned in 3,600 frames, 0 pictures scaled |

The pictures were looked at once a second, so a fault of a single frame at a change of size could have been missed. NOT run on the console.

Defaults changed with it (app/dmc4_switch_defaults.toml, src/game_menu.cpp): SMAA off (it would have started to run), the docked rows shown as they are (1080, no
dynamic resolution); dynamic resolution, when turned on, is for 60 fps: 15.8 ms of GPU time (34.5 before, a 30 fps game's), down after 0.5 s, up after
2 s, only the render thread counted as the CPU's side. These numbers are a first choice, to be set from a console run.

**The upscalers.** The newer base (github.com/ChanseyIsTheBest/renut_nx_ultimate_base, ports 945-948; our copy ends at 905) also has MAKO's scaler. Its
console times there, 540 to 720 lines: MAKO 1.50 ms (FP16; 1.84 and 2.33 the other forms), FSR 1 Lite 1.67, FSR 1 Full 2.31. Not taken over yet. Its port
940 makes a shader cache's variants for sizes below 720, which the rooms not yet seen at those sizes would need.

## 24. FSR draws the 3D at 540 lines by itself (2026-12-19)

**Undone the same day at the user's word ("revert to the base's fsr implementation"), commit 95ecb7d0: the key, the help text and the shaders' if / else are
gone; FSR is the filter alone and the resolution rows say the 3D's size. FSR's early return is therefore back, and with it FSR Full's purple dark areas
in Ryujinx (the hardware takes the return). What follows is kept for the fix and the cause.**

The user: "fixed handheld reso should be 1280 x 720, with FSR it should create a 720p by upscaling a 540p base on quality mode". In the base, FSR 1 is
only the filter: the 3D's size is the resolution row's alone, so FSR with 1280x720 chosen had nothing to scale.

Now (key `dmc4_fsr_base_percent`, 75; `FsrBase` in banjo_renut_tuning.cpp, where the two sizes are read): with Upscaling FSR Full or FSR Lite and the
display's own size chosen, the 3D is drawn at 75 % of its lines, rounded to the sizes' grid of 36: 540 for 720, 792 for 1080. A smaller size chosen
stays the base as it is; 100 is the old way. AMD's own "Quality" is 1.5 times (67 here: 468 for 720 on this grid); 540 to 720 is 1.33 times, sharper than it.
Bilinear (the default) still draws 720 lines: the default picture has not changed. Live, from the menu's row. The row's help text says it, in 12 languages.

**FSR's wrong colours in the emulator.** The first test showed FSR Full's flat, dark areas purple. RenderDoc: the pixel (400, 480) had green 0.257 after
EASU and -0.068 after RCAS, red and blue right. Both shaders leave main early on a flat pixel with a `return`; uam makes that PRET and RET, which the
hardware takes (the address set is the program's EXIT), but Ryujinx says "Invalid return on main function" and runs on over the output registers.
Both are if / else now (SSY, BRA, SYNC; the arithmetic is the same; RCAS's code the same size, EASU's 64 bytes longer). The base has the same two shaders:
for a hand-off.

Emulator, by hand, one run with the filters taking turns every 15 s (`renut_diag_bench_cycle = "up:2,up:5,up:0"`): title, Mission 2's opening, mission
screen, tutorial card, plaza with two enemies: the colours right with each, the HUD at 1280x720, "Render resolution" 960x540 with both FSRs and 1280x720 with
bilinear, no shader warning. The menu's row itself was not pressed (the cycle goes through the same function). NOT run on the console.

## 25. The newer base and MAKO: started, put off by the user (2026-12-19)

The user: "revert to the base's fsr implementation, also update the base and add mako for comparison", then "cancel the mako rebasing for now, we'll take it
up in another update". The port is back at 95ecb7d0; nothing of the newer base is in master. For that update:

- **../base-new**: a clone of github.com/ChanseyIsTheBest/renut_nx_ultimate_base at a362ebfb (ports 906-976). D:\renut-ultimate\base was not touched (8f48c3d5).
- **Branch base-a362ebfb**: the newer base's files as one commit on our first one (no history, our line ends; out/base_merge_commit.py). **Branch
  base-update-976** (6527b984): it merged into 95ecb7d0, 8 conflicts in 7 files resolved. Our hooks, native lists and settings kept; Katamari's SDK natives off
  (`RENUT_KATAMARI_SDK_NATIVES`); D3DResource_AddRef / Release in the base's short form at 8216FF90 and 82170008. It has never been built.
- **Left to do there:** MAKO is `banjo_renut_upscale_filter` 6 and its sharpness a menu row. The code has to be generated again (out/regen.sh; batch 8, the
  reloads after calls off, the raw rule of port 974; about 75 minutes last time) and all of the Switch build compiled (sdk/include/rex/ppc/context.h changed). uam
  (patch 19) and XenosRecomp (ports 915, 916) have to be built and the 2,070 shaders translated before the shader cache is made again. The PC's uam of the
  newer source is in out/deko3d_tools/uam-build_976.
- **out/deko3d_tools/uam-build** is a copy of shadow-nx's folder: its CMakeCache points there. tools/deko3d_build_tools.bat stops on it; give it an empty folder.

## 26. LSFG from 60 to 120 on the TV: can it work? (2026-12-19, a check only, nothing built)

The user: "I wanted to check if we can implement usable lsfg with option to scale 60 to 120 for docked mode".

- **The display.** github.com/masagrator/FPSLocker (with SaltyNX) sets the docked refresh rate, up to 120 Hz. github.com/masagrator/sys-dock lifts the OLED's docked limit
  (75 Hz at 1080p) to 120 at 1080p; its README warns of unexpected results that can damage hardware. 1280x720 at 120 Hz needs less than the OLED's
  normal limit, by the pixel rate (not tried). SaltyNX is made for retail games: whether the refresh rate holds while a homebrew NRO runs was found nowhere; to be tried.
- **The code today** has modes for 30, 25 and 20 real frames only, and 60 Hz is written in: kRefreshNs in lsfg_present.cpp (the swap interval), kRefreshNs in
  katamari_keys.cpp, the menu's help. Nothing reads the display's real rate for LSFG; display_sync.cpp measures it when it runs.
- **To build:** mode 4 "60 x2" (the limiter holds 60, already able to: g_renut_lsfg_hold_fps), the refresh measured from the vsync event, docked and 100 Hz or more
  only (else no frame generation, the game as it is), the menu row in the menu's languages, the log's shown rate.
- **The GPU.** Run 10 (handheld, 720 lines, 460.8 MHz, 110 windows of 10 s): median 13.0 ms, 90th percentile 18.1, longest 27.5. By the clock alone (768 MHz docked): 7.8, 10.8,
  16.5. LSFG 4.01 ms handheld at 540 lines (Katamari, port 903), 2.4 to 4 docked. 106 of the 110 windows stay under 16 ms. An estimate: memory does not speed up
  with the GPU, and no docked run of this game has been measured. 1080 lines for the 3D would not fit.
- The shader files come from the player's own Lossless.dll (installer, lib/lsfg.js), on the card under /config/lsfg: outside the folder we may touch, so the player puts them there.

### 26b. Built: "60 x2 (120 Hz)" (2026-12-19; the user: "just bake in the functionality so that it can be tested later", their screen cannot take 120 Hz)

- `renut_lsfg_mode` 4, a choice in the menu's "Frame generation (LSFG)" row (help text in 12 languages, not proof-read). The game is held at 60; docked only, and
  only while the display's measured refresh is 115 Hz or more (off again under 105); else the game runs as with LSFG off. The log says which: `[lsfg] 60 x2 is on / off: ...`.
- The rate is measured from the vsync event (app/src/renut_engine/display_rate.h, tools/tests/display_rate_test.cpp: all ok). display_sync.cpp's 8 ms guard would have
  dropped refreshes of a 120 Hz display: 3 ms there now, and only there; at 60 Hz it runs as before.
- For tests: `renut_lsfg_display_hz` (a rate in place of the measured one), `renut_lsfg_pace_test` (no generator; each real frame shown twice).
- **Emulator, its screen set to 120 Hz, with the pace test** (no shader files, so NO frame was generated): 60.0 real, 120.0 shown, 8.3 ms before a generated and 8.4 before a
  real image, none over 25 ms in steady running; the opening's 3D scene 30 to 35 real in the emulator, 58 to 68 shown. Screen at 60 Hz: off, 60.0 fps. 30 x2 at 60 Hz: 30.0 real, 60.0
  shown. The menu's row was not looked at: the test's pad does not reach the menu's button combination.
- Not tried: the console at 120 Hz, the generator in this game (picture, GPU time), any docked console run.
- **The shader files.** The user's Lossless.dll (Steam's normal branch, 3.3.0.0, 91BF76C2...) has 234 DXBC shaders and no SPIR-V: the installer's preparer refuses it
  (`shader_set_unknown`). It wants SPIR-V resources in two equal blocks of 26 or more. Steam has a branch "lsfg-vk" for Lossless Scaling with Vulkan shaders, in a file lsfg-vk.dll;
  whether the preparer can read that one is not known. out/make_lsfg_cache.cjs runs the preparer from node.
- Any LSFG mode without its shader files crashes THIS EMULATOR (not new): the base throws a C++ exception there, and Ryujinx does not know the unwinder's MRS GCSPR_EL0.
- The online changelog is the same as base-new's (976); all its LSFG ports (731-733, 750, 902, 903, 905) are in this build.

### 26c. LSFG with real generated frames (2026-12-19)

- The user's Lossless.dll from Steam's "lsfg-vk" branch (98 SPIR-V modules) is ACCEPTED by the preparer: 26 + 26 files. The branch's other file, lsfg-vk.dll, is
  refused (`shader_interface_mismatch`): the player picks Lossless.dll.
- Emulator, its screen at 120 Hz, performance flow 1/4, x2: 60.0 real and 120.0 shown in steady running, 8.4 / 8.3 ms.
- The picture, ten saved triples looked at: things that move about 5 px or more a frame are truly put in between. Movement under about 4 px comes out as a plain
  blend of the two frames at the default motion detail ("Quarter"); Half or Full may catch it and cost more GPU time (not tried). Ghosts and bent
  letterbox edges only at very large movement (the emulator's 30 real frames).
- Not tried: the console at 120 Hz, the GPU time there.

## 27. The web installer (2026-12-19; the user: "let's build the web installer")

D:\360ports\X360-Games\DMC4\dmc4-nx-installer, its own repository, from the ultimate base's installer. NOT published. The player gives the page the disc image or the
game folder; the browser makes the SD card package; nothing is uploaded.

- **The release NRO** holds no game shader (`BANJO_RENUT_RELEASE_SHADERS=ON`, out/renut_release_shaders.nro). 2,070 shaders: 68 in default.xex, 2,002 in 27 records of the
  game's files. app/out/switch is back to OFF.
- **The template's shader translator crashed on this game's shaders.** Its wasm was older than our sources. Rebuilt from dmc4-nx with Emscripten 6.0.11 (the
  user's yes to the download; D:\360ports\X360-Games\DMC4\emsdk-6.0.11, no longer needed once built).
- **The variants:** tools/dmc4_merge_lists.py joins pipeline lists (console run 10 and the emulator's small sizes: 5,943 records): 8,192 variants.
- **The page's uam and the PC's uam.exe give different bytes, every shader.** The page is the one like the console: of 340 variants the console compiled itself, 251 are in the
  page's list and all 251 are the same bytes. The PC tool's own build is the odd one out (249 tried: 62 the same; the cause was not looked for). So
  test/uam_node.mjs against this uam.exe is no test of the page; compare with a console cache (out/uam_vs_console.mjs).
- GLSL: 489 of 2,070 the same text as the PC's, 1,581 not (another DXC version; only the text was compared, not what each shader computes).
- **The browser test's server** ended runs with "Failed to fetch" (four times, at 0.3 to 1.3 GB). Cause from Chrome's net log: one connection to 127.0.0.1 never answered
  (ERR_CONNECTION_TIMED_OUT) with a new connection for each read. serve.py keeps them open now, with a longer queue. The test only: a player's browser reads the disk.
- **The whole page in Chrome:** 764 s on this PC (shaders 680 s), a package of 7,031,668,237 bytes: the 2,109 game files byte for byte right, deko3d_shaders.bin the same
  as Node's build, the shader text compressed to 6.8 MB. Those two files' hashes are in release/manifest.json as the reference.
- **Booted in the emulator, two runs.** The first made 125 vertex shaders itself (about 0.2 s each in the emulator), though dksh_cache_missing.py said none were missing. Cause: the
  release list was made without `--raw-inputs` (the vertex layouts' constants, 1430 + location) and without `--generic` (the variant a draw uses while its own is compiled; it
  keeps those constants). With both, every one of the 125 is in the list: 8,192 variants. The checking tool took the variant without the layouts as good enough: it
  wants every one now (283 missing before, 0 after).
- **The second run:** 0 shaders compiled from the start through the title, the opening and into Mission 1 (moving, shooting), by hand, the cache the same size after; the
  picture right. No later mission, no console.
- The release command needs `--variant-arg=--generic --variant-arg=--raw-inputs --variant-arg=<pipeline_list.bin>` (the installer's README).
- out/compile_list.mjs compiles a list with the page's own code over kept GLSL: 44 s in place of 13 minutes.
- Before it is published: the user's word, and first the question of PGO + LTO.

## 28. PGO: the training build (2026-12-19; the user: "Yes build the pgo")

- **Built:** app/out/switch-pgo-gen, the options of app/out/switch plus `-DBANJO_PGO=generate -DBANJO_SWITCH_LTO=ON` (also `-DREX_SWITCH_OPUS=OFF`, as the everyday build).
  14 minutes, 101,811,616 bytes, sha dbbdd89ccef5cde3, from commit fdf6fca6. Kept as out/renut_pgo_training.nro. The game's shaders are inside (release shaders OFF), so
  the card's present files go with it.
- **Until the final build is done: no change to a source file or a compile option**, or the changed functions lose their counts.
- **Recording and merging work:** the emulator runs wrote pgo/banjo_pgo_1.stream after 2 minutes (3.4 MB); tools/pgo_merge.py made 595 .gcda of it, one for each of the 595
  instrumented objects. They were moved out again: pgo-inplace holds README.txt only. The test streams (out/pgo_teststreams) are not training data.
- **The training build does NOT get into the game in Ryujinx.** 5 starts of 5 stop right after the main guest thread starts (the everyday build passes there in 1 s, same
  settings, same day). So neither its picture nor its stability in play is tested.
  - Seen through the emulator's GDB port (attach only after the stop: attached during the start, it stops somewhere else): the main guest thread stands at the first
    instruction of a block (sub_822D9A18+0x3A0, after the seeding loop of a random generator), 0 ms of CPU, no system call; a single step does not move it.
  - Ruled out: our watchdog or a suspend call pausing it (their counters are 0), the emulator's 256 MB JIT region (the everyday build passes it too), its memory mode
    (HostMapped and HostMappedUnsafe the same).
  - Taken from that, not proven: the stop is inside Ryujinx, while it translates the next block. A real CPU has nothing to wait for there. The host side was not looked at.
- **Next:** the user plays it on the Switch (about 20 minutes, Mission 2's fights above all), the stream comes back, then app/out/switch-pgo-use.
  The card's present NRO to put back: out/console/after_run11_copy/dmc4-nx.nro (sha 5bf3e07275add4bc).

## 29. PGO: the training run and the final build (2026-12-19)

- **Console run 12, the training build:** it starts and plays on the Switch, so the stop at the start (notes 28) is the emulator's. 33 minutes by the user, handheld 1280x720, the prologue and
  Mission 1 on (scene archives m00 and m01), no error line; the one gap of 40 s was HOME. 37 to 60 fps: the counting costs time, so nothing is to be read from it about speed.
  Files: out/console/run12_pgo (the stream 6,374,618 bytes, the log, the pipeline list).
- **Merge:** 595 .gcda from 1 session in pgo-inplace (7.4 MB, now in the repository: no personal details in them).
- **The final build:** app/out/switch-pgo-use, `-DBANJO_PGO=use -DBANJO_SWITCH_LTO=ON -DBANJO_RENUT_RELEASE_SHADERS=ON -DREX_SWITCH_OPUS=OFF`, 13 minutes, 69,297,568 bytes,
  sha a5d5f6c1e3ead022 (out/renut_pgo_final.nro). tools/pgo_profile_check.py on its three default files: 1,697 functions, 0 missing from the profile, 0 changed.
  It also has LSFG "60 x2" (notes 26b), which the card's everyday NRO 5bf3e072 does not.
- **The installer's release again** (dmc4-nx-installer 58516ab): this NRO, the pipeline lists with run 12's 181 new records (6,124), 8,349 variants. The whole package in node: 328 s,
  7,101,999,494 bytes; check_zip: 2,109 game files and the shader files right. The page in Chrome was not run again: only the release files changed.
- **Emulator, by hand, with the package's own shader files:** title, opening, menu, Mission 1's tutorial (moving, shooting, being hit, fire): the picture right, 0 shaders compiled.
- **NOT known: how much faster it is.** Only the console can say. To compare: run 10 (Mission 2, everyday build; the same scenes).
- **For the card:** to_sd_final (NRO, deko3d_glsl.bin, deko3d_shaders.bin with its index, pipeline_list.bin): the release NRO holds no game shader, so deko3d_glsl.bin must go with it.
  Not copied: the user's word first. The card has the training NRO until then.
- From now a source change costs its functions their counts: small fixes are fine, a change to the draw path wants a new training run.

## 30. The PGO + LTO build on the console (run 13, 2026-12-19, all of Mission 2)

NRO a5d5f6c1e3ead022 with the package's shader files, handheld 1280x720. Two sessions: 22:01 to 22:05 (the user quit it; no crash) and 22:37 to 22:56 (the full mission).
No error line but the old `ResolvePath(\\Device)`. Against run 10 (the same mission, the build without PGO): out/match_runs.py, out/cmp_runs.py.

**Not a like-for-like run: SMAA is on** (the player's menu, `renut_aa_handheld = "SMAA"`, as in run 12); run 10 had 0 frames with it. The frame cap is "60", not "Off".

| Scene (run 10 / run 13) | fps | render thread ms | GPU ms | draws |
|---|---|---|---|---|
| first fight | 58.7 / 54.5 | 8.2 / 5.1 | 15.7 / 18.1 | 349 / 300 |
| the crowd, 22:42:10 | 59.3 / 52.7 | 11.1 / 8.2 | 14.8 / 18.1 | 764 / 776 |
| room st004 | 58.8 / 55.9 | 11.7 / 8.2 | 14.9 / 17.3 | 536 / 506 |
| boss fight, the minute the CPU held (notes 22) | 55.3 / 56.8 | 8.0 / 5.3 | 11.9 / 14.5 | 328 / 299 |
| boss scenes | 48.3 / 44.6 | 7.4 / 5.2 | 20.3 / 22.2 | 380 / 377 |
| last scenes | 47.8 / 45.1 | 6.4 / 4.5 | 20.5 / 21.9 | 245 / 243 |

- **The render thread: 24.4 to 16.6 us a draw (median of the windows with 200 draws or more), 32 % less.**
- **The whole mission: 57.5 to 55.7 fps on average, because the GPU takes 1.4 to 3.3 ms more in like scenes.** Windows under 58 fps with the GPU at 16 ms or more: 12 to 40; with less: 12 to 8.
  SMAA is the likely cause (the one picture setting that differs). NOT proven: no run of this build without it.
- Shaders: 23 made on the console, all in the background; 0 draws waited. The run adds 130 pipeline records (out/pipeline_list_run13.bin, 6,254): for the installer's release before it is published.
- Long frames (50 ms or more): 68 / 65, the longest 0.46 / 0.47 s; those of 100 ms or more nearly all with the GPU at 2 to 4 ms (loads and fades), so PGO does not change them.
- **Next:** the same mission with the handheld anti-aliasing at Off.
- **Was there any edge smoothing before? No** (the user asked: with SMAA off the edges look sharper than they remember). Runs 7 to 10: 0 frames with SMAA, msaa_level 1 in every saved
  settings file; console pictures of run 2 have stair-steps; the emulator's picture of 09:28 (lean1, before 7309d8e0 made SMAA work here) and tonight's with it off are 97.8 % the same pixels in the
  same view, 0.02 % off by more than 16. SMAA has been on in the player's file since run 12 at the latest. **The game's own 2x MSAA is off in this port** (msaa_level 1, the base's default), so the
  edges are rougher than on the Xbox 360: the user's decision; its cost on the Switch is not measured.

## 31. The four edge-smoothing options: tried in the emulator, the console comparison dropped (2026-12-19)

- Emulator (docked, 1920x1080, the PGO + LTO build, run aa_cycle1): `renut_diag_bench_cycle = "aa:off,aa:smaa,aa:fxaa,msaa:2"` with `renut_gpu_profile = 5.0` and AA "Off" goes through all four while the
  game runs. No crash, 0 shader compiles, no new error line. Mission 1's first view looks right with each; pixels off by more than 4 against Off (still part of the picture): SMAA 0.65 %, FXAA 2.61 %, MSAA 2x 0.98 %.
  The emulator's GPU times say nothing about the Switch.
- **The comparison on the console was not done: the user is satisfied with the port's performance for now.** Nothing was copied to the card; its settings file is the player's own.
  So the cost of SMAA, FXAA and MSAA 2x on the Switch stays unmeasured, and SMAA as the reason for run 13's longer GPU time stays unproven. The keys above are all a later test needs.

## 32. The installer's release with run 13's pipeline records (2026-12-19)

- dmc4-nx-installer de0fb03 (local, not published): the same NRO (a5d5f6c1e3ead022), out/pipeline_list_run13.bin, 6,254 pipelines. Variants 8,349 to 8,391: 42 new, none lost.
- `test/full_node.mjs` on the game folder: 2,070 shaders, 8,391 variants; deko3d_glsl.bin is the one of the release before, deko3d_shaders.bin 44,443,244 bytes (63b73259d63a8734), the new reference.
  611 s this time (328 s the last; why is not known). `test/check_zip.py`: 2,114 entries, 2,109 game files right.
- **The page in the app's browser (Chrome 156), test/browser.html:** 430 s (shaders 340 s), no error; check_zip: the 2,109 game files and both shader files right. Again with the
  licence file, the author and the icon below in the release: 426 s, 2,115 entries right, LICENSES.txt and the NRO in the zip the release's.
- **LICENSES.txt was the template's (Beautiful Katamari's) and never reached the package.** `tools/dmc4_licenses.py` writes this port's: out went Expat, libopus and nxvideo's FFmpeg 7.1 (no symbol of
  theirs in the build); in came the menu's fonts (Karla and Cousine OFL 1.1, Roboto Apache-2.0, ProggyTiny MIT), SMAA, FSR 1, lsfg-deko3d, CLI11, the SDK's small cryptography sources and RenderDoc's
  header. make_release gets it with `--file <LICENSES.txt>`, so it is in the zip. THIRD_PARTY_NOTICES.md lost its Katamari lines too.
- **This port's author is jetstrike94 (the user, 2026-12-19), not ChanseyIsTheBest** (the base's author): corrected in LICENSES.txt, THIRD_PARTY_NOTICES.md, app/CMakeLists.txt and the release's NRO
  (`tools/nro_label.py`: the asset section only, the code is the same; out/renut_release.nro). The commits before this one carry the base author's name.
- The icon was the user's picture (the cover art) for a few hours; taken out on 2026-12-20 (notes 37).
- It names https://github.com/jetstrike94/devilmc-nx as the source's address: **that repository must be public when the installer is** (GPL-3.0, LGPL-2.1).
- Not done: a start on the Switch from this package; the NRO with the new asset section has not been started (the program in it is byte for byte the one on the card).

## 33. The public name: devilmc-nx (2026-12-20, the user)

- The port's public name is **devilmc-nx** (repositories devilmc-nx and devilmc-nx-installer, the package's folder `switch/devilmc-nx`, the NRO devilmc-nx.nro). The folders on this PC, the code's comments, these notes and
  the user's own card (`switch/dmc4-nx`) keep dmc4-nx. The game finds its folder from argv[0]; only the emulator's fallback names `/switch/dmc4-nx` (app/CMakeLists.txt).
- README.md: this port's part on top, the base's own text below it unchanged, with all credits.
- No cover art in the source or on the page: plain text icons (the PC build's was still Beautiful Katamari's cover). The NRO too (notes 37).
- Every commit of both repositories has Claude as its author and committer; the hashes in these notes are the new ones. This PC's user folder is out of the two build scripts, in the history too.
  The way back: out/backup_before_rename/*.bundle.
- The renamed package from the page in the browser: 405 s, 2,115 entries right, everything under `switch/devilmc-nx`. Not started on a Switch from that folder yet.

## 34. The copyright check before publishing: it did not pass, nothing was published (2026-12-20)

- **The released NRO holds the game's own code, recompiled: 29,400 of its functions** (out/pgo_nm.txt). That is CAPCOM's copyright whatever the port's licence says, and no permission for it is known. The NRO's
  icon is CAPCOM's art too. So devilmc-nx-installer, which carries the NRO, is not to be published as it is; its README's "no game data is in this repository" is wrong for the same reason.
- The installer's release/deko3d_glsl.dict (128 KB) is readable text of the game's translated shaders.
- The source repository: no game file, no generated code (app/generated is ignored), no game art in the present tree or of this game in the history. Open points: reNut has no licence file, its author's permission is for
  ChanseyIsTheBest's ports (does it cover this one?); the base's Beautiful Katamari cover is still in the history; the readme's Install part points to the installer.

## 35. What is new upstream (2026-12-20, read only, nothing taken)

- renut_nx_ultimate_installer: one commit after the local copy (3f8d5d8c), 9e07c8d8: wasm/uam and the DKSH tag to bnx7. Ours has both already, with a later uam (the port's own).
- The base: after a362ebfb, cbb77d8b (ports 977-984) and 4618885d (985-987). For the postponed update: 960 (the Switch's exception handler commits guest memory on its first touch; that touch was fatal),
  949 (uam checks a pixel shader's colour outputs), MAKO, 985-987.
- **Port 976's bug (tools/call_reloads.py did not see calls of named functions) does not touch this game:** our release was made with the old tool, so both versions were run on copies of app/generated taken back
  to that step: 58 places each, the same 58, and the release's. The only named functions here are xstart and the register save / restore helpers.

## 36. The version without the game's code: the player makes the NRO (2026-12-20)

- **make_nro.bat / tools/make_nro.ps1**: `make_nro.bat <the .iso or the folder>` checks the tools and default.xex (SHA-256), builds glslang and rexglue, translates the code, runs tools/post_codegen.py and builds the
  Switch program with LTO and pgo-inplace's profile into `devilmc-nx.nro`. No download. `-CheckOnly`, `-NoPgo`, `-Jobs N`. Logs in out/make_nro.
- **The profile needs the path it was trained at** (GCC looks functions up by their source's path): the script makes a junction of that name to the repository while step 5 runs and takes it away after. With no drive D: it
  uses subst for the same time. The subst way is NOT tested (this PC has a D:).
- **A clean copy did not build at first.** Missing from git: nine generated FFmpeg files and the profile's source_root.sha256 (nested ignore rules; the base has them), and three PC tools for the renderer's own
  shaders (DXC, SPIRV-Cross, the host uam). Those 58 shaders now come compiled: app/config/host_shaders (tools/host_shaders_made.py; CMake stops when a source no longer matches). Windows' own dxc.exe cannot make them
  (no SPIR-V). .gitattributes keeps every file's bytes.
- app/config/shader_table.cpp: the table of the 2,070 game shaders (hashes, masks, vertex formats; no shader code).
- **The test, a fresh clone and the .iso:** 40 minutes (code passes 23, the Switch program 16). All generated code the same as the development tree's but renut_recomp.60.cpp: 8 assignments there are marked dead in the
  development tree and stay in the clone (same results; why the pass differs is not known). The program's three sections have the sizes of the release; every function tools/pgo_profile_check.py looks at is in the profile.
- **The installer** (game.json `own_nro`, lib/own_nro.js): the player gives the NRO; the page checks its format, title and shader tag, and refuses a cut, foreign or older one. release/ has no NRO and no
  deko3d_glsl.dict. In the browser with the NRO given: 450 s, 2,115 entries, all right, both shader files the reference's.
- **The history:** the NROs and the dictionary are out of every commit of the installer, Beautiful Katamari's cover out of every commit of the port; every other file of every commit is the same. The way back:
  out/backup_before_public/*.bundle (with the old NROs: not for publishing). Push `master` only: the two base-* branches are for updates.
- **The browser cannot make the NRO** (the user asked): 161 generated C++ files, 184 MB, 82 processor-minutes of GCC for the Switch and a whole-program link, after 23 minutes of Python passes. No such compiler is in the page.
- **The clone's program started** (Ryujinx, run public_clean4): its own objects relinked by tools/relink_emu.py, as the console's form cannot start there (0xE401). By hand: movie, title, menus, loading, the first scene of a new game, all right. NOT
  tested: the clone's NRO on a Switch, and fights. `input_live_file` is only read when `input_script` is set too.

## 37. No cover art anywhere, the old name out of the public package files (2026-12-20, the user)

- **The cover art is out of the port for good:** tools/switch/icon/private_icon.jpg and the build's use of it are gone, and the NROs kept in out/ (renut_release.nro, own_nro/devilmc-nx.nro) have the plain text
  icon. LICENSES.txt and THIRD_PARTY_NOTICES.md say so. No picture in either history is cover art (every .jpg, .ico and .png ever committed was listed).
- **dist/switch/devilmc-nx** (was dmc4-nx), its README, PACKAGE_NOTES, tomls and tools/package_switch.ps1 use the public name. The code's comments, these notes and the user's own card keep dmc4-nx.
- Checked again: every commit of both repositories has Claude as author and committer; no line of the base's README, ultimate-fixes.md or LICENSE is missing; the base's credits are all in THIRD_PARTY_NOTICES.md.
- **The user's own edits of 2026-12-20, 09:47, not committed and not changed here:** make_nro.bat and tools/make_nro.ps1 deleted, the readmes' parts about making the NRO taken out (a copy: out/user_edits_backup).
  Open: the installer page still asks the player for a devilmc-nx.nro, and nothing in the repository makes one in one run any more.

## 38. The installer back to the ultimate base's (2026-12-20, the user)

- The user: leave make_nro out, put the installer back to match the ultimate base, no added functionality. So notes 36's player-made NRO is gone: make_nro.bat and tools/make_nro.ps1 deleted here, and in the installer
  the "add your NRO" step, lib/own_nro.js and `own_nro`. `release/devilmc-nx.nro` is in the release again, as the base's example has its NRO (the one with the plain icon).
- The page, worker.js, lib/ (but the cache tag), serve.py, test/ and tools/ are the base's files (3f8d5d8), byte for byte but for line ends. Still this port's own: game.json, icon.png, the readme and notices, release/, and
  the shader tools of the port's base copy (py/, wasm/renut_hlsl, wasm/uam, the bnx7 tag in lib/variants.js): the base's own stop at this game's shaders.
- serve.py lost its two fixes for browser tests too (connections kept open, a longer queue): a test/browser.html run may stop with "Failed to fetch"; the page itself does not use that server for the game's files.
- Notes 34 holds again: the release's NRO has 29,400 of the game's functions, recompiled (CAPCOM's copyright). Publishing is the user's decision; nothing is published.

## 39. Private backups on GitHub, and the installer on another PC (2026-12-20, the user)

- Both repositories are on GitHub under jetstrike94, PRIVATE (master only): devilmc-nx and devilmc-nx-installer. The installer's has the NRO, so it is not to be made public, nor served with GitHub Pages (a Pages site is public).
- start.bat and tools/start.ps1 in the installer (the user: use it on another PC without setting anything up): Windows PowerShell 5.1's HttpListener serves the page at localhost:8193 (or the next free port) and opens the browser.
  No page file changed. Tested from a ZIP as GitHub makes it, in Edge 159 with the real .iso: 317 s, the zip downloaded, 2,115 entries right. Not tested on a second PC. The app's built-in browser cannot register sw.js on any server.

## 40. The repository cleaned up, and the check for copyrighted material (2026-12-20, the user)

- **natives/ is not required:** none of its 148 files is opened by any build (.ninja_deps and build.ninja of the PC, the emulator's and the release's builds), and its own readme says so. It held other games' hand natives.
- **Taken out, 272 files, 151,245 lines, all still in the base's repository or in this one's history:** natives/ and its tools; shaders/ (old shader tools) and its tools; 57 files of app/src that nothing built includes
  (nfsmw-nx's and Nuts & Bolts' old hook layers, Katamari's stage diagnostic and movie hook, the desktop menus); app/config/shader_table.cpp (this game's shader hashes and masks, left from make_nro; no shader code);
  app/icon/app.aps; CMakeLists-linux.cmake; tools/d3d and Katamari's own tools. No built file was changed. The credits stay.
- **The build is the same:** build.ninja of a new release configure before and after: 17,804 lines, 0 different. All 877 sources outside the generated code go through the preprocessor. The tests give the same results
  (18 of 117 stopped before the change too: most want an argument or a tool). No full LTO build: 3.6 GB of commit memory free (the rule is 8).
- **Game material in the source:** no file in the repository's whole history is one of the game's files (files up to 30 MB compared byte for byte). Of the port's own files (not the vendored libraries) 11 share 24 bytes or more with
  the executable: PNG headers, Xbox 360 API names, one C runtime message and one engine file name in these notes. No recompiled function. The NRO is another matter (notes 34) and is not in this repository.
- The history still has the files taken out.
- Later on 2026-12-20 both repositories were found public on GitHub, the installer served with GitHub Pages: notes 39's "PRIVATE" was true when written. The user's four README edits made on GitHub are merged here.
