#include "RushMenu.h"
#include "RushDrive.h"
#include "Zhongjie.h"
#include "GameFramework/PlayerController.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/KismetSystemLibrary.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"

namespace
{
FString PrefPath(){return FPaths::ProjectSavedDir()/TEXT("RushQuality.txt");}
void SetQuality(int32 Tier)
{
    const int32 I=Tier-FRushMenu::Balanced;
    auto Set=[I](const TCHAR* Name,int32 Low,int32 Normal,int32 High,int32 Ultra){
        const int32 Values[]={Low,Normal,High,Ultra};
        if(auto* Var=IConsoleManager::Get().FindConsoleVariable(Name))
            Var->Set(Values[I],ECVF_SetByCode);
    };
    Set(TEXT("r.ScreenPercentage"),85,120,135,120);
    Set(TEXT("r.SSR.Quality"),2,4,4,4);
    Set(TEXT("r.SSGI.Quality"),2,3,4,4);
    Set(TEXT("r.Shadow.MaxResolution"),2048,4096,4096,4096);
    Set(TEXT("r.VolumetricFog.GridPixelSize"),16,8,6,8);
}
}
const TCHAR* FRushMenu::Title(int32 Tier)
{
    static const TCHAR* Names[]={TEXT("流畅"),TEXT("标准"),TEXT("高画质"),TEXT("极致")};
    return Names[Tier-Balanced];
}
void FRushMenu::Load()
{
    FString Value;
    if(FFileHelper::LoadFileToString(Value,*PrefPath())){
        int32 Tier;
        if(LexTryParseString(Tier,*Value)&&Tier>=0&&Tier<=Extreme-Balanced)Saved=Balanced+Tier;
    }else if(Zhongjie::Profile())Saved=Extreme;
    Active=Zhongjie::Profile()?Extreme:(Saved==Extreme?Standard:Saved);
    if(Active!=Standard)SetQuality(Active);
    Pending=Saved;
}
void FRushMenu::Save()
{
    WriteError=!FFileHelper::SaveStringToFile(FString::FromInt(Pending-Balanced),*PrefPath(),
        FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
    if(WriteError)return;
    Saved=Pending;
    if((Active==Extreme)==(Saved==Extreme)){
        Active=Saved;
        SetQuality(Active);
        Open=false;
    }
}

static FString SetupFile(){return FPaths::ProjectSavedDir()/TEXT("RushTuning.txt");}

void FRushMenu::LoadTuning(FVehicleConfig& Vehicle,bool& Show)
{
    FString Value;
    int32 K=0;
    if(FFileHelper::LoadFileToString(Value,*SetupFile())&&LexTryParseString(K,*Value)&&K>=0&&K<1440){
        Vehicle=FVehicleConfig::Decode(K/2);
        Show=(K%2)!=0;
    }
}

bool FRushMenu::SaveTuning()
{
    WriteError=!FFileHelper::SaveStringToFile(FString::FromInt(Draft.Key()*2+int(DraftGhost)),*SetupFile());
    return !WriteError;
}

void FRushMenu::Cycle(int32 Action)
{
    switch(Action){
        case Tune:Draft.tune=(Draft.tune+1)%5;break;
        case Drive:Draft.drive=(Draft.drive+1)%4;break;
        case Aid:Draft.aid=(Draft.aid+1)%3;break;
        case Spring:Draft.suspension=(Draft.suspension+1)%3;break;
        case Bottle:Draft.large=!Draft.large;break;
        case Abs:Draft.absOn=!Draft.absOn;break;
        case Ghost:DraftGhost=!DraftGhost;break;
    }
}

void ARushMode::MenuInput(APlayerController* PC)
{
    using UI=FRushMenu;
    const bool Visible=Ready||ShowHelp||Done||Paused||Menu.Open;
    if(PC->bShowMouseCursor!=Visible){
        PC->bShowMouseCursor=Visible;
        if(Visible)
            PC->SetInputMode(FInputModeGameAndUI().SetHideCursorDuringCapture(false)
                 .SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock));
        else PC->SetInputMode(FInputModeGameOnly());
    }
    Menu.Hover=UI::None;
    if(!Visible)return;
    float X,Y;
    int32 W,H;
    PC->GetViewportSize(W,H);
    if(W<=0||H<=0||!PC->GetMousePosition(X,Y))return;
    const float Scale=FMath::Min(W/1920.f,H/1080.f);
    auto Check=[&](int32 Action){
        if(UI::Bounds(Action,W/Scale,H/Scale).IsInside(FVector2D(X/Scale,Y/Scale)))Menu.Hover=Action;
    };
    if(Menu.InGarage){
        for(int I=UI::Tune;I<=UI::Ghost;++I)Check(I);
        Check(UI::Back);Check(UI::Apply);
    }else if(Menu.Open){
        for(int I=UI::Back;I<=UI::Apply;++I)Check(I);
    }else if(ShowHelp)Check(UI::Back);
    else if(Done||Paused){Check(UI::Resume);Check(UI::Reset);Check(UI::SheetQuit);}
    else {
        for(int I=0;I<RushCourses::SelectableCount;++I)Check(I);
        for(int I=UI::Start;I<=UI::Quit;++I)Check(I);
        Check(UI::Practice);Check(UI::Garage);
    }
    const int32 Action=Menu.Hover;
    if(Action==UI::None||!PC->WasInputKeyJustPressed(EKeys::LeftMouseButton))return;
    if(Menu.InGarage){
        if(Action==UI::Back)Menu.InGarage=false;
        else if(Action==UI::Apply){
            if(Menu.SaveTuning()){
                static_cast<FVehicleConfig&>(Car)=Menu.Draft;
                ShowGhost=Menu.DraftGhost;
                Menu.InGarage=false;
                ResetCar();
            }
        }else Menu.Cycle(Action);
        return;
    }
    if(Action<UI::Start){
        const int32 Id=RushCourses::IdAtRow(Action);
        if(Id>=0)ChangeCourse(Id,Id==FRushTrack::Training?0:-1);
    }
    else if(Action>=UI::Balanced&&Action<=UI::Extreme)Menu.Pending=Action;
    else switch(Action){
        case UI::Garage:Menu.Draft=Car;Menu.DraftGhost=ShowGhost;Menu.WriteError=false;Menu.InGarage=true;break;
        case UI::Start:Ready=false;break;
        case UI::Help:ShowHelp=true;break;
        case UI::Settings:Menu.Open=true;Menu.Pending=Menu.Saved;Menu.WriteError=false;break;
        case UI::Back:Menu.Open=ShowHelp=false;break;
        case UI::Apply:Menu.Save();break;
        case UI::Resume:if(Done)ResetCar();else Paused=false;break;
        case UI::Reset:ResetCar();break;
        case UI::Practice:
            if(Track.IsTraining())ResetCar(0,RushGround::Sprint);
            else ResetCar(Track.Practice());
            break;
        case UI::Quit:case UI::SheetQuit:
            UKismetSystemLibrary::QuitGame(this,PC,EQuitPreference::Quit,false);break;
    }
}
