    bool Sample=false;
    bool Replaced(double S,double Margin=0.)const
    {
        return Sample && Zhongjie::Contains(S,Margin);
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
            Groups.FindOrAdd(Name).Emplace(FRotator(0.,Yaw(Start)+Angle,0.).Quaternion(),
                P(Start+X,Y,Z),FVector::OneVector);
        };
        struct FLot {int Id,Dir;double X,Setback;};
        constexpr FLot Lots[]={
#define ZJ_LOT(Id,Side,X,W,Y,Floors,Bays,Style,Shop,Sign) {Id,Side,X,Y},
#include "ZhongjieLots.inl"
#undef ZJ_LOT
        };
        Add(TEXT("SM_Road"),0,0,0);
        for(int D:{-1,1})
        {
            for(int X=0;X<320;X+=4)
                Add(TEXT("SM_Walk"),D>0?X:X+4,0,0,D>0?0:180);
            for(double X:{13.,55.7,98.6,146.,189.4,221.3,259.9,293.1})
                Add(TEXT("SM_Sump"),X+(D<0?1.7:0.),8.79*D,0);
        }
        for(const FLot& L:Lots)
        {
            for(const TCHAR* Prefix:{TEXT("Block"),TEXT("Pane")})
                Add(FString::Printf(TEXT("SM_%s%d"),Prefix,L.Id),L.X,L.Dir*L.Setback,.15,L.Dir>0?0:180);
        }
        struct FSilhouette {int Id;double X,Y,Angle;};
        for(auto T:TArray<FSilhouette>{{3,37,-56,178},{0,108,-47,195},{1,206,-57,177},
            {2,266,-65,170},{1,44,68,7},{3,143,53,-8},{0,187,82,17},{2,239,62,4},{3,287,55,-3}})
            Add(FString::Printf(TEXT("SM_Skyline%d"),T.Id),T.X,T.Y,-.18,T.Angle);
        struct FTree {int Type;double X,Y,Angle;};
        for(auto T:TArray<FTree>{{1,9,-11.7,42},{3,31,-12,97},{2,47,-11.8,14},{4,78,-12,118},
            {0,109,-14,92},{2,116,-15,140},{3,138,-13.4,21},{1,146,-12,68},{4,171,-12,17},
            {0,199,-11.6,133},{2,228,-11.8,4},{3,241,-13,204},{1,262,-12.6,52},{4,298,-11.7,115},
            {0,18,12,64},{3,42,11.9,118},{4,65,11.8,31},{1,91,12,174},{2,123,11.8,68},
            {0,151,12,38},{4,159,14,200},{1,178,13,101},{3,188,12,33},{2,214,12.2,82},
            {4,247,12,125},{0,285,11.8,169},{1,309,11.9,4}})
            Add(FString::Printf(TEXT("SM_Tree%d"),T.Type),T.X,T.Y,.15,T.Angle);
        for(double X:{-112.,-133.,-142.,154.,174.,193.,-256.,282.})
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
        TMap<FString,UStaticMesh*> Assets;
        for(const auto& G:Groups)
        {
            const FString Ref=FString::Printf(TEXT("/Game/Zhongjie/%s.%s"),*G.Key,*G.Key);
            auto* Asset=LoadObject<UStaticMesh>(nullptr,*Ref);
            if(!Asset){UE_LOG(LogTemp,Error,TEXT("Missing %s, using original street"),*Ref);return false;}
            Assets.Add(G.Key,Asset);
        }
        for(const auto& G:Groups)
        {
            auto* ISM=NewPart<UInstancedStaticMeshComponent>();
            ISM->SetStaticMesh(Assets.FindChecked(G.Key));
            const bool Pane=G.Key.StartsWith(TEXT("SM_Pane"));
            ISM->SetCastShadow(!Pane);
            const bool Small=G.Key==TEXT("SM_Sump")||G.Key==TEXT("SM_Post")||G.Key.EndsWith(TEXT("_fbx"));
            if(Small)ISM->SetCullDistances(19500,25000);
            else if(G.Key!=TEXT("SM_Road")&&G.Key!=TEXT("SM_Walk"))ISM->SetCullDistances(75000,96000);
            ISM->AddInstances(G.Value,false,false,false);
            ISM->RegisterComponent();
        }
        auto Spot=[&](FVector From,FVector To,float K,float Cd,float Reach,bool Street)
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
            Light->SetSourceRadius(Street?16.f:9.f);
            Light->SetOuterConeAngle(Street?61.f:72.f);
            Light->SetInnerConeAngle(Street?32.f:41.f);
            Light->SetAttenuationRadius(Reach);
            Light->SetCastShadows(true);
            Light->SetMaxDrawDistance(Street?26000.f:14500.f);
            Light->SetMaxDistanceFadeRange(4200.f);
            Light->RegisterComponent();
        };
        if(!Zhongjie::Day())for(double X:Lamps)
        {
            const double D=X<0?-1.:1.,S=Start+FMath::Abs(X);
            Spot(P(S,D*8.01,7.29),P(S,D*3.42,0),3750,2350,2090,true);
        }
        for(auto L:Lots)
        {
            const int Count=(L.Id==5||L.Id==9||L.Id==20)?5:3;
            for(int J=0;J<Count;++J)
            {
                const double S=Start+L.X+(J-(Count-1)*.5)*5.1;
                Spot(P(S,L.Dir*(L.Setback+1.91),3.42),P(S,L.Dir*(L.Setback+.63),.54),
                    L.Id==9?4100.f:2970.f,485,774,false);
            }
        }
        return true;
    }
