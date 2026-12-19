// app/src/renut_engine/display_rate.h: g++ -std=c++20 -I app/src tools/tests/display_rate_test.cpp -o out/display_rate_test
#include "renut_engine/display_rate.h"

#include <cmath>
#include <cstdio>
#include <random>

using banjo::display_sync::RateMeter;

static int failures = 0;
static void Near(const char *what, double got, double want, double by) {
  const bool ok = std::abs(got - want) <= by;
  failures += !ok;
  std::printf("%s %s: %.2f (wanted %.2f +- %.2f)\n", ok ? "ok  " : "FAIL", what, got, want, by);
}

int main() {
  std::mt19937 rng(4);
  std::uniform_real_distribution<double> late(0.0, 1.5e6);  // a wake-up up to 1.5 ms late
  double t = 1e12;
  RateMeter m;
  const auto run = [&](double hz, double seconds, int miss_every, bool double_fire) {
    const int n = int(hz * seconds);
    for (int i = 0; i < n; ++i) {
      t += 1e9 / hz;
      if (miss_every && i % miss_every == miss_every - 1)
        continue;
      const double at = t + late(rng);
      m.Event(uint64_t(at));
      if (double_fire)
        m.Event(uint64_t(at + 2e4));
    }
  };
  Near("nothing yet", m.Hz(), 0.0, 0.0);
  run(60.0, 3.0, 0, false);
  Near("60 Hz", m.Hz(), 60.0, 0.5);
  run(59.94, 3.0, 0, true);
  Near("59.94 Hz, events that fire twice", m.Hz(), 59.94, 0.5);
  run(120.0, 3.0, 0, false);
  Near("120 Hz", m.Hz(), 120.0, 1.0);
  run(120.0, 3.0, 70, false);
  Near("120 Hz, an event missed now and then", m.Hz(), 120.0, 3.0);
  run(60.0, 2.6, 0, false);
  Near("back to 60 Hz after 2.6 s", m.Hz(), 60.0, 0.5);
  t += 5e9;  // asleep
  m.Event(uint64_t(t));
  Near("after a sleep", m.Hz(), 0.0, 0.0);
  run(100.0, 1.0, 0, false);
  Near("100 Hz", m.Hz(), 100.0, 1.0);
  std::printf(failures ? "%d FAILED\n" : "all ok\n", failures);
  return failures != 0;
}
