#include "RushEnvironment.h"
#include "RushLook.h"
#include "RushTrack.h"
#include "RenderUtils.h"
#include "DynamicRHI.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Engine/TextureCube.h"
#include "Engine/World.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "ProceduralMeshComponent.h"
#include "Misc/CommandLine.h"

namespace {
template<class T> T* Attach(AActor* Owner)
{
    auto* Part=NewObject<T>(Owner);
    Owner->AddInstanceComponent(Part);
    Part->SetMobility(EComponentMobility::Movable);
    Part->SetupAttachment(Owner->GetRootComponent());
    Part->SetCanEverAffectNavigation(false);
    return Part;
}

// Fixed pool of crossed streaks. The vertex shader moves them, not the CPU.
// Confine to open carriageway and outer pavement, clear of all shop eaves.
UProceduralMeshComponent* MakeDrops(AActor* Owner)
{
    auto* M=Attach<UProceduralMeshComponent>(Owner);
    M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    M->SetCastShadow(false);
    M->SetVisibleInRayTracing(false);
    M->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Zhongjie/M_Precipitation.M_Precipitation")));
    TArray<FVector> Points;
    TArray<int32> Index;
    TArray<FVector2D> UV,Seed;
    FRandomStream R(84375);
    for(int i=0;i<2100;++i)
    {
        const FVector P(R.FRandRange(-1600,1600),R.FRandRange(-1090,1090),473);
        const FVector2D Phase(R.FRand(),R.FRand()*6.28);
        const double Size=R.FRandRange(.42,1.48);
        for(FVector Axis:{FVector::ForwardVector,FVector::RightVector})
        {
            const int Base=Points.Num();
            for(int j=0;j<4;++j)
            {
                Points.Add(P+Size*((j&1?1.:-1.)*Axis+(j&2?1.:-1.)*FVector::UpVector));
                UV.Emplace(j&1,j>>1);
                Seed.Add(Phase);
            }
            Index.Append({Base,Base+1,Base+2,Base+1,Base+3,Base+2});
        }
    }
    M->CreateMeshSection(0,Points,Index,{},UV,Seed,{},{},{},{},false);
    M->SetBoundsScale(1.3f);
    M->RegisterComponent();
    return M;
}
}

void FRushEnvironment::Setup(AActor* Owner,UCameraComponent* View,UDirectionalLightComponent* Primary,
                             USkyLightComponent* Ambient,UExponentialHeightFogComponent* Haze,bool DefaultDay,bool Replay)
{
    Camera=View; Sun=Primary; Sky=Ambient; Fog=Haze;
    Moon=Attach<UDirectionalLightComponent>(Owner);
    Moon->SetAtmosphereSunLight(true);
    Moon->SetAtmosphereSunLightIndex(1);
    Moon->SetLightColor(FLinearColor(.65f,.767f,1.f));
    Moon->SetLightSourceAngle(.535f);
    Moon->SetCastRaytracedShadows(Sun->GetCastRaytracedShadow());
    Moon->SetDynamicShadowDistanceMovableLight(31500);
    Moon->RegisterComponent();
    Air=Attach<USkyAtmosphereComponent>(Owner);
    Air->RegisterComponent();
    Midnight.Reset(LoadObject<UTextureCube>(nullptr,TEXT("/Game/Zhongjie/rogland_moonlit_night_hdri.rogland_moonlit_night_hdri")));
    Noon.Reset(LoadObject<UTextureCube>(nullptr,TEXT("/Game/Zhongjie/urban_street_04_hdri.urban_street_04_hdri")));
    Sky->SourceType=SLS_SpecifiedCubemap;
    auto* Collection=LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Zhongjie/MPC_Environment.MPC_Environment"));
    Parameters=Owner->GetWorld()->GetParameterCollectionInstance(Collection);
    TInlineComponentArray<USpotLightComponent*> Lights(Owner);
    for(auto* L:Lights)
    {
        const FVector P=L->GetComponentLocation();
        const float Offset=.12f*FMath::Sin(.0031*P.X+.0043*P.Y);
        const bool Road=L->ComponentHasTag(TEXT("ZJRoadLamp"));
        if(Road&&IsRayTracingEnabled()&&GRHISupportsRayTracingShaders){
            // Blend complementary intensities outside the light's 24.6 m reach.
            // Neither component changes shadow method while in the frustum.
            auto* Trace=DuplicateObject<USpotLightComponent>(L,Owner);
            Owner->AddInstanceComponent(Trace);
            Trace->SetupAttachment(Owner->GetRootComponent());
            Trace->SetRelativeTransform(L->GetRelativeTransform());
            Trace->SetCastRaytracedShadows(ECastRayTracedShadow::Enabled);
            Trace->SetIntensity(0);
            Trace->RegisterComponent();
            Street.Add({L,Trace,L->Intensity,Offset});
        }else Fixtures.Add({L,L->Intensity,Offset,Road,L->ComponentHasTag(TEXT("Cove"))});
    }
    const TCHAR* Args=FCommandLine::Get();
    float Start=DefaultDay?12.f:0.f, Intensity=1.f,Speed=Replay?0.f:1.f;
    FString Weather;
    FParse::Value(Args,TEXT("RushHour="),Start);
    FParse::Value(Args,TEXT("RushRate="),Speed);
    FParse::Value(Args,TEXT("RushWeather="),Weather);
    FParse::Value(Args,TEXT("RushIntensity="),Intensity);
    FString Look;
    FParse::Value(Args,TEXT("RushLook="),Look);
    bEnhancedLook=Look.Equals(TEXT("enhanced"),ESearchCase::IgnoreCase);
    if(!Look.IsEmpty()&&!bEnhancedLook&&!Look.Equals(TEXT("baseline"),ESearchCase::IgnoreCase))
        UE_LOG(LogTemp,Warning,TEXT("Unknown RushLook; using baseline"));
    if(bEnhancedLook)
        Camera->PostProcessSettings.LumenReflectionQuality=RushLook::EnhancedReflectionQuality;
    UE_LOG(LogTemp,Display,TEXT("RUSH_LOOK profile=%s"),bEnhancedLook?TEXT("enhanced"):TEXT("baseline"));

    Rate=FMath::IsFinite(Speed)?Speed:0.;
    // At accelerated solar rates the irradiance cache must track the sun,
    // especially at twilight. Keep normal play and locked shots at defaults.
    if(FMath::Abs(Rate)>60.||FParse::Param(Args,TEXT("RushCycle"))){
        auto& PP=Camera->PostProcessSettings;
        PP.bOverride_LumenSceneLightingUpdateSpeed=true;
        PP.bOverride_LumenFinalGatherLightingUpdateSpeed=true;
        PP.LumenSceneLightingUpdateSpeed=4;
        PP.LumenFinalGatherLightingUpdateSpeed=4;
        PP.bOverride_AutoExposureSpeedUp=PP.bOverride_AutoExposureSpeedDown=true;
        PP.AutoExposureSpeedUp=PP.AutoExposureSpeedDown=8;
    }
    Set(Start,Weather.Equals(TEXT("rain"),ESearchCase::IgnoreCase)?Intensity:0.f,
              Weather.Equals(TEXT("snow"),ESearchCase::IgnoreCase)?Intensity:0.f);
    UE_LOG(LogTemp,Display,TEXT("RUSH_AIR Rayleigh=%.6f Mie=%.6f lamps=%d"),Air->RayleighScatteringScale,Air->MieScatteringScale,Street.Num());
    UE_LOG(LogTemp,Display,TEXT("RUSH_ENV hour=%.4f rate=%.3f rain=%.3f snow=%.3f fixtures=%d"),
           Hour,Rate,Rain,Snow,Fixtures.Num());
}

void FRushEnvironment::Set(double Hours,float Wet,float Frozen)
{
    Hour=FMath::IsFinite(Hours)?FMath::Fmod(Hours,24.):0.;
    if(Hour<0.)Hour+=24.;
    Rain=FMath::Clamp(Wet,0.f,1.f);
    Snow=FMath::Clamp(Frozen,0.f,1.f-Rain);
    const float Cloud=Rain+Snow;
    const double Phase=(Hour-12.)*UE_DOUBLE_PI/12.;
    // A slightly longer summer day. At 06/18 the sun still grazes the horizon.
    const float Elevation=.09f+.91f*FMath::Cos(Phase);
    Daylight=FMath::SmoothStep(-.185f,.35f,Elevation);
    const float Direct=FMath::Pow(FMath::Max(0.f,Elevation),1.4f);
    const float Twilight=1.f-FMath::SmoothStep(.0f,.49f,FMath::Abs(Elevation));
    // Twilight extends past the geometric horizon. Continue atmospheric
    // scattering below it, keeping the moon independently in motion.
    // A grazing sun should not carry noon direct light into the first
    // visible fraction of the disk. Ramp it up after clearing the horizon.
    const float TwilightLux=96.f*FMath::Pow(2.f,47.f*FMath::Min(0.f,Elevation))
        *FMath::SmoothStep(-.29f,-.21f,Elevation)*(1.f-FMath::SmoothStep(.01f,.18f,Elevation));
    Sun->SetRelativeRotation(FRotator(-39.*Elevation,-66.+15.*(Hour-12.),0));
    Moon->SetRelativeRotation(FRotator(34.14634*Elevation,112.+15.*Hour,0));
    Sun->SetLightColor(FLinearColor(1,.932,.85)-FLinearColor(0,.46,.62,0)*Twilight*(1.f-Cloud));
    Sun->SetIntensity((40200.f*Direct+TwilightLux)*(1.f-.88f*Cloud));
    Sun->SetLightSourceAngle(1.26f+Cloud*3.2f);
    Moon->SetIntensity(.26f*FMath::SmoothStep(0.f,.31f,-Elevation)*(1.f-.65f*Cloud));
    // These are coefficients, not normalised sliders. Preserve the
    // calibrated molecular baseline on a clear day or the moon turns red.
    const auto* Defaults=GetDefault<USkyAtmosphereComponent>();
    Air->SetMieScatteringScale(Defaults->MieScatteringScale+.038f*Cloud);
    Air->SetRayleighScatteringScale(Defaults->RayleighScatteringScale*(1.f-.41f*Cloud));
    if(!bEnhancedLook)Fog->SetFogDensity(.014f-.006f*Daylight+.012f*Cloud);
    Sky->SetCubemapBlend(Midnight.Get(),Noon.Get(),Daylight);
    const float Fill=Daylight*Daylight*(.032f+.968f*Direct);
    Sky->SetIntensity((1.32f+9719.f*Fill)*(1.f-.36f*Cloud));
    Sky->SetLightColor(FLinearColor(1.f-.14f*Rain,1.f-.07f*Rain,1.f));
    auto& PP=Camera->PostProcessSettings;
    const float EV=FMath::Log2(1.f+8000.f*Fill)/13.f;
    PP.AutoExposureMinBrightness=-.65f+9.65f*EV;
    PP.AutoExposureMaxBrightness=4.f+11.f*EV;
    PP.AutoExposureBias=-.18f*Cloud;
    if(bEnhancedLook){
        const auto Look=RushLook::Evaluate(Daylight,Twilight,Rain,Snow);
        Fog->SetFogDensity(Look.FogDensity);
        Fog->SetStartDistance(Look.FogStartCm);
        Fog->SetVolumetricFogExtinctionScale(Look.Extinction);
        Fog->SetVolumetricFogScatteringDistribution(Look.Scattering);
        PP.BloomIntensity=Look.Bloom;
        PP.VignetteIntensity=Look.Vignette;
        PP.ColorSaturation=FVector4(1,1,1,Look.Saturation);
        PP.ColorContrast=FVector4(1,1,1,Look.Contrast);
    }

    Lamps=1.f-FMath::SmoothStep(.09f,.92f,Daylight*(1.f-.46f*Cloud));
    if(LastFill!=Fill||LastPower!=Lamps){
        for(auto& F:Fixtures){
            const float Dim=FMath::SmoothStep(.02f+F.Offset,.96f+F.Offset,Lamps);
            const float Scale=(F.Road||F.Cove)?Dim:1.f+Fill*(5.7f+F.Offset*3.f);
            F.Light->SetIntensity(F.Cd*Scale);
        }
        LastFill=Fill;
        LastPower=Lamps;
    }
    Parameters->SetScalarParameterValue(TEXT("Rain"),Rain);
    Parameters->SetScalarParameterValue(TEXT("Snow"),Snow);
    Parameters->SetScalarParameterValue(TEXT("Daylight"),Fill);
    Parameters->SetScalarParameterValue(TEXT("Lamp"),Lamps+.09f*Daylight);
    for(auto& Tile:Drops){
        if(Cloud>0&&!Tile)Tile=MakeDrops(Sun->GetOwner());
        if(Tile)Tile->SetVisibility(Cloud>0);
    }
}

void FRushEnvironment::ClearWorldParameters()
{
    // The collection outlives Scenery. Other courses share vehicle materials.
    Parameters->SetScalarParameterValue(TEXT("Rain"),0.f);
    Parameters->SetScalarParameterValue(TEXT("Snow"),0.f);
    Parameters->SetScalarParameterValue(TEXT("Daylight"),0.f);
    Parameters->SetScalarParameterValue(TEXT("Lamp"),1.f);
}

void FRushEnvironment::Advance(double Seconds)
{
    if(Rate==0.)return;
    Pending+=Seconds;
    if(Pending<.1&&FMath::Abs(Pending*Rate)<1.)return;
    Set(Hour+Pending*Rate/3600.,Rain,Snow);
    Pending=0.;
}

void FRushEnvironment::Position(const FRushTrack& Track,double Distance)
{
    const FVector Eye=Track.At(Distance);
    if(LastDim!=Lamps||(Lamps>0&&FVector::DistSquared(Eye,LastEye)>900.)){
        LastEye=Eye;
        LastDim=Lamps;
        for(auto& Pair:Street){
            const float D=FVector::Distance(Eye,Pair.Map->GetComponentLocation());
            const float Trace=1.f-FMath::SmoothStep(2600.f,3600.f,D);
            const float Cd=Pair.Cd*FMath::SmoothStep(.02f+Pair.Offset,.96f+Pair.Offset,Lamps);
            Pair.Map->SetIntensity(Cd*(1.f-Trace));
            Pair.Trace->SetIntensity(Cd*Trace);
        }
    }
    if(!Drops[0]||!Drops[0]->IsVisible())return;
    const int32 Next=FMath::RoundToInt(Distance/32.);
    if(Sector==Next)return;
    Sector=Next;
    // Only the far tile moves when the car crosses a boundary. Nearby
    // flakes stay in world space, including while the vehicle is stationary.
    for(int32 Index=Next-1;Index<=Next+1;++Index){
        const double S=FMath::Clamp(Index*32.,0.,Track.Length());
        Drops[(Index%3+3)%3]->SetWorldLocationAndRotation(Track.At(S),
            FRotator(0,FMath::RadiansToDegrees(Track.Heading(S)),0));
    }
}
