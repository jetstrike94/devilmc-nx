<h1 align=center>devilmc-nx</h1>

<p align=center>Devil May Cry 4 (Xbox 360) on the Nintendo Switch, recompiled to run natively, by jetstrike94.</p>

> [!IMPORTANT]
> This repository holds no game files, no code generated from the game and no game artwork. You need your own copy of the
> Xbox 360 disc; everything made from it is made on your own computer.

## Install

**1. Make the package** with the web installer, [devilmc-nx-installer](https://jetstrike94.github.io/devilmc-nx-installer/). It
runs in your browser and uploads nothing: give it your Xbox 360 disc of the game. It makes the shaders and packs the
game. The package goes to `switch/devilmc-nx/` on the SD card (about 6.5 GB); start the game from a forwarder made in Sphaira,
with a 39-bit address space.

`devilmc-nx.nro` and the package hold the game: they are for your own Switch. Do not share them.

- The port's own menu: A + B + X + Y + L + R together. The settings are kept in `dmc4.toml`, next to the program.
- Its options include the frame rate cap, the render height, dynamic resolution, an upscaler (FSR 1), edge smoothing (SMAA or
  FXAA) and frame generation (LSFG: it needs your own copy of Lossless Scaling).

## State

Version 0.1.0, built with PGO and LTO. What is in it: [CHANGELOG.md](CHANGELOG.md).

- Played on a real Switch in handheld mode at 1280x720: the opening, the tutorial and Missions 1 and 2. **Later missions are not
  tested.**
- Holds 60FPS in 80%+ scenarios.
- The original game's 2x MSAA is off, as in the base; SMAA and FXAA are in the menu.
- Frame generation support from 60 to 120 fps in docked mode is built in, but it was not tested on a 120 Hz display. Scales down to 30 to 60 fps on 60Hz display.

## About this port

It was called dmc4-nx while it was made, so the notes, the code's comments and some file names say that.
[docs/dmc4-notes.md](docs/dmc4-notes.md) has what was found and measured, and [docs/building.md](docs/building.md) the whole build.
Files of the base that this game's build never opens are left out here: its `natives/` library (hand-written natives of other
games' ports), `shaders/` (old shader tools) and code that only its other ports used. They are in
[the base's repository](https://github.com/ChanseyIsTheBest/renut_nx_ultimate_base).
The code was written with Claude (Anthropic), the author of this repository's commits.

Devil May Cry is a trademark of CAPCOM CO., LTD. This project is not affiliated with or endorsed by Capcom.

---
## Credits

- **ChanseyIsTheBest** — the ports and this base.
- **[Tom Clay](https://github.com/rexglue/rexglue-sdk)** — the ReXGlue SDK, built on the work of the
  **[Xenia](https://xenia.jp)** team.
- **reNut and [masterspike52](https://github.com/masterspike52/reNut)** — reNut's Direct3D-level renderer; reNut's own contributors are credited in [app/README.md](app/README.md).
- **[StevensND](https://github.com/StevensND/nfsmw-nx)** — nfsmw-nx: the Switch layer of the SDK and much of the method.
- **[nebadasSwifty](https://github.com/nebadasSwifty/masseffect-nx)** — masseffect-nx.
- **[hedge-dev](https://github.com/hedge-dev/XenosRecomp)** — XenosRecomp, the Xenos shader translator.
- **[plume](https://github.com/renderbag/plume)** (from UnleashedRecomp), **[deko3d](https://github.com/devkitPro/deko3d)**
  and **[uam](https://github.com/devkitPro/uam)** by fincs, with SwitchWakerHD's uam patches.
- **[devkitPro](https://devkitpro.org) and [switchbrew](https://github.com/switchbrew/libnx)** — devkitA64 and libnx.
- **[KhronosGroup](https://github.com/KhronosGroup/SPIRV-Cross)** — SPIRV-Cross.
- The ports whose fixes are here: [renut-nx](https://github.com/ChanseyIsTheBest/renut-nx),
  [katamari-nx](https://github.com/ChanseyIsTheBest/katamari-nx), [kameo-nx](https://github.com/ChanseyIsTheBest/kameo-nx),
  [bangaio-nx](https://github.com/ChanseyIsTheBest/bangaio-nx), [pacman-nx](https://github.com/ChanseyIsTheBest/pacman-nx),
  [keflings-nx](https://github.com/ChanseyIsTheBest/keflings-nx), [sa2-nx](https://github.com/ChanseyIsTheBest/sa2-nx),
  [futari-nx](https://github.com/ChanseyIsTheBest/futari-nx),
  [feedingfrenzy-nx](https://github.com/ChanseyIsTheBest/feedingfrenzy-nx), the Halo 3, Viva Piñata, Ridge Racer 6, Sonic &
  All-Stars Racing Transformed, Blur and Feeding Frenzy 2 ports, [dishonored-nx](https://github.com/cznn999/dishonored-nx)
  (cznn999), mk9-nx (Thorhax), ds3-nx (VasilkovND) and LostOdysseyRecomp.
- The other libraries listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Legal

No affiliation with Microsoft, Nintendo or any game's publisher. This repository contains no game files and no code
generated from a game. Users must provide their own legally obtained copy, and everything made from it (`app/generated/`,
the shaders) is made on their own computer. Running homebrew requires custom firmware, which violates Nintendo's ToS and can
get a console banned — your call.

Source code is provided under the GPL-3.0 License (see [LICENSE](LICENSE)), like the ports it builds on. The SDK keeps its
BSD-3-Clause license (see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
