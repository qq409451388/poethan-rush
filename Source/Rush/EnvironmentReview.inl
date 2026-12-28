static int EnvironmentFreeze()
{
    static const int32 Frame=FParse::Param(FCommandLine::Get(),TEXT("RushCycle"))?203:265;
    return Frame;
}

// RushCheck=5 only. Preserve chase frames before freezing the replay.
// The camera, exposure bounds and sky below are read back from live components.
static bool ReviewEnvironment(ARushMode& Mode,int Frame)
{
    static FString Job;
    static const bool Active=FParse::Value(FCommandLine::Get(),TEXT("RushReview="),Job);
    if(!Active)return false;
    if(!Mode.Environment||Job.IsEmpty()||!Job.Equals(FPaths::GetCleanFilename(Job))||Job.Contains(TEXT(".."))){
        UE_LOG(LogTemp,Error,TEXT("Environment unavailable or invalid capture job"));
        FPlatformMisc::RequestExit(false);
        return true;
    }
    auto& Env=*Mode.Environment;
    const bool Cycle=FParse::Param(FCommandLine::Get(),TEXT("RushCycle"));
    auto Capture=[&](const FString& Id){
        const FString Dir=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),ReviewFolder(),
                                         Cycle?TEXT("videos"):TEXT("screenshots"),Job);
        IFileManager::Get().MakeDirectory(*Dir,true);
        const FString File=FPaths::ConvertRelativePathToFull(Dir/(Id+TEXT(".png")));
        if(IFileManager::Get().FileExists(*File)){FPlatformMisc::RequestExit(false);return;}
        const auto& PP=Env.Camera->PostProcessSettings;
        UE_LOG(LogTemp,Display,TEXT("RUSH_SHOT %s frame=%d hour=%.5f rain=%.3f snow=%.3f station=%.3f speed=%.3f eye=%s rotation=%s fov=%.3f minEV=%.4f maxEV=%.4f bias=%.4f sun=%.3f moon=%.3f lamps=%.4f look=%s bloom=%.4f vignette=%.4f saturation=%.4f contrast=%.4f reflection=%.4f"),
               *Id,Frame,Env.Hour,Env.Rain,Env.Snow,Mode.S,Mode.Car.speed,*Mode.View->GetActorLocation().ToString(),
               *Mode.View->GetActorRotation().ToString(),Env.Camera->FieldOfView,PP.AutoExposureMinBrightness,
               PP.AutoExposureMaxBrightness,PP.AutoExposureBias,Env.Sun->Intensity,Env.Moon->Intensity,Env.Lamps,
               Env.bEnhancedLook?TEXT("enhanced"):TEXT("baseline"),PP.BloomIntensity,PP.VignetteIntensity,
               PP.ColorSaturation.W,PP.ColorContrast.W,PP.LumenReflectionQuality);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    };
    if(Frame<=EnvironmentFreeze()){
        if(!Cycle&&(Frame==203||Frame==226||Frame==249||Frame==258))
            Capture(FString::Printf(TEXT("drive-%03d"),Frame));
        return true;
    }
    const int Step=Frame-EnvironmentFreeze()-1;
    if(Cycle){
        // Preserve equally spaced output samples. Integrate all intervening
        // lighting changes in finer steps when the sun crosses the horizon.
        static int Sample=0,Substep=0;
        if(Sample>240){FPlatformMisc::RequestExit(false);return true;}
        const int Phase=Sample%120;
        const int Divisor=(Sample>=47&&Sample<62)||(Sample>=178&&Sample<193)?30:
                          Phase>=40&&Phase<80?12:2;
        Env.Set((Sample+double(Substep)/Divisor)*.1,Env.Rain,Env.Snow);
        Mode.Illuminate();
        if(Mode.Lamps)Mode.Lamps->SetScalarParameterValue(TEXT("Glow"),.14f+.7f*Env.Lamps);
        if(Substep==0)Capture(FString::Printf(TEXT("cycle-%03d"),Sample));
        if(++Substep==Divisor){++Sample;Substep=0;}
        if(Sample==240&&Substep==1)Sample=241;
        return true;
    }
    struct FAngle {const TCHAR* Name;double X,Y,Z,TX,TY,TZ;};
    constexpr FAngle Views[]={
        {TEXT("mingyuan-close"),4261,-6,2.15,4261,-15,2.7},
        {TEXT("mingyuan-mid"),4253,7,2.25,4262,-15,7},
        {TEXT("fushun-close"),4274,-8,1.7,4283,-16,3.3},
        {TEXT("fushun-mid"),4275,7,2.1,4283,-16,4.8},
        {TEXT("shengjing-close"),4298,-8,2,4312,-18,4.6},
        {TEXT("shengjing-mid"),4303,9,2.5,4312,-18,7.2}};
    const int I=Step/36;
    if(I>=UE_ARRAY_COUNT(Views)){FPlatformMisc::RequestExit(false);return true;}
    const auto& V=Views[I];
    const FVector Eye=Mode.Track.At(V.X,V.Y)+FVector(0,0,V.Z*100);
    const FVector Target=Mode.Track.At(V.TX,V.TY)+FVector(0,0,V.TZ*100);
    Mode.View->SetActorLocationAndRotation(Eye,(Target-Eye).Rotation());
    Env.Camera->SetFieldOfView(78);
    Env.Position(Mode.Track,V.X);
    if(Step%36==34)Capture(V.Name);
    return true;
}
