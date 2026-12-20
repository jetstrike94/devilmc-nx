devilmc-nx: Devil May Cry 4 (Xbox 360, title 434307DF) on the Nintendo Switch
=============================================================================

A ReXGlue static recompilation, built from the renut-nx ultimate base: its SDK fork, its post-codegen CPU passes and
Renut's Direct3D-level renderer on a native deko3d back end (no NVK, no PM4 ring, no EDRAM model). Your own game files
are needed; nothing of the game's data is in this package.

Credits: Renut's renderer (its author permits its reuse in these ports), the renut-nx ultimate base and the ports whose
fixes it carries (docs/ultimate-fixes.md in the source), renut-nx, sa2-nx (input, CPU items), NetherSX2_nx (the
four-core layout), battd_nx (the GPU arena), and the bejeweled3-nx and zuma ports (the hot-function method).
GPL-3.0 where the sources are.

SD card layout
--------------
sdmc:/switch/devilmc-nx/devilmc-nx.nro              the program
sdmc:/switch/devilmc-nx/dmc4.toml                settings, the only toml the NRO reads (see "The tomls")
sdmc:/switch/devilmc-nx/deko3d_shaders.bin       the prebuilt shader cache, when the package has one. Without it the NRO
                                              compiles shaders as they are needed: expect stutters in new places
sdmc:/switch/devilmc-nx/game_root/               the disc's files: default.xex and nativeXenon/
                                              (extract your own copy; a disc image or package is not read)

Start it with full memory: hold R while starting a game to open the homebrew menu, or use a forwarder. Started from the
Album the game has too little memory.

The tomls
---------
The settings are compiled into the NRO (app/dmc4_switch_defaults.toml), and it reads one file over them: dmc4.toml. A
toml under any other name does nothing, so to use one of those in configs/, copy it over dmc4.toml. Delete dmc4.toml
and the next start writes the player's short default one.

renut.toml          the player's options with the test log on. The package carries it as dmc4.toml.
renut_play.toml     the player's options alone (for playing).
renut_ab.toml       the same with an in-run A/B list: 30 s halves, and target 1 as the do-nothing control. Stand still in
                    one place for 10 minutes or more; the log's "[renut A/B]" lines give each target's result.
renut_profile.toml  a console profile (below).

Edge smoothing (msaa_level) is 1, off. 2 and 4 are there to try; they cost GPU time.

Getting a console profile
-------------------------
1. Copy configs/renut_profile.toml over dmc4.toml.
2. Start the game, go to a busy fight and stay in it for five minutes. Close the game from its own menu or the Home menu.
3. Send sdmc:/switch/devilmc-nx/logs/rex/rex_profile.log and the newest log beside it.
4. Copy configs/renut_play.toml back over dmc4.toml.
devilmc-nx.elf and source_<commit>.tgz in this package are the ones this NRO was built from: the profile's addresses map to
source lines with them, so keep both.

Cores
-----
The port runs on the three cores a homebrew launch gets. Four cores are optional and off.
