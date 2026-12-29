#pragma once
#include "CoreMinimal.h"
class AActor;
class FRushTrack;
namespace RushTrackBundle {
bool Requested();
bool Supported(int32 Course);
bool HasRegistry(int32 Course);
bool LoadComplete(AActor* Owner,const FRushTrack& Track,FString& Error);
}
