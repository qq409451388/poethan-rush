    // Optional editor-imported candidate assets. No boxed stand-ins or old
    // district fallback. The authored route remains usable for geometry tests
    // even while actual UE asset import/material verification is outstanding.
    void ZhongguancunPreviewAssets()
    {
        struct FPlot { const TCHAR* Name; double Station, Side; double YawOffset=0.; };
        static constexpr FPlot Plots[]={
            {TEXT("ZGC_DANLING_MS_WEST"),75.,43.},
            {TEXT("ZGC_DANLING_MS_EAST"),134.,45.},
            {TEXT("ZGC_DANLING_FINANCE_STUDY"),95.,-46.},
            {TEXT("ZGC_DANLING_SOHO_STUDY"),172.,-46.},
            {TEXT("ZGC_DANLING_CEC_HERO"),260.,54.},
            {TEXT("ZGC_HAIDIAN_ERA_NETWORK_STUDY"),8095.,47.}
        };
        #include "ZgcV5Plots.inl"
        #include "ZgcV6Plots.inl"
        // Explicit opt-in, never replace the earlier verified-hash preview
        // with a partially imported V5 asset set. Both remain practice-only.
        bool bV5=FParse::Param(FCommandLine::Get(),TEXT("RushZgcArtV5"));
        TArray<UStaticMesh*> V5Meshes;
        if(bV5)
        {
            for(const auto& Plot:V5Plots)
            {
                const FString Path=FString::Printf(TEXT("/Game/ZhongguancunPreviewV5/%s.%s"),Plot.Name,Plot.Name);
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if(!Mesh||Mesh->GetStaticMaterials().IsEmpty()){bV5=false;break;}
                bool bMaterials=true;
                for(const auto& Slot:Mesh->GetStaticMaterials())
                {
                    if(!Slot.MaterialInterface||!Slot.MaterialInterface->GetPathName().StartsWith(TEXT("/Game/ZhongguancunPreviewV5/M_")))
                    {
                        bMaterials=false;break;
                    }
                }
                if(!bMaterials){bV5=false;break;}
                V5Meshes.Add(Mesh);
            }
            if(!bV5)
            {
                UE_LOG(LogTemp,Warning,TEXT("ZGC V5 requested but staging is incomplete; using original preview without V5 materials"));
                V5Meshes.Reset();
            }
        }
        // V6 must be a fully staged, independent nine-hero set. Partial import
        // cannot override V5 or V3. No normal menu/default behavior changes.
        bool bV6=FParse::Param(FCommandLine::Get(),TEXT("RushZgcArtV6"));
        TArray<UStaticMesh*> V6Meshes;
        if(bV6)
        {
            for(const auto& Plot:V6Plots)
            {
                const FString Path=FString::Printf(TEXT("/Game/ZhongguancunPreviewV6/%s.%s"),Plot.Name,Plot.Name);
                auto* Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
                if(!Mesh||Mesh->GetStaticMaterials().IsEmpty()){bV6=false;break;}
                for(const auto& Slot:Mesh->GetStaticMaterials())
                {
                    if(!Slot.MaterialInterface||!Slot.MaterialInterface->GetPathName().StartsWith(TEXT("/Game/ZhongguancunPreviewV6/M_")))
                    {
                        bV6=false;break;
                    }
                }
                if(!bV6)break;
                V6Meshes.Add(Mesh);
            }
            if(!bV6)
            {
                UE_LOG(LogTemp,Warning,TEXT("ZGC V6 requested but staging is incomplete; V6 not selected"));
                V6Meshes.Reset();
            }
        }
        const FPlot* ActivePlots=bV6?V6Plots:(bV5?V5Plots:Plots);
        const int32 PlotCount=bV6?int32(UE_ARRAY_COUNT(V6Plots)):(bV5?int32(UE_ARRAY_COUNT(V5Plots)):int32(UE_ARRAY_COUNT(Plots)));
        struct FSwatch { const TCHAR* Name; float R,G,B,Rough,Metal,Glow; };
        #include "ZgcPreviewSwatches.inl"
        int32 Loaded=0;
        for(int32 PlotIndex=0;PlotIndex<PlotCount;++PlotIndex)
        {
            const auto& Plot=ActivePlots[PlotIndex];
            const FString Asset=FString::Printf(TEXT("/Game/ZhongguancunPreview/%s.%s"),Plot.Name,Plot.Name);
            auto* Mesh=bV6?V6Meshes[PlotIndex]:(bV5?V5Meshes[PlotIndex]:LoadObject<UStaticMesh>(nullptr,*Asset));
            if(!Mesh)continue;
            auto* Part=NewPart<UStaticMeshComponent>();
            Part->SetStaticMesh(Mesh);
            const FVector Pivot=P(Plot.Station,Plot.Side,0.);
            const FRotator Rotation(0.,Yaw(Plot.Station)+Plot.YawOffset,0.);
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
            for(int32 I=0;!bV5&&I<Slots.Num()&&!bV6;++I)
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
        UE_LOG(LogTemp,Display,TEXT("RUSH Zhongguancun %s candidate meshes %d/%d; preview only, records disabled"),bV6?TEXT("V6 PBR"):(bV5?TEXT("V5 PBR"):TEXT("V3")),Loaded,PlotCount);
    }
