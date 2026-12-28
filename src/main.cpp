// DWG3 host entry point: app registration, GPU hints, and guest hooks.
// All guest code comes from the locally generated title code (dwg3_recomp.N.cpp).
#include <bit>
#include <cmath>
#include <memory>
#include <vector>

#include <rex/cvar.h>
#include <rex/image_info.h>
#include <rex/logging.h>
#include <rex/ppc/context.h>
#include <rex/rex_app.h>
#include <rex/ui/windowed_app_context.h>

#include "camera_control.h"
#include "camera_refresh.h"
#include "fov_visibility.h"

extern "C" __declspec(dllimport) int Dwg2FovPercent();

extern "C" {
void __imp__sub_821289B8(PPCContext&, uint8_t*);
void __imp__sub_82128700(PPCContext&, uint8_t*);
void __imp__sub_8223C188(PPCContext&, uint8_t*);
void __imp__sub_824784B0(PPCContext&, uint8_t*);
void __imp__sub_82127ED0(PPCContext&, uint8_t*);
void __imp__sub_82197248(PPCContext&, uint8_t*);
void __imp__sub_822420B0(PPCContext&, uint8_t*);
void __imp__sub_82145FF8(PPCContext&, uint8_t*);
void __imp__sub_82256688(PPCContext&, uint8_t*);
void sub_82474B38(PPCContext&, uint8_t*);
}

#ifndef REX_LOAD_U32
#if REX_PLATFORM_WIN32 || (REX_PLATFORM_MAC && REX_ARCH_ARM64)
#define DWG3_PHYS_OFFSET(x) ((uint32_t(x) >= 0xE0000000u) ? 0x1000u : 0u)
#else
#define DWG3_PHYS_OFFSET(x) 0u
#endif
#define REX_LOAD_U32(x) __builtin_bswap32(*(volatile uint32_t*)(base + uint32_t(x) + DWG3_PHYS_OFFSET(x)))
#define REX_STORE_U32(x, y) (*(volatile uint32_t*)(base + uint32_t(x) + DWG3_PHYS_OFFSET(x)) = __builtin_bswap32(y))
#define REX_STORE_U8(x, y) (*(volatile uint8_t*)(base + uint32_t(x) + DWG3_PHYS_OFFSET(x)) = uint8_t(y))
#endif

static thread_local dwg2::camera::RefreshTracker dwg3_camera_refresh;

namespace {
struct PayloadFovCache {
  struct Entry {
    uint32_t data = 0;
    int boost = 0;
    uint32_t orig_bits = 0;
    uint32_t near_bits = 0;
    uint32_t aspect_bits = 0;
    uint32_t proj_x_bits = 0;
    uint32_t proj_y_bits = 0;
    uint32_t mode = 0;
    bool valid = false;
    bool matched = false;
    double adj_fov = 0.0;
    float adj_near = 0.0f;
  };
  Entry entries[4]{};
  uint32_t next_slot = 0;

  const Entry& LookupOrCompute(uint32_t data, int boost, uint32_t orig_bits, uint32_t near_bits,
                               uint32_t aspect_bits, uint32_t proj_x_bits, uint32_t proj_y_bits,
                               uint32_t mode) {
    Entry* reuse = nullptr;
    for (Entry& e : entries) {
      if (!e.valid) {
        if (!reuse) reuse = &e;
        continue;
      }
      if (e.data == data) {
        if (e.boost == boost && e.orig_bits == orig_bits && e.near_bits == near_bits &&
            e.aspect_bits == aspect_bits && e.proj_x_bits == proj_x_bits &&
            e.proj_y_bits == proj_y_bits && e.mode == mode) {
          return e;
        }
        reuse = &e;
      }
    }
    Entry& slot = reuse ? *reuse : entries[next_slot++ & 3u];
    const float orig_angle = std::bit_cast<float>(orig_bits);
    const float orig_near = std::bit_cast<float>(near_bits);
    const dwg2::camera::ProjectionSample sample{orig_angle, std::bit_cast<float>(aspect_bits),
                                                std::bit_cast<float>(proj_x_bits),
                                                std::bit_cast<float>(proj_y_bits), mode};
    const bool matched = dwg2::camera::MatchesProjection(sample, boost);
    const double adj_fov =
        matched ? dwg2::camera::AdjustedAngle(double(orig_angle), boost) : double(orig_angle);
    const float adj_near =
        matched ? dwg2::camera::AdjustedNear(orig_near, double(orig_angle), adj_fov) : orig_near;
    slot = Entry{data,     boost,   orig_bits, near_bits, aspect_bits, proj_x_bits,
                 proj_y_bits, mode,  true,      matched,   adj_fov,     adj_near};
    return slot;
  }
};
}  // namespace

static thread_local PayloadFovCache dwg3_payload_fov_cache;

static bool TryScalePayloadFov(uint32_t data, int boost, double scale, float input, float& out_fov,
                               float* out_near, uint8_t* base) {
  if (!boost || !data || uint64_t(data) + 336 > 0x100000000ULL) return false;
  const uint32_t orig_bits = REX_LOAD_U32(data + 312);
  const uint32_t near_bits = REX_LOAD_U32(data + 304);
  const uint32_t aspect_bits = REX_LOAD_U32(data + 316);
  const uint32_t proj_x_bits = REX_LOAD_U32(data + 176);
  const uint32_t proj_y_bits = REX_LOAD_U32(data + 196);
  const uint32_t mode = REX_LOAD_U32(data + 328);
  const auto& cached = dwg3_payload_fov_cache.LookupOrCompute(
      data, boost, orig_bits, near_bits, aspect_bits, proj_x_bits, proj_y_bits, mode);
  if (!cached.matched) return false;
  const float orig_angle = std::bit_cast<float>(orig_bits);
  if (!std::isfinite(input) || std::abs(input - float(double(orig_angle) * scale)) > 1e-6f) {
    return false;
  }
  out_fov = float(cached.adj_fov * scale);
  if (out_fov == input) return false;
  if (out_near) *out_near = cached.adj_near;
  return true;
}

struct ScopedPayloadFovNearPatch {
  uint32_t data = 0;
  uint32_t saved_fov = 0;
  uint32_t saved_near = 0;
  bool active = false;
  uint8_t* base = nullptr;

  ScopedPayloadFovNearPatch(uint32_t payload, int boost, uint8_t* guest_base)
      : data(payload), base(guest_base) {
    if (!boost || !data || uint64_t(data) + 336 > 0x100000000ULL) return;
    saved_fov = REX_LOAD_U32(data + 312);
    float adj_fov = 0.0f;
    float adj_near = 0.0f;
    if (TryScalePayloadFov(data, boost, 1.0, std::bit_cast<float>(saved_fov), adj_fov, &adj_near,
                           base)) {
      saved_near = REX_LOAD_U32(data + 304);
      REX_STORE_U32(data + 312, std::bit_cast<uint32_t>(adj_fov));
      REX_STORE_U32(data + 304, std::bit_cast<uint32_t>(adj_near));
      active = true;
    }
  }

  ~ScopedPayloadFovNearPatch() {
    if (active) {
      REX_STORE_U32(data + 312, saved_fov);
      REX_STORE_U32(data + 304, saved_near);
    }
  }
};

// Camera::BuildProjMatrix(camera): scale perspective FOV and near plane temporarily and
// restore afterward so FOV interpolators (e.g. sub_82306D28) never double-scale.
extern "C" void sub_821289B8(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost == 0) {
    __imp__sub_821289B8(ctx, base);
    return;
  }
  struct ScopedCameraFovNearPatch {
    uint32_t camera = 0;
    uint32_t saved_fov = 0;
    uint32_t saved_near = 0;
    bool active = false;
    uint8_t* base = nullptr;

    ScopedCameraFovNearPatch(uint32_t cam, int fov_boost, uint8_t* guest_base)
        : camera(cam), base(guest_base) {
      if (!camera || uint64_t(camera) + 354 > 0x100000000ULL || REX_LOAD_U32(camera + 344) != 0) {
        return;
      }
      saved_fov = REX_LOAD_U32(camera + 328);
      const float orig_angle = std::bit_cast<float>(saved_fov);
      if (std::isfinite(orig_angle) && orig_angle > 0.0f && orig_angle < 3.1415927f) {
        const double adj_angle = dwg2::camera::AdjustedAngle(double(orig_angle), fov_boost);
        const float adj = static_cast<float>(adj_angle);
        if (adj != orig_angle) {
          saved_near = REX_LOAD_U32(camera + 320);
          const float orig_near = std::bit_cast<float>(saved_near);
          const float adj_near = dwg2::camera::AdjustedNear(orig_near, double(orig_angle), adj_angle);
          REX_STORE_U32(camera + 328, std::bit_cast<uint32_t>(adj));
          REX_STORE_U32(camera + 320, std::bit_cast<uint32_t>(adj_near));
          active = true;
        }
      }
    }

    ~ScopedCameraFovNearPatch() {
      if (active) {
        REX_STORE_U32(camera + 328, saved_fov);
        REX_STORE_U32(camera + 320, saved_near);
      }
    }
  };
  ScopedCameraFovNearPatch patch(ctx.r3.u32, boost, base);
  __imp__sub_821289B8(ctx, base);
}

// Force immediate projection rebuild when the live FOV setting changes.
static void Dwg3RefreshCamera(PPCContext& ctx, uint8_t* base) {
  const uint32_t camera = ctx.r3.u32;
  if (camera && uint64_t(camera) + 354 <= 0x100000000ULL &&
      dwg3_camera_refresh.NeedsRefresh(camera, Dwg2FovPercent())) {
    REX_STORE_U8(camera + 353, 1);
  }
}

extern "C" void sub_82128700(PPCContext& ctx, uint8_t* base) {
  Dwg3RefreshCamera(ctx, base);
  __imp__sub_82128700(ctx, base);
}

extern "C" void sub_8223C188(PPCContext& ctx, uint8_t* base) {
  Dwg3RefreshCamera(ctx, base);
  __imp__sub_8223C188(ctx, base);
}

// Keep InvProj/InvViewProj (sub_82189918 -> tanf at 0x82189988) FOV and near in sync with Proj.
extern "C" void sub_824784B0(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost != 0 && uint32_t(ctx.lr) == 0x82189988u) {
    const uint32_t data = ctx.r31.u32 ? ctx.r31.u32 + 16u : 0u;
    float adj_fov = 0.0f;
    float adj_near = 0.0f;
    if (TryScalePayloadFov(data, boost, 0.5, float(ctx.f1.f64), adj_fov, &adj_near, base)) {
      ctx.f1.f64 = double(adj_fov);
      ctx.f30.f64 = double(adj_near);
    }
  }
  __imp__sub_824784B0(ctx, base);
}

// Keep screen/LOD scale (sub_821975A8) in sync with Proj.
extern "C" void sub_82127ED0(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost != 0 && uint32_t(ctx.lr) == 0x821975E8u) {
    float adj_fov = 0.0f;
    if (TryScalePayloadFov(ctx.r5.u32, boost, 0.5, ctx.v1.f32[3], adj_fov, nullptr, base)) {
      ctx.v1.f32[3] = adj_fov;
    }
  }
  __imp__sub_82127ED0(ctx, base);
}

// Keep frustum side-plane normals and near plane (sub_8219AC60 / sub_821974E0) in sync.
extern "C" void sub_82197248(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost == 0) {
    __imp__sub_82197248(ctx, base);
    return;
  }
  ScopedPayloadFovNearPatch patch(ctx.r5.u32, boost, base);
  __imp__sub_82197248(ctx, base);
}

// Keep scene culling planes and near plane (sub_822420B0) in sync with Proj.
extern "C" void sub_822420B0(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost == 0) {
    __imp__sub_822420B0(ctx, base);
    return;
  }
  const uint32_t camera = ctx.r4.u32;
  const uint32_t payload =
      (camera && uint64_t(camera) + 354 <= 0x100000000ULL) ? camera + 16u : 0u;
  ScopedPayloadFovNearPatch patch(payload, boost, base);
  __imp__sub_822420B0(ctx, base);
}

// Keep CSM shadow-frustum bounds and near plane (sub_82145FF8) covering widened camera views.
extern "C" void sub_82145FF8(PPCContext& ctx, uint8_t* base) {
  const int boost = Dwg2FovPercent();
  if (boost != 0) {
    uint32_t data = 0;
    switch (uint32_t(ctx.lr)) {
      case 0x82146508u:
      case 0x82146BA8u:
        data = ctx.r31.u32;
        break;
      case 0x8214AAE0u:
      case 0x8214B5F8u:
        data = ctx.r11.u32;
        break;
      case 0x8214A838u:
        data = ctx.r8.u32;
        break;
    }
    float adj_fov = 0.0f;
    float adj_near = 0.0f;
    if (data && TryScalePayloadFov(data, boost, 1.0, float(ctx.f1.f64), adj_fov, &adj_near, base)) {
      ctx.f1.f64 = double(adj_fov);
      ctx.f3.f64 = double(adj_near);
    }
  }
  __imp__sub_82145FF8(ctx, base);
}

REXCVAR_DEFINE_BOOL(dwg3_skip_startup_logos, true, "DWG3",
                    "Skip startup branding logos into the title screen");

// Scene 2 (vtable 0x82003008) update: after phase 0 runs fade/async-preload init,
// jump straight to phase 6 so the existing cooperative stop/wait transitions to Scene 4.
extern "C" void sub_82256688(PPCContext& ctx, uint8_t* base) {
  constexpr uint32_t kScene2LogoVtable = 0x82003008u;
  const uint32_t obj = ctx.r3.u32;
  __imp__sub_82256688(ctx, base);
  if (REXCVAR_GET(dwg3_skip_startup_logos) && obj && uint64_t(obj) + 28 <= 0x100000000ULL &&
      REX_LOAD_U32(obj) == kScene2LogoVtable) {
    const uint32_t phase = REX_LOAD_U32(obj + 16);
    if (phase >= 1u && phase <= 5u) {
      REX_STORE_U32(obj + 12, 30u);  // next tick increments to 31 (> 30) and polls sub_8223BA90
      REX_STORE_U32(obj + 16, 6u);
      REXLOG_INFO("DWG3 startup: branding logos skipped (phase {} -> 6)", phase);
    }
  }
}

#ifdef _WIN32
extern "C" {
__declspec(dllexport) unsigned long NvOptimusEnablement = 0x00000001;
__declspec(dllexport) int AmdPowerXpressRequestHighPerformance = 1;
}
#endif

// Image info is emitted by the local codegen pipeline from the user's ISO.
extern const rex::PPCImageInfo PPCImageConfig;
extern PPCFuncMapping PPCFuncMappings[];

// Guest 0x825DFF00: 16-byte thunk skipped by codegen discovery (the
// byte-identical stubs at 0x825DFF10/0x825DFF20 were discovered). Ground
// truth = generated sub_825DFF10 (dwg3_recomp.6.cpp): the stub loads the
// address of a discovered function into r3 and branches to shared trampoline
// 0x82474B38; only the addi immediate differs per stub.
extern "C" void dwg3_Thunk825DFF00(PPCContext& ctx, uint8_t* base) {
  ctx.r11.s64 = -2107768832;        // lis r11,0x825E (sign-extended)
  ctx.r3.s64 = ctx.r11.s64 + 9840;  // addi r3,r11,0x2670 -> 0x825E2670
  sub_82474B38(ctx, base);          // b 0x82474B38
}

// runtime.cpp registers func_mappings until a {0,0} sentinel; the generated
// table misses 0x825DFF00 (the sole unregistered pointer in the game's
// function table at 0x825F0300). Extend it once, host-side: generated files
// are rebuilt by every codegen run, so the fix must live here.
static const rex::PPCImageInfo& Dwg3ImageInfo() {
  static const std::vector<PPCFuncMapping> mappings = [] {
    std::vector<PPCFuncMapping> m;
    for (size_t i = 0; PPCFuncMappings[i].guest != 0; ++i) m.push_back(PPCFuncMappings[i]);
    m.push_back({0x825DFF00, dwg3_Thunk825DFF00});
    m.push_back({0, nullptr});
    return m;
  }();
  static const rex::PPCImageInfo info = [&] {
    rex::PPCImageInfo extended = PPCImageConfig;
    extended.func_mappings = mappings.data();
    return extended;
  }();
  return info;
}

class Dwg3App : public rex::ReXApp {
 public:
  using rex::ReXApp::ReXApp;
  static std::unique_ptr<rex::ui::WindowedApp> Create(rex::ui::WindowedAppContext& ctx) {
    return std::unique_ptr<Dwg3App>(new Dwg3App(ctx, "dwg3", Dwg3ImageInfo()));
  }

 protected:
  // Default game data to <exe dir>/game-data when no CLI/cvar override was
  // given, so a plain double-click finds the ISO extraction (junction).
  void OnConfigurePaths(rex::PathConfig& paths) override {
    if (paths.game_data_root.empty()) {
      auto guess = paths.config_path.parent_path() / "game-data";
      if (std::filesystem::is_directory(guess)) paths.game_data_root = guess;
    }
  }
};
REX_DEFINE_APP(dwg3, Dwg3App::Create)

// UCRT startup (mainCRTStartup) requires a plain main(); the SDK's windowed
// host entry is wWinMain (windowed_app_main_sdl.cpp, WIN32 branch).
int WINAPI wWinMain(HINSTANCE, HINSTANCE, LPWSTR, int);
int main() {
  return wWinMain(GetModuleHandleW(nullptr), nullptr, GetCommandLineW(), SW_SHOWNORMAL);
}