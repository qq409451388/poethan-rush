// One movable mesh per background group. Section geometry is generated only
// when the route changes. The frame loop updates rigid transforms only.
static void Ambient05(ARushMode& Mode,bool Build)
{
    if(!Mode.Scenery)return;
    const int Route=Mode.Track.Id;
    struct FLifeMesh
    {
        struct FBatch
        {
            TArray<FVector> Pos,Normals;
            TArray<int32> Tri;
        };
        TMap<uint32,FBatch> Pieces;
        void Panel(uint32 C,FVector A,FVector B,FVector D,FVector E)
        {
            auto& P=Pieces.FindOrAdd(C);
            const int32 I=P.Pos.Num();
            const FVector N=((E-A)^(B-A)).GetSafeNormal();
            P.Pos.Append({A*100.,B*100.,D*100.,E*100.});
            P.Normals.Append({N,N,N,N});
            P.Tri.Append({I,I+1,I+2,I,I+2,I+3});
        }
        void Solid(uint32 C,FVector O,double L,double W,double H)
        {
            const FVector X(L*.5,0.,0.),Y(0.,W*.5,0.),Z(0.,0.,H*.5);
            for(int D:{-1,1})
            {
                const FVector U=X*double(D),V=Y*double(D),T=Z*double(D);
                Panel(C,O+U-Y-T,O+U-Y+T,O+U+Y+T,O+U+Y-T);
                Panel(C,O+V-Z-U,O+V-Z+U,O+V+Z+U,O+V+Z-U);
                Panel(C,O+T-X-V,O+T-X+V,O+T+X+V,O+T+X-V);
            }
        }
        void Wire(uint32 C,FVector A,FVector B,double Size)
        {
            const FVector W=((B-A)^FVector::ForwardVector).GetSafeNormal()*Size;
            Panel(C,A-W,A+W,B+W,B-W);
            const FVector X(Size,0.,0.);
            Panel(C,A-X,A+X,B+X,B-X);
        }
        void Ring(uint32 C,FVector A,double R0,FVector B,double R1,bool Vertical,int Seg=18)
        {
            auto Radial=[&](int I){
                const double T=I*UE_TWO_PI/Seg;
                return Vertical?FVector(FMath::Cos(T),FMath::Sin(T),0.):
                                FVector(0.,FMath::Cos(T),FMath::Sin(T));
            };
            for(int I=0;I<Seg;I++)
            {
                const FVector V=Radial(I),U=Radial(I+1);
                Panel(C,A+V*R0,B+V*R1,B+U*R1,A+U*R0);
            }
        }
    };
    // The high byte is an emissive flag, RGB is sRGB.
    constexpr uint32 White=0xede9d9,Dark=0x142430,Red=0xc63528,Blue=0x167d99,
                     Amber=0xf0a633,Glow=0x1ffba63,Ice=0x1c0ecff,Ruby=0x1ff2914;
    if(Build)
    {
        Mode.AmbientNodes.Reset();
        TMap<uint32,UMaterialInterface*> Paint;
        auto Add=[&](FLifeMesh& Model)
        {
            auto* M=Part<UProceduralMeshComponent>(Mode.Scenery);
            M->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            M->SetGenerateOverlapEvents(false);
            M->SetCastShadow(false);
            M->SetReceivesDecals(false);
            M->SetCullDistance(130000.f);
            int32 Index=0;
            for(auto& Pair:Model.Pieces)
            {
                auto& G=Pair.Value;
                auto*& Mat=Paint.FindOrAdd(Pair.Key);
                if(!Mat)Mat=RushPaint(Mode.Scenery,Hex(Pair.Key),.49f,.08f,(Pair.Key>>24)?4.8f:0.f);
                M->CreateMeshSection(Index,G.Pos,G.Tri,G.Normals,{}, {}, {},false);
                M->SetMaterial(Index++,Mat);
            }
            M->RegisterComponent();
            Mode.AmbientNodes.Add(M);
        };
        if(Route==1)
        {
            FLifeMesh Jet;
            constexpr double X[]={-18.,-14.,-8.,10.,14.4,16.,17.};
            constexpr double Radii[]={.18,1.27,2.03,2.03,1.69,1.11,.08};
            for(int I=0;I<6;I++)
                Jet.Ring(I==0?Blue:White,FVector(X[I],0.,0.),Radii[I],FVector(X[I+1],0.,0.),Radii[I+1],false);
            Jet.Panel(Blue,{-16.,0.,.8},{-18.4,0.,7.39},{-16.,0.,7.39},{-9.,0.,1.2});
            Jet.Panel(Amber,{-17.,-.025,4.1},{-17.4,-.025,4.96},{-13.7,-.025,4.96},{-12.7,-.025,4.1});
            for(double D:{-1.,1.})
            {
                Jet.Panel(White,{4.6,0.,-.64},{-6.,D*18.,1.03},{-8.,D*18.,1.03},{-4.,0.,-.64});
                Jet.Panel(Blue,{-6.,D*18.,1.03},{-7.,D*18.6,2.39},{-8.,D*18.6,2.39},{-8.,D*18.,1.03});
                Jet.Panel(White,{-10.,0.,.5},{-15.,D*6.9,1.69},{-17.,D*6.9,1.69},{-15.3,0.,.53});
                Jet.Solid(D<0.?Ruby:Ice,{-7.3,D*18.6,2.41},.54,.26,.22);
                Jet.Solid(Blue,{1.,D*1.99,-.13},19.8,.14,.42);
                for(int I=-7;I<=10;I++)Jet.Solid(Dark,{I*1.11,D*1.98,.49},.46,.12,.43);
                Jet.Solid(Dark,{13.92,D*1.61,.5},2.46,.31,.73);
                Jet.Solid(White,{.35,D*5.44,-.85},2.83,.41,1.53);
                Jet.Ring(Blue,{-1.,D*5.44,-1.81},.69,{3.24,D*5.44,-1.81},1.24,false);
                Jet.Ring(Dark,{3.24,D*5.44,-1.81},1.13,{3.28,D*5.44,-1.81},.03,false);
            }
            Add(Jet);
            for(int J=0;J<4;J++)
            {
                FLifeMesh Kite;
                auto Foil=[](int I,double U)
                {
                    const double A=(I-9)*.145;
                    return FVector(U*3.8-1.16*FMath::Square(A),FMath::Sin(A)*7.3,
                                   6.9*FMath::Cos(A)+1.32*U*(1.-U));
                };
                for(int I=0;I<18;I++)
                {
                    const uint32 C=I%4==0?White:J%2?Blue:Red;
                    for(int K=0;K<3;K++)
                        Kite.Panel(K==2?Amber:C,Foil(I,K/3.),Foil(I+1,K/3.),
                                   Foil(I+1,(K+1)/3.),Foil(I,(K+1)/3.));
                    if(I%3==0)Kite.Wire(Dark,Foil(I,.41),{.5,0.,-3.3},.034);
                }
                Kite.Wire(Dark,Foil(18,.41),{.5,0.,-3.3},.034);
                Kite.Solid(Dark,{.48,0.,-3.68},1.44,.63,.83);
                Kite.Solid(Amber,{.54,0.,-3.04},.42,.42,.48);
                Add(Kite);
            }
        }
        else if(Route==2)
        {
            for(int J=0;J<4;J++)
            {
                FLifeMesh Balloon;
                constexpr double Heights[]={0.,2.4,7.9,12.7,16.4,19.7,22.4,23.4};
                constexpr double Widths[]={1.6,2.87,7.2,9.14,9.,7.65,4.48,.03};
                auto Point=[](double T,double W,double H)
                {
                    const double Angle=T*UE_TWO_PI/24.;
                    return FVector(FMath::Cos(Angle)*W,FMath::Sin(Angle)*W,H);
                };
                for(int I=0;I<24;I++)for(int K=0;K<7;K++)
                {
                    const uint32 C=K==2||K==5?White:(I/3)%2?Amber:(J%2?Blue:Red);
                    auto Pt=[&](int U,int V){return Point(U,Widths[V],Heights[V]);};
                    Balloon.Panel(C,Pt(I,K),Pt(I,K+1),Pt(I+1,K+1),Pt(I+1,K));
                }
                for(double D:{-1.,1.})for(double E:{-1.,1.})
                    Balloon.Wire(Dark,{D*1.1,E*1.1,.1},{D*.79,E*.79,-2.7},.044);
                Balloon.Solid(0x815134,{0.,0.,-3.33},1.93,1.91,1.58);
                Balloon.Solid(Dark,{0.,0.,-2.51},2.01,2.01,.16);
                Add(Balloon);
            }
        }
        else if(Route==0)
        {
            for(int J=0;J<6;J++)
            {
                FLifeMesh Coach;
                Coach.Solid(Dark,{0.,0.,.56},11.2,2.41,.58);
                Coach.Solid(J%2?Blue:Red,{0.,0.,1.22},11.6,2.62,1.05);
                Coach.Solid(Dark,{0.,0.,2.2},11.58,2.59,1.13);
                Coach.Solid(White,{0.,0.,2.91},11.7,2.66,.33);
                Coach.Solid(Dark,{-.64,0.,3.18},4.53,2.04,.29);
                for(double D:{-1.,1.})
                {
                    for(int I=-4;I<=4;I++)
                        Coach.Solid(J%2?Glow:Ice,{I*1.21,1.3*D,2.27},1.06,.032,.82);
                    Coach.Solid(Ice,{5.84,.91*D,1.01},.14,.48,.31);
                    Coach.Solid(Ruby,{-5.84,.98*D,1.04},.14,.24,.58);
                    Coach.Solid(Dark,{3.7*D,0.,.48},1.13,2.53,.96);
                }
                Add(Coach);
            }
        }
        else
        {
            // Lantern clusters float high above the festival gateways.
            for(int I=0;I<6;I++)
            {
                FLifeMesh Lights;
                for(int J=0;J<10;J++)
                {
                    const double P=J*2.4+I*1.77;
                    const FVector V(29.*FMath::Sin(P),7.*FMath::Cos(P),J*1.74);
                    const double W=.46+.18*FMath::Sin(P*2.1);
                    Lights.Ring(0x1ed6026,V,W*.72,V+FVector(0.,0.,1.),W,true,8);
                    Lights.Ring(0x1ba2516,V+FVector(0.,0.,1.),W,V+FVector(0.,0.,1.38),W*.51,true,8);
                    Lights.Solid(Glow,V,W,.73,.46);
                }
                Add(Lights);
            }
        }
    }
    if(!Build&&(Mode.Paused||Mode.ShowHelp))return;
    const double T=Mode.UiTime;
    for(int I=0;I<Mode.AmbientNodes.Num();I++)
    {
        USceneComponent* Node=Mode.AmbientNodes[I];
        double X=0.,Y=0.,Z=0.,Station=0.,Pitch=0.,Heading=0.,Roll=0.;
        if(Route==1&&I==0)
        {
            Station=2140.;
            const double Distance=FMath::Fmod(T*67.+1340.,2720.)-1360.;
            Heading=-68.;
            X=Distance*.37461;Y=-Distance*.92718;
            Z=101.+Distance*.044;
            Pitch=3.4;
        }
        else if(Route==1)
        {
            constexpr double Sites[]={1082.,3895.,7110.,10894.};
            Station=Sites[I-1];
            const double P=T*.144+I*1.113;
            X=85.*FMath::Sin(P);Y=-104.+42.*FMath::Cos(P);
            Z=42.+6.7*FMath::Sin(T*.31+I);
            Heading=FMath::RadiansToDegrees(FMath::Atan2(-42.*FMath::Sin(P),85.*FMath::Cos(P)));
            Roll=9.*FMath::Sin(P);
        }
        else if(Route==2)
        {
            constexpr double Sites[]={1207.,3265.,5700.,8432.};
            Station=Sites[I];
            X=37.*FMath::Sin(T*.028+I*1.31);
            Y=-89.+22.*FMath::Cos(T*.049+I);
            Z=48.+8.*FMath::Cos(T*.079+I*1.29);
            Heading=T*2.7+I*41.;
        }
        else if(Route==0)
        {
            constexpr double Sites[]={620.,11690.,15240.},Angles[]={-16.,19.,-21.};
            const double D=I%2?-1.:1.,Angle=FMath::DegreesToRadians(Angles[I/2]);
            Station=Sites[I/2];
            const double Offset=(FMath::Fmod(T*(I%2?13.8:16.5)+I*27.+32.,224.)-112.)*D;
            X=3.2*D*FMath::Cos(Angle)-Offset*FMath::Sin(Angle);
            Y=3.2*D*FMath::Sin(Angle)+Offset*FMath::Cos(Angle);
            Z=9.36;
            Heading=Angles[I/2]+D*90.;
        }
        else
        {
            constexpr double Sites[]={156.,3009.,4287.,5437.,7282.,9310.};
            Station=Sites[I];
            X=16.*FMath::Cos(T*.086+I*2.);
            Y=4.*FMath::Sin(T*.17+I*.76);
            Z=24.+4.2*FMath::Sin(T*.19+I);
            Heading=3.9*FMath::Cos(T*.21);
        }
        const bool InView=!(Zhongjie::Enabled(Route)&&Zhongjie::Contains(Station))&&FMath::Abs(Station-Mode.S)<(Route==1&&I==0?1500.:1160.);
        if(Node->IsVisible()!=InView)Node->SetVisibility(InView);
        if(!InView)continue;
        const double A=Mode.Track.Heading(Station);
        const FVector Pos=Mode.Track.At(Station,Y)+100.*FVector(X*FMath::Cos(A),X*FMath::Sin(A),Z);
        Node->SetRelativeLocationAndRotation(Pos,FRotator(Pitch,FMath::RadiansToDegrees(A)+Heading,Roll));
    }
}
