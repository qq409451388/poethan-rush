#pragma once
#include "CoreMinimal.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"

namespace Zhongjie
{
    constexpr double Start=4224., End=4544.;
    inline bool Profile()
    {
        return FConfigCacheIni::GetCustomConfigString()==TEXT("Extreme");
    }
    inline bool Enabled(int32 Route)
    {
        return Route==3 && Profile() && !FParse::Param(FCommandLine::Get(),TEXT("ZJBaseline"));
    }
    inline bool Day()
    {
        return FParse::Param(FCommandLine::Get(),TEXT("ZJDay"));
    }
    inline bool Contains(double S,double Margin=0.)
    {
        return S+Margin>=Start && S-Margin<End;
    }
}
