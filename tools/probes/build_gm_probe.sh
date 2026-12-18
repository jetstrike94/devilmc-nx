#!/bin/sh
# Builds gm_probe.c into <out folder>/renut.nro, so that tools/run_ryujinx.ps1 -Build gm_probe can run it
# (out folder: app/out/gm_probe).
set -e
export DEVKITPRO=C:/devkitPro; D=C:/devkitPro; O=${1:-app/out/gm_probe}; mkdir -p "$O"
"$D/devkitA64/bin/aarch64-none-elf-gcc" -O1 -g -Wall -D__SWITCH__ -march=armv8-a+crc+crypto -mtune=cortex-a57 -mtp=soft -fPIE \
  -I$D/libnx/include tools/probes/gm_probe.c -specs=$D/libnx/switch.specs -L$D/libnx/lib -lnx -o "$O/gm_probe.elf"
# the emulator does not start an NRO without a title block and an icon
"$D/tools/bin/nacptool" --create "gm probe" "dmc4-nx" "1.0" "$O/gm_probe.nacp"
"$D/tools/bin/elf2nro" "$O/gm_probe.elf" "$O/renut.nro" --icon=tools/switch/icon/dmc4_icon.jpg --nacp="$O/gm_probe.nacp"
ls -la "$O"
