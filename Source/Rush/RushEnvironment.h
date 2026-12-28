#pragma once
#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"

class UTextureCube;
class USkyLightComponent;
class UDirectionalLightComponent;
class UExponentialHeightFogComponent;
class USkyAtmosphereComponent;
class UMaterialParameterCollectionInstance;
class USpotLightComponent;
class UProceduralMeshComponent;
class UCameraComponent;
class FRushTrack;

// Visual clock in local solar hours. No reference to race state or physics.
struct FRushEnvironment
{
    struct FFixture { USpotLightComponent* Light; float Cd,Offset; bool Road,Cove; };
    TArray<FFixture> Fixtures;
    struct FLamp {USpotLightComponent *Map,*Trace;float Cd,Offset;};
    TArray<FLamp> Street;
    FVector LastEye=FVector::ZeroVector;
    float LastDim=-1.f,LastFill=-1.f,LastPower=-1.f;
    TStrongObjectPtr<UTextureCube> Noon,Midnight;
    UMaterialParameterCollectionInstance* Parameters=nullptr;
    UDirectionalLightComponent *Sun=nullptr,*Moon=nullptr;
    USkyLightComponent* Sky=nullptr;
    USkyAtmosphereComponent* Air=nullptr;
    UExponentialHeightFogComponent* Fog=nullptr;
    UCameraComponent* Camera=nullptr;
    UProceduralMeshComponent* Drops[3]={};
    double Hour=0.,Rate=0.,Pending=0.;
    float Rain=0,Snow=0,Lamps=1,Daylight=0;
    bool bEnhancedLook=false;
    int32 Sector=MIN_int32;

    void Setup(AActor* Owner,UCameraComponent* View,UDirectionalLightComponent* Primary,
               USkyLightComponent* Ambient,UExponentialHeightFogComponent* Haze,bool DefaultDay,bool Replay);
    void Set(double Hours,float Wet,float Frozen);
    void ClearWorldParameters();
    void Advance(double Seconds);
    void Position(const FRushTrack& Track,double Distance);
};
