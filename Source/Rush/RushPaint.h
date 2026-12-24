#pragma once
#include "CoreMinimal.h"
#include "Materials/MaterialInterface.h"
UMaterialInterface* RushPaint(UObject* Owner,const FLinearColor& Color,float Rough=.65f,float Metal=0.f,float Glow=0.f);
UMaterialInterface* RushAsphalt(UObject* Owner);
