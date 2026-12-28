    // Optional editor-imported candidate assets. No boxed stand-ins or old
    // district fallback. The authored route remains usable for geometry tests
    // even while actual UE asset import/material verification is outstanding.
    void ZhongguancunPreviewAssets()
    {
        struct FPlot { const TCHAR* Name; double Station, Side; };
        static constexpr FPlot Plots[]={
            {TEXT("ZGC_DANLING_MS_WEST"),75.,43.},
            {TEXT("ZGC_DANLING_MS_EAST"),134.,45.},
            {TEXT("ZGC_DANLING_FINANCE_STUDY"),95.,-46.},
            {TEXT("ZGC_DANLING_SOHO_STUDY"),172.,-46.},
            {TEXT("ZGC_DANLING_CEC_HERO"),260.,54.},
            {TEXT("ZGC_HAIDIAN_ERA_NETWORK_STUDY"),8095.,47.}
        };
        struct FSwatch { const TCHAR* Name; float R,G,B,Rough,Metal,Glow; };
        #include "ZgcPreviewSwatches.inl"
        int32 Loaded=0;
        for(const auto& Plot:Plots)
        {
            const FString Asset=FString::Printf(TEXT("/Game/ZhongguancunPreview/%s.%s"),Plot.Name,Plot.Name);
            auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Asset);
            if(!Mesh)continue;
            auto* Part=NewPart<UStaticMeshComponent>();
            Part->SetStaticMesh(Mesh);
            const FVector Pivot=P(Plot.Station,Plot.Side,0.);
            const FRotator Rotation(0.,Yaw(Plot.Station),0.);
            Part->SetRelativeLocation(Pivot);
            Part->SetRelativeRotation(Rotation);
            // Individual ground pads extend under each checked footprint;
            // using the old 240 m offset ribbons would fold at tight bends.
            const FBox Bounds=Mesh->GetBoundingBox();
            FVector Local=Bounds.GetCenter();
            Local.Z=Bounds.Min.Z-9.;
            FVector Size=Bounds.GetSize()*.01+FVector(1.2,1.2,0.);
            Size.Z=.18;
            Solid(0x777773,Block,Pivot+Rotation.RotateVector(Local),Size,Rotation.Quaternion());
            // Preview only: convert original Blender swatches to the game's
            // existing material. This is not the final PBR texture pipeline.
            const auto& Slots=Mesh->GetStaticMaterials();
            for(int32 I=0;I<Slots.Num();++I)
            {
                const FString Name=Slots[I].MaterialSlotName.ToString();
                bool Bound=false;
                for(const auto& M:Swatches)if(Name==M.Name){
                    Part->SetMaterial(I,RushPaint(Owner,FLinearColor(M.R,M.G,M.B),M.Rough,M.Metal,M.Glow));
                    Bound=true;break;
                }
                if(!Bound)UE_LOG(LogTemp,Warning,TEXT("ZGC preview unknown material %s/%s"),Plot.Name,*Name);
            }
            Part->RegisterComponent();
            ++Loaded;
        }
        UE_LOG(LogTemp,Display,TEXT("RUSH Zhongguancun candidate meshes %d/%d; preview only, records disabled"),Loaded,int32(UE_ARRAY_COUNT(Plots)));
    }
