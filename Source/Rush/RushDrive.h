#pragma once
#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/HUD.h"
#include "RushTrack.h"
#include "RushMenu.h"
#include "RaceSession.h"
#include "M4Dynamics.h"
#include "TrainingGround.h"
#include "TimeTrial.h"
#include "RushDrive.generated.h"

class ACameraActor;
class UProceduralMeshComponent;
class UMaterialInstanceDynamic;
class UAudioComponent;
class UStaticMeshComponent;
class USpotLightComponent;

UCLASS()
class ARushMode : public AGameModeBase
{
    GENERATED_BODY()
public:
    ARushMode();
    virtual void StartPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    FM4Dynamics Car;
    FTimeTrial Trial;
    FString TrialPath;
    bool ShowGhost=true;
    UStaticMeshComponent* Ghost[5]={};
    UMaterialInstanceDynamic *GhostColor=nullptr,*GhostTrim=nullptr;
    UPROPERTY(Transient) TObjectPtr<UMaterialInstanceDynamic> Edges;
    void ReviewGhost();
    void StartTrial();
    void UpdateTrial();
    void DrawGhost();
    FRushTrack Track;
    double S=0,Side=0,MaxKmh=0,Split[3]={},UiTime=0,Hit=0;
    bool Ready=true,Paused=false,Done=false,Far=false,Muted=false,ShowHelp=false,Assisted=false;
    FRaceSession Race;
    double CameraAngle=0,BoostMix=0,CamOffset=0;
    int32 Station=0;
    RushGround::SprintRun Sprint;
    bool OnStrip() const { return Track.IsTraining()&&Station==RushGround::Sprint; }
    double DistanceDriven=0,BrakeDistance=0;
    bool MeasuringBrake=false;
    int32 TestFrame=0,TestMode=0;
    int32 NextShot=0;
    AActor *Scenery=nullptr,*Vehicle=nullptr;
    TArray<USpotLightComponent*> StreetLights;
    TArray<USceneComponent*> AmbientNodes;
    USpotLightComponent *Beams[2]={};
    USpotLightComponent *BackGlow=nullptr;
    TSharedPtr<struct FRushEnvironment> Environment;
    bool bZhongjieReady=false;
    TArray<UStaticMeshComponent*> ScanSurfaces;
    double NextPrestream=0.;
    float LastLampPower=-1.f;
    int LitBlock=-100;
    ACameraActor* View=nullptr;
    UStaticMeshComponent* Body=nullptr;
    UStaticMeshComponent* Wheel[4]={};
    UAudioComponent* Sounds[3]={};
    UMaterialInstanceDynamic* Lamps=nullptr;
    UProceduralMeshComponent* ChassisTrim=nullptr;
    TArray<float> TrimGlow;
    UProceduralMeshComponent *Horizon=nullptr,*Rubber=nullptr,*Contact=nullptr,*TyreContact=nullptr,*Mist=nullptr;
    struct FTrailPair {FVector Point[2];double Time;bool Join;};
    TArray<FTrailPair> Trails;
    bool WasSliding=false;
    double TrailTime=0,MistTime=0,Heat=0;
    struct FCloud {FVector Origin,Velocity;double Time,Seed,Strength;};
    TArray<FCloud> Clouds;
    FRushMenu Menu;
    void MenuInput(APlayerController* PC);
    bool BuildScene();
    void ChangeCourse(int Next,int32 StartStation=-1);
    void Illuminate();
    void BuildCar();
    UPROPERTY(Transient) TArray<TObjectPtr<UMaterialInterface>> StandardPaint;
    void UpdateFinishes();
    void ResetCar(double Distance=0,int32 StartStation=-1);
    void Animate(float Dt);
    void MarkTyres();
    void WheelMist(float Dt);
    void CaptureTest();
    bool ReviewTrackBundle(float Dt);
    int32 BundleReviewIndex=0,BundleReviewFrames=0;
};

UCLASS()
class ARushHUD : public AHUD
{
    GENERATED_BODY()
public:
    virtual void DrawHUD() override;
};
