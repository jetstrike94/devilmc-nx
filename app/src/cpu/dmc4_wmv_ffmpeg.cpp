// dmc4-nx (2026-12-18, the user: "The intro movie still got stuck though"): Devil May Cry 4's movies decoded by FFmpeg on
// the host instead of Microsoft's decoder in guest code. From the base's katamari_wmv_ffmpeg.cpp (vivapinata-nx's,
// banjo-nx's and culdcept-nx's; credit all three, and sasrt-nx's and tw2de_nx's method before them) and nights-nx's rules for
// VC-1 advanced profile (docs/media-compression.md).
//
// Why: on the console (run 1, handheld, CPU 1020 MHz) the decoder thread took 98-99 % of a core and made about 2/3 of the
// 1280x720 attract movie's speed; the player never shows a late frame, so the picture stood still (docs/dmc4-notes.md 8.2).
//
// The wrapper is the XMedia WMV9 wrapper of Culdcept, N&B, Viva and Katamari, at the same distances from GetData; the
// interface filler sub_821DC670 stores the functions into C at +4 / +8 / +12 / +16 / +40:
//   GetData sub_821DBCC0   status sub_821DBBE8 (-0xD8)   flush sub_821DBF80 (+0x2C0)   destroy sub_821DBFD8 (+0x318)
//   decode  sub_821DC088 (+0x3C8)   get output sub_821DC0E8 (+0x428)   the payload fetch (mode 2) sub_821AD238
// Statuses: 0 OK, 9 no more output, GetData's last chunk 10. All are reached through tables only.
// C+32 is the wrapper V: +32 width, +36 height, +44 FourCC, +72 pts, +84 / +88 the sequence header, +108 the I420 size.
#include <rex/cvar.h>
#include <rex/hook.h>
#include <rex/logging.h>
#include <rex/ppc/func.h>
#include <rex/system/xmemory.h>
#include <fmt/format.h>

#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <mutex>
#include <string>
#include <unordered_map>
#include <vector>

extern "C" {
#include <libavcodec/avcodec.h>
#include <libavutil/cpu.h>
#include <libavutil/frame.h>
#include <libavutil/mem.h>
#include <libavutil/pixfmt.h>
}

REXCVAR_DEFINE_INT32(dmc4_wmv_ffmpeg, 1, "DMC4/Media",
                     "The movies' video: 0 the game's decoder (guest code), 1 FFmpeg on the host for the VC-1 movie, 2 both for every movie, each "
                     "picture compared ([wmv] log lines; the game's is shown)")
    .range(0, 2);
REXCVAR_DEFINE_BOOL(dmc4_wmv_plain_c, false, "DMC4/Media",
                    "A test: FFmpeg without its processor-specific code, to estimate on a PC what the Switch's build costs");

REX_EXTERN(__imp__sub_821DC088);  // decode (C, u32* pcb)
REX_EXTERN(__imp__sub_821DC0E8);  // get output (C, buf, size, u32* pcb, u32*, u64* pts, u32* flag)
REX_EXTERN(__imp__sub_821DBF80);  // flush (C)
REX_EXTERN(__imp__sub_821DBFD8);  // destroy (C)
REX_EXTERN(__imp__sub_821DBCC0);  // GetData (C, offset, u8** p, min, u32* n, u32* not_end)
REX_EXTERN(__imp__sub_821AD238);  // the sample's payload fetch (S, u8** p, u32* n, ...)
REX_EXTERN(__imp__sub_821DBBE8);  // the decoder's status to an HRESULT

namespace {
using Clock = std::chrono::steady_clock;
double Ms(Clock::time_point a) { return std::chrono::duration<double, std::milli>(Clock::now() - a).count(); }

template <typename T> T Ld(const uint8_t *base, uint32_t va) {
  T v;
  std::memcpy(&v, base + va, sizeof(T));
  if constexpr (sizeof(T) == 8) return __builtin_bswap64(v);
  else if constexpr (sizeof(T) == 4) return __builtin_bswap32(v);
  else return __builtin_bswap16(v);
}
void St32(uint8_t *base, uint32_t va, uint32_t v) {
  if (!va) return;
  v = __builtin_bswap32(v);
  std::memcpy(base + va, &v, 4);
  rex::memory::MarkStoreCardsAt(base, va, 4);
}
void St64(uint8_t *base, uint32_t va, uint64_t v) {
  if (!va) return;
  v = __builtin_bswap64(v);
  std::memcpy(base + va, &v, 8);
  rex::memory::MarkStoreCardsAt(base, va, 8);
}

constexpr uint32_t kV = 32, kWidth = 32, kHeight = 36, kFourCC = 44, kPts = 72, kSequence = 84, kSequenceLen = 88,
                   kFrameSize = 108;
constexpr uint32_t kStatusOk = 0, kStatusNoMoreOutput = 9;
constexpr uint32_t kWVC1 = 0x57564331u;  // as the guest compares it (sub_821DC670)

struct Movie {
  std::mutex mutex;
  AVCodecContext *avctx = nullptr;
  AVPacket *packet = nullptr;
  AVFrame *frame = nullptr, *next = nullptr;
  bool refused = false;  // FFmpeg did not open for this movie: the game's decoder plays it from its first frame
  bool first = true;     // the first frame since the start or a flush
  bool have = false;     // a picture decoded and not yet taken by get output
  std::vector<uint8_t> bytes;
  uint32_t width = 0, height = 0, fourcc = 0;
  uint64_t frames = 0, decoded = 0, none = 0, damaged = 0;
  uint64_t compared = 0, differ = 0, samples = 0, presence = 0;  // mode 2
  uint32_t worst = 0;
  double ffmpeg_ms = 0.0, copy_ms = 0.0, guest_ms = 0.0, slowest_ms = 0.0;
  uint64_t timed = 0;
  Clock::time_point since{};
};

std::mutex g_movies_mutex;
std::unordered_map<uint32_t, Movie *> g_movies;  // by the guest codec's address

Movie &MovieFor(uint32_t c) {
  std::lock_guard lock(g_movies_mutex);
  Movie *&m = g_movies[c];
  if (!m) m = new Movie();
  return *m;
}

void CloseDecoder(Movie &m) {
  av_frame_free(&m.frame);
  av_frame_free(&m.next);
  av_packet_free(&m.packet);
  avcodec_free_context(&m.avctx);
  m.have = false;
  m.first = true;
  m.refused = false;
}

AVCodecContext *NewContext(const uint8_t *base, uint32_t v) {
  const bool advanced = Ld<uint32_t>(base, v + kFourCC) == kWVC1;
  const AVCodec *codec = avcodec_find_decoder(advanced ? AV_CODEC_ID_VC1 : AV_CODEC_ID_WMV3);
  if (!codec) return nullptr;
  AVCodecContext *a = avcodec_alloc_context3(codec);
  if (!a) return nullptr;
  a->width = a->coded_width = int(Ld<uint32_t>(base, v + kWidth));
  a->height = a->coded_height = int(Ld<uint32_t>(base, v + kHeight));
  a->thread_count = 1;
  const uint32_t seq = Ld<uint32_t>(base, v + kSequence), len = Ld<uint16_t>(base, v + kSequenceLen);
  if (seq && len && len < 256) {
    a->extradata = static_cast<uint8_t *>(av_mallocz(len + AV_INPUT_BUFFER_PADDING_SIZE));
    if (a->extradata) {
      std::memcpy(a->extradata, base + seq, len);
      a->extradata_size = int(len);
    }
  }
  if (avcodec_open2(a, codec, nullptr) < 0) avcodec_free_context(&a);
  return a;
}

// The movie's decoder, opened with its first frame. False: FFmpeg cannot play it, and the game's decoder does.
bool Open(Movie &m, const uint8_t *base, uint32_t v) {
  if (m.avctx) return true;
  if (m.refused) return false;
  m.width = Ld<uint32_t>(base, v + kWidth);
  m.height = Ld<uint32_t>(base, v + kHeight);
  m.fourcc = Ld<uint32_t>(base, v + kFourCC);
  if (REXCVAR_GET(dmc4_wmv_plain_c)) av_force_cpu_flags(0);
  m.avctx = NewContext(base, v);
  m.packet = av_packet_alloc();
  m.frame = av_frame_alloc();
  m.next = av_frame_alloc();
  const char cc[5] = {char(m.fourcc >> 24), char(m.fourcc >> 16), char(m.fourcc >> 8), char(m.fourcc), 0};
  if (!m.avctx || !m.packet || !m.frame || !m.next) {
    CloseDecoder(m);
    m.refused = true;
    REXLOG_WARN("[wmv] FFmpeg's decoder did not open for a {}x{} {} movie: the game's decoder plays it", m.width, m.height, cc);
    return false;
  }
  REXLOG_INFO("[wmv] FFmpeg's decoder for a {}x{} {} movie (dmc4_wmv_ffmpeg {}{})", m.width, m.height, cc,
              REXCVAR_GET(dmc4_wmv_ffmpeg), REXCVAR_GET(dmc4_wmv_plain_c) ? ", plain C" : "");
  return true;
}

// Every picture FFmpeg has ready: the newest is kept in m.frame.
void Receive(Movie &m, AVCodecContext *a) {
  while (avcodec_receive_frame(a, m.next) >= 0) {
    av_frame_unref(m.frame);
    av_frame_move_ref(m.frame, m.next);
    m.have = true;
  }
}

// One frame's bytes. Both decoders hold a reference picture back for the B pictures; the game's shows the first frame's own
// picture at once (nights-nx), which FFmpeg gives only when drained: a decoder of its own.
void Decode(Movie &m, const uint8_t *base, uint32_t v) {
  m.have = false;
  ++m.frames;
  // A skipped frame (a 1-byte payload) is a P picture that repeats the last one: the B pictures around it refer to it, so
  // FFmpeg must have it, but the game's decoder answers it with no picture.
  const bool skipped = m.bytes.size() <= 1;
  av_packet_unref(m.packet);
  if (av_new_packet(m.packet, int(m.bytes.size())) < 0) return;
  std::memcpy(m.packet->data, m.bytes.data(), m.bytes.size());
  if (avcodec_send_packet(m.avctx, m.packet) >= 0) Receive(m, m.avctx);
  if (skipped) {
    m.have = false;
    ++m.none;
    return;
  }
  if (!m.have && m.first) {
    if (AVCodecContext *a = NewContext(base, v)) {
      if (avcodec_send_packet(a, m.packet) >= 0 && avcodec_send_packet(a, nullptr) >= 0) Receive(m, a);
      avcodec_free_context(&a);
    }
  }
  m.first = false;
  if (!m.have) {
    if (++m.none <= 8) REXLOG_WARN("[wmv] FFmpeg gave no picture for frame {} ({} bytes)", m.frames, m.bytes.size());
    return;
  }
  ++m.decoded;
  if (m.frame->decode_error_flags || (m.frame->flags & AV_FRAME_FLAG_CORRUPT)) ++m.damaged;
}

// The frame's chunks through the guest's GetData until its last, as the guest's decoder takes them: the pts (V+72) and the
// payload's release stay the guest's. The out-arguments lie in a scratch frame below the stack.
void TakeFrame(PPCContext &ctx, uint8_t *base, uint32_t c, std::vector<uint8_t> &bytes) {
  bytes.clear();
  const uint32_t r1 = ctx.r1.u32, frame = r1 - 128;
  const uint32_t p_out = frame + 80, n_out = frame + 84, end_out = frame + 88;
  for (int i = 0; i < 4096; ++i) {
    ctx.r1.u64 = frame;
    ctx.r3.u64 = c;
    ctx.r4.u64 = 0;
    ctx.r5.u64 = p_out;
    ctx.r6.u64 = 4;
    ctx.r7.u64 = n_out;
    ctx.r8.u64 = end_out;
    __imp__sub_821DBCC0(ctx, base);
    const uint32_t status = ctx.r3.u32, p = Ld<uint32_t>(base, p_out), n = Ld<uint32_t>(base, n_out),
                   not_end = Ld<uint32_t>(base, end_out);
    if (p && n && (status == 0 || status == 10)) bytes.insert(bytes.end(), base + p, base + p + n);
    if ((status != 0 && status != 10) || !n || !not_end) break;
  }
  ctx.r1.u64 = r1;
}

// FFmpeg's picture (YUV420P) against, or into, the player's I420 buffer: Y pitch W, then U and V pitch W / 2.
template <typename F> void EachRow(const Movie &m, uint32_t buf, uint32_t w, uint32_t h, F &&f) {
  const uint32_t planes[3] = {buf, buf + w * h, buf + w * h + (w / 2) * (h / 2)};
  for (int k = 0; k < 3; ++k) {
    const uint32_t fw = std::min<uint32_t>(w, uint32_t(m.frame->width)) >> (k ? 1 : 0);
    const uint32_t fh = std::min<uint32_t>(h, uint32_t(m.frame->height)) >> (k ? 1 : 0), pitch = k ? w / 2 : w;
    for (uint32_t y = 0; y < fh; ++y)
      f(planes[k] + y * pitch, m.frame->data[k] + ptrdiff_t(y) * m.frame->linesize[k], fw);
  }
}

void Report(Movie &m, uint32_t c, bool closing) {
  const auto now = Clock::now();
  if (m.since.time_since_epoch().count() == 0) m.since = now;
  if (!m.timed || (!closing && now - m.since < std::chrono::seconds(10))) return;
  const double n = double(m.timed);
  REXLOG_INFO("[wmv] {:08X}{}: {} frames in {:.1f} s ({}x{}): FFmpeg {:.2f} ms a frame (slowest {:.1f}), copying {:.2f}{}; so far "
              "{} pictures, {} frames without, {} damaged{}",
              c, closing ? " closed" : "", m.timed, std::chrono::duration<double>(now - m.since).count(), m.width, m.height,
              m.ffmpeg_ms / n, m.slowest_ms, m.copy_ms / n,
              m.guest_ms > 0.0 ? fmt::format(", the game's decoder {:.2f}", m.guest_ms / n) : std::string(), m.decoded, m.none,
              m.damaged,
              m.compared ? fmt::format("; compared {}: {} pictures DIFFER ({} samples, worst {}), {} times only one had a picture",
                                       m.compared, m.differ, m.samples, m.worst, m.presence)
                         : std::string());
  m.ffmpeg_ms = m.copy_ms = m.guest_ms = m.slowest_ms = 0.0;
  m.timed = 0;
  m.since = now;
}

thread_local Movie *t_capture = nullptr;  // mode 2: the movie whose decode call is running on this thread
}  // namespace

// Decode: one frame.
REX_HOOK_RAW(sub_821DC088) {
  const int mode = REXCVAR_GET(dmc4_wmv_ffmpeg);
  const uint32_t c = ctx.r3.u32, pcb = ctx.r4.u32, v = Ld<uint32_t>(base, c + kV);
  Movie &m = MovieFor(c);
  std::lock_guard lock(m.mutex);
  // Mode 1 takes the VC-1 movie only (adv_for.wmv, compared whole: 0 pictures differ). The 256x144 WMV3 clips play in time with
  // the game's decoder on the console, and have not been compared.
  if (mode == 0 || (mode == 1 && Ld<uint32_t>(base, v + kFourCC) != kWVC1) || !Open(m, base, v)) {
    __imp__sub_821DC088(ctx, base);
    return;
  }
  if (mode == 2) {
    m.bytes.clear();
    t_capture = &m;
    const auto t0 = Clock::now();
    __imp__sub_821DC088(ctx, base);
    m.guest_ms += Ms(t0);
    t_capture = nullptr;
    const uint32_t result = ctx.r3.u32, size = Ld<uint32_t>(base, pcb);
    if (m.bytes.empty()) return;  // the stream's end
    const auto t1 = Clock::now();
    Decode(m, base, v);
    const double ms = Ms(t1);
    m.ffmpeg_ms += ms;
    m.slowest_ms = std::max(m.slowest_ms, ms);
    ++m.timed;
    if ((size != 0) != m.have && ++m.presence <= 20)
      REXLOG_WARN("[wmv] frame {} ({} bytes): the game's decoder says {:08X}, {} bytes out; FFmpeg {}", m.frames, m.bytes.size(),
                  result, size, m.have ? "has a picture" : "has none");
    Report(m, c, false);
    ctx.r3.u64 = result;
    return;
  }
  TakeFrame(ctx, base, c, m.bytes);
  if (m.bytes.empty()) {  // the stream's end: the game's decoder answers as it would (it finds no bytes either)
    ctx.r3.u64 = c;
    ctx.r4.u64 = pcb;
    __imp__sub_821DC088(ctx, base);
    return;
  }
  const auto t0 = Clock::now();
  Decode(m, base, v);
  const double ms = Ms(t0);
  m.ffmpeg_ms += ms;
  m.slowest_ms = std::max(m.slowest_ms, ms);
  ++m.timed;
  St32(base, pcb, m.have ? Ld<uint32_t>(base, v + kFrameSize) : 0);
  ctx.r3.u64 = kStatusOk;
  __imp__sub_821DBBE8(ctx, base);
  Report(m, c, false);
}

// Get output: the decoded frame into the player's buffer (I420).
REX_HOOK_RAW(sub_821DC0E8) {
  const int mode = REXCVAR_GET(dmc4_wmv_ffmpeg);
  const uint32_t c = ctx.r3.u32, buf = ctx.r4.u32, size = ctx.r5.u32, pcb = ctx.r6.u32, p7 = ctx.r7.u32, pts = ctx.r8.u32,
                 flag = ctx.r9.u32, v = Ld<uint32_t>(base, c + kV);
  Movie &m = MovieFor(c);
  std::lock_guard lock(m.mutex);
  if (mode == 0 || !m.avctx) {
    __imp__sub_821DC0E8(ctx, base);
    return;
  }
  const uint32_t w = Ld<uint32_t>(base, v + kWidth), h = Ld<uint32_t>(base, v + kHeight);
  if (mode == 2) {
    __imp__sub_821DC0E8(ctx, base);  // the game's picture into buf
    if (m.have && Ld<uint32_t>(base, pcb) != 0) {
      ++m.compared;
      uint64_t samples = 0;
      uint32_t worst = 0;
      EachRow(m, buf, w, h, [&](uint32_t at, const uint8_t *row, uint32_t n) {
        if (!std::memcmp(base + at, row, n)) return;
        for (uint32_t x = 0; x < n; ++x) {
          const int d = int(base[at + x]) - int(row[x]);
          samples += d != 0;
          worst = std::max(worst, uint32_t(d < 0 ? -d : d));
        }
      });
      m.samples += samples;
      m.worst = std::max(m.worst, worst);
      if (samples && ++m.differ <= 8)
        REXLOG_WARN("[wmv] frame {} (type {}): {} samples differ, the worst by {}", m.frames,
                    av_get_picture_type_char(m.frame->pict_type), samples, worst);
    }
    m.have = false;
    return;
  }
  const uint32_t frame_size = Ld<uint32_t>(base, v + kFrameSize);
  if (frame_size > size || (h & 1)) {  // the game's answer to a small buffer or an odd height
    ctx.r3.u64 = 0x80500006u;
    return;
  }
  const bool shown = m.have && m.frame->format == AV_PIX_FMT_YUV420P;
  if (shown) {
    const auto t0 = Clock::now();
    EachRow(m, buf, w, h, [&](uint32_t at, const uint8_t *row, uint32_t n) { std::memcpy(base + at, row, n); });
    rex::memory::MarkStoreCardsAt(base, buf, w * h * 3 / 2);
    m.copy_ms += Ms(t0);
  }
  St32(base, pcb, shown ? frame_size : 0);
  St32(base, p7, 0);
  m.have = false;
  St64(base, pts, Ld<uint64_t>(base, v + kPts));
  St32(base, flag, 1);
  ctx.r3.u64 = shown ? kStatusOk : kStatusNoMoreOutput;
  __imp__sub_821DBBE8(ctx, base);
}

// Flush (a seek, a stop, the skip to a key frame): FFmpeg's references go too.
REX_HOOK_RAW(sub_821DBF80) {
  {
    Movie &m = MovieFor(ctx.r3.u32);
    std::lock_guard lock(m.mutex);
    if (m.avctx) avcodec_flush_buffers(m.avctx);
    m.have = false;
    m.first = true;
  }
  __imp__sub_821DBF80(ctx, base);
}

// Destroy: the movie's decoder freed (the next movie's codec may take the same address).
REX_HOOK_RAW(sub_821DBFD8) {
  const uint32_t c = ctx.r3.u32;
  {
    Movie &m = MovieFor(c);
    std::lock_guard lock(m.mutex);
    Report(m, c, true);
    CloseDecoder(m);
    m.frames = m.decoded = m.none = m.damaged = m.compared = m.differ = m.samples = m.presence = m.timed = 0;
    m.worst = 0;
    m.ffmpeg_ms = m.copy_ms = m.guest_ms = m.slowest_ms = 0.0;
    m.since = {};
  }
  __imp__sub_821DBFD8(ctx, base);
}

// Mode 2: the payload the game's decoder is handed, taken as it goes (the decode call's own thread only: t_capture).
REX_HOOK_RAW(sub_821AD238) {
  Movie *m = t_capture;
  const uint32_t pp = ctx.r4.u32, pn = ctx.r5.u32;
  __imp__sub_821AD238(ctx, base);
  if (m && int32_t(ctx.r3.u32) >= 0 && pp && pn) {
    const uint32_t p = Ld<uint32_t>(base, pp), n = Ld<uint32_t>(base, pn);
    if (p && n && n < (16u << 20)) m->bytes.insert(m->bytes.end(), base + p, base + p + n);
  }
}
