// Only called by RushCheck=5. Freeze the replay after the 4240 m reference
// frame so switching render passes never changes camera, car or light positions.
static void ReviewPass(UWorld* World,int32 Frame)
{
    const int32 Step=Frame-204;
    static constexpr const TCHAR* Views[]={TEXT("Lit"),TEXT("BaseColor"),TEXT("WorldNormal"),
        TEXT("Roughness"),TEXT("Metallic"),TEXT("MaterialAO"),TEXT("PreTonemapHDRColor"),
        TEXT("Diffuse"),TEXT("Indirect"),TEXT("NoSky"),TEXT("NoGI"),TEXT("Direct")};
    constexpr int32 Hold=18;
    const int32 I=Step/Hold;
    if(I>=UE_ARRAY_COUNT(Views)){FPlatformMisc::RequestExit(false);return;}
    auto Cmd=[&](const FString& C){World->GetFirstPlayerController()->ConsoleCommand(C,true);};
    if(Step==0){
        Cmd(TEXT("r.ProfileGPU.ShowUI 0"));
        Cmd(TEXT("ProfileGPU"));
        Cmd(TEXT("ListStreamingTextures"));
    }
    if(Step%Hold==0){
        if(I==1)Cmd(TEXT("viewmode visualizebuffer"));
        if(I>=1&&I<=6)Cmd(FString(TEXT("r.BufferVisualizationTarget "))+Views[I]);
        if(I==7){Cmd(TEXT("viewmode lit"));Cmd(TEXT("showflag.Specular 0"));}
        if(I==8){Cmd(TEXT("showflag.Specular 2"));Cmd(TEXT("showflag.DirectLighting 0"));}
        if(I==9){Cmd(TEXT("showflag.DirectLighting 2"));Cmd(TEXT("showflag.SkyLighting 0"));}
        if(I==10){Cmd(TEXT("showflag.SkyLighting 2"));Cmd(TEXT("showflag.GlobalIllumination 0"));}
        if(I==11)Cmd(TEXT("showflag.SkyLighting 0"));
    }
    if(Step%Hold==Hold-2){
        const FString Dir=FPaths::Combine(FPaths::ProjectDir(),TEXT("outputs"),RushVersion::Release(),
            TEXT("diagnostics"),Zhongjie::Day()?TEXT("day"):TEXT("night"));
        IFileManager::Get().MakeDirectory(*Dir,true);
        FScreenshotRequest::RequestScreenshot(FPaths::ConvertRelativePathToFull(Dir/(FString(Views[I])+TEXT(".png"))),false,false);
    }
}

static void ReviewTiming(int32 Frame)
{
    FTextureMemoryStats Stats;
    RHIGetTextureMemoryStats(Stats);
    static double Previous=FPlatformTime::Seconds();
    const double Now=FPlatformTime::Seconds();
    UE_LOG(LogTemp,Display,TEXT("ZJ_STATS %d wall=%.2f game=%.2f render=%.2f gpu=%.2f rssMB=%lld textureMB=%lld poolMB=%lld"),
        Frame,1000.*(Now-Previous),FPlatformTime::ToMilliseconds(GGameThreadTime),
        FPlatformTime::ToMilliseconds(GRenderThreadTime),FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()),
        (long long)(FPlatformMemory::GetStats().UsedPhysical>>20),(long long)(Stats.StreamingMemorySize>>20),
        (long long)(Stats.TexturePoolSize>>20));
    Previous=Now;
}
