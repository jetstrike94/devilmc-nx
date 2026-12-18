# Devil May Cry 4: what is not exact, counted on this game

From one census run (tools/cg13_census.ps1 with the porting prompt's keys): out/pc_runs/cg13_play, 2026-12-18, 300 s:
the attract trailer, the title and menu, the opening scenes and about 200 s of the tutorial fight in the church. One
arena and one enemy: run it again on a later mission (several enemies, a boss, the outdoor areas) before a release.
Switches: docs/off-by-default.md and the porting prompt's step 7. "Cleared" means the census allows it; "on" means built
or set so.

## Checks that must be 0

| Check | Looked at | Differences |
|---|---|---|
| Device snapshot deltas (`banjo_renut_snapshot_deltas_verify`) | 461,665 draws | 0 |
| Delta layout guard | 32 looks, 4,096 marked groups, 57 changed | 0 unmarked; retired |
| r1 mirror | 1,839,645,046 calls | 0 |
| Stack forwards against the real load | 59,778,052 | 0 |
| Flush-mode checks proven redundant | 892,216,120 | 0 had to switch |
| Elided stack stores read back | all guest loads | 0 |

## One flush mode (CG-13, `BLUR_FPCR_ONE_MODE`, on in the Switch build)

27 of 29 windows met denormals: usually 280-750 regions a second of about a million, 13,641 at most (the opening
scenes). The sites, by function (generated lines of that build):

| Function | Count | What it computes | Verdict |
|---|---|---|---|
| 8216DDB8 | 208,862 | XAudio's reverb (natives_find.py names it): delay lines that decay to silence; no division, root or compare in it | harmless: a sample under 1e-38 |
| 823F6038 | 90,227 | animation: blend of two keys by a fraction | harmless |
| 8210D160 | 69,644 | a dot product plus a bias, to an integer sort key | harmless: rounds to the same integer |
| 823DBAA8 | 67,089 | 4x4 matrix products after a blend; the function has roots elsewhere, none ahead of this site | harmless |
| 823C8440 | 97,280 | points along a line; its one division is by the number of steps | harmless |
| 823150F8 | 14,197 | random numbers into a polynomial; compares against zero ahead of it | harmless; not looked at further |
| 823F2FF0, 8284DCD0, 821068C8, 82836CC8 | 18,121 | vectors, matrix products, a sine polynomial, coordinates | harmless |
| 823960C8, 82375918 | 576 | one over a size, after a test against zero | the flushed value takes the "zero" way, where the exact one divides by almost nothing; rare; the game's own way for zero |

banjo::FormsSelfCheck's sites are its own, at start-up. Verdict: keep the one flush mode; nothing found that needs
`-DBLUR_FPCR_ONE_MODE=OFF`. Read from the code, not proven by a comparison of two runs.

## The switches

| Switch | Census | Verdict |
|---|---|---|
| near-exact #1, signalling NaNs at float copy stores | 0 | cleared, not built |
| #2, NaNs into float-to-integer conversions | 192,673 (all in the first 100 s) | **off** |
| #5, integer compares copying XER[SO] = 1 | 0 | cleared, not built |
| #17, divisions by zero, INT_MIN / -1 | 0 | cleared, not built |
| #41, float compares with a NaN | 6,508 | **off** |
| #42, vector max / min with a differing lane | 2,568,703 of 133,419,239 (1.9 %) | **off** |
| Denormal flush of float copies (`REX_SSASR_PURE_FLUSH`) | 510,287 | **off** |
| Relaxed floats (`SSASR_RELAXED_FLOATS`) | 111,509,358 of 480,446,893 single operations have an input that is not a single; 33,997,784 land one ulp off, none further, no NaN or infinity apart | off: can change the picture, the user's decision. Far more than other ports met (28,140 of 129 M) |
| FPSCR rounding mode | never written | nothing to do |
| `kernel_handle_lookup_striped` | 43,695 lookups a second, 1,019 found the lock taken | census fine, clean in Ryujinx (emu7); off until a console A/B |
| `kernel_critsec_direct_futex` (Switch only) | 1,901 waits a second | census fine, clean in Ryujinx (emu7); off until a console A/B |
| `thread_mutant_acquire_fast` | 0 mutant waits | off, nothing to act on |
| `thread_event_pulse_exact` | 0 PulseEvent, 0 SignalObjectAndWait | off, nothing to act on |
| `ssasr_tags_narrow` | 8 % of staged draws carry a tag, nearly all word 2's alone | off: no console gain measured in other ports |
| `ssasr_submit_worker` | on for the census, verify 0 | off; a console A/B decides |

Not run yet, as each needs its own build or run: the stale-read and memo censuses (d), the ABI and NaN-sign guard races
(c, f), loose barriers (e), the poison race (i), the merged loads' check (l).

## Audio

The game fills all six channels: FL, FR, RL and RR in every frame with sound, the centre in 81 %, LFE in 20 % (of 1,876
frames). Told it has stereo speakers (`audio_speaker_config = 1`; run stereo1, 140 s, title to the first fight) the game drops
the centre and LFE to 0 and still fills FL, FR, RL and RR in every frame: it folds the centre in itself, not the rears.
The mixer does 4 channels instead of 6. Off: it changes the mix, so its gain on the console and its loudness against
the 5.1 mix (`audio_stereo_frame_gain`) come first, and then it is the user's decision.

## Keys decided from the log (gameplay windows only)

| Key | Log | Set to |
|---|---|---|
| `sasrt_gpu_skip_inert_draws` | 0 in all 64 windows of three runs | false |
| `banjo_renut_stream_redeem` | its line never printed in three runs | false |
| `ultimate_renut_replay_inherit_same` | no line in these builds' logs | left at the base's value |
| `banjo_renut_tags_check` | no line in these builds' logs | left at the base's value |

`kernel_handle_lookup_striped = true` ran in stereo1 too: no error beyond the usual \\Device line, 165 frames a second.

Both on in Ryujinx (emu7, 270 s, opening and tutorial fight): no error. The fight ran at 42-44 frames a second against 44-46
in emu6 without them: one run each, so not a result. They are in configs/renut_threading.toml for the console.

## Frame rate on the PC

The game does not hold itself to 60: it ran at the display's 165 frames a second. The Switch's display gives 60.
