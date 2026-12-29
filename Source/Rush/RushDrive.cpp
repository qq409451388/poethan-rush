#include "RushDrive.h"
#include "RushTrackBundle.h"
#include "RushEnvironment.h"
#include "RushVersion.h"
#include "Zhongjie.h"
#include "RushController.h"
#include "RushMotion.h"
#include "CameraController.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/AudioComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "HAL/PlatformMisc.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "UnrealClient.h"
#include "InputKeyEventArgs.h"
#include "HAL/IConsoleManager.h"
#include "RenderTimer.h"
#include "DynamicRHI.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "ZhongjieReview.inl"
#include "EnvironmentReview.inl"
#include "ZhongjieShadow.inl"
ARushMode::ARushMode(){
    PrimaryActorTick.bCanEverTick=true;
    DefaultPawnClass=nullptr;
    PlayerControllerClass=ARushController::StaticClass();
    HUDClass=ARushHUD::StaticClass();
}
void ARushMode::StartPlay(){
    Super::StartPlay();
    FParse::Value(FCommandLine::Get(),TEXT("RushCheck="),TestMode);
    if(TestMode==5||TestMode==6)Track.Select(3);
    Menu.Load();
    if(!TestMode)Menu.LoadTuning(Car,ShowGhost);
    int32 BundleCourse=Track.Id;
    if(RushTrackBundle::Requested()){
        if(TestMode||!FParse::Value(FCommandLine::Get(),TEXT("RushBundleCourse="),BundleCourse)||!RushTrackBundle::Supported(BundleCourse)){
            UE_LOG(LogTemp,Error,TEXT("RushBundleCourse must be 1 (Sanya) or 2 (Miaofeng)"));
            FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundle"));return;
        }
        Track.Select(BundleCourse);
    }
    if(!BuildScene()){FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundle"));return;}
    BuildCar();
    if(auto* Material=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/SpeedEdges.SpeedEdges"))){
        Edges=UMaterialInstanceDynamic::Create(Material,this);
        View->GetCameraComponent()->AddOrUpdateBlendable(Edges.Get(),1.f);
    }
    ResetCar();
    auto* PC=GetWorld()->GetFirstPlayerController();
    if(PC){
        PC->bAutoManageActiveCameraTarget=false;
        PC->SetViewTarget(View);
        PC->bShowMouseCursor=false;
        PC->SetInputMode(FInputModeGameOnly());
        if(!PC->GetHUD()) PC->ClientSetHUD(ARushHUD::StaticClass());
    }
    Animate(.01f);
    UE_LOG(LogTemp,Display,TEXT("RUSH ready | %s | M4 / 2 retained courses + ZGC preview + training / 120 Hz | mode %d"),*RushVersion::Full(),TestMode);
}
void ARushMode::ChangeCourse(int Next,int32 StartStation){
    if(!TestMode&&!RushCourses::IsSelectable(Next))return;
    if(RushTrackBundle::Requested()&&!RushTrackBundle::HasRegistry(Next)){
        UE_LOG(LogTemp,Warning,TEXT("Course %d unavailable in bundle mode: no candidate registry; retained current candidate"),Next);
        return;
    }
    if(Next!=Track.Id){
        AmbientNodes.Reset();StreetLights.Reset();LitBlock=-100;
        Scenery->Destroy();
        Track.Select(Next);
        if(!BuildScene()){FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundle"));return;}
    }
    ResetCar(0,StartStation);
    Animate(1.f/60);
    UE_LOG(LogTemp,Display,TEXT("RUSH course %d, %.0fm, finish elevation %.1f"),Track.Id,Track.Length(),Track.Elevation(Track.Length()));
}
void ARushMode::ResetCar(double Distance,int32 StartStation){
    const FVehicleConfig Config=Car;
    Car=FM4Dynamics{};
    static_cast<FVehicleConfig&>(Car)=Config;
    Race={};
    Race.Practice=RushTrackBundle::Requested()||Track.IsPreview()||(!Track.IsTraining()&&Distance>0);
    if(auto* Controller=Cast<ARushController>(GetWorld()->GetFirstPlayerController()))Controller->Driving.Sync();
    S=Distance;Side=-2.12;MaxKmh=Hit=BoostMix=CamOffset=0;
    Station=FMath::Clamp(StartStation,0,RushGround::StationCount-1);
    Sprint={};
    DistanceDriven=BrakeDistance=0;
    MeasuringBrake=false;
    if(Track.IsTraining()){
        const auto& Start=RushGround::Stations[Station];
        S=Start.X;Side=Start.Y;
        Car.fuel=FM4Dynamics::NitroCapacity;
    }
    Car.yaw=Car.heading=CameraAngle=Track.Heading(S);
    for(double& V:Split)V=0;
    Done=Paused=ShowHelp=Assisted=false;
    Ready=Track.IsTraining()?StartStation<0:S<.1;
    if(!Ready&&!Track.IsTraining()){Car.fuel=FM4Dynamics::NitroCapacity;Car.speed=Track.Id==2?32.:45.;Assisted=true;}
    StartTrial();
    if(Rubber)Rubber->ClearAllMeshSections();
    if(Mist)Mist->ClearAllMeshSections();
    Clouds.Reset();MistTime=Heat=0;
    Trails.Reset();WasSliding=false;TrailTime=0;
}
// Explicit offscreen asset-load and three-station rendered smoke check.
// This is NOT a full-route timed drive or performance/art acceptance.
bool ARushMode::ReviewTrackBundle(float Dt){
    if(!RushTrackBundle::Requested()||!FParse::Param(FCommandLine::Get(),TEXT("RushVerifyBundle")))return false;
    FString Job;
    if(!FParse::Value(FCommandLine::Get(),TEXT("RushBundleReview="),Job)||Job.IsEmpty()||
       Job!=FPaths::GetCleanFilename(Job)||Job.Contains(TEXT(".."))){
        UE_LOG(LogTemp,Error,TEXT("Invalid RushBundleReview capture job"));
        FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundleReview"));return true;
    }
    const FString Dir=FPaths::ProjectSavedDir()/TEXT("TrackBundleReports")/Job;
    IFileManager::Get().MakeDirectory(*Dir,true);
    if(BundleReviewIndex>=3){
        UE_LOG(LogTemp,Display,TEXT("RUSH_BUNDLE_RUNTIME_SMOKE course=%d captures=3"),Track.Id);
        FPlatformMisc::RequestExitWithStatus(false,0,TEXT("RUSH TrackBundleReview"));return true;
    }
    const double Sites[]={20.,Track.Length()*.5,Track.Length()-20.};
    const FString File=FPaths::ConvertRelativePathToFull(Dir/FString::Printf(TEXT("station-%d.png"),BundleReviewIndex));
    if(BundleReviewFrames==0){
        if(IFileManager::Get().FileExists(*File)){
            UE_LOG(LogTemp,Error,TEXT("Bundle review capture already exists"));
            FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundleReview"));return true;
        }
        ResetCar(Sites[BundleReviewIndex]);Car.speed=0.;Ready=false;
    }
    // Hold the existing chase camera at each real game-coordinate position.
    Animate(FMath::Clamp(Dt,.001f,.033f));
    if(++BundleReviewFrames==50){
        UE_LOG(LogTemp,Display,TEXT("RUSH_BUNDLE_CAPTURE course=%d station=%.2f path=%s"),Track.Id,S,*File);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    }
    if(BundleReviewFrames>=60&&IFileManager::Get().FileExists(*File)){
        ++BundleReviewIndex;BundleReviewFrames=0;
    }else if(BundleReviewFrames>=300){
        UE_LOG(LogTemp,Error,TEXT("Bundle screenshot did not arrive: %s"),*File);
        FPlatformMisc::RequestExitWithStatus(false,1,TEXT("RUSH TrackBundleReview"));
    }
    return true;
}
void ARushMode::Tick(float Dt){
    Super::Tick(Dt);
    auto* PC=Cast<ARushController>(GetWorld()->GetFirstPlayerController());
    if(!PC||!View||!Body||!Scenery)return;
    if(PC->GetViewTarget()!=View)PC->SetViewTarget(View);
    UiTime+=Dt;
    if(ReviewTrackBundle(Dt))return;
    if(Environment)Environment->Advance(Dt);
    if(TestMode==3||TestMode==4){
        ++TestFrame;
        auto Press=[&](int Begin,int End,FKey K){
            if(TestFrame==Begin||TestFrame==End){
                const bool Down=TestFrame==Begin;
                auto Params=FInputKeyEventArgs::CreateSimulated(K,Down?IE_Pressed:IE_Released,Down?1.f:0.f);
                PC->InputKey(Params);
            }
        };
        if(TestMode==4){
            Press(49,51,EKeys::T);Press(50,115,EKeys::W);
            Press(121,152,EKeys::W);
            Press(95,111,EKeys::LeftShift);Press(95,106,EKeys::D);
            Press(159,161,EKeys::One);Press(196,199,EKeys::T);
            Press(196,335,EKeys::W);
            if(TestFrame==248)ResetCar(7782.);
            if(TestFrame==305)ResetCar(13240.);
            Press(307,314,EKeys::LeftControl);
            Press(340,343,EKeys::Three);
            Press(378,380,EKeys::T);Press(379,519,EKeys::Up);
            if(TestFrame==437)ResetCar(4225.);
            if(TestFrame==489)ResetCar(9585.);
            Press(528,531,EKeys::Two);
            if(TestFrame==548)ResetCar(11974.);
            Press(600,603,EKeys::Four);
            Press(638,640,EKeys::T);Press(638,825,EKeys::W);
            if(TestFrame==684)ResetCar(4710.);
            if(TestFrame==720)ResetCar(2852.);
            if(TestFrame==752)ResetCar(3690.);
            if(TestFrame==779)ResetCar(9140.);
            if(TestFrame==811)ResetCar(10484.);
            Press(855,857,EKeys::Two);
            if(TestFrame==860)ResetCar(2920.);
            if(TestFrame==890)ResetCar(6010.);
            if(TestFrame==921)ResetCar(8380.);
            Press(952,955,EKeys::One);
            if(TestFrame==967)ResetCar(3660.);
            if(TestFrame==1001)ResetCar(14020.);
            Press(1035,1038,EKeys::Three);
            if(TestFrame==1041)ResetCar(7720.);
            // Check that straight-line weaving cannot extend a single boost.
            Press(1084,1087,EKeys::Four);
            if(TestFrame==1100)ResetCar(4190.);
            Press(1100,1720,EKeys::W);
            Press(1100,1105,EKeys::C);
            for(int K=0; K<23; ++K){
                const int Start=1100+22*K;
                Press(Start,Start+20,EKeys::LeftShift);
                Press(K==0?Start:Start-2,Start+11,K%2?EKeys::A:EKeys::D);
            }
            Press(1604,1606,EKeys::A);
            if(TestFrame>=1101 && (TestFrame%30==0||TestFrame%150==50||TestFrame==1101)){
                UE_LOG(LogTemp,Display,TEXT("RUSH weave f=%d tuning=%d stock=%.4f pending=%.4f left=%.4f side=%.3f hit=%d"),
                       TestFrame,Car.Key(),Car.fuel,Car.pending,Car.nitro,Side,int(Hit>0));
            }
        }else{
        Press(51,235,EKeys::Up);Press(55,59,EKeys::T);
        // 400 ms of ordinary steering, followed by a release and a left turn.
        Press(60,84,EKeys::Right);Press(102,126,EKeys::Left);
        if(TestFrame==60||TestFrame==84||TestFrame==102||TestFrame==126||TestFrame==150)
            UE_LOG(LogTemp,Display,TEXT("RUSH steering %d lateral=%.3f m yaw=%.2f deg drift=%d hit=%d"),TestFrame,Side,FMath::RadiansToDegrees(Car.yaw),int(Car.drift),int(Hit>0));
        Press(101,112,EKeys::LeftControl);
        if(TestFrame==170){ResetCar(4460);Car.speed=53.;Car.fuel=.87;}
        Press(190,217,EKeys::LeftShift);Press(190,217,EKeys::Left);
        Press(217,235,EKeys::Right);Press(242,256,EKeys::Up);
        Press(258,262,EKeys::H);Press(290,294,EKeys::H);
        Press(299,304,EKeys::Escape);Press(318,322,EKeys::Escape);
        if(TestFrame==332){ResetCar(Track.Length()-18);Car.speed=66;}
        // Two drifts using WASD only. No opposite input during either exit.
        if(TestFrame==390){ResetCar(4460);Car.speed=53.;}
        Press(392,430,EKeys::W);
        Press(410,421,EKeys::LeftShift);Press(410,421,EKeys::A);
        Press(438,476,EKeys::W);
        Press(460,471,EKeys::LeftShift);Press(460,471,EKeys::D);
        Press(483,492,EKeys::W);Press(496,519,EKeys::W);
        if(TestFrame==430||TestFrame==437||TestFrame==440||TestFrame==456||TestFrame==482||TestFrame==485||TestFrame==510)
            UE_LOG(LogTemp,Display,TEXT("RUSH W-only %d drift=%d ready=%d lift=%d chain=%d mini=%.3f hit=%d"),TestFrame,int(Car.drift),int(Car.SlideReady()),int(Car.WaitingForGas()),Car.chain,Car.mini,int(Hit>0));
        if(TestFrame==250||TestFrame==95||TestFrame==153||TestFrame==210||TestFrame==275||TestFrame==315)
            UE_LOG(LogTemp,Display,TEXT("RUSH controls %d S=%.1f speed=%.1f drift=%d nitro=%.2f mini=%.2f paused=%d help=%d"),TestFrame,S,Car.speed*3.6,int(Car.drift),Car.nitro,Car.mini,int(Paused),int(ShowHelp));
        }
    }
    auto Key=[&](FKey K){return PC->IsInputKeyDown(K)||PC->WasInputKeyJustPressed(K);};
    auto Tap=[&](FKey K){return PC->WasInputKeyJustPressed(K);};
    if(!TestMode){
        MenuInput(PC);
        if(Menu.Open||Menu.InGarage){
            PC->Driving.Sync();
            Race.Suspend();
            if(Tap(EKeys::Escape))Menu.Open=Menu.InGarage=false;
            return;
        }
    }
    if((Paused||Done)&&Tap(EKeys::Q)){UKismetSystemLibrary::QuitGame(this,PC,EQuitPreference::Quit,false);return;}
    static const FKey Shortcuts[]={EKeys::F1,EKeys::F2,EKeys::F3,EKeys::F4};
    for(int32 J=0;J<int32(UE_ARRAY_COUNT(Shortcuts));++J){
        if(Tap(Shortcuts[J])){
            ChangeCourse(FRushTrack::Training,J+1);
            return;
        }
    }
    // Keep historic screenshot/diagnostic scripts on their original key/ID
    // mapping; normal play shares the catalog used by the menu and HUD.
    int32 Row=-1;
    if(Tap(EKeys::One)||Tap(EKeys::NumPadOne))Row=0;
    else if(Tap(EKeys::Two)||Tap(EKeys::NumPadTwo))Row=1;
    else if(Tap(EKeys::Three)||Tap(EKeys::NumPadThree))Row=2;
    else if(Tap(EKeys::Four)||Tap(EKeys::NumPadFour))Row=3;
    else if(TestMode&&(Tap(EKeys::Five)||Tap(EKeys::NumPadFive)))Row=4;
    if(Row>=0){
        const int32 Next=TestMode?Row:RushCourses::IdAtRow(Row);
        ChangeCourse(Next,Next==FRushTrack::Training?0:-1);
    }else if(Ready&&!ShowHelp&&!Paused){
        if(Tap(EKeys::Right))ChangeCourse(TestMode?(Track.Id+1)%5:RushCourses::Cycle(Track.Id,1));
        else if(Tap(EKeys::Left))ChangeCourse(TestMode?(Track.Id+4)%5:RushCourses::Cycle(Track.Id,-1));
    }
    if(Tap(EKeys::R))ResetCar(0,0);
    if(Tap(EKeys::T)){
        if(Track.IsTraining())ResetCar(0,(Station+1)%RushGround::StationCount);
        else ResetCar(Track.Practice());
    }
    if(Tap(EKeys::H)){ShowHelp=!ShowHelp;}
    if(Tap(EKeys::Escape)||Tap(EKeys::P)){
        if(ShowHelp)ShowHelp=false;
        else if(Done)ResetCar();
        else Paused=!Paused;
    }
    if(Tap(EKeys::X)&&!Done){
        Car.suspension=(Car.suspension+1)%3;
        if(!Track.IsTraining()){
            if(Race.Elapsed>0){Race.Practice=true;Trial.best.clear();}
            else StartTrial();
        }
    }
    if(Tap(EKeys::G))ShowGhost=!ShowGhost;
    if(Tap(EKeys::M))Muted=!Muted;
    if(Tap(EKeys::V))Far=!Far;
    if(Tap(EKeys::F8)){
        if(auto* Scale=IConsoleManager::Get().FindConsoleVariable(TEXT("r.ScreenPercentage"))){
            Scale->Set(Scale->GetFloat()>100.f?85.f:120.f,ECVF_SetByCode);
        }
    }
    if(Tap(EKeys::Enter)){
        if(Done)ResetCar();
        else if(ShowHelp)ShowHelp=false;
        else if(Paused)Paused=false;
        else Ready=false;
    }
    bool Gas=Key(EKeys::Up)||Key(EKeys::W);
    bool Brake=Key(EKeys::Down)||Key(EKeys::S);
    double Turn=int(Key(EKeys::Right)||Key(EKeys::D))-int(Key(EKeys::Left)||Key(EKeys::A));
    bool Hand=Key(EKeys::SpaceBar);
    bool Shift=Key(EKeys::LeftShift)||Key(EKeys::RightShift);
    bool Boost=Key(EKeys::LeftControl)||Key(EKeys::RightControl)||Key(EKeys::C);
    if(TestMode==6){
        ++TestFrame;
        Gas=Brake=Shift=Hand=Boost=false;Turn=0.;
        if(TestFrame==36){Menu.Draft=Car;Menu.InGarage=true;}
        if(TestFrame==49){Menu.Cycle(FRushMenu::Tune);Menu.Cycle(FRushMenu::Drive);Menu.Cycle(FRushMenu::Bottle);}
        if(TestFrame==65){Menu.InGarage=false;ResetCar(Track.Practice());Car.speed=78.;}
        if(TestFrame==102){ResetCar(Track.Practice());Car.reverse=true;Car.speed=5.;}
        if(TestFrame==153){
            ResetCar(Track.Practice());
            ReviewGhost();
        }
        if(TestFrame==200){ResetCar();ShowHelp=true;}
        if(TestFrame>=65&&TestFrame<102){Gas=true;Boost=TestFrame==66;}
        if(TestFrame>=102&&TestFrame<153)Brake=true;
        if(TestFrame>=153&&TestFrame<200)Gas=true;
        if(TestFrame==222){ResetCar(Track.Practice());Car.speed=290./3.6;}
        if(TestFrame>=222)Gas=true;
        if(TestFrame==405){ResetCar(Track.Practice());Car.large=true;Car.speed=80.;}
        if(TestFrame>=405&&TestFrame<=465)Boost=true;
        if(TestFrame==492){
            Car.large=false;
            ChangeCourse(2);
            ResetCar(1096.);
            Car.speed=41.;Car.fuel=.55;Side=2.;
        }
        if(TestFrame>=492){
            const int I=TestFrame-492;
            Shift=I<95;
            if(Shift)Turn=I%10<3?-1:0;
            else{
                const double Error=Car.speed*.33*Track.Curve(S+.33*Car.speed)-std::atan2(Side,std::max(15.,Car.speed*.55))
                    -(Car.heading-Track.Heading(S))-.19*Car.spin;
                Turn=std::abs(Error)<.007?0:Error>0?1:-1;
                Boost=Car.fuel>=1.&&S>1265;
            }
            if(TestFrame%30==0)UE_LOG(LogTemp,Display,TEXT("Review bend %d s=%.2f slip=%.1f fuel=%.3f nitro=%.2f hit=%.2f"),
                TestFrame,S,FMath::RadiansToDegrees(Car.slip),Car.fuel,Car.nitro,Hit);
        }
    }else if(TestMode==5){
        // Dedicated visual replay. Use the same chase camera, physics and
        // starting speed as the Shenyang practice shortcut.
        ++TestFrame;
        if(TestFrame>EnvironmentFreeze()&&ReviewEnvironment(*this,TestFrame))return;
        if(FParse::Param(FCommandLine::Get(),TEXT("ZJDiagnostic"))&&TestFrame>=204){
            ReviewPass(GetWorld(),TestFrame);
            return;
        }
        const int32 Freeze=ShadowFrame(bZhongjieReady);
        if(Freeze&&TestFrame>Freeze){
            ShadowAudit(*this,TestFrame-Freeze-1);
            return;
        }
        ReviewTiming(TestFrame);
        Menu.Open=TestFrame>=49&&TestFrame<61;
        if(TestFrame==61)ResetCar(Track.Practice());
        Gas=TestFrame>=61;
        Brake=Shift=Boost=false;
        Turn=0.;
    }else if(TestMode&&TestMode!=3&&TestMode!=4){
        ++TestFrame;
        if(TestFrame==55)ResetCar(3800);
        if(TestFrame==169){ResetCar(4460);Car.speed=53;}
        Gas=TestFrame>=55;Boost=TestFrame>=100&&TestFrame<111;
        if(TestFrame>=190&&TestFrame<=216){Turn=-1;Shift=true;}
        if(TestFrame>=217&&TestFrame<=235)Turn=1;
        if(TestFrame>=236&&TestFrame<=242)Gas=false;
        if(TestFrame==258)ShowHelp=true;
        if(TestFrame==295){ShowHelp=false;Paused=true;}
        if(TestFrame==332){ResetCar(Track.Length()-18);Car.speed=66;}
    }
    if(!Paused&&!ShowHelp&&!Done){
        if(Ready&&(TestMode?(Gas||Brake):PC->Driving.StartRequested()))Ready=false;
        if(!Ready){
            constexpr double Step=FRaceSession::Step;
            const int PreviousDrops=Race.Truncated;
            if(TestMode){
                // Scripted visual fixtures use a synthetic 60 Hz clock.
                if(Race.Last<0)Race.Last=0;
                Race.Frame(Race.Last+1./60.);
                PC->Driving.Sync();
                if((PC->WasInputKeyJustReleased(EKeys::W)&&!Key(EKeys::Up)) ||
                   (PC->WasInputKeyJustReleased(EKeys::Up)&&!Key(EKeys::W)))Car.ReleaseThrottle();
            }else {
                const bool Timing=OnStrip()?Sprint.Time>0&&!Sprint.Complete():Race.Elapsed>0;
                Race.Frame(FPlatformTime::ToSeconds64(FPlatformTime::Cycles64()),Timing);
            }
            if(Race.Truncated!=PreviousDrops){
                if(OnStrip())Sprint.Interrupt();
                UE_LOG(LogTemp,Warning,TEXT("RUSH clock | slow=%d clipped=%d lost=%.2fms worst=%.2fms S=%.1f"),
                    Race.SlowFrames,Race.Truncated,Race.Lost*1000,Race.Worst*1000,S);
            }
            double Boundary;
            while(!Done&&Race.Next(Boundary)){
                if(!TestMode){
                    const auto Input=PC->Driving.Read(Boundary);
                    Turn=Input.Turn;Gas=Input.Gas;Brake=Input.Brake;Shift=Input.Shift;Boost=Input.Boost;Hand=Input.Hand;
                    if(Input.Lift)Car.ReleaseThrottle();
                }
                const double Original=Car.speed,PreviousS=S;
                const double Reached=AdvanceRushCar(Track,Car,S,Side,Hit,Step,Turn,Gas,Brake,Shift,Boost,Hand);
                if(OnStrip())Sprint.Tick(Step,PreviousS,S,Side,Original,Car.speed,Car.nitro>0||Car.mini>0);
                DistanceDriven+=Car.speed*Step;
                if(Brake&&!Car.reverse&&Original>0){
                    if(!MeasuringBrake)BrakeDistance=0;
                    MeasuringBrake=true;
                    BrakeDistance+=Car.speed*Step;
                }else MeasuringBrake=false;
                if(Car.nitro>0||Car.mini>0)Assisted=true;
                const bool Finished=!Track.IsTraining()&&S>=Track.Length();
                const double Before=Race.Elapsed;
                Race.Tick(Gas||Brake||Car.speed>0,Finished?FRaceSession::Crossing(PreviousS,Reached,Track.Length()):1.);
                MaxKmh=FMath::Max(MaxKmh,Car.speed*3.6);
                if(!OnStrip())for(int j=0;j<3;j++){
                    double Target=(j==0?100.:j==1?200.:290.)/3.6;
                    if(Split[j]==0&&Original<Target&&Car.speed>=Target-.00001){
                        const double At=Before+Step*FRaceSession::Crossing(Original,Car.speed,Target);
                        if(At<=Race.Elapsed)Split[j]=At;
                    }
                }
                if(Finished){S=Track.Length();Done=true;}
                UpdateTrial();
                if(Finished){
                    UE_LOG(LogTemp,Display,TEXT("RUSH finish | %.4fs eligible=%d slow=%d clipped=%d lost=%.2fms worst=%.2fms"),
                        Race.Elapsed,int(Race.CanRecord(Done)&&!TestMode),Race.SlowFrames,Race.Truncated,Race.Lost*1000,Race.Worst*1000);
                }
            }
        }
        Animate(TestMode?1.f/60:Dt);
    }
    if(Paused||ShowHelp||Done||Ready){
        Race.Suspend();
        PC->Driving.Sync();
    }
    const float V=(Muted||Paused||Done||ShowHelp)?.0001f:1.f;
    const float Pace=FMath::Clamp(float(Car.speed/90.),0.f,1.15f);
    const float Level[]={float((Ready?.048:Gas?.185:.092)*(Car.nitro>0?1.21:1.)),.34f*Pace*Pace,float(.25*FMath::Min(1.,FMath::Abs(Car.slip)*2.))};
    const float Pitch[]={float(.375+Car.rpm*.00014+(Gas?.042:0)),.57f+.69f*Pace,.88f+.4f*Pace};
    for(int i=0;i<3;i++){
        Sounds[i]->SetVolumeMultiplier(FMath::Max(.0001f,V*Level[i]));
        Sounds[i]->SetPitchMultiplier(Pitch[i]);
        if(!TestMode&&!Sounds[i]->IsPlaying()&&V*Level[i]>.001f)Sounds[i]->Play();
    }
    if(TestMode)CaptureTest();
}
void ARushMode::Animate(float Dt){
    auto Smooth=[&](double A,double B,double K){return FMath::Lerp(A,B,1.-FMath::Exp(-K*Dt));};
    const auto Origin=Track.At(S,Side);
    const double Incline=Track.Grade(S)/(1.-Track.Curve(S)*Side);
    const double RelYaw=Car.yaw-Track.Heading(S);
    Vehicle->SetActorLocationAndRotation(Origin,FRotator(FMath::RadiansToDegrees(FMath::Atan(Incline*FMath::Cos(RelYaw))),
        FMath::RadiansToDegrees(Car.yaw),FMath::RadiansToDegrees(FMath::Atan(Incline*FMath::Sin(RelYaw)))));
    Illuminate();
    Body->SetRelativeRotation(FRotator(FMath::RadiansToDegrees(Car.pitch),0,-FMath::RadiansToDegrees(Car.roll)));
    Body->SetRelativeLocation(FVector(-Car.pitch*29,-Car.roll*34,Car.heave*100.));
    for(int j=0;j<4;++j){
        const double R=j<2?36.34:37.17;
        const double Offset=(j<2?79.06:81.84)*(j%2?1:-1);
        Wheel[j]->SetRelativeLocation(FVector(j<2?143.:-143.,Offset,R-.3));
        Wheel[j]->SetRelativeRotation(FRotator(-FMath::RadiansToDegrees(FMath::Fmod(Car.travel*100./R,2.*UE_DOUBLE_PI)),j<2?Car.FrontWheelDegrees():0.,0.));
    }
    if(Lamps)Lamps->SetScalarParameterValue(TEXT("Glow"),bZhongjieReady?(Car.braking?4.2f:.14f+.7f*Environment->Lamps):(Car.braking?10.f:1.55f));
    const double F=FMath::Clamp(Car.speed/83.,0.,1.17);
    const double Fast=F*F*(2.22-1.22*F);
    const double Axis=Track.Heading(S);
    BoostMix=Smooth(BoostMix,Car.nitro>0?1.:Car.mini>0?.4:0.,6.);
    const auto Chase=FChaseLens::Evaluate(Car,Axis,BoostMix,Far,Track.IsTraining());
    const double AimAngle=Chase.angle;
    CameraAngle+=Smooth(0.,FMath::UnwindRadians(AimAngle-CameraAngle),8.4);
    CamOffset=Smooth(CamOffset,FMath::Clamp(Car.spin*Car.speed/44.,-1.,1.),5.);
    const double Reach=Chase.distance;
    const double Height=(Far?374.:232.)-Fast*(Far?19.:46.)+Car.heave*48.-Car.pitch*110.;
    const FVector Forward(FMath::Cos(CameraAngle),FMath::Sin(CameraAngle),0.);
    const FVector Right(-Forward.Y,Forward.X,0.);
    const double Along=FMath::Cos(CameraAngle-Axis);
    FVector Eye=Origin-Reach*Forward+Right*(CamOffset*26.)+FVector(0,0,Height+Hit*11.*FMath::Sin(97.*UiTime)-Reach*Incline*Along);
    FVector Target=Origin+Forward*702.+Right*(CamOffset*44.)+FVector(0,0,42.-Fast*7.+702.*Along*Track.Grade(S+10.*Along));
    double Lens=Chase.fov;
    if(Ready){
        double A=.73+.045*FMath::Sin(UiTime*.25);
        FVector Dir(FMath::Cos(A),FMath::Sin(A),0.),R(-Dir.Y,Dir.X,0.);
        Eye=Origin-Dir*796.+FVector(0,0,149.+5.*FMath::Sin(UiTime*.35)-Incline*796.*Dir.X);
        Target=Origin-R*72.+FVector(0,0,96.);
        Lens=61.;
    }
    FRotator Aim=(Target-Eye).Rotation();
    Aim.Roll=Ready?0.:.55*CamOffset+.85*Car.slip;
    View->SetActorLocationAndRotation(Eye,Aim);
    View->GetCameraComponent()->SetFieldOfView(float(Lens));
    View->GetCameraComponent()->PostProcessSettings.MotionBlurAmount=float(Chase.blur);
    if(Edges)Edges->SetScalarParameterValue(TEXT("Strength"),Ready?0.f:float(Chase.periphery));
    DrawGhost();
    if(Horizon)Horizon->SetWorldLocation(Eye);
    MarkTyres();
    WheelMist(Dt);
}
void ARushMode::WheelMist(float Dt){
    bool Sliding=Car.drift&&FMath::Abs(Car.slip)>.08&&Car.speed>7.;
    Heat=Sliding?1.:FMath::Max(0.,Heat-Dt*.69);
    if(!Sliding&&Heat<=0&&Clouds.IsEmpty())return;
    if(Heat>0&&Race.Elapsed-MistTime>.015&&Car.speed>5.){
        MistTime=Race.Elapsed;
        for(int32 Sign:{-1,1}){
            double Seed=FMath::Sin(Race.Elapsed*124.24+Sign*34.3);
            FVector Pt=Vehicle->GetActorTransform().TransformPosition(FVector(-155,Sign*83.,24.));
            FVector Vel=FVector(FMath::Cos(Car.heading),FMath::Sin(Car.heading),0.)*Car.speed*(29.+Seed*6.)+Vehicle->GetActorRightVector()*Sign*61.;
            Clouds.Add({Pt,Vel,Race.Elapsed,Seed,Heat*Heat});
        }
    }
    while(Clouds.Num()&&Race.Elapsed-Clouds[0].Time>1.15)Clouds.RemoveAt(0,1,EAllowShrinking::No);
    if(Clouds.IsEmpty()){Mist->ClearAllMeshSections();return;}
    TArray<FVector> P;TArray<int32>I;TArray<FColor>Colors;
    const FVector R=View->GetActorRightVector(),Up=View->GetActorUpVector();
    for(const FCloud& Q:Clouds){
        const double T=Race.Elapsed-Q.Time;
        const double Radius=48.+11.*Q.Seed+182.*FMath::Sqrt(T);
        const FVector Center=Q.Origin+Q.Velocity*((1.-FMath::Exp(-4.*T))*.25)+FVector(0,0,T*46.);
        const int32 First=P.Num(),N=16;
        for(int i=0;i<3;i++)for(int j=0;j<N;j++){
            const double A=2*UE_DOUBLE_PI*j/N;
            const double Z=i==0?0.:i==1?.53:1.;
            const double Size=Radius*Z*(1.+.18*FMath::Sin(3.*A+Q.Seed*11.+T*3.));
            const FVector V=Center+Size*(R*FMath::Cos(A)*1.24+Up*FMath::Sin(A));
            P.Add(V);
            const double Alpha=FMath::Clamp(V.Z/23.,0.,1.)*Q.Strength*FMath::Square(1.-T/1.15);
            Colors.Emplace(255,255,255,uint8(Alpha*(i==0?136:i==1?59:0)));
            int32 L=First+i*N+j,M=First+i*N+(j+1)%N;
            if(i>0)I.Append({L,M,M-N,L,M-N,L-N});
        }
    }
    Mist->CreateMeshSection(0,P,I,{},{},Colors,{},false);
}
void ARushMode::MarkTyres(){
    bool Sliding=Car.drift&&FMath::Abs(Car.slip)>.078&&Car.speed>6.;
    if(!Sliding&&!WasSliding&&Trails.IsEmpty())return;
    if(Sliding&&Race.Elapsed-TrailTime>=.012){
        FTrailPair Mark;
        for(int i=0;i<2;i++)Mark.Point[i]=Vehicle->GetActorTransform().TransformPosition(FVector(-143,i?81.84:-81.84,1.9));
        Mark.Time=Race.Elapsed;Mark.Join=WasSliding&&Race.Elapsed-TrailTime<.15;
        Trails.Add(Mark);TrailTime=Race.Elapsed;WasSliding=true;
    }
    if(!Sliding)WasSliding=false;
    while(Trails.Num()&&(Race.Elapsed-Trails[0].Time>14.||Trails.Num()>640))Trails.RemoveAt(0,1,EAllowShrinking::No);
    if(Trails.Num()<2){Rubber->ClearAllMeshSections();return;}
    TArray<FVector>P;TArray<FColor>C;TArray<int32>I;
    for(int j=0;j<Trails.Num();j++){
        const FTrailPair& M=Trails[j];
        float Alpha=float(FMath::Clamp((14.-Race.Elapsed+M.Time)/4.,0.,1.));
        for(int i=0;i<2;i++){
            FVector D=M.Point[i]-Trails[FMath::Max(j-1,0)].Point[i];
            const FVector Sideways=FVector(-D.Y,D.X,0).GetSafeNormal()*14.;
            int K=P.Num();
            P.Add(M.Point[i]+Sideways);P.Add(M.Point[i]-Sideways);
            C.Emplace(255,255,255,uint8(Alpha*208));C.Add(FColor(255,255,255,uint8(Alpha*208)));
            if(j&&M.Join)I.Append({K-4,K-3,K,K,K-3,K+1});
        }
    }
    Rubber->CreateMeshSection(0,P,I,{},{},C,{},false);
}
void ARushMode::CaptureTest(){
    if(TestMode==6){
        const FString Dir=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),RushVersion::Release(),TEXT("screenshots"));
        for(int Frame:{31,46,61,92,149,181,216,453,480,557,601,805})if(TestFrame==Frame){
            IFileManager::Get().MakeDirectory(*Dir,true);
            const FString File=FPaths::ConvertRelativePathToFull(Dir/FString::Printf(TEXT("review-%03d.png"),Frame));
            if(!IFileManager::Get().FileExists(*File))FScreenshotRequest::RequestScreenshot(File,false,false);
        }
        const bool BendClip=TestFrame>=510&&TestFrame<=855;
        if((BendClip||(TestFrame>=240&&TestFrame<405))&&TestFrame%3==0){
            const FString Frames=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),RushVersion::Release(),TEXT("videos/frames"));
            IFileManager::Get().MakeDirectory(*Frames,true);
            const FString File=FPaths::ConvertRelativePathToFull(Frames/FString::Printf(TEXT("%s-%03d.png"),BendClip?TEXT("bend"):TEXT("speed"),TestFrame));
            if(!IFileManager::Get().FileExists(*File))FScreenshotRequest::RequestScreenshot(File,false,false);
            if(!BendClip)UE_LOG(LogTemp,Display,TEXT("Review speed %d %.5f"),TestFrame,Car.speed*3.6);
        }
        if(TestFrame>856)FPlatformMisc::RequestExit(false);
        return;
    }
    if(TestMode==5){
        if(ReviewEnvironment(*this,TestFrame))return;
        if(ShadowFrame(bZhongjieReady))return;
        if(FParse::Param(FCommandLine::Get(),TEXT("ZJDiagnostic")))return;
        if(FParse::Param(FCommandLine::Get(),TEXT("ZJAngles"))){
            ReviewAngles(Track,View,TestFrame);
            return;
        }
        if(FParse::Param(FCommandLine::Get(),TEXT("ZJTiming"))){
            if(TestFrame>=515)FPlatformMisc::RequestExit(false);
            return;
        }
        const TCHAR* Shot=nullptr;
        if(TestFrame==48)Shot=TEXT("menu");
        else if(TestFrame==60)Shot=TEXT("settings");
        else if(TestFrame>=61){
            static constexpr double Stations[]={4200,4240,4280,4345,4400,4460,4520};
            if(NextShot<UE_ARRAY_COUNT(Stations)&&S>=Stations[NextShot]){
                Shot=TEXT("drive");
                ++NextShot;
            }
        }
        const bool Dense=FParse::Param(FCommandLine::Get(),TEXT("ZJDense"));
        if(Dense&&TestFrame>=155&&TestFrame%4==0)Shot=TEXT("drive");
        if(Shot){
            const FString Name=FString::Printf(TEXT("%03d-%s-%04dm.png"),TestFrame,Shot,int32(FMath::RoundToInt(S)));
            const FString Dir=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),ReviewFolder(),
                Dense?TEXT("videos/frames"):TEXT("screenshots"),bZhongjieReady?TEXT("extreme"):TEXT("original"),
                bZhongjieReady&&Zhongjie::Day()?TEXT("day"):TEXT("night"));
            IFileManager::Get().MakeDirectory(*Dir,true);
            FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(Dir/Name),false,false);
            UE_LOG(LogTemp,Display,TEXT("RUSH visual %s at %.2fm %.2fkm/h"),*Name,S,Car.speed*3.6);
        }
        if(S>(Dense?4563.:4540.)||TestFrame>720)FPlatformMisc::RequestExit(false);
        return;
    }
    static constexpr int Regular[]={47,93,157,211,280,310,375,428,435,446,489};
    static constexpr int Visual[]={47,93,113,126,148,190,238,263,289,332,371,429,480,524,595,630,677,709,744,774,804,847,885,916,948,996,1030,1070,1108,1170,1235,1254,1391,1410,1561,1706};
    for(int32 Frame:(TestMode==4?MakeArrayView(Visual):MakeArrayView(Regular))){
        if(Frame!=TestFrame)continue;
        const FString File=FPaths::Combine(FPaths::ProjectSavedDir(),FString::Printf(TEXT("run%d-%d.png"),TestMode,TestFrame));
        FScreenshotRequest::RequestScreenshot(File,false,false);
        UE_LOG(LogTemp,Display,TEXT("RUSH snapshot %s: s %.2f, km/h %.2f, N2O %.3f fuel %.3f"),*File,S,Car.speed*3.6,Car.nitro,Car.fuel);
    }
    if(TestFrame>(TestMode==4?1730:TestMode==3?526:410))FPlatformMisc::RequestExit(false);
}
