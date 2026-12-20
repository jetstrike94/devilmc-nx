# dmc4-nx progress log

Times are IST. One line per step done, with where its evidence is.

## 2026-12-17

- 20:45 Start. Inputs checked: the disc ISO; `00000002` (update / DLC) empty; D: 274 GB free.
- 20:48 Disc extracted to `..\game` (6.5 GB, 2,110 files).
- 20:55 dmc4-nx made from the base's committed files (git archive of 8f48c3d5), its own history; first commit 5ac00d58.
- 20:58 This PC's tool paths and helpers from shadow-nx's setup commits (2495b7ce).
- 21:00 Katamari's lists, profiles, WMV hook and stage diagnostic out (fcf08467).
- 21:03 `default.xex` unpacked (tools/xex_unpack.py); XDK 2.0.6274; no setjmp / longjmp; codegen config written.
- 21:05 `ryu-data\dmc4` made from shadow's system folders, keys and firmware (no sdcard).
- 21:05 Host build of the code generator started (out/build_host.log).
- 21:10 Generator built. Shader scan done: the 27 .bfx effect files hold all 2,140 containers; the .arc archives are
  encrypted (no entry inflates). State tables found (render 0x82987118, sampler 0x829875D8).
- 21:12 First codegen: one unresolved branch (three leaves without .pdata), declared; pointer sweep 136, gap sweep 0,
  built_ptr_scan 0. post_codegen.py started in full.
- 21:15-21:35 Hook map: 313 hooks placed (6274 table, leads, by hand), 0 duplicates, 11 not linked. Device layout:
  Katamari's up to the tiling block, +8 / +16 in the private tail, 0x5780 bytes; tools/dmc4_device_remap.py (58 rules).
  Data words, GetCurrentThreadId, XMemFree placed; N&B's tile-count hook gated.
- 21:40 Switch tomls (from shadow-nx's, its own fixes out), dmc4.toml as the player's file, a plain text icon, NRO
  version 0.1.0.
- 21:30 post_codegen's first run stopped (it had started before the last hook edits); code generated again from an empty
  folder and post_codegen restarted in full on fresh code (its notes: one run on fresh code for a release).
- 21:35 Hook argument check on this game's side (tools/dmc4_hook_args.py): 286 match, 2 extra reads are the
  documented PendingMask3. Shader census: 1,599 pixel (0x102A1100) + 600 vertex (0x102A1101) containers, nothing
  else; copied to app/shaders (git-ignored). Package tomls generator (tools/make_dmc4_tomls.py); Katamari's package
  folder out.
- 21:39 Media census from headers (tools/dmc4_media_census.py): 160 small WMV3 clips + one VC-1 720p trailer
  (XMedia WMV9 c9e decoder in the image), 215 XMA2 sounds in the XDK's fmt-less RIFF. No FFmpeg here: estimates only.

## 2026-12-18

The session was interrupted overnight; work went on from 13:08, after the 10:00 stop.

- 13:35 First PC build with Renut; attract trailer and title run, with picture faults (docs/dmc4-notes.md, section 10).
- 13:50 RenderDoc captures of the title work (out/pc_runs/rdc4, rdc5).
- 13:54 Three settings compared on one build: view sync and bind-time surface headers give the whole scene.
- 13:59 New Game played to the tutorial fight, 225 s, no crash (out/pc_runs/play2).
- 14:07 Wrapped surface size found and fixed; build started (out/build_pc4.log).
- 14:08 Fourth PC build, all picture fixes in; title equal to the SDK's emulated GPU (own2, ref1). Committed (a068d81c).
- 14:15 Census run of 300 s (out/pc_runs/cg13_play): title, opening scenes, tutorial fight. Results: docs/dmc4-near-exact.md.
- 14:17 Full code generation started with this game's own promotions (238 call sites) and 23 many-target sites.
- 14:24 Stereo check and the lock-free handle lookup (out/pc_runs/stereo1, 140 s): no new error.
- 14:34 All 2,070 shaders compiled for the Switch.
- 15:04 The Switch build's 46 libraries built (two compilers at low priority: a game of the user's was using the memory).
- 15:31 Full code generation done (114 steps). 363 hooked addresses, 0 bypassed; hook arguments as before (292 match, 2 more,
  23 less, all known); calling convention: no pointer-reached function reads v0 or v32-v63 on entry, 0 of 16,660 indirect
  call sites read a dead register after the call.
- 15:30 Web installer copy (..\dmc4-nx-installer): game.json, icon; tools/dmc4_shader_records.py finds all 2,070 shaders in the
  player's files (68 in default.xex, 2,002 in 27 effect files).
- 15:35 Switch build of the game started.
- 15:42 The Switch build really started: the build chain's own check had read the wrong output stream and stopped it at 15:35.
- 16:34 Switch build done, no error; 16:35 packaged (first_untested). NVK not linked; the one endless branch is the game's own.
- 16:4x PC build with the regenerated code started (one job).
- 17:16 Emulator: the console's NRO ends at 0xE401 (no loader, the pseudo-handle). A probe found that a real own handle works.
- 17:23 tools/relink_emu.py: the game starts; 17:26-17:33 emu5, 430 s through the opening scenes, no crash.
- 17:4x-17:5x emu6, 800 s into the tutorial fight with the prebuilt shader cache; emu7 with the two threading options.
- 17:54 Package emulator_tested (the same NRO, with the prebuilt shader cache and renut_threading.toml).
- 18:00 PC rebuilt with the regenerated code (identical to the NRO's); the four code checks repeated, same results.
- 18:08 PC play3 (225 s) and the pacing comparison with the old program done.
- 18:12 Console run 1 (the user's word): no other session active; sys-botbase 2.5 and FTP answer; the Home menu is idle and
  has no tile for this game. switch_remote.py (it is in base\renut_nx_ultimate_base\tools) makes no folders, and the card has no
  /switch/dmc4-nx: one put of dmc4.toml was refused (450), nothing on the card changed, no button pressed. Waiting on
  the user for the folder and for the first start. to_sd\switch\dmc4-nx on the PC is ready to copy (game files hard-linked).
- 18:36 The user copied to_sd to the card. tools/console_verify.py: 2,120 of 2,120 sizes right; NRO, shader cache, dmc4.toml and
  default.xex read back identical. tools/console_watch.py waits for the user's first start (it presses nothing).
- 18:37 Console run 1 (the user's start): boots with no crash, then the attract movie's picture freezes (the guest decoder at 98-99 % of a
  core makes about 2/3 of real time). Closed there by the user at 18:40. Logs and shots in out/console/run1.
- 18:46 Reproduced on the PC with the decoder thread slowed to 0.67; START leaves the film to the title (dmc4-notes.md 8.2).
- 19:21 Console run 2's log, profile and shader list copied (tools/console_fetch.py, read only).
- 19:32 The attract movie by FFmpeg, identical over the whole film (624d247b); shader cache remade with run 2's list.
- 19:36 Switch NRO built. 20:04 emulator run emu8 (220 s): the movie plays, the game starts, 0 draws waited for a shader, no new error.
- Console run 3 (handheld, played by the user): the movie in real time, no long shader waits. Two picture faults: blue for a few seconds in the
  cutscene after the rolling lesson (in play only), squares round the gunshots on the result screen.
- Blue: the emulator never shows it. The draw vs B984A3246BF22F95 / ps 27515A9AEB7A09D1 (depth test ALWAYS, depth written by the shader) gives the
  photo's picture when computed with GREATER_EQUAL against the last frame's depth (93 % of the pixels fail). Why the GPU does that is not known.
  The second such draw (ps 99691AAD3277AF59) is not the one: its depth is all 0 before it. Fix written, NOT BUILT OR TESTED: `dmc4_depth_overwrite`
  (1 state sent again, 2 old depth cleared under a proven full cover, 3 both = default, 0 off), in both draw paths of render/draw.cpp.
- Squares: in the emulator too (out/emu_runs/rdchh1, captures 17-19): glass shards, draws from about event 285 to 329 of capture 17 into
  R10G10B10A2, blend SrcAlpha / InvSrcAlpha, textures: scene copy, R8G8 normals, BC4, BC1. Cause not found yet (next: the shader's alpha, the BC4).
- The dips are the GPU (handheld, 460.8 MHz): windows under 58 fps average 18.6 ms of GPU and 10.1 ms of render thread; 60 fps needs 16.6.
  Next: a GPU profile by pass on the console (renut_gpu_profile), with the user's word.
- The emulator's Config.json is back to docked.
- Squares: cause found (a clear through another EDRAM layout that a draw did not see) and fixed: `dmc4_edram_wipe_before_draw`. dmc4-notes.md 13.
- 23:07 Switch and emulator builds with both fixes. 23:08-23:24 emulator run fix1, boot to the result screen: squares gone, no blue, no new error.
- 23:27 Shader cache 3 from every run's list (255 variants that console run 3 compiled in play are in it). to_sd has the new NRO and cache; the
  card has NOT got them. Next, with the user's word: copy both, console run 4 (the blue cutscene, a GPU profile by pass).
- 23:36 (the user's word) The new NRO and shader cache 3b (4,495 variants: cache 3 and what the card's own had gained) put on the card and read
  back identical. The card's files from before are in out/console/run3b_final. dmc4.toml there is as it was: no GPU profile yet.
- CPU or GPU (tools/bottleneck_split.py, console run 3, 1020 / 460.8 MHz, 126 windows of 10 s): 66 windows under 58 fps; in 48 the GPU fills the
  frame (19.6 of 20.1 ms; render thread 10.4, the game thread's own time 9.1). CPU total 167 % of 300 % there. The CPU is behind the HITCHES: of 105
  listed frames over 40 ms, 64 wait on the render thread and 34 on the game thread, 6 on the GPU; 22 draws waited 5.0 s in all for a shader to
  compile (cache 3b has them). One scene has both at the limit (20:29: render thread 16-17.6 ms, GPU 16-17 ms, 640-720 draws a frame).
- The card's dmc4.toml has the GPU profiler on (renut_gpu_profile 10, counters, by shader) for console run 4; tried in the emulator first (gpuprof).
- Console run 4 (the user's, handheld, profiler on): the blue cutscene and the squares are gone. GPU time by pass: dmc4-notes.md 15 (5.3 of 20.4 ms
  in the heavy scenes is depth and colour copying: the first target).
- 2026-12-19: the dark opening is the game's own grading, not a fault (dmc4-notes.md 14). Open for the user: `banjo_renut_game_gamma`, the game's
  display curve. Found on the way: the port menu's Brightness row does nothing while that key is off.
- Next shader cache: merge out/console/run4_final (pipeline_list.bin, deko3d_shaders.bin). The profiler is still on in the card's dmc4.toml.
- 2026-12-19 00:35-01:25 The display curve on (the user's word) and the image copies taken out: dmc4-notes.md 16. Four emulator runs (cover1 to cover4);
  in cover4 Mission 1 played to its result screen by hand (the user: no scripts for play, they fail the tutorial's lessons). out/hand.py, out/play.ps1.
- 01:24 Switch and emulator builds with the keys built in. Shader cache 4: 4,827 variants, every recorded list covered (emu_cover4 and console run 4
  too). 01:33 the exact package started in the emulator (its own dmc4.toml): clears joined, 0 shader compiles. It needs `renut_prefetch_selftest = false`
  there (run ship4 ended at the first frame without it: the emulator's limit, the console passes that test) and an `input_script` for live input.
  to_sd has the new NRO and cache; the card has NOT got them. Next, with the user's word: copy both, console run 5 with the profiler, compare with run 4.
- Later the same night, on the user's word ("Yes, copy them"): the NRO (74,212,768 bytes) and shader cache 4 (19,141,212 bytes) copied to the card and
  read back, byte for byte the same. The card's dmc4.toml was left alone: the GPU profiler is still on in it. Console run 5 is the user's to play.
- 2026-12-19, console run 5 (the user's, handheld, profiler on): GPU median 15.4 to 12.6 ms against run 4, 59 of 90 windows at 58 fps or more. What is
  left: 17 of 31 slow windows are the GPU's, most others the render thread's, core 1, which the user saw full. Cause: no draw took the fast path, because
  `banjo_renut_chain_reuse` had been off since 2026-12-18. On again, with one check more: dmc4-notes.md 17.
- The user's answers: the Brightness row works; the white flashes are the game's design (leave them); no stutters.
- Four-core mode: on in the settings, never active (the game was started from the homebrew menu, so it has cores 0 to 2). It needs a forwarder.
- 02:03-02:23 Emulator run fast1 with the verify keys on, played by hand: no difference found. Shader cache 5: 4,883 variants (19,343,612 bytes), every
  recorded list covered, console run 5's too. 02:25 to_sd has the new NRO (74,212,768 bytes, sha256 7094ef46d4c4b80b...) and cache 5; the card has NOT
  got them. Next, with the user's word: copy both, console run 6 with the profiler still on, compare the render thread's ms a frame with run 5.
- 02:26-02:50 Emulator run ship5: the package as it is, 25 minutes, no error. Neither run reached Mission 1's result screen: look at it in console run 6.
- 08:24 (the user's word, "Yes, copy them") The NRO (74,212,768 bytes) and the shader cache (19,353,900 bytes) put on the card and read back, byte for byte
  the same. The cache is cache 5 with the card's own: 4,887 variants (the card had compiled 4 that cache 5 lacked); to_sd has the same file. The card's
  cache from before is in out/console/run5_final. Its dmc4.toml was left alone: the GPU profiler is still on. Console run 6 is the user's to play.
- 2026-12-19 08:34-08:49 Console run 6 (the user's, handheld, profiler on): the fast draw path works: 29.0 to 21.3 us a draw on the render thread, which
  limits no slow window any more (run 5: 6). 65 of 89 windows at 58 fps or more. What is left is the GPU (15 windows) and loading: dmc4-notes.md 18.
  Shader cache 6: 4,915 variants, every recorded list covered, in to_sd; the card has NOT got it (nothing waits for it). Next: GPU time in the scene.
- 2026-12-19 09:20-09:33 GPU cuts for the heavy scenes: depth buffers without a stencil plane until a draw uses it (`dmc4_depth_lean`), the displayed
  picture read from its target (`banjo_deko3d_scanout_handover` on). Emulator runs lean1 and lean2 by hand: picture right, the cutscene after the rolling
  lesson too, every switch toggled (dmc4-notes.md 19). to_sd has the new NRO (74,216,864 bytes, sha256 7390434876e6a265...) and configs/renut_gpu_ab.toml;
  the card has NOT got them. No speed measured yet. Next, with the user's word: copy both, console run 7 with the comparison in the heavy fight.
- 09:4x The user said to copy: the build of section 19 is on the card, read back byte for byte the same (sha256 7390434876e6a265...). The card's own
  dmc4.toml was kept (menu settings, buttons), only the GPU profiler's lines replaced by the comparison of renut_gpu_ab.toml. The old build is in
  out/console/run7, with the log and lists of a session played on it (renut_011.log). Next: the comparison run, the user's to play.
- Console run 7 (the user's, 08:52-09:16, the OLD build, profiler on; out/console/run7/renut_011.log): 111 of 142 windows at 58 fps or more, 5 below 50.
  **Open: resolve targets pile up**: 31 (74 MB) at 08:53, 258 (285 MB) at 09:01, 408 (515 MB) at 09:16, never down. At 09:13:18 the memory left hit the
  CPU side's reserve: the 2048x2048 depth target (32 MB) could not be made 8 times in 0.13 s, then the memory emergency freed some; again without that error
  at 09:15:44. The new build's depth target is 16 MB there, which delays this and does not cure it. Find why they are kept (a new destination a room?).
  **Open: 313 shaders compiled in play** (new scenes): the next shader cache from run7's pipeline_list.bin, merged with the card's own cache.
- The pile-up of resolve targets: found and fixed (`dmc4_release_dead_resolves`, on; notes section 20). Emulator run dead1, by hand: 88 MB after 8 minutes
  (305 MB before). NOT run on the console yet.
- **Open: occasional black flicker** (the user, console run 8, 09:54, the GPU comparison build; Mission 2, the view over the street under the bridge with
  the burning cars). 167 screenshots (one every 1.3 to 1.5 s, 09:54 to 10:00) show only the black smoke moving: too slow for a flicker of a frame or two.
  Next: the Switch's own 30 s video, and the run's log. Suspects: the comparison's targets 256, 257, 74, 258 switch every 20 s. The screenshots add
  load, so leave 09:54 to 10:00 out of the run's A/B numbers.
- **The flicker caught** (the user's 10 s Album video, 10:01:09, read frame by frame with out/mp4frames.py and out/video_flicker.py): 4 of 588 frames (128,
  196, 398 and 569; the overlay's clock says 10:01:01, :02, :05 and :08) have NO 3D scene, pure black, each for one frame, with the mini-map drawn as usual;
  the frames around them are right. So the display works and the scene is lost before the last pass. Cause NOT known. Lead: the same symptom as "Whole
  frames without the scene" of notes section 10 (an EDRAM view or a surface header read late). Two of the settings changed since then: banjo_renut_chain_reuse
  (since the fast-path build) and banjo_deko3d_scanout_handover (this build). Also open: the comparison's own switches (256, 257, 74, 258). Stencil was used
  only by the cutscene in the emulator runs, so the depth rebuild is an unlikely cause. Next: this run's log, against those times; then one switch at a time.
- **The flicker fixed** (`dmc4_edram_wipe_late_targets`, on; notes section 21): the scene's depth target, built again after 250 ms unused, missed the clear
  the game had just made through another view of that memory, and the scene failed the depth test for one frame. None of the leads above was it. Emulator
  runs black1 to black3, by hand: 7 and 9 lost frames before, 0 in about 4,000 pictures after. NOT run on the console yet. Console run 8's comparison
  read too: tiled caching off, lazy depth decompression off, the other two on (as the build has them).
- to_sd has the build with the flicker fix and the memory fix (74241440 bytes, sha256 13b549d5fda804e1...) and shader cache 8: 5,597 variants, every pipeline
  of console runs 7 and 8 covered (cache 6 lacked 231). The console did not answer (asleep or off): the card has NOT got them. Before copying the cache,
  merge it with the card's own. out/card_normal.toml is the card's dmc4.toml without the comparison's lines.
- 10:5x The user said to copy: that build (sha256 13b549d5fda804e1...), shader cache 8 merged with the card's own (5,706 variants; where both had a shader
  the card's was kept) with a fresh index, and the card's dmc4.toml without the comparison's lines: on the card, read back byte for byte the same. The
  card's files from before are in out/console/run8_final (the old build: out/console/run8/dmc4-nx_gpucuts.nro). Next: console run 9, the user's to play:
  the place of the flicker, and a long session for the resolve targets (notes 20).
- **Console run 9 (the user's, 10:59-11:26, the flicker and memory fixes, profiler off; out/console/run9).** No error line that matters, no crash.
  Memory: image memory 184 to 280 MB in the samples from 11:09 to the end (run 7 climbed until a target could not be made); 543 dead destinations
  released, at most 87 MB waiting; no target failed. The budget's reserve was touched 32 times, all 11:08:24 to 11:09:56 (the first released 1358 cold
  textures), never after. Flicker: the log cannot tell; targets built after a clear took it 256 times or more. The user has to say if any was seen.
  Shaders: 20 compiled in play (avg 368 ms), 313 in run 7. One draw waited: the 409 ms hitch at 11:21:29. The 457 ms ones at about 11:06:50-11:07:00 and
  11:08:19 have no compile; the second is at a scene change. Their cause is not known.
  Speed: 127 of 161 windows at 58 fps or more, 5 below 50. The scene of run 8 (1090 draws): 56.4 to 57.8 fps, GPU 16.9 to 17.4 ms, render thread 16.2
  to 16.8. **Open: the worst windows are the GPU's, with few draws**: 11:19:01-11 (33 fps, 29.8 ms, 305 draws) and 11:21:31-11:22:11 (37 to 53 fps,
  18 to 26 ms, 230 to 285 draws), the GPU's clock at 460.8 MHz throughout. So large effects over the screen, not objects. Next: which scenes
  these are, and the GPU profiler there.
- 11:3x The user said to turn the GPU profiler on: its three keys added to the card's dmc4.toml, read back the same (out/card_gpuprof.toml; without it:
  out/card_normal.toml). The user thinks the slow part is a boss's entry cutscene. Next: console run 10, that scene and the fight, with the clock noted.
  Put card_normal.toml back afterwards.
- The user asked if the menu's upscaler works: no. banjo_renut_smaa_after_ps is still N&B's 981A6A58F2ABFA42, so no frame has a composite (162 of 162
  reports of run 9: 0 scaled, 0 SMAA frames) and every frame is drawn at the display's size (surfaces.cpp, LatchResolutionScaleLocked): the rows for
  the resolution, dynamic resolution, upscaling and anti-aliasing (SMAA / FXAA) do nothing here; docked would draw at 1080p whatever the row says. To
  make them work: find this game's last 3D composite before the HUD (RenderDoc). Then also: dynamic resolution's target is 34.5 ms (a 30 fps game's),
  and SMAA is on by default, so it would start to run. Not exact: the user's decision. PGO + LTO: a CPU gain only, last, when the user says.
- **Console run 10 (the user's, 11:35-11:53, Mission 2, the GPU profiler on; out/console/run10).** No error that matters. The slow part is the boss room
  (st009), notes 22: the cutscenes by the GPU (particles, a full-screen noise, a blur: 8 to 11 ms of 22 to 30), a minute of the fight by the game's main
  thread. Next, the user's word first: the menu's resolution rows made to work (dynamic resolution; not exact, off by default); then the particle
  shader's instructions (exact); PGO + LTO last, for the fight. The card still has card_gpuprof.toml: put card_normal.toml back with the next copy.
- **The menu's resolution, dynamic resolution, upscaling and anti-aliasing rows work now (the user's yes; not exact, all off by default).** The renderer
  learns each scene's last 3D pass (`dmc4_learn_composite`, notes 23). Four emulator runs by hand in Mission 2: 540 fixed, a size step every 4 s, 540 with
  FSR Lite and FXAA, the defaults. A fifth was void: started before the last run's script had put the settings file back, so it used the FSR file.
  Wait for that script to end before the next start. Shader cache: the card's (run 9), 75 made by the emulator at the smaller sizes, 2 of run 10's list; 5,803
  in all, none missing for the lists of runs 9, 10 and the emulator's. On the card since 14:37 (NRO 5bf3e072, the cache, card_normal.toml; read back, the same). The user asked FSR or MAKO: MAKO is the cheapest of the sharper
  ones (notes 23) but needs the newer base (945-948) downloaded: their word first. Next: console run 11 with card_normal.toml back.
- **FSR draws the 3D at 540 lines by itself (the user's wish; notes 24).** `dmc4_fsr_base_percent` 75: with 1280x720 chosen, FSR Full and Lite upscale 960x540
  (docked 1920x1080 from 1408x792). FSR's two shaders are if / else now: their early return gave wrong colours in the emulator. One emulator run by hand with the filters in
  turn: right. The shader cache is the same file (none missing). The new NRO is in to_sd, NOT on the card: the user's word first.
- **FSR is the base's again (the user's word, 95ecb7d0); the base update with MAKO was started and put off (the user's word; notes 25).** The merge waits on the
  branch base-update-976, not built. The renderer is the one on the card (7309d8e0's code). to_sd has the card's NRO 5bf3e072 again.
- **LSFG 60 to 120 on the TV looked into (notes 26), nothing built.** It should fit with the 3D at 720 lines or less; first to be tried: does 120 Hz hold while the port runs.
- **LSFG "60 x2 (120 Hz)" is in (notes 26b), in to_sd, NOT on the card.** The pacing is tried in the emulator only; the shader files cannot be made from the user's DLL yet (wrong Steam branch).
- **The web installer works in Chrome (notes 27), not published.** Its package is checked file by file and plays in the emulator into Mission 1 with 0 shaders compiled there (the first try made 125: the release list lacked the vertex layouts). LSFG makes real frames in
  the emulator with the lsfg-vk branch's Lossless.dll (notes 26c). Next: PGO + LTO if the user says (it needs a console session with a training build), then the release build again.
- **The PGO training build is made (notes 28), NOT on the card yet.** Its recording and the merge work; in Ryujinx it stops at the start (the emulator, as far as can be told), so the Switch
  is its first real test. Sources stay as they are until the final build.
- **The PGO + LTO build is made (notes 29), in to_sd_final, NOT on the card yet.** The user's 33-minute training run was good. The installer's release has the new NRO, its package is checked;
  it plays in the emulator. Its speed on the Switch is not measured: next, a console run in Mission 2 to compare with run 10. The installer is not published.
- **The PGO + LTO build is on the card and played through Mission 2 (run 13, notes 30).** The render thread needs 32 % less a draw. The fps is not higher yet: the player's SMAA was on and
  the GPU holds the frame. Next: the same mission with SMAA off; then the installer's release with run 13's pipeline records.
- **The edge-smoothing comparison on the console is dropped (notes 31):** the user is satisfied with the performance for now. Left: the installer's release with run 13's pipeline records, before anything is published.
- **The installer's release has run 13's pipeline records (notes 32, dmc4-nx-installer de0fb03):** 8,391 variants, the package checked. Ready but not published: that needs the user's word.
- **The installer page tested in a browser with the release's corrections (notes 32):** its own LICENSES.txt in the package, jetstrike94 as the port's author, the user's icon. Not published.
- **The public name is devilmc-nx (notes 33):** readme, licence file, page, package and NRO; Claude the author of every commit; no cover art in the source. Tested up to the finished package. Not published.
- **Not published: the copyright check (notes 34) did not pass.** The NRO in the installer has the game's recompiled code in it. The source alone could go public after the open points there.
- **A version without the game's code is ready to look at (notes 36):** make_nro.bat makes the NRO from the player's disc (tested in a fresh clone), the installer takes it. Nothing uploaded.
- **Cover art out, the public name in the package files (notes 37).** Open: where the player's NRO comes from, now that the user has taken make_nro out. Not published.
- **The installer is the ultimate base's again (notes 38):** no player-made NRO, make_nro gone, the NRO in release/. Not published.
- **Private backups on GitHub; start.bat runs the installer on any Windows PC (notes 39).**
- **The repository cleaned up (notes 40):** natives/, shaders/ and the code no build opens are out (272 files); the build's own instructions are unchanged. No game material found in the source or its history.
