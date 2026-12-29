#include "RushDrive.h"
#include "RushTrackBundle.h"
#include "RushVersion.h"
#include "RushMotion.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Components/StaticMeshComponent.h"
#include "Materials/MaterialInstanceDynamic.h"

namespace {
void LoadTrial(FTimeTrial& Trial,const FString& TrialPath,double Length)
{
    const int64 Size=IFileManager::Get().FileSize(*TrialPath);
    if(Size>0&&Size<=int64(FTimeTrial::Limit*sizeof(FGhostPose))){
        TArray<uint8> Bytes;
        if(FFileHelper::LoadFileToArray(Bytes,*TrialPath))Trial.Read(Bytes.GetData(),Bytes.Num(),Length);
    }
}

bool SaveTrial(const FTimeTrial& Trial,const FString& TrialPath)
{
    auto& Files=IFileManager::Get();
    Files.MakeDirectory(*FPaths::GetPath(TrialPath),true);
    const FString Temp=TrialPath+TEXT(".tmp");
    const TArrayView<const uint8> Bytes(reinterpret_cast<const uint8*>(Trial.run.data()),
        int32(Trial.run.size()*sizeof(FGhostPose)));
    if(!FFileHelper::SaveArrayToFile(Bytes,*Temp)||!Files.Move(*TrialPath,*Temp,true)){
        return false;
    }
    return true;
}
}

void ARushMode::StartTrial()
{
    Trial.Start();
    for(auto* M:Ghost)if(M)M->SetVisibility(false);
    if(RushTrackBundle::Requested()||Track.IsPreview()||Track.IsTraining()||!Race.Eligible()||TestMode)return;
    const FString Folder=FPaths::ProjectSavedDir()/TEXT("Trials")/RushVersion::Full();
    TrialPath=Folder/FString::Printf(TEXT("M4-%d-%d.rush"),Track.Id,Car.Key());
    LoadTrial(Trial,TrialPath,Track.Length());
    Trial.Record(0,S,Side,Car);
}

void ARushMode::UpdateTrial()
{
    if(RushTrackBundle::Requested()||TestMode||Track.IsPreview()||Track.IsTraining()||!Race.Eligible())return;
    Trial.Record(Race.Elapsed,S,Side,Car,Done);
    if(!Trial.Candidate(Race,Done,false,Track.Length()))return;
    if(!SaveTrial(Trial,TrialPath)){Trial.writeError=true;return;}
    Trial.improved=true;
    Trial.best.swap(Trial.run);
}

void ARushMode::DrawGhost()
{
    const bool Playing=ShowGhost&&!Ready&&!Done&&Race.Eligible()&&Trial.Best()>Race.Elapsed;
    if(!Playing){for(auto* M:Ghost)if(M)M->SetVisibility(false);return;}
    const auto F=Trial.At(Race.Elapsed);
    const FVector Base=Track.At(F.s,F.side);
    const double Range=FVector::Dist(Base,Vehicle->GetActorLocation());
    if(!Ghost[0]){
        auto* Glass=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/Glass.Glass"));
        if(!Glass)return;
        GhostColor=UMaterialInstanceDynamic::Create(Glass,this);
        GhostColor->SetVectorParameterValue(TEXT("Paint"),FLinearColor(.025,.32,.47));
        GhostColor->SetScalarParameterValue(TEXT("Glow"),.27f);
        GhostTrim=UMaterialInstanceDynamic::Create(Glass,this);
        GhostTrim->SetVectorParameterValue(TEXT("Paint"),FLinearColor(.009,.039,.055));
        GhostTrim->SetScalarParameterValue(TEXT("Glow"),.10f);
        for(int i=0;i<5;++i){
            auto* M=NewObject<UStaticMeshComponent>(Vehicle);
            Vehicle->AddInstanceComponent(M);
            M->SetMobility(EComponentMobility::Movable);
            M->SetStaticMesh((i?Wheel[i-1]:Body)->GetStaticMesh());
            M->SetCanEverAffectNavigation(false);
            M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            M->SetGenerateOverlapEvents(false);
            M->SetCastShadow(false);
            M->SetVisibleInRayTracing(false);
            for(int j=0;j<M->GetNumMaterials();++j)M->SetMaterial(j,i==0&&(j==2||j==7||j==9)?GhostColor:GhostTrim);
            M->RegisterComponent();
            Ghost[i]=M;
        }
    }
    GhostColor->SetScalarParameterValue(TEXT("Alpha"),.16f*FMath::Clamp(float((Range-140.)/380.),0.f,1.f));
    GhostTrim->SetScalarParameterValue(TEXT("Alpha"),.105f*FMath::Clamp(float((Range-140.)/380.),0.f,1.f));
    const double Incline=Track.Grade(F.s)/(1.-Track.Curve(F.s)*F.side),Rel=F.yaw-Track.Heading(F.s);
    const FTransform Pose(FRotator(FMath::RadiansToDegrees(FMath::Atan(Incline*FMath::Cos(Rel))),
        FMath::RadiansToDegrees(F.yaw),FMath::RadiansToDegrees(FMath::Atan(Incline*FMath::Sin(Rel)))),Base);
    for(int i=0;i<5;++i){
        const int j=i-1;
        const double R=j<2?36.34:37.17;
        const FVector Local=i?FVector(j<2?143.:-143.,(j%2?1:-1)*(j<2?79.06:81.84),R-.3):
            FVector(-F.pitch*29,-F.roll*34,F.heave*100.);
        const FRotator Rotation=i?FRotator(-FMath::RadiansToDegrees(F.travel*100./R),j<2?F.steer:0.,0.):
            FRotator(FMath::RadiansToDegrees(F.pitch),0,-FMath::RadiansToDegrees(F.roll));
        Ghost[i]->SetWorldTransform(FTransform(Rotation,Local)*Pose);
        Ghost[i]->SetVisibility(Range>140.&&Range<50000.);
    }
}

// Isolated test drive through the actual course and 120 Hz simulation.
// Exercise the on-disk round trip without opening or writing a player record.
void ARushMode::ReviewGhost()
{
    if(TestMode!=6)return;
    FM4Dynamics Driver;
    FTimeTrial Sample;
    double At=0,Lane=-2.12,ContactTime=0;
    FRaceSession Clock;
    Sample.Record(0,At,Lane,Driver);
    int Turn=0;
    const double Finish=Track.Length();
    for(int TickIndex=0;TickIndex<60000&&At<Finish;++TickIndex){
        if(TickIndex%18==0){
            const double Error=Driver.speed*.27*Track.Curve(At+.31*Driver.speed)
                -std::atan2(Lane,std::max(15.,Driver.speed*.55))-(Driver.heading-Track.Heading(At))-.14*Driver.spin;
            Turn=std::abs(Error)<.012?0:Error>0?1:-1;
        }
        const double Previous=At;
        const double Reached=AdvanceRushCar(Track,Driver,At,Lane,ContactTime,FRaceSession::Step,Turn,true,false,false,false);
        Clock.Tick(true,At>=Finish?FRaceSession::Crossing(Previous,Reached,Finish):1.);
        Sample.Record(Clock.Elapsed,At,Lane,Driver,At>=Finish);
    }
    const FString File=FPaths::ProjectSavedDir()/TEXT("Review11/ghost-test.rush");
    if(FTimeTrial::Complete(Sample.run,Finish)&&SaveTrial(Sample,File))LoadTrial(Trial,File,Finish);
    if(Trial.Best()!=Clock.Elapsed||Trial.best.empty()){
        UE_LOG(LogTemp,Error,TEXT("Review ghost validation failed"));return;
    }
    for(auto& F:Trial.best)if(F.s>=S+11.){Race.Elapsed=F.time;break;}
    Race.Practice=false;
    Car.speed=Driver.speed;
    UE_LOG(LogTemp,Display,TEXT("Review ghost round trip %.6fs %d poses"),Clock.Elapsed,int(Trial.best.size()));
}
