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
