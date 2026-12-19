// dmc4-nx (2026-12-19, diagnostic): the black flicker (docs/dmc4-notes.md section 21). The last frames' clears, resolves,
// view copies, targets built and draws, kept in memory and written to a file when a captured frame has lost its scene.
// Compiled in only with DMC4_BLACK_TRACE 1 (off: nothing of it is in the build).
#pragma once
#ifndef DMC4_BLACK_TRACE
#define DMC4_BLACK_TRACE 0
#endif
#if DMC4_BLACK_TRACE
#include <cstdint>
#include <cstdio>
#include <deque>
#include <mutex>
#include <string>
#include <vector>
namespace renut::gpu::dmc4_trace {
struct Frame {
  uint64_t number = 0;
  std::vector<std::string> lines;
};
inline std::mutex g_mutex;
inline std::deque<Frame> g_frames;
inline void Note(std::string line) {
  std::lock_guard lock(g_mutex);
  if (g_frames.empty())
    g_frames.emplace_back();
  if (g_frames.back().lines.size() < 6000)
    g_frames.back().lines.push_back(std::move(line));
}
inline void NextFrame(uint64_t number) {
  std::lock_guard lock(g_mutex);
  g_frames.push_back({number, {}});
  while (g_frames.size() > 16)
    g_frames.pop_front();
}
inline void Dump(const std::string &path) {
  std::deque<Frame> frames;
  {
    std::lock_guard lock(g_mutex);
    frames = g_frames;
  }
  if (std::FILE *f = std::fopen(path.c_str(), "wb")) {
    for (const Frame &fr : frames) {
      std::fprintf(f, "=== frame %llu\n", (unsigned long long)fr.number);
      for (const std::string &l : fr.lines)
        std::fprintf(f, "%s\n", l.c_str());
    }
    std::fclose(f);
  }
}
}  // namespace renut::gpu::dmc4_trace
#define DMC4_TRACE(...) ::renut::gpu::dmc4_trace::Note(fmt::format(__VA_ARGS__))
#else
#define DMC4_TRACE(...) ((void)0)
#endif
