// dmc4-nx (2026-12-19, the user: "implement usable lsfg with option to scale 60 to 120 for docked mode"): the display's
// refresh rate measured from the times of its vsync events, alone so that tools/tests/display_rate_test.cpp can check it.
// The console's TV output can run at up to 120 Hz (FPSLocker / SaltyNX), changed while the game runs, and nothing tells
// an application: the events are the only sign.
#pragma once

#include <algorithm>
#include <cstdint>

namespace banjo::display_sync {

class RateMeter {
 public:
  // One event at 'now' (ns). True when a window ended, so Hz() may have changed.
  bool Event(uint64_t now) {
    if (!last_) {
      Restart(now);
      return false;
    }
    const uint64_t gap = now - last_;
    if (gap < kMinGapNs)
      return false;  // an event that did not clear
    if (gap > kMaxGapNs) {  // the display slept: what was measured before says nothing now
      Reset();
      Restart(now);
      return true;
    }
    last_ = now;
    ++count_;
    if (now - start_ < kWindowNs)
      return false;
    // Whole refreshes between the window's first and last event: the wake-ups' jitter is spread over half a second.
    windows_[next_] = double(count_) * 1e9 / double(now - start_);
    next_ = (next_ + 1) % kWindows;
    known_ = std::min(known_ + 1, kWindows);
    Restart(now);
    return true;
  }

  // The rate; 0: not known yet. The highest of the last windows: a thread woken too late misses an event (a window
  // reads low), and none reads high by more than its jitter.
  double Hz() const {
    double hz = 0.0;
    for (int i = 0; i < known_; ++i)
      hz = std::max(hz, windows_[i]);
    return hz;
  }

 private:
  static constexpr uint64_t kMinGapNs = 3'000'000;      // (240 Hz is 4.2 ms)
  static constexpr uint64_t kMaxGapNs = 250'000'000;
  static constexpr uint64_t kWindowNs = 500'000'000;
  static constexpr int kWindows = 4;  // two seconds

  void Restart(uint64_t now) {
    start_ = last_ = now;
    count_ = 0;
  }
  void Reset() {
    known_ = next_ = 0;
  }

  uint64_t last_ = 0, start_ = 0;
  uint32_t count_ = 0;
  double windows_[kWindows] = {};
  int next_ = 0, known_ = 0;
};

}  // namespace banjo::display_sync
