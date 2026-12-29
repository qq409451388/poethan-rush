#include "RushEnvironment.h"
#include "RushDrive.h"
#include "RushTrackBundle.h"
#include "RushPaint.h"
#include "Zhongjie.h"
#include "Components/SkyAtmosphereComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Engine/TextureCube.h"
#include "DynamicRHI.h"
#include "RenderUtils.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/AudioComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/ExponentialHeightFogComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Sound/SoundWave.h"
#include "ProceduralMeshComponent.h"
#include "Trim04.inl"

namespace
{
FLinearColor Hex(uint32 Value){
    return FLinearColor::FromSRGBColor(FColor((Value>>16)&255,(Value>>8)&255,Value&255));
}
AActor* Empty(UWorld* W){
    auto* A=W->SpawnActor<AActor>();
    auto* Root=NewObject<USceneComponent>(A);
    Root->SetMobility(EComponentMobility::Movable);
    A->SetRootComponent(Root);
    A->AddInstanceComponent(Root);
    Root->RegisterComponent();
    return A;
}
template<class T> T* Part(AActor* A){
    auto* C=NewObject<T>(A);
    C->SetMobility(EComponentMobility::Movable);
    C->SetupAttachment(A->GetRootComponent());
    A->AddInstanceComponent(C);
    C->SetCanEverAffectNavigation(false);
    return C;
}
UProceduralMeshComponent* Mesh(AActor* A,const TCHAR* Path){
    auto* M=Part<UProceduralMeshComponent>(A);
    M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    M->SetCastShadow(false);
    M->SetMaterial(0,LoadObject<UMaterialInterface>(nullptr,Path));
    M->RegisterComponent();
    return M;
}
}
#include "Ambient05.inl"
#include "ZhongjieLight.inl"
bool ARushMode::BuildScene(){
    LastLampPower=-1.f;
    if(Environment)Environment->ClearWorldParameters();
    Environment.Reset();
    Scenery=Empty(GetWorld());
    const double Begin=FPlatformTime::Seconds();
    const bool Bundle=RushTrackBundle::Requested();
    if(Bundle){
        FString Error;
        if(!RushTrackBundle::LoadComplete(Scenery,Track,Error)){
            UE_LOG(LogTemp,Error,TEXT("Requested track bundle failed; refusing legacy fallback: %s"),*Error);
            Scenery->Destroy();Scenery=nullptr;
            return false;
        }
        bZhongjieReady=false;
    }else bZhongjieReady=Track.Build(Scenery);
    ScanSurfaces.Reset();
    if(bZhongjieReady){
        TInlineComponentArray<UStaticMeshComponent*> Parts(Scenery);
        for(auto* Part:Parts)
            if(Part->ComponentHasTag(TEXT("ZJScans")))ScanSurfaces.Add(Part);
        UE_LOG(LogTemp,Display,TEXT("ZJ build %.2f ms, stream sets %d of %d meshes"),
            1000.*(FPlatformTime::Seconds()-Begin),ScanSurfaces.Num(),Parts.Num());
    }
    NextPrestream=0.;
    if(Track.Id==3&&Zhongjie::Profile())
        UE_LOG(LogTemp,Display,TEXT("ZJ scene ready=%d legacy lamps=%d"),int(bZhongjieReady),int(!bZhongjieReady));
    if(!RushTrackBundle::Requested()&&!Track.IsTraining()&&!Track.IsPreview())Ambient05(*this,true);
    const bool North=Track.Id==3, Night=Track.Id==0||North, Autumn=Track.Id==2;
    const bool Extreme=bZhongjieReady||Bundle;
    if(!View)View=GetWorld()->SpawnActor<ACameraActor>();
    auto* C=View->GetCameraComponent();
    C->bConstrainAspectRatio=false;
    C->SetFieldOfView(83);
    C->PostProcessBlendWeight=1;
    auto& PP=C->PostProcessSettings;
    PP.bOverride_AutoExposureMinBrightness=PP.bOverride_AutoExposureMaxBrightness=false;
    PP.bOverride_LumenSceneLightingQuality=PP.bOverride_LumenFinalGatherQuality=false;
    PP.bOverride_LumenSceneLightingUpdateSpeed=PP.bOverride_LumenFinalGatherLightingUpdateSpeed=false;
    PP.bOverride_AutoExposureSpeedUp=PP.bOverride_AutoExposureSpeedDown=false;
    PP.bOverride_LumenReflectionQuality=PP.bOverride_LumenFrontLayerTranslucencyReflections=false;
    PP.bOverride_AutoExposureMethod=true; PP.AutoExposureMethod=AEM_Manual;
    PP.bOverride_AutoExposureApplyPhysicalCameraExposure=true; PP.AutoExposureApplyPhysicalCameraExposure=false;
    PP.bOverride_AutoExposureBias=true; PP.AutoExposureBias=North?.36f:Night?.49f:Autumn?.14f:-.11f;
    PP.bOverride_BloomIntensity=true; PP.BloomIntensity=North?.67f:Night?.8f:.32f;
    PP.bOverride_LensFlareIntensity=true; PP.LensFlareIntensity=Night?.045f:.055f;
    PP.bOverride_VignetteIntensity=true; PP.VignetteIntensity=Night?.39f:.31f;
    PP.bOverride_ScreenSpaceReflectionIntensity=true;PP.ScreenSpaceReflectionIntensity=100;
    PP.bOverride_ScreenSpaceReflectionQuality=true;PP.ScreenSpaceReflectionQuality=100;
    PP.bOverride_ScreenSpaceReflectionMaxRoughness=true;PP.ScreenSpaceReflectionMaxRoughness=.64f;
    PP.bOverride_AmbientOcclusionIntensity=true;PP.AmbientOcclusionIntensity=1.35f;
    PP.bOverride_AmbientOcclusionQuality=true;PP.AmbientOcclusionQuality=100;
    PP.bOverride_AmbientOcclusionRadius=true;PP.AmbientOcclusionRadius=120.f;
    PP.bOverride_MotionBlurAmount=true; PP.MotionBlurAmount=.15f;
    PP.bOverride_MotionBlurMax=true; PP.MotionBlurMax=2.7f;
    PP.bOverride_MotionBlurTargetFPS=true;PP.MotionBlurTargetFPS=60;
    PP.bOverride_ColorSaturation=true; PP.ColorSaturation=FVector4(1,1,1,North?.91:Night?.856:.87);
    PP.bOverride_ColorContrast=true; PP.ColorContrast=FVector4(1.,1.,1.,Night?1.035:1.057);
    auto* Sun=Part<UDirectionalLightComponent>(Scenery);
    Sun->SetRelativeRotation(Autumn?FRotator(-31.,42.,0.):FRotator(-32.,-144.,0.));
    Sun->SetLightColor(North?FLinearColor(1.f,.517f,.33f):Night?FLinearColor(.48f,.64f,1.f):Autumn?FLinearColor(1.f,.64f,.34f):FLinearColor(1.f,.788f,.568f));
    Sun->SetIntensity(North?.72f:Night?.425f:Autumn?5.85f:6.36f);
    Sun->SetLightSourceAngle(1.12f);
    Sun->SetDynamicShadowDistanceMovableLight(31500);
    Sun->SetDynamicShadowCascades(4);
    Sun->SetShadowBias(.38f);
    Sun->SetCastShadows(true);Sun->RegisterComponent();
    auto* Fog=Part<UExponentialHeightFogComponent>(Scenery);
    Fog->SetFogInscatteringColor(North?FLinearColor(.16f,.099f,.131f):Night?FLinearColor(.045f,.078f,.13f):
        Autumn?FLinearColor(.61f,.64f,.67f):FLinearColor(.59f,.754f,.902f));
    Fog->SetFogDensity(North?.047f:Night?.048f:Autumn?.028f:.022f);Fog->SetFogHeightFalloff(Autumn?.008f:.13f);
    Fog->SetVolumetricFog(true);
    Fog->SetVolumetricFogDistance(17700.f);
    Fog->SetVolumetricFogExtinctionScale(Night?.46f:.34f);
    Fog->SetVolumetricFogScatteringDistribution(.43f);
    Fog->SetStartDistance(Autumn?1600.f:2400.f);Fog->SetFogMaxOpacity(.93f);
    Fog->SetFogCutoffDistance(265000);Fog->RegisterComponent();
    Horizon=nullptr;
    if(!Extreme){
        Horizon=Mesh(Scenery,North?TEXT("/Game/RushArt/Northern05.Northern05"):Night?TEXT("/Game/RushArt/Dusk04.Dusk04"):
        Autumn?TEXT("/Game/RushArt/PeakSky04.PeakSky04"):TEXT("/Game/RushArt/Sky.Sky"));
        TArray<FVector> P,N;TArray<int32> I;TArray<FVector2D> UV;
        constexpr int H=32,U=120;
        for(int j=0;j<=H;j++)for(int k=0;k<=U;k++){
            double a=(double(k)/U-.5)*2*UE_DOUBLE_PI,b=(double(j)/H-.5)*UE_DOUBLE_PI;
            FVector D(FMath::Cos(a)*FMath::Cos(b),FMath::Sin(a)*FMath::Cos(b),FMath::Sin(b));
            P.Add(D*440000.);N.Add(-D);
            double TY=b>0?.817-.805*FMath::Min(1.,b/1.02):.817-.18*FMath::Max(-1.,b*1.5);
            double TX=.52+a*.32;
            if(TX<0)TX=-TX;if(TX>1)TX=2.-TX;
            UV.Add(FVector2D(TX,TY));
            if(k<U&&j<H){int b0=j*(U+1)+k;I.Append({b0,b0+1,b0+U+2,b0,b0+U+2,b0+U+1});}
        }
        Horizon->CreateMeshSection(0,P,I,N,UV,TArray<FColor>(),TArray<FProcMeshTangent>(),false);
    }
    auto* Sky=Part<USkyLightComponent>(Scenery);
    Sky->SkyDistanceThreshold=4900.f;Sky->SetIntensity(Night?.62f:.70f);
    Sky->SetLightColor(Night?FLinearColor(.53f,.65f,1.f):FLinearColor(.97f,.92f,.87f));
    Sky->SetCastShadows(false);
    if(Extreme){
        NorthLight(Scenery,PP,Sun,Fog,Sky);
        Environment=MakeShared<FRushEnvironment>();
        Environment->Setup(Scenery,C,Sun,Sky,Fog,Bundle||Zhongjie::Day(),TestMode!=0);
        UE_LOG(LogTemp,Display,TEXT("RUSH Extreme | active environment %s | Ray tracing %d | RHI %s"),
               Environment->Daylight>.5f?TEXT("day"):TEXT("night"),int(IsRayTracingEnabled()),GDynamicRHI->GetName());
    }
    Sky->RegisterComponent();Sky->RecaptureSky();
    if(!Extreme){
        auto* Fill=Part<UDirectionalLightComponent>(Scenery);
        Fill->SetRelativeRotation(FRotator(-34.,22.,0.));
        Fill->SetLightColor(Night?FLinearColor(.69f,.77f,1.f):FLinearColor(.93f,.94f,1.f));
        Fill->SetIntensity(Night?.31f:.94f);Fill->SetCastShadows(false);Fill->RegisterComponent();
        // Softbox reflection isolated to the chassis and wheels. Preserve
        // legibility when entering deep shadow without washing out the road.
        auto* Rim=Part<UDirectionalLightComponent>(Scenery);
        Rim->SetRelativeRotation(FRotator(-25.,50.,0.));
        Rim->SetLightColor(Night?FLinearColor(.96f,.83f,1.f):FLinearColor(1.f,.86f,.72f));
        Rim->SetIntensity(Zhongjie::Profile()&&!North?.24f:(Night?1.14f:1.07f));
        Rim->SetLightingChannels(false,true,false);
        Rim->SetLightSourceAngle(11.f);Rim->SetCastShadows(false);Rim->RegisterComponent();
    }
    if(Night){
        for(int i=0;i<16;++i){
            auto* Bulb=Part<USpotLightComponent>(Scenery);
            Bulb->SetCastShadows(false);
            Bulb->SetIntensityUnits(ELightUnits::Candelas);
            Bulb->SetIntensity(North?635.f:610.f);
            Bulb->SetSourceRadius(13.f);
            Bulb->SetSoftSourceRadius(25.f);
            Bulb->SetOuterConeAngle(62);Bulb->SetInnerConeAngle(28);
            Bulb->SetAttenuationRadius(3110.f);
            Bulb->RegisterComponent();StreetLights.Add(Bulb);
        }
    }
    if(Body&&Zhongjie::Profile())UpdateFinishes();
    Rubber=Mesh(Scenery,TEXT("/Game/RushArt/Trail.Trail"));
    Mist=Mesh(Scenery,TEXT("/Game/RushArt/Trail.Trail"));
    auto* SmokeMat=Mist->CreateDynamicMaterialInstance(0);
    if(SmokeMat){
        SmokeMat->SetVectorParameterValue(TEXT("Paint"),FLinearColor(.51f,.57f,.63f));
        SmokeMat->SetScalarParameterValue(TEXT("Alpha"),.74f);
    }
    Mist->SetTranslucentSortPriority(1);
    return true;
}
void ARushMode::Illuminate(){
    if(!RushTrackBundle::Requested()&&!Track.IsTraining()&&!Track.IsPreview())Ambient05(*this,false);
    if(Environment)Environment->Position(Track,S);
    const float Light=Environment?Environment->Lamps:(Track.Id==0||Track.Id==3?1.f:0.f);
    const bool Night=Light>0.f;
    // Beishi at the start uses the same custom-UV surfaces as the sample.
    if(bZhongjieReady&&(S<185.||Zhongjie::Contains(S,425.))&&FPlatformTime::Seconds()>=NextPrestream){
        // The representative components live as long as this scenery actor.
        for(auto* Part:ScanSurfaces){
            if(S<185.&&Part->ComponentHasTag(TEXT("ZJPrintOnly")))continue;
            Part->PrestreamTextures(9.f,false);
        }
        NextPrestream=FPlatformTime::Seconds()+4.;
    }
    if(!BackGlow)return;
    if(LastLampPower!=Light){
        for(auto* Beam:Beams){
            Beam->SetVisibility(Night);
            Beam->SetIntensity(1680.f*Light);
        }
        if(Environment)for(auto* Bulb:StreetLights)
            Bulb->SetIntensity((Bulb->CastShadows?340.f:635.f)*Light);
        LastLampPower=Light;
    }
    BackGlow->SetVisibility(!bZhongjieReady&&(Night||Car.braking));
    BackGlow->SetIntensity(Car.braking?9.5f:1.55f);
    if(!Night)return;
    // Keep a single soft-shadow representation over the entire approach.
    // No distance-triggered render-state rebuild at a lamp boundary.
    const int Block=FMath::FloorToInt((S-20.)/40.);
    if(Block==LitBlock)return;
    LitBlock=Block;
    for(int i=0;i<StreetLights.Num();i++){
        const int n=Block-1+i/2;
        auto* Bulb=StreetLights[i];
        const int Dir=i%2?1:-1;
        const double At=20.+40.*n;
        const bool District=bZhongjieReady;
        Bulb->SetVisibility(!(District&&Zhongjie::Contains(At)));
        if(District){
            // The two legacy lamp pairs at the approaches used to shine
            // through the car and double the light at the first new pole.
            const bool Approach=Zhongjie::Contains(At,85.);
            Bulb->SetCastShadows(Approach);
            Bulb->SetSourceRadius(Approach?24.f:13.f);
            Bulb->SetIntensity((Approach?340.f:635.f)*Light);
        }
        if(!Bulb->IsVisible())continue;
        const bool Plaza=Track.Id==0&&At>7690&&At<8110;
        const double Y=Dir<0&&Plaza?-24.:Dir*(Track.Id==3?9.25:8.1);
        const FVector Lamp=Track.At(At,Y)+FVector(0,0,966);
        const FVector Aim=Track.At(At,Y*.29)-Lamp;
        Bulb->SetWorldLocationAndRotation(Lamp,Aim.Rotation());
        if(Track.Id==3)Bulb->SetLightColor((At>8100.&&n%3)?FLinearColor(.53f,.72f,1.f):FLinearColor(1.f,.51f,.216f));
        else Bulb->SetLightColor(Plaza||(n/3)%3==1?FLinearColor(1.f,.515f,.22f):FLinearColor(.44f,.70f,1.f));
    }
    if(TestMode==5&&Track.Id==3&&Zhongjie::Contains(S)){
        int32 Visible=0;
        for(auto* Bulb:StreetLights)Visible+=Bulb->IsVisible();
        UE_LOG(LogTemp,Display,TEXT("ZJ lamps block=%d active=%d total=%d"),Block,Visible,StreetLights.Num());
    }
}
void ARushMode::UpdateFinishes(){
    int32 Index=0;
    const bool Sample=bZhongjieReady;
    for(auto* M:{Body,Wheel[0],Wheel[1],Wheel[2],Wheel[3]}){
        for(int32 I=0;I<M->GetNumMaterials();++I)M->SetMaterial(I,StandardPaint[Index++]);
        if(Sample||(Track.Id!=3&&Zhongjie::Profile()))ZhongjieFinish(M);
    }
    if(ChassisTrim){
        for(int32 I=0;I<ChassisTrim->GetNumMaterials();++I)
            if(auto* Detail=Cast<UMaterialInstanceDynamic>(ChassisTrim->GetMaterial(I)))
                Detail->SetScalarParameterValue(TEXT("Glow"),Sample?0.f:TrimGlow[I]);
    }
    // In the district use the four wheel patches only. The chassis already
    // casts a traced shadow and the old full-width contact doubles it.
    Contact->SetVisibility(!Sample);
    if(TyreContact)TyreContact->SetVisibility(Sample);
    for(auto* Beam:Beams){
        Beam->SetCastShadows(Sample);
        Beam->SetIntensity(Sample?610.f:1680.f);
        Beam->ContactShadowLength=Sample?.04f:0.f;
    }
}
void ARushMode::BuildCar(){
    Vehicle=Empty(GetWorld());
    struct FCoat{uint32 RGB;float Rough,Metal,Glow=0;};
    const FCoat BodyColors[]={
      {0x242937,.29f,.38f},{0x242c31,.39f,.62f},{0xef2916,.195f,.52f},{0x101518,.7f,.04f},
      {0x11131a,.44f,.11f},{0x15232b,.08f,.22f},{0xebeef5,.115f,.94f},{0xff0911,.19f,.12f,2.3f},
      {0x091622,.09f,.43f},{0xc6e0ff,.12f,.35f,2.1f},{0xfd2610,.28f,.14f,.42f},{0xf81b0a,.31f,.32f},
      {0x0b1018,.3f,.25f},{0xf4f7ff,.45f,.04f,.35f}};
    const FCoat WheelColors[]={{0x434852,.3f,.64f},{0xc9d3e0,.17f,.83f},{0x72767c,.51f,.72f},{0x191a1e,.81f,.01f}};
    const TCHAR* Names[]={TEXT("Body"),TEXT("FL"),TEXT("FR"),TEXT("RL"),TEXT("RR")};
    for(int j=0;j<5;++j){
        auto* M=Part<UStaticMeshComponent>(Vehicle);
        const FString Path=FString::Printf(TEXT("/Game/M4/%s.%s"),Names[j],Names[j]);
        auto* Asset=LoadObject<UStaticMesh>(nullptr,*Path);
        M->SetStaticMesh(Asset);
        M->SetLightingChannels(true,true,false);
        M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        M->SetCastShadow(true);M->SetReceivesDecals(false);
        UE_LOG(LogTemp,Display,TEXT("RUSH mesh %s : %d slots"),Names[j],M->GetNumMaterials());
        const int Max=j?4:14;
        for(int i=0;i<FMath::Min(Max,M->GetNumMaterials());++i){
            auto& Ink=j?WheelColors[i]:BodyColors[i];
            UMaterialInterface* Paint=nullptr;
            if(!j&&i==2){
                if(auto* Coat=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/Enamel05.Enamel05"))){
                    auto* Clearcoat=UMaterialInstanceDynamic::Create(Coat,Vehicle);
                    Clearcoat->SetVectorParameterValue(TEXT("Paint"),Hex(0xe2271b));
                    Paint=Clearcoat;
                }
            }
            if(!j&&i==5){
                if(auto* Glass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/Glass.Glass"))){
                    auto* Lens=UMaterialInstanceDynamic::Create(Glass,Vehicle);
                    Lens->SetVectorParameterValue(TEXT("Paint"),Hex(Ink.RGB));
                    Lens->SetScalarParameterValue(TEXT("Rough"),Ink.Rough);
                    Lens->SetScalarParameterValue(TEXT("Alpha"),.135f);Paint=Lens;
                }
            }
            if(!Paint)Paint=RushPaint(Vehicle,Hex(Ink.RGB),Ink.Rough,Ink.Metal,Ink.Glow);
            M->SetMaterial(i,Paint);
            if(!j&&i==7)Lamps=Cast<UMaterialInstanceDynamic>(Paint);
        }
        M->RegisterComponent();
        if(j)Wheel[j-1]=M;else Body=M;
    }
    ChassisTrim=AddTrim04(Vehicle,Body,TrimGlow);
    for(int i=0;i<3;++i){
        auto* Beam=Part<USpotLightComponent>(Vehicle);
        const bool Rear=i==2;
        if(Rear)BackGlow=Beam;else Beams[i]=Beam;
        Beam->SetRelativeLocationAndRotation(Rear?FVector(-242,0,61):FVector(221,i==0?-68.:68.,64),
            Rear?FRotator(-39,180,0):FRotator(-5.,i==0?-4.:4.,0));
        Beam->SetIntensityUnits(ELightUnits::Candelas);
        Beam->SetLightColor(Rear?FLinearColor(1.f,.012f,.002f):FLinearColor(.68f,.812f,1.f));
        Beam->SetIntensity(Rear?1.55f:1680.f);
        Beam->SetOuterConeAngle(Rear?67.f:20.f);Beam->SetInnerConeAngle(Rear?18.f:6.5f);
        Beam->SetSourceRadius(Rear?13.f:5.f);Beam->SetAttenuationRadius(Rear?340.f:5650.f);
        Beam->SetCastShadows(false);Beam->RegisterComponent();
    }
    // Soft contact beneath the floor pan and four distinct contact patches.
    Contact=Mesh(Vehicle,TEXT("/Game/RushArt/Trail.Trail"));
    TArray<FVector> P;TArray<int32> Ind;TArray<FColor> Col;TArray<FVector2D> UV;
    constexpr int32 Pts=36,IndicesPerPatch=Pts*3*6;
    for(int j=-1;j<4;j++){
        const double X=j<0?-11:j<2?143:-143,Y=j<0?0:(j%2?1:-1)*(j<2?79.06:81.84);
        const int Base=P.Num();
        for(int b=0;b<=3;b++)for(int k=0;k<Pts;k++){
            const double A=k*2*UE_DOUBLE_PI/Pts,R=b==0?0.:b==1?.61:b==2?.83:1.;
            auto power=[](double v){return FMath::Sign(v)*FMath::Pow(FMath::Abs(v),.59);};
            P.Emplace(X+power(FMath::Cos(A))*R*(j<0?284.:42.),Y+power(FMath::Sin(A))*R*(j<0?129.:25.),2.2+j*.06);
            Col.Emplace(255,255,255,b==0?247:b==1?216:b==2?115:0);UV.Emplace(0,0);
            if(b>0){int a0=Base+b*Pts+k,a1=Base+b*Pts+(k+1)%Pts;Ind.Append({a0,a1,a1-Pts,a0,a1-Pts,a0-Pts});}
        }
    }
    Contact->CreateMeshSection(0,P,Ind,{},UV,Col,{},false);
    if(Zhongjie::Profile()){
        TyreContact=Mesh(Vehicle,TEXT("/Game/RushArt/Trail.Trail"));
        Ind.RemoveAt(0,IndicesPerPatch);
        for(auto& C:Col)C.A=uint8(C.A*.52);
        TyreContact->CreateMeshSection(0,P,Ind,{},UV,Col,{},false);
        for(auto* M:{Body,Wheel[0],Wheel[1],Wheel[2],Wheel[3]})
            for(int32 I=0;I<M->GetNumMaterials();++I)StandardPaint.Add(M->GetMaterial(I));
        UpdateFinishes();
    }
    const TCHAR* Clips[]={TEXT("engine"),TEXT("air6"),TEXT("skid")};
    for(int i=0;i<3;i++){
        const FString Path=FString::Printf(TEXT("/Game/RushArt/%s.%s"),Clips[i],Clips[i]);
        auto* Audio=Part<UAudioComponent>(Vehicle);
        Audio->bAutoActivate=false;Audio->bAllowSpatialization=false;
        Audio->SetSound(LoadObject<USoundWave>(nullptr,*Path));
        Audio->SetVolumeMultiplier(.0001f);Audio->RegisterComponent();Audio->Play();
        Sounds[i]=Audio;
    }
}
