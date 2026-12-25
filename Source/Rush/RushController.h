#pragma once
#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "DrivingInput.h"
#include "RushController.generated.h"

UCLASS()
class ARushController : public APlayerController
{
    GENERATED_BODY()
public:
    FDrivingInput Driving;
    virtual bool InputKey(const FInputKeyEventArgs& Params) override;
    virtual void FlushPressedKeys() override;
};
