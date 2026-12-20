"""devilmc-nx (2026-12-17; shadow-nx's tools/make_shadow_tomls.py, credit it): the Switch package's tomls, made from the
player's toml the NRO carries (app/dmc4_switch.toml).

The NRO (KATAMARI_BUILTIN_CONFIG=ON) has its fixed settings compiled in (app/dmc4_switch_defaults.toml: no log, no
profiler, no diagnostics) and reads one toml next to it, dmc4.toml, which holds the player's options; a key added there
overrides the built-in one. So each file here is the player's toml plus the keys of its purpose, put above the first
[input_pN] table (TOML: a key after a table header belongs to the table).

  dist/switch/devilmc-nx/renut.toml            the shipped options, with the log on (the 10 s Renut lines) for a test
  dist/switch/devilmc-nx/renut_play.toml       exactly what ships: the options alone, diagnostics off (built-in)
  dist/switch/devilmc-nx/renut_ab.toml         renut.toml + the in-run A/B, 30 s halves, target 1 the control
  dist/switch/devilmc-nx/renut_gpu_ab.toml     renut.toml + the in-run A/B of the GPU cuts, 20 s halves
  dist/switch/devilmc-nx/configs/renut_profile.toml    renut.toml + the console profile (rex_profile.log every 10 s)
  (no threading config yet: shadow-nx's two threading keys wait for this game's census)

Run: python tools/make_dmc4_tomls.py   (then python -c "import tomllib" checks each; this script does it)
"""
import pathlib
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
PLAYER = ROOT / "app" / "dmc4_switch.toml"
OUT = ROOT / "dist" / "switch" / "devilmc-nx"

CREDITS = (
    "# Credits: Renut's renderer (its author permits reuse in these ports), the renut-nx ultimate base and the ports whose\n"
    "# fixes it carries (docs/ultimate-fixes.md), renut-nx, sa2-nx, NetherSX2_nx, battd_nx and the bejeweled3-nx / zuma\n"
    "# ports. GPL-3.0 where the sources are.\n"
)

LOG = """# A test's log (devilmc-nx): logs/ next to the NRO, with Renut's report every 10 s (fps from its wall-clock lines).
# Bring the logs folder back after a test. renut_play.toml is the same without it.
log_level = "info"
log_file_writer = true
# L3 + R3 (both sticks pressed in together) shows or hides the profiler window: frame pacing, the game thread's CPU and
# waits, Renut's render thread, the GPU, each thread's CPU. While it shows, a line a second goes to
# logs/rex/rex_overlay.log. For stack sampling as well, put an empty file named perfil_pilas.flag next to the NRO
# (configs/perfil_pilas.flag in the package) and start the game; delete it for normal runs.
profiler_overlay_combo = true
"""

AB = """# The in-run A/B (banjo_renut_ab_targets): each target is switched off and on for 30 s each, in turn; the 10 s report
# has a "[renut A/B]" line for each with its halves so far. Target 1 (banjo_renut_precise_barriers) is a Vulkan-only key:
# it does nothing on the Switch, so its two halves are the control (the console's drift between halves).
#   25 the lean executor (banjo_renut_fast_draw)      28 render-state numbers by content
#   22 whole-buffer copies                            26 setters mark only changed values
#   33 merged draws                                   42 mesh objects
banjo_renut_ab_targets = "25,28,22,26,33,42,1"
banjo_renut_ab_s = 30
"""

GPU_AB = """# The in-run A/B for the GPU (banjo_renut_ab_targets): each target runs an off and an on half of 20 s, in turn; the 10 s
# report has a "[renut A/B]" line for each with its halves so far. Target 1 does nothing on the Switch: the control (the
# console's drift between halves). The GPU's per-pass profile stays off here: it would add work of its own.
#   256 depth buffers without a stencil plane while no draw uses it (dmc4_depth_lean)
#    74 the display's picture read from the target itself (banjo_deko3d_scanout_handover)
#   257 Maxwell's tiled caching: ON in the OFF half        258 lazy depth decompression: ON in the OFF half
banjo_renut_ab_targets = "256,257,74,258,1"
banjo_renut_ab_s = 20
"""

PROFILE = """# A console profile (docs/optimising-functions.md, "Getting a console profile"): logs/rex/rex_profile.log, one report
# every 10 s, every thread's CPU and every sampled pc. Play the slow scene, note the scene and the time, and keep the
# ELF of this exact NRO (devilmc-nx.elf in the package). Sampling pauses busy threads, so read shares, not frame rates.
switch_profile_stacks = true
"""

def split_player(text):
    i = text.find("\n[input_p")
    if i < 0:
        return text.rstrip("\n") + "\n", ""
    return text[: i + 1], text[i + 1:]


def make(head_comment, extra, player):
    options, tables = split_player(player)
    body = head_comment + CREDITS + "\n" + options.rstrip("\n") + "\n"
    for block in extra:
        body += "\n" + block
    if tables:
        body += "\n" + tables
    tomllib.loads(body)  # the runtime refuses an invalid file without a word: check it here
    return body


def main():
    player = PLAYER.read_text(encoding="utf-8")
    files = {
        "renut.toml": make("# devilmc-nx: the shipped options with the test log on. Copy it next to the NRO as dmc4.toml.\n",
                           [LOG], player),
        "renut_play.toml": make("# devilmc-nx: exactly what ships (diagnostics off). Copy it next to the NRO as dmc4.toml.\n",
                                [], player),
        "renut_ab.toml": make("# devilmc-nx: renut.toml with the in-run A/B. Copy it next to the NRO as dmc4.toml.\n",
                              [LOG, AB], player),
        "renut_gpu_ab.toml": make("# devilmc-nx: the log on, with the in-run A/B of the GPU cuts. Copy it next to the NRO as dmc4.toml.\n",
                                  [LOG, GPU_AB], player),
        "configs/renut_profile.toml": make("# devilmc-nx: renut.toml with the console profile. Copy it as dmc4.toml.\n",
                                           [LOG, PROFILE], player),
    }
    for name, body in files.items():
        p = OUT / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8", newline="\n")
        print(f"{p.relative_to(ROOT)}: {body.count(chr(10))} lines")


if __name__ == "__main__":
    main()
