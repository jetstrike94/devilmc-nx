# dmc4-nx progress log

Times are IST. One line per step done, with where its evidence is.

## 2026-12-17

- 20:45 Start. Inputs checked: the disc ISO; `00000002` (update / DLC) empty; D: 274 GB free.
- 20:48 Disc extracted to `..\game` (6.5 GB, 2,110 files).
- 20:55 dmc4-nx made from the base's committed files (git archive of 8f48c3d5), its own history; first commit c874f955.
- 20:58 This PC's tool paths and helpers from shadow-nx's setup commits (9d030b53).
- 21:00 Katamari's lists, profiles, WMV hook and stage diagnostic out (e7aa7214).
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
