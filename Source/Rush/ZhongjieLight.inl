// Called after course selection. Use one camera response for the entire
// run, including approaches, so there is no exposure switch at a boundary.
static void NorthLight(AActor* WorldRoot,FPostProcessSettings& PP,UDirectionalLightComponent* Sun,
                       UExponentialHeightFogComponent* Fog,USkyLightComponent* Sky,bool Day)
{
    PP.bOverride_AutoExposureMinBrightness=PP.bOverride_AutoExposureMaxBrightness=true;
    PP.AutoExposureMethod=AEM_Histogram;
    PP.AutoExposureMinBrightness=Day?9.f:-.65f;
    PP.AutoExposureMaxBrightness=Day?15.f:4.f;
    PP.AutoExposureBias=0.f;
    PP.BloomIntensity=.18f;
    PP.VignetteIntensity=.13f;
    PP.LensFlareIntensity=0;
    PP.ColorContrast=PP.ColorSaturation=FVector4(1,1,1,1);
    PP.MotionBlurMax=.64f;
    PP.AmbientOcclusionIntensity=.66f;
    PP.bOverride_LumenSceneLightingQuality=true;
    PP.LumenSceneLightingQuality=2;
    PP.bOverride_LumenFinalGatherQuality=true;
    PP.LumenFinalGatherQuality=2;
    PP.bOverride_LumenReflectionQuality=true;
    PP.LumenReflectionQuality=2;
    PP.bOverride_LumenFrontLayerTranslucencyReflections=true;
    PP.LumenFrontLayerTranslucencyReflections=true;
    Sun->SetRelativeRotation(Day?FRotator(-39.,-66.,0.):FRotator(-28.,112.,0.));
    Sun->SetLightColor(Day?FLinearColor(1.f,.932f,.85f):FLinearColor(.65f,.767f,1.f));
    Sun->SetIntensity(Day?40200.f:.26f);
    Sun->SetLightSourceAngle(Day?1.26f:.535f);
    // Use one traced directional source on shader-capable hardware. Shop
    // fixtures retain VSM. This avoids marking the entire city in each clipmap.
    if(IsRayTracingEnabled()&&GRHISupportsRayTracingShaders)
        Sun->SetCastRaytracedShadows(ECastRayTracedShadow::Enabled);
    Sun->SetAtmosphereSunLight(true);
    Sun->ContactShadowLength=.065f;
    Sun->MarkRenderStateDirty();
    Part<USkyAtmosphereComponent>(WorldRoot)->RegisterComponent();
    if(auto* CloudMat=LoadObject<UMaterialInterface>(nullptr,
        TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")))
    {
        auto* Cloud=Part<UVolumetricCloudComponent>(WorldRoot);
        Cloud->SetMaterial(CloudMat);
        Cloud->RegisterComponent();
    }
    Fog->SetFogDensity(Day?.008f:.014f);
    Fog->SetFogInscatteringColor(FLinearColor::Black);
    Fog->SetVolumetricFogDistance(30000);
    Sky->SetCastShadows(true);
    Sky->SetLightColor(FLinearColor::White);
    if(auto* Cube=LoadObject<UTextureCube>(nullptr,Day?
        TEXT("/Game/Zhongjie/urban_street_04_hdri.urban_street_04_hdri"):
        TEXT("/Game/Zhongjie/rogland_moonlit_night_hdri.rogland_moonlit_night_hdri")))
    {
        Sky->SourceType=SLS_SpecifiedCubemap;
        Sky->SetCubemap(Cube);
        Sky->SetIntensity(Day?9720.f:1.32f);
    }
    else Sky->SetIntensity(1.f);
    UE_LOG(LogTemp,Display,TEXT("RUSH Extreme | Zhongjie %s | Ray tracing %d | RHI %s"),
        Day?TEXT("day"):TEXT("night"),int(IsRayTracingEnabled()),GDynamicRHI->GetName());
}

static void ZhongjieFinish(UStaticMeshComponent* Mesh)
{
    struct FFinish {const TCHAR* Slot;const TCHAR* Instance;};
    static constexpr FFinish Finishes[]={
        {TEXT("Paint"),TEXT("Vermilion")},{TEXT("Carbon"),TEXT("Carbon")},
        {TEXT("Glass"),TEXT("Cabin")},{TEXT("Lens"),TEXT("Glass")},
        {TEXT("Reflector"),TEXT("Reflector")},{TEXT("Rim"),TEXT("Alloy")},{TEXT("RimInner"),TEXT("Steel")},
        {TEXT("Disc"),TEXT("Rotor")},{TEXT("Tyre"),TEXT("Rubber")}
    };
    for(const auto& F:Finishes)
    {
        const int32 I=Mesh->GetMaterialIndex(FName(F.Slot));
        if(I==INDEX_NONE)continue;
        const FString Path=FString::Printf(TEXT("/Game/Zhongjie/MI_%s.MI_%s"),F.Instance,F.Instance);
        if(auto* M=LoadObject<UMaterialInterface>(nullptr,*Path))Mesh->SetMaterial(I,M);
    }
}
