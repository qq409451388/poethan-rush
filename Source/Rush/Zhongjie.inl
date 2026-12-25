    bool Sample=false;
    bool Replaced(double S,double Margin=0.)const
    {
        return Sample && Zhongjie::Contains(S,Margin);
    }

    void ShopLight(FVector From,FVector To,float K,float Cd,float Reach,bool Street,bool Cove=false)
    {
        auto* Light=NewObject<USpotLightComponent>(Owner);
        Owner->AddInstanceComponent(Light);
        Light->SetupAttachment(Owner->GetRootComponent());
        Light->SetMobility(EComponentMobility::Movable);
        Light->SetRelativeLocationAndRotation(From,(To-From).Rotation());
        Light->SetIntensityUnits(ELightUnits::Candelas);
        Light->SetUseTemperature(true);
        Light->SetTemperature(K);
        Light->SetIntensity(Cd);
        if(Street)Light->ComponentTags.Add(TEXT("ZJRoadLamp"));
        Light->SetSourceRadius(Street?78.f:Cove?52.f:23.f);
        if(Cove)Light->SetSourceLength(115.f);
        if(Cove)Light->ComponentTags.Add(TEXT("Cove"));
        // A recessed fitting does not illuminate the outside fog column.
        if(!Street)Light->SetVolumetricScatteringIntensity(0.f);
        Light->ContactShadowLength=.04f;
        Light->SetOuterConeAngle(72.f);
        Light->SetInnerConeAngle(Street?32.f:41.f);
        Light->SetAttenuationRadius(Reach);
        Light->SetCastShadows(true);
        if(Street)Light->SetCastRaytracedShadows(ECastRayTracedShadow::Disabled);
        Light->SetMaxDrawDistance(Street?26000.f:12800.f);
        Light->SetMaxDistanceFadeRange(4200.f);
        Light->RegisterComponent();
    }

    // The first two existing shop plots on each side beyond the clock hotel
    // face the chase camera throughout the last block. Fit the old frontages
    // without moving plots, changing the random stream or extending the road.
    int SightlineLots[2]={0,0};
    UStaticMesh* ReturnShops[4][2]={};
    bool DressReturn(double S,int D,double Width,double Front)
    {
        if(!Sample||S<Zhongjie::End||S>Zhongjie::End+94.)return false;
        const int Side=D>0?1:0;
        if(SightlineLots[Side]>=2)return false;
        const int Slot=2*SightlineLots[Side]+Side;
        ++SightlineLots[Side];
        const int Id=23+Slot;
        constexpr double Nominal[]={24.,25.,28.,27.};
        const double K=(Width-.82)/Nominal[Slot];
        const FTransform Pose(FRotator(0,Yaw(S)+(D>0?0.:180.),0).Quaternion(),
            P(S,D*Front,-.082),FVector(K,1.,1.));
        for(int I=0;I<2;++I)
        {
            auto* Part=NewPart<UInstancedStaticMeshComponent>();
            Part->SetStaticMesh(ReturnShops[Slot][I]);
            Part->SetCastShadow(I==0);
            Part->SetCullDistances(75000,96000);
            Part->AddInstance(Pose);
            Part->RegisterComponent();
        }
        for(double U:{-.31,.0,.31})
        {
            const double X=S+U*Width;
            ShopLight(P(X,D*(Front+1.9),3.26),P(X,D*(Front+.53),.52),Id==24?3810:3100,111,660,false);
        }
        return true;
    }

    // Queue everything before registration. A missing package leaves the
    // original street intact, including its road and curb.
    bool BuildZhongjie()
    {
        if(!Zhongjie::Enabled(Path.Id))return false;
        constexpr double Start=Zhongjie::Start;
        TMap<FString,TArray<FTransform>> Groups;
        auto Add=[&](const FString& Name,double X,double Y,double Z,double Angle=0.)
        {
            Groups.FindOrAdd(Name).Emplace(FRotator(0.,Yaw(Start+X)+Angle,0.).Quaternion(),
                P(Start+X,Y,Z),FVector::OneVector);
        };
        struct FLot {int Id,Dir;double X,Setback;};
        constexpr FLot Lots[]={
#define ZJ_LOT(Id,Side,X,W,Y,Floors,Bays,Style,Shop,Sign) {Id,Side,X,Y},
#include "ZhongjieLots.inl"
#undef ZJ_LOT
        };
        Add(TEXT("SM_Road"),0,0,0);
        Add(TEXT("SM_PrintWalk"),36,-15,.15,180);
        Add(TEXT("SM_Forecourt3"),60,-16,.15,180);
        Add(TEXT("SM_Forecourt4"),88,-18,.15,180);
        Add(TEXT("SM_ReadingWalk"),0,0,.15);
        Add(TEXT("SM_TailorWalk"),0,0,.15);
        for(int D:{-1,1})
        {
            for(int X=0;X<320;X+=4)
            {
                if(D<0&&X>=24&&X<104)continue;
                Add(TEXT("SM_Walk"),D>0?X:X+4,0,0,D>0?0:180);
            }
            for(double X:{13.,55.7,98.6,146.,189.4,221.3,259.9,293.1})
                Add(TEXT("SM_Sump"),X+(D<0?1.7:0.),8.79*D,0);
        }
        for(const FLot& L:Lots)
        {
            for(const TCHAR* Prefix:{TEXT("Block"),TEXT("Pane")})
                Add(FString::Printf(TEXT("SM_%s%d"),Prefix,L.Id),L.X,L.Dir*L.Setback,.15,L.Dir>0?0:180);
        }
        // The title screen looks at the original Beishi plot, not the sample.
        // Rebuild only the visible frontage on that plot.
        Add(TEXT("SM_Block22"),22.-Start,19.4,.15);
        Add(TEXT("SM_Pane22"),22.-Start,19.4,.15);
        for(int X=0;X<44;X+=4)Add(TEXT("SM_Walk"),X-Start,0,0);
        for(double X:{11.3,33.6}){
            Add(X<20?TEXT("SM_Tree0"):TEXT("tree_small_02_fbx"),X-Start,13.8,.15,X*8.);
            Add(TEXT("SM_Grate"),X-Start,13.8,.15);
        }
        auto Planter=[&](double X,double Y){
            Add(TEXT("planter_box_02_fbx"),X,Y,.15);
            Add(TEXT("SM_Grass"),X,Y,.15);
        };
        for(double X:{6.,15.,30.5,35.})Planter(X-Start,15.2);
        for(double X:{-20.,-65.,44.,62.4,83.,-111.,-117.,-135.,-140.,164.,166.,170.,-195.,-197.,-254.,-258.,-291.,305.})
            Planter(FMath::Abs(X),X<0?-12.71:13.11);
        Add(TEXT("SM_Hydrant"),30.4,10.13,.15,28.);
        Add(TEXT("SM_Hydrant"),62.3,-10.2,.15,165.);
        Add(TEXT("chinese_armchair_fbx"),55.,-15.46,.15,147.);
        Add(TEXT("chinese_armchair_fbx"),54.,-15.36,.15,197.);
        struct FSilhouette {int Id;double X,Y,Angle;};
        for(auto T:TArray<FSilhouette>{{3,37,-56,178},{0,108,-47,195},{1,206,-57,177},
            {2,266,-65,170},{0,54,77,18},{3,143,53,-8},{3,193,95,17},{1,252,74,24},{3,287,55,-3}})
            Add(FString::Printf(TEXT("SM_Skyline%d"),T.Id),T.X,T.Y,-.18,T.Angle);
        struct FTree {int Type;double X,Y,Angle;};
        for(auto T:TArray<FTree>{{1,9,-11.7,42},{3,30,-11.61,95},{2,47,-11.8,14},{4,73,-12,118},
            {0,109,-14,92},{2,116,-15,140},{3,138,-13.4,21},{0,127.8,-14.2,174},{1,146,-12,68},{4,171,-12,17},
            {0,199,-11.6,133},{2,228,-11.8,4},{3,241,-13,204},{1,262,-12.6,52},{4,298,-11.7,115},
            {0,18,12,64},{1,41,11.9,118},{3,65,11.8,31},{2,92,12,174},{2,123,11.8,68},
            {0,151,12,38},{4,159,14,200},{1,178,13,101},{3,188,12,33},{1,204,12,63},{2,214,12.2,82},
            {4,247,12,125},{0,285,11.8,169},{1,309,11.9,4}})
        {
            Add(T.Type==3?FString(TEXT("tree_small_02_fbx")):FString::Printf(TEXT("SM_Tree%d"),T.Type),T.X,T.Y,.15,T.Angle);
            Add(TEXT("SM_Grate"),T.X,T.Y,.15);
        }
        for(double X:{-39.,57.,-81.,-112.,-133.,-142.,154.,174.,193.,-256.,282.})
            Add(TEXT("painted_wooden_bench_fbx"),FMath::Abs(X),X<0?-12.9:12.9,.15,X<0?0:180);
        for(double X:{-24.,64.,-97.,136.,-181.,225.,-291.})
            Add(TEXT("water_manhole_cover_fbx"),FMath::Abs(X),X<0?-7.48:3.61,-.029,X*7.);
        for(int D:{-1,1})
            for(double X:{102.,104.,106.,149.,151.,153.,230.,232.,234.})
                Add(TEXT("SM_Post"),X+(D>0?29.:0.),9.68*D,.15);

        // Negative stations specify the left pavement. Lamps are staggered
        // to keep shop thresholds and the theatre forecourt unobstructed.
        constexpr double Lamps[]={-5.,21.,-35.,52.,-69.,86.,-101.,119.,-136.,149.,
            -167.,183.,-201.,216.,-234.,251.,-270.,286.,-301.,316.};
        for(double X:Lamps)Add(TEXT("SM_Lamp"),FMath::Abs(X),X<0?-10.13:10.13,.15,X<0?180:0);
        // No partial replacement. Check the return shops before the main
        // frontage, plus the maps and finishes loaded by name outside the ISMs.
        for(const TCHAR* Name:{TEXT("urban_street_04_hdri"),TEXT("rogland_moonlit_night_hdri")})
        {
            const FString Ref=FString::Printf(TEXT("/Game/Zhongjie/%s.%s"),Name,Name);
            if(!LoadObject<UTextureCube>(nullptr,*Ref))return false;
        }
        if(!LoadObject<UMaterialParameterCollection>(nullptr,TEXT("/Game/Zhongjie/MPC_Environment.MPC_Environment"))||
           !LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Zhongjie/M_Precipitation.M_Precipitation")))return false;
        for(const TCHAR* Name:{TEXT("Road"),TEXT("Vermilion"),TEXT("Carbon"),TEXT("Smoke"),TEXT("Cabin"),TEXT("Glass"),
                                TEXT("Reflector"),TEXT("Alloy"),TEXT("Steel"),TEXT("Rotor"),TEXT("Rubber")})
        {
            const FString Ref=FString::Printf(TEXT("/Game/Zhongjie/MI_%s.MI_%s"),Name,Name);
            if(!LoadObject<UMaterialInterface>(nullptr,*Ref))return false;
        }
        for(int Slot=0;Slot<4;++Slot)
            for(int I=0;I<2;++I)
            {
                const FString Name=FString::Printf(TEXT("SM_%s%d"),I?TEXT("Pane"):TEXT("Block"),23+Slot);
                const FString Ref=FString::Printf(TEXT("/Game/Zhongjie/%s.%s"),*Name,*Name);
                ReturnShops[Slot][I]=LoadObject<UStaticMesh>(nullptr,*Ref);
                if(!ReturnShops[Slot][I])return false;
                for(const auto& Material:ReturnShops[Slot][I]->GetStaticMaterials())
                    if(!Material.MaterialInterface)return false;
            }
        const double LoadStart=FPlatformTime::Seconds();
        TMap<FString,UStaticMesh*> Assets;
        for(const auto& G:Groups)
        {
            const FString Ref=FString::Printf(TEXT("/Game/Zhongjie/%s.%s"),*G.Key,*G.Key);
            auto* Asset=LoadObject<UStaticMesh>(nullptr,*Ref);
            if(!Asset){UE_LOG(LogTemp,Error,TEXT("Missing %s, using original street"),*Ref);return false;}
            for(const auto& Slot:Asset->GetStaticMaterials())
                if(!Slot.MaterialInterface)return false;
            if(FParse::Param(FCommandLine::Get(),TEXT("RushAssetCheck")) &&
               (G.Key.StartsWith(TEXT("SM_Forecourt"))||G.Key==TEXT("SM_PrintWalk")||G.Key==TEXT("SM_Block2")||G.Key==TEXT("SM_Block3")||
                G.Key==TEXT("SM_Block4")||G.Key==TEXT("SM_Pane2")||G.Key==TEXT("SM_Pane3")||G.Key==TEXT("SM_Pane4")))
            {
                const auto* Data=Asset->GetRenderData();
                if(!Data||Data->LODResources.IsEmpty())return false;
                const auto& Buffers=Data->LODResources[0].VertexBuffers;
                const auto* Body=Asset->GetBodySetup();
                UE_LOG(LogTemp,Display,TEXT("RUSH_ASSET %s uv=%u exposure=%u collision=%d"),*G.Key,
                    Buffers.StaticMeshVertexBuffer.GetNumTexCoords(),Buffers.ColorVertexBuffer.GetNumVertices(),
                    Body?Body->AggGeom.GetElementCount():0);
            }
            Assets.Add(G.Key,Asset);
        }
        UE_LOG(LogTemp,Display,TEXT("ZJ mesh load %d packages %.2f ms"),Assets.Num(),
            1000.*(FPlatformTime::Seconds()-LoadStart));
        for(const auto& G:Groups)
        {
            auto* ISM=NewPart<UInstancedStaticMeshComponent>();
            ISM->SetStaticMesh(Assets.FindChecked(G.Key));
            if(G.Key==TEXT("SM_Road"))ISM->ComponentTags.Add(TEXT("ZJCarriageway"));
            const bool Pane=G.Key.StartsWith(TEXT("SM_Pane"));
            ISM->SetCastShadow(!Pane&&G.Key!=TEXT("SM_Road"));
            // One representative per shared scan set. The scene refreshes
            // these requests while in range instead of pinning every lot.
            if(G.Key==TEXT("SM_Road")||G.Key==TEXT("SM_Walk")||G.Key==TEXT("SM_Block2")||
               G.Key==TEXT("SM_PrintWalk")||G.Key==TEXT("SM_Block3")||G.Key==TEXT("SM_Block13")||G.Key==TEXT("tree_small_02_fbx"))
                ISM->ComponentTags.Add(TEXT("ZJScans"));
            if(G.Key==TEXT("SM_Block2")||G.Key==TEXT("SM_PrintWalk"))
                ISM->ComponentTags.Add(TEXT("ZJPrintOnly"));
            const bool Small=G.Key==TEXT("SM_Grate")||G.Key==TEXT("SM_Grass")||G.Key==TEXT("SM_Sump")||G.Key==TEXT("SM_Post")||G.Key.EndsWith(TEXT("_fbx"));
            if(Small)ISM->SetCullDistances(19500,25000);
            else if(G.Key!=TEXT("SM_Road")&&G.Key!=TEXT("SM_Walk"))ISM->SetCullDistances(75000,96000);
            ISM->AddInstances(G.Value,false,false,false);
            ISM->RegisterComponent();
        }
        for(double X:Lamps)
        {
            const double D=X<0?-1.:1.,S=Start+FMath::Abs(X);
            ShopLight(P(S,D*8.01,7.29),P(S,D*3.42,0),4020,275,2460,true);
        }
        {
            // Small warm sources under the colonnade, directed back onto wood
            // and masonry. Upper room lamps point at the recessed rear wall.
            for(double S:{3.7,11.,18.1,22.,26.,32.7,39.8})
            {
                ShopLight(P(S,20.68,3.45),P(S,21.94,.84),2990,139,610,false);
                ShopLight(P(S,16.9,3.91),P(S,18.8,2.6),2810,63,495,false);
            }
            for(double S:{10.8,22.,33.2})
                ShopLight(P(S,17.79,5.14),P(S,19.36,7.02),3110,38,491,false);
            ShopLight(P(22.,16.32,5.82),P(22.,16.96,4.28),3140,83,402,false);
            // Recessed linear luminaires at the parapet and vestibule.
            for(double X:{4258.2,4264.1,4269.})
                ShopLight(P(X,-14.56,11.54),P(X,-15.38,10.18),3060,3.7f,356,false,true);
            ShopLight(P(4261,-13.66,3.41),P(4261,-15.12,.69),3050,32,408,false,true);
            // Actual pendants inside the reading rooms. Partial blinds shield
            // the glass and keep the upper rooms dimmer than the book cases.
            ShopLight(P(4266.135,-16.79,7.30),P(4266.135,-18.3,5.27),3180,86,492,false);
            ShopLight(P(4259.63,-16.79,10.81),P(4259.63,-18.3,9.32),3720,53,434,false);
            // Cutting table and pendant diffusers above the portrait stages.
            ShopLight(P(4278.9,-18.66,8.06),P(4278.9,-17.67,5.61),3150,69,449,false);
            ShopLight(P(4322.8,-19.91,9.23),P(4323.2,-21.25,6.21),4280,97,564,false);
            ShopLight(P(4305.6,-19.91,9.45),P(4306.6,-19.29,6.39),3520,76,518,false);
            // Lit rooms behind windows. No free-standing facade uplights.
            for(auto L:Lots)
            {
                if(L.Id==2||L.Id==4||L.Id%3==0)continue;
                const double X=Start+L.X+(L.Dir>0?-3.7:2.9);
                ShopLight(P(X,L.Dir*(L.Setback+.67),7.23),P(X,L.Dir*(L.Setback+2.06),6.12),
                          L.Id%2?3070:3870,31,367,false);
            }
        }
        for(auto L:Lots)
        {
            const double C=Start+L.X;
            auto Fitting=[&](double Offset,float Cd,float Kelvin)
            {
                const double X=C+Offset*L.Dir;
                ShopLight(P(X,L.Dir*(L.Setback+1.8),3.68),P(X,L.Dir*(L.Setback+1.48),.96),
                          Kelvin,Cd,594,false);
            };
            // Centres of the continuous light shelves in courts.py, measured
            // in local X. Leave the vestibule to the neighbouring fittings.
            switch(L.Id)
            {
                case 2:
                {
                    // Under the actual diffusers in bookshop.retail, clear of the case tops.
                    constexpr double Shelves[][2]={{-7.45,1.06},{-4.15,1.36},{0,2.17},{5.65,.72},{7.88,3.57}};
                    for(const auto& XY:Shelves)
                    {
                        const double X=C-XY[0],Y=-L.Setback-XY[1];
                        const float Cd=XY[0]==0?81.f:XY[0]<-3.?76.f:104.f;
                        ShopLight(P(X,Y,3.14),P(X,Y-.68,.93),XY[0]>0?3610:3220,Cd,580,false);
                    }
                    break;
                }
                case 3: for(double X:{-8.4,-4.2,4.2,8.4})Fitting(X,137,2960);break;
                case 4: for(double X:{-12.,-.5,6.25,12.75})Fitting(X,189,4270);break;
                case 9: for(double X:{-14.25,-8.2,-1.7,9.1,14.75})Fitting(X,203,3910);break;
                case 13:for(double X:{-11.75,-6.,4.5,11.25})Fitting(X,198,3140);break;
                case 14:for(double X:{-9.9,-6.05,-2.05,5.2,9.7})Fitting(X,145,3830);break;
                default:
                    const int Count=L.Id==5||L.Id==20?5:3;
                    for(int J=0;J<Count;++J)Fitting((J-(Count-1)*.5)*5.1,123,3150);
            }
        }
        return true;
    }
