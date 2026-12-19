// dmc4-nx (2026-12-19): the frame's last full-screen pass, learned (key dmc4_learn_composite, render/draw.cpp).
// The internal resolution's upscale and SMAA / FXAA run after the draw that finishes the 3D image, which the base finds by
// its pixel shader (banjo_renut_smaa_after_ps). Devil May Cry 4 ends its frame with another pass in each room and cutscene
// (2C010E4B, FBD12DF4, DCCB3B52, 7D5642A4 in part of the frames, ...), so here the passes of the last frames say it: a
// pass (its shader, and which of that shader's draws in the frame) that was a frame's last one within kKeepFrames is taken
// as the composite, the first such pass of a frame. Too early (a later pass follows): that pass is drawn at the display's
// resolution, the same image for a little more GPU time. None: the frame's HUD is drawn at the 3D's resolution, the one
// frame after a change of scene.
#pragma once
#include <cstdint>

namespace renut::gpu::dmc4_composite {

constexpr uint32_t kKeepFrames = 30, kSlots = 8;

struct Pass {
  uint64_t hash = 0;
  uint32_t nth = 0;
  bool operator==(const Pass &o) const { return hash == o.hash && nth == o.nth; }
};
struct State {
  struct {
    Pass pass;
    uint64_t frame = 0;  // the last frame it ended; 0: the slot is free
  } last[kSlots];
  uint64_t frame = kKeepFrames + 1;
  Pass current;       // this frame's latest pass
  uint64_t seen[24];  // this frame's passes, in order
  uint32_t count = 0;
  bool fired = false;
  bool wanted = false;  // this frame: a smaller 3D image, dynamic resolution or anti-aliasing is set (the latch); else no cost
  // the 10 s report's
  uint64_t frames = 0, with_passes = 0, fired_frames = 0, early = 0;
};
inline State g_state;  // the render thread's (under the renderer's lock)

// A full-screen pass of the finished picture's target. True when it is taken as the frame's composite.
inline bool Note(uint64_t ps_hash) {
  State &s = g_state;
  Pass p{ps_hash, 0};
  for (uint32_t i = 0; i < s.count; ++i)
    p.nth += s.seen[i] == ps_hash;
  if (s.count < 24)
    s.seen[s.count++] = ps_hash;
  s.current = p;
  if (s.fired)
    return false;
  for (const auto &l : s.last)
    if (l.frame && l.pass == p && s.frame - l.frame <= kKeepFrames) {
      s.fired = true;
      return true;
    }
  return false;
}

// Once a frame, at the Swap's latch.
inline void EndFrame() {
  State &s = g_state;
  ++s.frames;
  if (s.count) {
    ++s.with_passes;
    s.fired_frames += s.fired;
    uint32_t to = 0;
    for (uint32_t i = 0; i < kSlots; ++i) {
      if (s.last[i].frame && s.last[i].pass == s.current) {
        to = i;
        break;
      }
      if (s.last[i].frame < s.last[to].frame)
        to = i;
    }
    s.last[to].pass = s.current;
    s.last[to].frame = s.frame;
  }
  ++s.frame;
  s.count = 0;
  s.fired = false;
}

}  // namespace renut::gpu::dmc4_composite
