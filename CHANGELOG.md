# Changelog

What changed in `devilmc-nx.nro`, the Switch port of Devil May Cry 4. The base's own changelog is
[docs/changelog.md](docs/changelog.md).

## v1 (2026-12-20)

The first version. The program's own version label is 0.1.0.

### The game

- Devil May Cry 4 (Xbox 360) runs natively on the Switch, recompiled with ReXGlue and drawn by Renut's renderer on deko3d.
- 1280x720 in handheld mode by default, 1920x1080 docked.
- Shaders are prepared before the first start. In a full run of Mission 2, no draw had to wait for one.
- The intro movie plays in real time. It froze at first, because the game's own decoder was too slow on the Switch.
- The game's original display curve is applied.

### Picture fixes

- Blue screen for a few seconds in the cutscene after the rolling tutorial.
- Square outlines around the gunshots on the mission result screen.
- Black flicker: single frames without the 3D scene, seen in Mission 2.

### Stability

- Memory no longer builds up over a long session. It had grown until a large image could not be created.

### Performance

- Built with PGO and LTO, trained on a 33-minute play session on a Switch. The thread that prepares the drawing takes 32 % less time
  per draw in Mission 2 than in the build before.
- That thread's faster drawing path works for this game: 21.3 instead of 29.0 microseconds per draw.
- Less image copying on the graphics chip: 2.1 ms of a heavy frame instead of 5.3 ms.
- Smaller depth buffers, and the finished picture is shown without an extra copy.

Measured in handheld mode at 1280x720 over all of Mission 2, with SMAA on: 55.7 fps on average. Most of the mission holds close
to 60; crowded fights and boss scenes drop, to about 45 fps in the boss cutscenes.

### Options in the port's menu

Open it with A + B + X + Y + L + R together. All of these are off by default:

- Lower render heights and dynamic resolution, with the HUD kept sharp.
- FSR 1 upscaling (Full or Lite).
- Edge smoothing: SMAA, FXAA, or MSAA at 2x or 4x.
- Frame generation (LSFG), including 60 to 120 fps when docked. It needs shaders made from your own copy of Lossless Scaling.

Language, brightness, the frame rate cap, rumble and the button layout can be changed too. The settings are kept in `dmc4.toml`, next to the program.

### Not tested yet

- Missions after Mission 2.
- Docked mode on a Switch. It was only run in an emulator.
- Frame generation on a Switch, and at 120 Hz on a real display.
- Dynamic resolution, FXAA and MSAA on a Switch. They were checked in an emulator. FSR had only a short try on a Switch, and its
  speed was not measured.
- Four-core mode. It needs its own forwarder and has not been active in any run.

### Known limits

- 60 fps is not held in crowded fights and boss scenes.
- Edges are rougher than on the Xbox 360: the game's original 2x MSAA is off by default, and its cost on the
  Switch is not measured.
- Short stops of up to half a second can happen while a room loads.
- FSR Full shows purple dark areas in the Ryujinx emulator.

### Credits

By jetstrike94, on [renut_nx_ultimate_base](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base) by ChanseyIsTheBest and
[reNut](https://github.com/masterspike52/reNut)'s renderer by masterspike52. Everyone else is in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
