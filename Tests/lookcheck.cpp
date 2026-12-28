#include "RushLook.h"
#include <cassert>
#include <cmath>
#include <iostream>
#include <limits>
using RushLook::Evaluate;
using RushLook::FResponse;
static void Bounds(const FResponse& x){
    constexpr float eps=1e-6f;
    assert(x.FogDensity>=.009f-eps && x.FogDensity<=.027f+eps);
    assert(x.FogStartCm>=1750.f-eps && x.FogStartCm<=2600.f+eps);
    assert(x.Extinction>=.34f-eps && x.Extinction<=.59f+eps);
    assert(x.Scattering>=.32f-eps && x.Scattering<=.56f+eps);
    assert(x.Bloom>=.18f-eps && x.Bloom<=.34f+eps);
    assert(x.Vignette>=.10f-eps && x.Vignette<=.1251f+eps);
    assert(x.Saturation>=.955f-eps && x.Saturation<=1.f+eps);
    assert(x.Contrast>=.975f-eps && x.Contrast<=1.0251f+eps);
}
int main(){
    // All legal weather combinations at dawn, noon, dusk, and night,
    // plus intermediate blends and input guarding.
    int states=0;
    for(int d=0;d<=40;++d)for(int t=0;t<=20;++t)
        for(int r=0;r<=20;++r)for(int s=0;s<=20-r;++s){
            Bounds(Evaluate(d/40.f,t/20.f,r/20.f,s/20.f));
            ++states;
        }
    const auto clear=Evaluate(0,0,0,0);
    const auto rain=Evaluate(0,0,1,0);
    const auto snow=Evaluate(0,0,0,1);
    assert(rain.FogDensity>clear.FogDensity && snow.FogDensity>rain.FogDensity);
    assert(rain.Scattering>clear.Scattering && snow.Scattering<clear.Scattering);
    assert(rain.Bloom>clear.Bloom);
    assert(Evaluate(1,0,0,0).Bloom<clear.Bloom);
    Bounds(Evaluate(std::numeric_limits<float>::quiet_NaN(), INFINITY,-1.f,9.f));
    auto a=Evaluate(.4f,.5f,.5f,.2f), b=Evaluate(.4001f,.5001f,.5001f,.2001f);
    assert(std::fabs(a.FogDensity-b.FogDensity)<.00001f);
    assert(std::fabs(a.Bloom-b.Bloom)<.0001f);
    static_assert(RushLook::EnhancedReflectionQuality>2.f);
    std::cout<<"Look response: "<<states<<" bounded combinations; wet/snow distinction and continuity passed\n";
}
