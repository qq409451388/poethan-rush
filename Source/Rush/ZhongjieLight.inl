// Called after course selection. Use one camera response for the entire
// run, including approaches, so there is no exposure switch at a boundary.
static void NorthLight(AActor* WorldRoot,FPostProcessSettings& PP,UDirectionalLightComponent* Sun,
                       UExponentialHeightFogComponent* Fog,USkyLightComponent* Sky)
{
    PP.bOverride_AutoExposureMinBrightness=PP.bOverride_AutoExposureMaxBrightness=true;
    PP.AutoExposureMethod=AEM_Histogram;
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
    // Use one traced directional source on shader-capable hardware. Shop
    // fixtures retain VSM. This avoids marking the entire city in each clipmap.
    if(IsRayTracingEnabled()&&GRHISupportsRayTracingShaders)
        Sun->SetCastRaytracedShadows(ECastRayTracedShadow::Enabled);
    Sun->SetAtmosphereSunLight(true);
    Sun->ContactShadowLength=.065f;
    Sun->MarkRenderStateDirty();

    if(auto* CloudMat=LoadObject<UMaterialInterface>(nullptr,
        TEXT("/Engine/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud_Inst.m_SimpleVolumetricCloud_Inst")))
    {
        auto* Cloud=Part<UVolumetricCloudComponent>(WorldRoot);
        Cloud->SetMaterial(CloudMat);
        Cloud->RegisterComponent();
    }
    Fog->SetFogInscatteringColor(FLinearColor::Black);
    Fog->SetVolumetricFogDistance(30000);
    Sky->SetCastShadows(true);
    Sky->SetLightColor(FLinearColor::White);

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
