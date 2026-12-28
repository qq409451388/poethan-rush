#pragma once
#include <algorithm>
#include <cmath>

// Optional, purely visual response. Inputs are the existing environment's
// normalized daylight, twilight and weather; no dependency on UE or racing.
namespace RushLook {
struct FResponse {
    float FogDensity, FogStartCm, Extinction, Scattering;
    float Bloom, Vignette, Saturation, Contrast;
};
inline float Unit(float v) {
    return std::isfinite(v) ? std::clamp(v, 0.f, 1.f) : 0.f;
}
inline FResponse Evaluate(float daylight, float twilight, float rain, float snow) {
    const float d=Unit(daylight), t=Unit(twilight);
    const float r=Unit(rain), s=std::min(Unit(snow),1.f-r);
    const float night=1.f-d, cloud=r+s;
    // More distant haze in dry weather; denser, softer air during precipitation.
    // Keep the near road clear instead of applying a foreground mist overlay.
    return {
        .009f+.005f*night+.008f*r+.011f*s+.002f*t*(1.f-cloud),
        2600.f-850.f*r-650.f*s,
        .34f+.10f*night+.15f*r+.12f*s,
        .43f+.13f*r-.11f*s,
        .18f+.09f*night+.04f*t*(1.f-cloud)+.06f*r*night+.025f*s,
        .10f+.025f*night,
        1.f-.045f*r-.025f*s,
        1.f+.025f*d*(1.f-cloud)-.025f*cloud
    };
}
inline constexpr float EnhancedReflectionQuality=3.f;
}
