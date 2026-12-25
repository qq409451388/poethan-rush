// RushCheck=5 only. Freeze after the requested frame. Every variant restores
// the original light/mesh state before masking one contribution.
static int32 ShadowFrame(bool Ready)
{
    static const int32 Frame=[](){
        int32 N=0;
        FParse::Value(FCommandLine::Get(),TEXT("ZJShadow="),N);
        return N==203||N==249||N==437?N:0;
    }();
    return Ready&&Frame&&!Zhongjie::Day()?Frame:0;
}

static void ShadowAudit(ARushMode& Mode,int32 Step)
{
    static constexpr const TCHAR* Views[]={TEXT("lit"),TEXT("patches"),TEXT("carShadow"),
        TEXT("streetShadow"),TEXT("sunShadow"),TEXT("specular"),TEXT("screenContact"),
        TEXT("beams"),TEXT("indirect"),TEXT("ao"),TEXT("direct"),TEXT("matteRoad"),TEXT("restore")};
    constexpr int Hold=22;
    const int I=Step/Hold;
    if(I>=UE_ARRAY_COUNT(Views)){FPlatformMisc::RequestExit(false);return;}
    if(Step%Hold==0){
        UE_LOG(LogTemp,Display,TEXT("ZJ isolate %s at %.2fm %.2fkm/h Eye %s FOV %.3f contact=%d tyres=%d"),
            Views[I],Mode.S,Mode.Car.speed*3.6,*Mode.View->GetActorLocation().ToString(),
            Mode.View->GetCameraComponent()->FieldOfView,int(Mode.Contact->IsVisible()),
            int(Mode.TyreContact&&Mode.TyreContact->IsVisible()));
        auto SetFlag=[&](const TCHAR* Flag,int Mask){
            if(I==Mask||I==Mask+1)
                Mode.GetWorld()->GetFirstPlayerController()->ConsoleCommand(
                    FString::Printf(TEXT("showflag.%s %d"),Flag,I==Mask?0:2),true);
        };
        if(Mode.TyreContact)Mode.TyreContact->SetVisibility(I!=1);
        Mode.Body->SetCastShadow(I!=2);
        for(auto* WheelMesh:Mode.Wheel)WheelMesh->SetCastShadow(I!=2);
        TInlineComponentArray<ULightComponent*> Lights(Mode.Scenery);
        for(auto* L:Lights){
            if(L->IsA<UDirectionalLightComponent>())L->SetCastShadows(I!=4);
            if(L->IsA<USpotLightComponent>()&&L->ComponentHasTag(TEXT("ZJRoadLamp")))
                L->SetCastShadows(I!=3);
        }
        for(auto* Beam:Mode.Beams)Beam->SetVisibility(I!=7);
        if(I==11||I==12){
            // Keep the exact road mesh and the light. Isolate its PBR response.
            TInlineComponentArray<UStaticMeshComponent*> Parts(Mode.Scenery);
            for(auto* Part:Parts)if(Part->ComponentHasTag(TEXT("ZJCarriageway"))){
                auto* Matte=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Zhongjie/MI_Rubber.MI_Rubber"));
                Part->SetMaterial(0,I==11?Matte:nullptr);
                UE_LOG(LogTemp,Display,TEXT("ZJ road control %s"),*GetNameSafe(Part->GetMaterial(0)));
            }
        }
        SetFlag(TEXT("Specular"),5);
        SetFlag(TEXT("ContactShadows"),6);
        SetFlag(TEXT("GlobalIllumination"),8);
        SetFlag(TEXT("AmbientOcclusion"),9);
        SetFlag(TEXT("DirectLighting"),10);
    }
    if(Step%Hold==Hold-2){
        const FString Dir=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),ReviewFolder(),
            TEXT("isolation"),FString::FromInt(FMath::RoundToInt(Mode.S)));
        IFileManager::Get().MakeDirectory(*Dir,true);
        const FString File=Dir/(FString(Views[I])+TEXT(".png"));
        if(!IFileManager::Get().FileExists(*File))
            FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(File),false,false);
    }
}
