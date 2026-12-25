#pragma once

#include "CoreMinimal.h"
#include "Misc/ConfigCacheIni.h"

namespace RushVersion
{
    inline const FString& Full()
    {
        static const FString Version = [] {
            FString Value;
            GConfig->GetString(TEXT("/Script/EngineSettings.GeneralProjectSettings"),
                TEXT("ProjectVersion"), Value, GGameIni);
            return Value;
        }();
        return Version;
    }

    inline FString Release()
    {
        int32 Separator;
        return Full().FindChar(TEXT('+'), Separator) ? Full().Left(Separator) : Full();
    }
}
