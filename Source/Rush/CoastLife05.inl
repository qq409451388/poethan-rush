    // Sanya's west shore. Rigid local coordinates keep large landmarks
    // circular even at a tight bend. Decks and signs use metres above road.
    struct FShore
    {
        FCourse& Site;
        FVector Origin;
        FQuat Rotation;
        FShore(FCourse& In,double S,double Offset,double Heading=0.)
            : Site(In),Origin(In.P(S,Offset,0.)),
              Rotation(FRotator(0.,In.Yaw(S)+Heading,0.).Quaternion()) {}
        FVector At(double X,double Y,double Z)const
        {
            return Origin+Rotation.RotateVector(100.*FVector(X,Y,Z));
        }
        void Piece(Ink Paint,double X,double Y,double Z,double Length,double Width,
                   double Height,Shape Type=Block,double Angle=0.,double Roll=0.)const
        {
            Site.Solid(Paint,Type,At(X,Y,Z),FVector(Length,Width,Height),
                        Rotation*FRotator(0.,Angle,Roll).Quaternion());
        }
        void Pipe(Ink Paint,const FVector& A,const FVector& B,double W)const
        {
            Site.Bar(Paint,A,B,W,W,Round);
        }
        void Cloth(Ink Paint,const FVector& A,const FVector& B,const FVector& C,
                   const FVector& D)const
        {
            Site.Surfaces.FindOrAdd(Paint).Face(A,B,C,D);
        }
    };

    // Timber-framed guide boards pivot towards approaching drivers.
    void BaySign(double S,double Y,const TCHAR* Legend,Ink Accent,double Span=8.)
    {
        constexpr double Heading=-38.;
        const FShore A(*this,S,Y,Heading);
        for(int D:{-1,1})
        {
            A.Piece(Stem,.35,Span*.4*D,1.1,.3,.34,6.3);
            A.Piece(Zinc,.35,Span*.4*D,.14,.35,.39,.44);
        }
        A.Piece(Navy,.19,0.,3.31,.29,Span,2.65);
        A.Piece(Accent,.12,0.,2.04,.23,Span+.08,.25);
        A.Piece(Cream,.10,0.,4.63,.31,Span+.22,.12);
        A.Piece(Accent,.12,Span*.5,3.41,.33,.18,2.55);
        Caption(FString(Legend),S,Y,3.39,1.18,Heading);
    }

    // Alternating panels stitched over radial steel spars.
    void Sunshade(const FShore& A,double X,double Y,double Floor,Ink Colour,double Scale)
    {
        const double Height=Floor+2.86*Scale;
        A.Piece(Stem,X,Y,(Height+Floor)*.5,.082,.082,Height-Floor+.19,Round);
        const FVector Peak=A.At(X,Y,Height);
        auto Edge=[&](int I,double T)
        {
            const double R0=I*UE_TWO_PI/10.;
            return A.At(X+FMath::Cos(R0)*T*1.84*Scale,Y+FMath::Sin(R0)*T*1.84*Scale,
                        Height-(.31*T+.37*T*T)*Scale);
        };
        for(int I=0;I<10;I++)
        {
            const Ink C=I%2?Snow:Colour;
            A.Cloth(C,Peak,Edge(I+1,.58),Edge(I,.58),Edge(I,.58));
            A.Cloth(C,Edge(I,.58),Edge(I+1,.58),Edge(I+1,1.),Edge(I,1.));
            const FVector Drop(0.,0.,16.*Scale);
            A.Cloth(C,Edge(I,1.),Edge(I+1,1.),Edge(I+1,1.)-Drop,Edge(I,1.)-Drop);
        }
    }

    void RescueStand(double S,double Y,Ink Trim)
    {
        const FShore A(*this,S,Y,-22.);
        for(int X:{-1,1})for(int B:{-1,1})
        {
            A.Pipe(Snow,A.At(X*1.94,B*1.72,-2.),A.At(X*1.39,B*1.19,3.37),.22);
            A.Pipe(Stem,A.At(X*1.74,B*1.56,-.72),A.At(-X*1.43,B*1.23,2.94),.12);
            A.Piece(Cream,X*1.58,B*1.12,4.72,.13,.13,2.89);
        }
        A.Piece(Stem,0.,0.,3.15,5.62,4.63,.35);
        A.Piece(Trim,0.,0.,3.96,3.19,2.24,1.36);
        A.Piece(Glass,0.,0.,5.22,3.1,2.16,1.23);
        A.Piece(Trim,0.,0.,5.94,4.71,3.54,.28);
        A.Piece(Cream,0.,0.,6.09,4.85,3.64,.095);
        for(int I=-2;I<=2;I++)
        {
            A.Piece(Snow,I*.78,1.09,5.24,.075,.08,1.33);
            A.Piece(Snow,I*1.28,2.21,3.82,.09,.09,1.);
        }
        A.Piece(Snow,0.,2.21,4.34,5.35,.09,.09);
        A.Piece(Snow,-1.614,0.,4.,.07,1.,.26);
        A.Piece(Snow,-1.624,0.,4.,.072,.26,1.);
        for(double D:{-1.,1.})
            A.Pipe(Snow,A.At(-2.4,D*.58,3.44),A.At(-5.38,D*.58,-1.52),.109);
        for(int I=0;I<12;I++)A.Piece(Stem,-2.54-I*.23,0.,3.2-I*.383,.31,1.22,.079);
        A.Piece(Zinc,1.34,0.,7.31,.067,.067,2.62,Round);
        for(int I=0;I<5;I++)
        {
            auto Flag=[&](int J,double H){return A.At(1.34+J*.36,.21*FMath::Sin(J*1.61),H-.04*J);};
            A.Cloth(Trim,Flag(I,8.53),Flag(I,7.63),Flag(I+1,7.63),Flag(I+1,8.53));
        }
    }

    // Longboards have a bevelled rail, a tapered nose and a deck stripe.
    void SurfRack(double S,double Y)
    {
        const FShore A(*this,S,Y,-24.);
        constexpr Ink Boards[]={Teal,Cream,Orange,0x22539a,Gold,Snow,0xde4967};
        for(int D:{-1,1})A.Piece(Stem,.48,2.45*D,.62,.16,.15,3.68);
        for(double H:{.48,1.94})A.Piece(Stem,.38,0.,H,.19,5.27,.16);
        for(int K=0;K<7;K++)
        {
            const double H=3.74+.56*FMath::Cos(1.92*K),Lean=.18*FMath::Sin(2.22*K);
            const Ink C=Boards[K];
            auto Pt=[&](int I,double Side)
            {
                const double T=I*.1;
                const double Width=.324*FMath::Pow(FMath::Max(0.,FMath::Sin(.18+T*2.95)),.48);
                return A.At(-.16+.46*T-.19*T*T*T+FMath::Abs(Side)*.073,
                            (K-3)*.709+T*Lean+Side*Width,-.4+H*T);
            };
            for(int I=0;I<10;I++)for(double D:{-1.,1.})
            {
                A.Cloth(I==6?Navy:C,Pt(I,0.),Pt(I,D),Pt(I+1,D),Pt(I+1,0.));
                A.Pipe(Cream,Pt(I,D),Pt(I+1,D),.047);
            }
        }
    }

    // Fresnel lantern housing, tapered white masonry, red daymarks.
    void BayLight(double S,double Y,double K)
    {
        const FShore A(*this,S,Y);
        for(int J=0;J<12;J++)
        {
            const double B=J*UE_TWO_PI/12.;
            Outcrop(A.At(7.*K*FMath::Cos(B),8.*K*FMath::Sin(B),-4.1),4.9*K,5.+1.4*FMath::Cos(3.*B));
        }
        A.Piece(0x776e60,0.,0.,-.84,17.*K,17.*K,4.6,Round);
        A.Piece(Cream,0.,0.,1.78,15.4*K,15.4*K,.82,Round);
        auto Ring=[&](int J,double Z,double Radius)
        {
            const double B=J*UE_TWO_PI/32.;
            return A.At(Radius*K*FMath::Cos(B),Radius*K*FMath::Sin(B),2.+Z*K);
        };
        constexpr Ink Red=0xbc2b21;
        for(int J=0;J<32;J++)
        {
            for(int I=0;I<5;I++)
            {
                const double W=5.47-.51*I,H=6.*I;
                A.Cloth(I%2?Red:Snow,Ring(J,H,W),Ring(J,H+6.,W-.51),
                        Ring(J+1,H+6.,W-.51),Ring(J+1,H,W));
            }
            A.Pipe(Navy,Ring(J,30.1,4.12),Ring(J+1,30.1,4.12),.079);
            A.Pipe(Navy,Ring(J,31.,4.12),Ring(J+1,31.,4.12),.091);
            A.Pipe(Navy,Ring(J,29.9,4.12),Ring(J,31.,4.12),.093);
            if(J%3==0)A.Pipe(Iron,Ring(J,30.,2.56),Ring(J,34.1,2.56),.165);
            A.Cloth(Red,Ring(J,34.1,3.35),Ring(J,36.2,.32),Ring(J+1,36.2,.32),Ring(J+1,34.1,3.35));
        }
        for(int J=0;J<5;J++)A.Piece(Navy,-K*(5.36-.5*J),0.,2.+K*(3.+J*6.),.4,1.11,2.04);
        A.Piece(Navy,0.,0.,2.+29.71*K,K*8.54,K*8.54,.53*K,Round);
        A.Piece(Glass,0.,0.,2.+32.*K,5.*K,5.*K,4.1*K,Round);
        A.Piece(Lamp,0.,0.,2.+32.27*K,5.09*K,5.09*K,.94*K,Round);
        A.Piece(Red,0.,0.,2.+34.*K,6.78*K,6.78*K,.33*K,Round);
        A.Piece(Iron,0.,0.,2.+37.*K,.21,.21,3.81*K,Round);
        A.Piece(LitRed,0.,0.,2.+38.9*K,.51,.51,.51,Ball);
        CommitSurfaces();
    }

    // Open lattice twin rims. The hub, spokes and gondolas are in one
    // rigid frame so the view from the 3.8 km practice point is complete.
    void BayWheel()
    {
        const FShore A(*this,4045.,-62.,-36.);
        constexpr int N=84;
        constexpr double R0=36.,Hub=43.;
        auto Rim=[&](int I,double X,double Radius)
        {
            const double Angle=UE_TWO_PI*I/N;
            return A.At(X,Radius*FMath::Cos(Angle),Hub+Radius*FMath::Sin(Angle));
        };
        A.Piece(Navy,0.,0.,-.46,32.,53.,3.37);
        A.Piece(Cream,0.,0.,1.17,33.,54.,.64);
        A.Piece(Glass,0.,0.,3.15,28.,32.,3.46);
        A.Piece(Teal,0.,0.,4.93,28.51,33.,.39);
        A.Piece(Snow,0.,0.,5.23,29.3,34.,.21);
        for(int D:{-1,1})
        {
            for(int J=-5;J<=5;J++)
                A.Piece(Snow,14.1*D,J*3.,3.27,.26,.19,3.73);
            for(int B:{-1,1})
            {
                A.Pipe(Snow,A.At(D*11.,B*17.6,1.4),A.At(D*4.7,0.,Hub),1.48);
                A.Piece(Iron,D*11.,B*17.6,1.91,3.3,3.3,.83,Round);
            }
            A.Pipe(Teal,A.At(D*8.5,-11.26,17.),A.At(D*8.5,11.26,17.),.74);
            A.Pipe(Snow,A.At(D*5.92,0.,Hub),A.At(D*4.46,0.,Hub),6.9);
            A.Pipe(Orange,A.At(D*6.18,0.,Hub),A.At(D*5.92,0.,Hub),4.29);
            A.Pipe(Teal,A.At(D*4.32,0.,Hub),A.At(D*2.4,0.,Hub),4.38);
            for(int I=0;I<N;I++)
            {
                A.Pipe(Snow,Rim(I,D*1.72,R0),Rim(I+1,D*1.72,R0),.405);
                Bar(Teal,Rim(I,D*1.45,R0-1.87),Rim(I+1,D*1.45,R0-1.87),.33);
                Bar(Cream,Rim(I,D*1.72,R0),Rim(I+1,D*1.45,R0-1.87),.143);
                if(I%3==0)
                {
                    Bar(Snow,A.At(D*3.51,0.,Hub),Rim(I,D*1.45,R0-1.87),.164);
                    Bar(Zinc,A.At(D*3.51,0.,Hub),Rim(I+1,D*1.45,R0-1.87),.082);
                }
            }
        }
        A.Pipe(Navy,A.At(-6.,0.,Hub),A.At(6.,0.,Hub),3.93);
        constexpr Ink Cab[]={Teal,Orange,0x267faf,Gold,0xe05e44,Snow,0x2b8071};
        for(int I=0;I<N;I+=3)
        {
            const Ink Colour=Cab[(I/3)%7];
            const double Angle=UE_TWO_PI*I/N;
            const double Y=R0*FMath::Cos(Angle),Z=Hub+R0*FMath::Sin(Angle);
            A.Pipe(Iron,Rim(I,-1.87,R0),Rim(I,1.87,R0),.31);
            A.Piece(Colour,0.,Y,Z-.35,3.24,2.88,.51);
            A.Piece(Glass,0.,Y,Z-1.29,2.92,2.56,1.56);
            A.Piece(Colour,0.,Y,Z-2.3,3.02,2.63,.74);
            for(int D:{-1,1})
            {
                A.Piece(Cream,-1.46,Y+D*1.23,Z-1.23,.12,.11,1.53);
                A.Piece(Colour,-1.47,Y+D*.51,Z-1.23,.13,.07,1.53);
            }
        }
        const FShore Walk(*this,4045.,-30.);
        Walk.Piece(Stem,0.,0.,.12,7.6,24.,.47,Block,0.,-3.9);
        for(int D:{-1,1})for(int I=-2;I<=2;I++)
            Walk.Piece(Cream,D*3.62,I*5.65,-.68-I*.39,.25,.25,4.1,Round);
    }

    // The sail canopy is a saddle surface under tension between posts.
    void BayAwning(const FShore& A,double RadiusX,double RadiusY,double Level,Ink C)
    {
        auto Surface=[&](int I,int J)
        {
            const double U=I*.25-1.,V=J*.25-1.;
            const double Z=Level+1.57*U*V-.52*(1.-U*U)*(1.-V*V);
            return A.At(RadiusX*U*(.86+.14*V*V),RadiusY*V*(.87+.13*U*U),Z);
        };
        for(int J=0;J<8;J++)for(int I=0;I<8;I++)
        {
            A.Cloth(C,Surface(I,J),Surface(I,J+1),Surface(I+1,J+1),Surface(I+1,J));
            if(I==0||I==7)
            {
                const int X=I==0?0:8;
                Bar(Iron,Surface(X,J),Surface(X,J+1),.066);
            }
            if(J==0||J==7)
            {
                const int Y=J==0?0:8;
                Bar(Snow,Surface(I,Y),Surface(I+1,Y),.095);
            }
        }
        for(int I:{-1,1})for(int J:{-1,1})
        {
            const double Z=Level+1.57*I*J+.68;
            A.Pipe(Zinc,A.At(I*RadiusX,J*RadiusY,-2.4),A.At(I*RadiusX,J*RadiusY,Z),.186);
            A.Piece(Orange,I*RadiusX,J*RadiusY,Z,.26,.26,.3,Round);
        }
    }

    void SeaJetty(double S,double Span,bool Fleet)
    {
        const FShore A(*this,S,-14.);
        constexpr Ink Wood=0x92674d;
        A.Piece(Stem,0.,-Span*.5,.02,5.43,Span,.62);
        const int Stages=FMath::CeilToInt32(Span*.18);
        const double Step=Span/Stages;
        for(int J=0;J<Stages;J++)
        {
            const double B=-Step*J;
            A.Piece(Wood,0.,B-Step*.5,.36,5.65,Step-.055,.14);
            for(double X:{-2.58,2.58})
            {
                A.Piece(Stem,X,B,-1.26,.42,.42,5.19,Round);
                A.Piece(Snow,X,B,1.36,.49,.49,.22,Round);
                A.Piece(Cream,X,B-Step*.5,1.2,.096,Step,.11);
                A.Piece(Iron,X,B-Step*.5,.76,.062,Step,.062);
            }
        }
        A.Piece(Stem,0.,-Span,-.17,Fleet?74.:22.4,8.63,1.04);
        for(int I=-3;I<=3;I++)for(int J:{-1,1})
            A.Piece(Stem,(Fleet?11.6:3.4)*I,-Span+J*3.71,-1.6,.68,.68,4.8,Round);
        BayAwning(FShore(*this,S,-14.-Span),8.6,4.3,5.46,Teal);
        if(Fleet)
        {
            constexpr Ink Hull[]={Teal,Orange,0x235692,0xa33129};
            for(int I=-4;I<=4;I++)
            {
                const double X=I*7.55,Y=-Span-12.6+FMath::Cos(I*2.);
                const Ink C=Hull[(I+4)%4];
                A.Piece(C,X,Y,-1.42,4.96,14.74,2.86,Ball);
                A.Piece(Cream,X,Y,-.83,4.66,13.71,1.87,Ball);
                A.Piece(Stem,X,Y,-.27,3.89,9.8,.45);
                A.Piece(Snow,X,Y+1.,.78,3.23,4.5,1.89);
                A.Piece(Glass,X,Y+1.,1.19,3.38,4.7,.62);
                A.Piece(C,X,Y+1.,1.83,3.88,5.6,.28);
                A.Piece(Iron,X,Y,4.4,.139,.139,5.61,Round);
                A.Pipe(Iron,A.At(X,Y,6.11),A.At(X+3.8,Y-3.,5.11),.115);
                A.Pipe(Iron,A.At(X,Y,6.11),A.At(X-3.8,Y-3.,5.11),.115);
                A.Piece(Orange,X+1.36,Y+3.59,.46,.68,.68,.68,Ball);
            }
        }
        CommitSurfaces();
    }

    void BayStalls(double S,int Count)
    {
        constexpr Ink Canvas[]={0x1c7775,0xc54e2f,0xd59737,0x2d5975};
        constexpr Ink Wood=0x6e4735;
        for(int I=0;I<Count;I++)
        {
            const FShore A(*this,S+I*6.48,-17.3);
            const Ink C=Canvas[(I+int(S/21.))%4];
            const double H=3.88+.24*FMath::Cos(I*1.32);
            A.Piece(Wood,0.,0.,-.46,6.83,9.48,1.03);
            A.Piece(Stem,0.,-1.12,1.74,5.85,4.81,3.52);
            A.Piece(Navy,0.,1.32,1.95,5.21,.16,2.76);
            A.Piece(Cream,0.,1.92,.71,5.71,1.24,1.39);
            A.Piece(C,0.,2.49,.85,5.79,.17,.74);
            A.Piece(Stem,0.,1.96,1.43,5.82,1.4,.19);
            A.Piece(C,0.,-1.05,H-.12,6.07,5.77,.33);
            for(int D:{-1,1})
            {
                A.Piece(Wood,2.83*D,3.56,H*.43,.17,.17,H*.86);
                A.Pipe(Wood,A.At(2.83*D,3.56,H*.58),A.At(2.83*D,2.61,H*.91),.12);
                A.Piece(Glass,D*2.96,-1.05,1.98,.18,3.94,1.76);
                A.Piece(0xbd3427,D*2.31,3.3,2.69,.54,.54,.69,Ball);
                A.Piece(Gold,D*2.31,3.3,2.27,.084,.084,.27,Round);
                A.Piece(Wood,D*2.31,3.3,3.12,.046,.046,.36,Round);
            }
            for(int J=0;J<11;J++)
            {
                const double X=(J-5)*.557;
                const Ink Stripe=J%2?Cream:C;
                A.Cloth(Stripe,A.At(X-.28,.72,H),A.At(X-.28,3.88,3.22),
                        A.At(X+.28,3.88,3.22),A.At(X+.28,.72,H));
                A.Piece(Stripe,X,3.89,3.07,.56,.053,.34);
            }
            for(int J=-2;J<=2;J++)
            {
                A.Piece(J%2?Teal:Orange,J*1.06,2.11,1.6,.98,.68,.26);
                A.Piece(J%2?Gold:0x619345,J*1.06,2.11,1.74,.83,.51,.33,Ball);
            }
        }
        CommitSurfaces();
    }

    // Granite sea stacks sit in the distance. The weathering profiles are
    // continuous across the crown so the natural arch has a real opening.
    void SeaArch()
    {
        const FShore A(*this,6200.,-98.,-49.);
        constexpr int N=56,M=20;
        auto& G=Surfaces.FindOrAdd(StoneRock);
        const int32 Base=G.Pos.Num();
        for(int I=0;I<=M;I++)for(int J=0;J<=N;J++)
        {
            const double T=J*UE_DOUBLE_PI/N,F=I*UE_TWO_PI/M;
            const double X=FMath::Cos(F),Y=-FMath::Sin(F);
            const double W=FMath::Cos(T),H=FMath::Sin(T);
            const double Grain=1.4*FMath::Cos(18.*T+2.*F)+.91*FMath::Sin(6.*F-12.*T)
                             +.46*FMath::Cos(8.*F-23.*T);
            const double R0=7.4+11.*W*W+Grain+1.6*FMath::Cos(7.*T);
            const FVector Pt=A.At(X*R0*1.24+3.6*FMath::Sin(2.*T),W*(32.+R0*Y),H*(26.+R0*Y)-3.6);
            const FVector Normal=A.Rotation.RotateVector(FVector(X,Y*W,Y*H));
            const FVector Axis=A.Rotation.RotateVector(FVector(0.,-H,W));
            PlantVertex(G,Pt,Normal,Axis,T*4.,F,LeafTint(.71+.049*Grain,1.06));
            if(I&&J)PlantQuad(G,Base+(I-1)*(N+1)+J-1,N+1);
        }
        for(int D:{-1,1})for(int J=0;J<17;J++)
            Outcrop(A.At(R(-12.,12.),D*R(28.,55.),-4.18),R(3.,11.),R(4.,11.6));
        for(int J=0;J<13;J++)
        {
            const double T=.92+.107*J;
            const double Z=FMath::Sin(T)*(33.4+11.*FMath::Square(FMath::Cos(T))+1.6*FMath::Cos(7.*T))-7.6;
            Crown(A.At(3.6*FMath::Sin(2.*T),FMath::Cos(T)*41.,Z),R(2.8,4.7),R(4.35,7.91));
        }
        CommitSurfaces();
    }
    void SeaStack(double S,double Y,double Size,double H)
    {
        const FShore A(*this,S,Y);
        constexpr int N=39,M=11;
        auto& G=Surfaces.FindOrAdd(StoneRock);
        const int32 Base=G.Pos.Num();
        for(int I=0;I<=M;I++)for(int J=0;J<=N;J++)
        {
            const double T=double(I)/M,F=J*UE_TWO_PI/N;
            const double X=FMath::Cos(F),B=FMath::Sin(F);
            const double ShapeNoise=.13*FMath::Sin(3.*F+S)+.069*FMath::Sin(9.*F+2.*T)+.046*FMath::Cos(15.*F-3.*T);
            const double Radius=Size*(1.-T*T)*(1.+ShapeNoise+.035*FMath::Sin(18.*T));
            const double Shift=Size*T*.29;
            const double Z=-3.75+H*(T+.11*(1.-T)*FMath::Sin(4.*F+T)*T);
            const FVector Normal=A.Rotation.RotateVector(FVector(X*(1.-T),B*(1.-T),T));
            const FVector Axis=A.Rotation.RotateVector(FVector(-B,X,0.));
            PlantVertex(G,A.At(X*Radius+Shift,.64*Radius*B,Z),Normal,Axis,F,T,LeafTint(.57+.32*T+ShapeNoise,1.07));
            if(I&&J)PlantQuad(G,Base+(I-1)*(N+1)+J-1,N+1);
        }
        for(int J=0;J<19;J++)
        {
            const double T=R(.37,.86),B=R(0.,6.28);
            const double X=Size*(.29*T+FMath::Cos(B)*(1.-T*T)*.83);
            const double D=.55*Size*FMath::Sin(B)*(1.-T*T);
            Crown(A.At(X,D,T*H-6.3),R(3.,6.5),R(6.8,11.6));
        }
        CommitSurfaces();
    }

    // A pair of staggered, swept hotel wings overlooking the bay. Floor
    // edges and recessed glass follow the changing outline independently.
    void SailHotel()
    {
        const FShore A(*this,9630.,-88.,-51.);
        A.Piece(Iron,0.,0.,-.62,66.,116.,4.23);
        A.Piece(Cream,0.,0.,1.57,67.,116.5,.63);
        A.Piece(Glass,0.,0.,6.18,54.,108.,8.77);
        for(int J=0;J<4;J++)A.Piece(Snow,0.,0.,2.+J*3.,57.,110.,.39);
        for(int I=-16;I<=16;I++)A.Piece(Stem,-27.5,I*3.21,6.1,.76,.38,8.59);
        for(int D:{-1,1})
        {
            const int Floors=D<0?29:21;
            auto Pt=[&](double Level,double F,double Overhang)
            {
                const double T=Level/Floors;
                const double Span=19.*(1.-.88*T*T)+4.1*FMath::Sin(UE_DOUBLE_PI*T);
                const double Across=(Span+Overhang)*FMath::Sin(F);
                const double Depth=(6.+Span*.48+Overhang)*FMath::Cos(F);
                return A.At(Depth-6.*D+8.*T*T,D*(23.4+18.*T*T)+Across,11.+Level*3.78);
            };
            constexpr int Panels=34;
            auto& Glazing=Surfaces.FindOrAdd(Glass);
            for(int I=0;I<=Floors;I++)for(int J=0;J<Panels;J++)
            {
                const double T=J*UE_TWO_PI/Panels,U=(J+1)*UE_TWO_PI/Panels;
                if(I<Floors)
                {
                    Glazing.Face(Pt(I,T,0.),Pt(I+1,T,0.),Pt(I+1,U,0.),Pt(I,U,0.));
                    if(J%3==0)Bar(Zinc,Pt(I,T,.24),Pt(I+1,T,.24),.155);
                }
            }
            for(int I=0;I<=Floors;I++)for(int J=0;J<Panels;J++)
            {
                const double T=J*UE_TWO_PI/Panels,U=(J+1)*UE_TWO_PI/Panels;
                auto& Trim=Surfaces.FindOrAdd(I%6==0?Cream:Snow);
                Trim.Face(Pt(I,T,-.24),Pt(I,U,-.24),Pt(I,U,1.19),Pt(I,T,1.19));
                Trim.Face(Pt(I,T,1.19),Pt(I+.153,T,1.19),Pt(I+.153,U,1.19),Pt(I,U,1.19));
                if(I==Floors)
                {
                    auto Cap=A.At(-6.*D+8.,D*41.4,11.+I*3.78);
                    Trim.Face(Pt(I,U,1.),Pt(I,T,1.),Cap,Cap);
                }
            }
            for(double F:{1.57,4.71})
                for(int I=0;I<Floors;I++)Bar(Snow,Pt(I,F,1.27),Pt(I+1,F,1.27),1.53);
        }
        const FShore Pier(*this,9630.,-40.);
        Pier.Piece(Stem,0.,0.,.62,8.7,48.,.89);
        for(int I=0;I<8;I++)for(int D:{-1,1})
            Pier.Piece(Cream,D*4.13,-21.+6.*I,-.5,.52,.52,5.03,Round);
        CommitSurfaces();
    }

    void CoastLife()
    {
        // Isolate the new placements from the seed used by the hotel strip.
        const FRandomStream Saved=Rand;
        Rand.Initialize(370512);
        RescueStand(462.,-21.8,Orange);
        for(int I=0;I<16;I++)
        {
            const double S=510.+I*6.06;
            const FShore A(*this,S,-21.2);
            Sunshade(A,0.,0.,-1.54,I%3?Teal:Orange,1.13);
        }
        CommitSurfaces();
        BaySign(839.,-16.,TEXT("SURF   CLUB"),Orange);
        for(double S:{866.,898.,959.,1048.})SurfRack(S,-15.4);
        BayAwning(FShore(*this,927.,-18.),9.8,5.3,5.1,Cream);
        BayAwning(FShore(*this,984.,-18.),9.8,5.3,5.1,Teal);
        RescueStand(1101.,-18.,Teal);
        CommitSurfaces();
        BayLight(1424.,-102.,1.23);
        SeaStack(1658.,-156.,43.,25.);
        // Low approach lights align with the runway across the road.
        for(int I=0;I<13;I++)
        {
            const double S=1918.+I*20.;
            Box(Iron,S,-16.,.44,.22,.22,4.32,0.,0.,0.,Round);
            Box(Orange,S,-16.,2.58,.32,2.63,.16);
            for(int J=-1;J<=1;J++)Box(J?LitGold:LitWhite,S,-16.+J,2.82,.38,.38,.34,0.,0.,0.,Ball);
        }
        SeaJetty(2850.,58.,false);
        BaySign(2882.,-16.7,TEXT("PIER    03"),Teal);
        BaySign(3011.,-17.1,TEXT("FISH   MARKET"),Gold,11.);
        BayStalls(3044.,9);BayStalls(3139.,6);
        for(int I=0;I<9;I++)
        {
            const FShore A(*this,3301.+I*5.1,-15.3);
            Sunshade(A,0.,0.,-.86,I%2?Gold:Orange,1.21);
            A.Piece(Stem,0.,0.,.34,1.46,1.46,.16,Round);
        }
        CommitSurfaces();
        BayWheel();
        BaySign(3574.,-16.4,TEXT("SANYA   EYE"),Teal,10.);
        RescueStand(4227.,-22.,Gold);
        for(int I=0;I<9;I++)
        {
            const double S=4534.+I*16.;
            const FShore A(*this,S,-17.,I%2?180.:0.);
            BayAwning(A,7.66,4.84,6.23+1.28*FMath::Sin(I*.88),I%3?Snow:Teal);
            A.Piece(Stem,0.,0.,-.78,16.37,10.13,1.77);
            A.Piece(Cream,0.,0.,.14,16.36,10.21,.22);
            for(int D:{-1,1})
            {
                A.Piece(Stem,D*3.,0.,.81,3.65,1.53,1.07);
                Thicket(A.At(D*3.,0.,1.32),1.48,1.23,9,I,.98);
            }
        }
        CommitSurfaces();
        SeaStack(4920.,-148.,47.,32.);
        SeaStack(5430.,-136.,37.,28.);
        SeaStack(5511.,-178.,46.,47.);
        SeaStack(5590.,-153.,28.,32.);
        SeaStack(5710.,-119.,33.,23.);
        BaySign(5773.,-16.8,TEXT("REEF   BAY"),Teal);
        SeaArch();
        BayLight(6766.,-78.,.74);
        RescueStand(7042.,-19.6,Teal);
        for(int I=0;I<12;I++)
        {
            const FShore A(*this,6935.+I*6.,-17.1);
            Sunshade(A,0.,0.,-1.7,I%3?Orange:Cream,1.35);
        }
        CommitSurfaces();
        BaySign(7497.,-23.4,TEXT("CORAL    BEACH"),Gold,11.);
        RescueStand(7850.,-23.,Orange);
        SeaStack(8190.,-122.,32.,24.);
        BaySign(8757.,-16.,TEXT("MARINA"),Teal);
        BayStalls(8810.,7);
        SeaJetty(8970.,39.,true);
        SailHotel();
        BaySign(9767.,-16.1,TEXT("SAIL    BAY"),Orange);
        SeaJetty(9871.,38.,false);
        BaySign(10534.,-16.3,TEXT("SUNSET    CLUB"),Gold,11.);
        for(int I=0;I<6;I++)
        {
            const FShore A(*this,10576.+I*11.,-18.1);
            BayAwning(A,5.06,4.21,4.81,I%2?Cream:Orange);
            A.Piece(Stem,0.,0.,-.96,11.68,9.36,2.27);
            Sunshade(A,0.,0.,.14,Gold,.79);
        }
        CommitSurfaces();
        SeaStack(11166.,-152.,64.,38.);
        RescueStand(11349.,-20.,Orange);
        CommitSurfaces();
        Rand=Saved;
    }
