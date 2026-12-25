#include "RushController.h"
#include "InputKeyEventArgs.h"

bool ARushController::InputKey(const FInputKeyEventArgs& Params)
{
    static const FKey DrivingKeys[]={EKeys::W,EKeys::Up,EKeys::S,EKeys::Down,EKeys::A,EKeys::Left,
        EKeys::D,EKeys::Right,EKeys::LeftShift,EKeys::RightShift,EKeys::C,EKeys::LeftControl,EKeys::RightControl,EKeys::SpaceBar};
    static_assert(UE_ARRAY_COUNT(DrivingKeys)==FDrivingInput::Count);
    if(Params.Event==IE_Pressed||Params.Event==IE_Released){
        for(int32 I=0;I<FDrivingInput::Count;++I){
            if(Params.Key!=DrivingKeys[I])continue;
            const uint64 Now=FPlatformTime::Cycles64();
            const uint64 Stamp=Params.EventTimestamp&&Params.EventTimestamp<=Now?Params.EventTimestamp:Now;
            Driving.Push(FPlatformTime::ToSeconds64(Stamp),I,Params.Event==IE_Pressed);
            break;
        }
    }
    return Super::InputKey(Params);
}
void ARushController::FlushPressedKeys()
{
    Super::FlushPressedKeys();
    Driving.Flush();
}
