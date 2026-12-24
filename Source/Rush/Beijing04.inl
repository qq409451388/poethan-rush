    // All measurements below are in metres in the local frame of the
    // building. The facade faces +Y. Rigid building axes keep the long
    // cornices straight, including when the boulevard bends past them.
    struct FBjPlot
    {
        FCourse& City;
        FVector Origin;
        FQuat Rotation;
        FBjPlot(FCourse& In,double S,double Y,double Angle=0.)
            : City(In),Origin(In.P(S,Y,0.)),
              Rotation(FRotator(0.,In.Yaw(S)+(Y>0.?180.:0.)+Angle,0.).Quaternion()){}
        FVector Pt(double X,double Y,double Z)const
        {
            return Origin+Rotation.RotateVector(FVector(X,Y,Z)*100.);
        }
        void Part(Ink C,double X,double Y,double Z,double L,double W,double H,Shape Type=Block)const
        {
            City.Solid(C,Type,Pt(X,Y,Z),FVector(L,W,H),Rotation);
        }
        void Angled(Ink C,double X,double Y,double Z,double L,double W,double H,double YawOffset)const
        {
            City.Solid(C,Block,Pt(X,Y,Z),FVector(L,W,H),Rotation*FRotator(0.,YawOffset,0.).Quaternion());
        }
        void Line(Ink C,double X,double Y,double Z,double U,double V,double T,double W)const
        {
            City.Bar(C,Pt(X,Y,Z),Pt(U,V,T),W);
        }
    };

    void BeijingLights(double S,int D)
    {
        const bool Plaza=S>=7740.&&S<=8040.;
        const double Y=D*((D<0&&Plaza)?34.:10.38);
        const FBjPlot A(*this,S,Y);
        const Ink Brass=0x997348;
        A.Part(Iron,0.,0.,.39,.54,.54,.89,Round);
        A.Part(Brass,0.,0.,4.58,.211,.211,7.87,Round);
        for(double Z:{.84,1.09,7.43,8.37})A.Part(LitGold,0.,0.,Z,.37,.37,.078,Round);
        A.Part(Cream,0.,0.,9.24,.14,.14,1.68,Round);
        // Seven globes and swept brass arms, aligned across the street.
        for(int I=-3;I<=3;I++)
        {
            double V=I*.57,Z=10.27-FMath::Abs(I)*.39;
            if(I)
            {
                A.Line(Cream,0.,0.,Z-1.09,0.,V,Z-.6,.092);
                A.Line(Brass,0.,V,Z-.6,0.,V,Z-.18,.1);
            }
            const double Size=I?.44:.56;
            A.Part(Brass,0.,V,Z-Size*.5,.32,.32,.13,Round);
            A.Part(I==0?LitWhite:LitGold,0.,V,Z,Size,Size,Size*1.13,Ball);
        }
        if(S>5950.&&S<9830.&&!Plaza)
        {
            A.Part(Brass,0.,.61,6.81,.079,1.27,.083);
            A.Part(LitRed,0.,.76,6.05,.52,.68,1.34,Round);
            for(double Z:{5.41,6.69})A.Part(LitGold,0.,.76,Z,.55,.72,.086,Round);
            A.Part(Gold,0.,.76,5.18,.12,.12,.47,Round);
        }
    }

    // Concave hipped roofs, rising corners, ridge ornaments and dougong.
    void BeijingRoof(const FBjPlot& A,double Z,double W,double D,double Height,double Ridge,bool Fine)
    {
        const Ink Tile=0xdf8222,Edge=0xffc05a;
        auto Top=[&](double U,double V,int Side)
        {
            return A.Pt(U*(Ridge+(W-Ridge)*V),Side*D*V,
                Z+Height*FMath::Pow(1.-V,1.78)+D*.153*FMath::Pow(FMath::Abs(U),6.)*V*V);
        };
        const int N=Fine?78:24,H=Fine?9:5;
        for(int Sign:{-1,1})
        {
            for(int I=0;I<N;I++)
            {
                const double U=2.*I/N-1.,T=U+2./N;
                for(int J=0;J<H;J++)
                {
                    const double V=double(J)/H,B=double(J+1)/H;
                    Surfaces.FindOrAdd(Tile).Face(Top(U,V,Sign),Top(U,B,Sign),
                        Top(T,B,Sign),Top(T,V,Sign),0.,1.,1.,true);
                    if(Fine&&Sign==1)
                        Bar(Edge,Top(U,V,Sign),Top(U,B,Sign),.066);
                }
                const FVector X=Top(U,1.,Sign),Y=Top(T,1.,Sign);
                Bar(LitGold,X,Y,Fine?.127:.086);
                const FVector Lower(0.,0.,22.);
                Bar(0xa34114,X-Lower,Y-Lower,.32);
            }
            for(int I=0;I<H;I++)
            {
                const double V=double(I)/H,B=double(I+1)/H;
                Surfaces.FindOrAdd(Tile).Face(Top(Sign,V,-1),Top(Sign,V,1),
                    Top(Sign,B,1),Top(Sign,B,-1),0.,1.,1.,true);
                for(int Side:{-1,1})
                {
                    const FVector End=Top(Sign,B,Side);
                    Bar(LitGold,Top(Sign,V,Side),End,.16);
                    if(Fine&&I>=3)Solid(Edge,Round,End+FVector(0.,0.,18.),FVector(.22,.21,.49),A.Rotation);
                }
            }
            Bar(LitGold,Top(Sign,1.,1),Top(Sign,1.,-1),.13);
            A.Part(Edge,Sign*Ridge,0.,Z+Height+.42,.95,1.04,1.48,Ball);
            A.Line(Edge,Sign*Ridge,0.,Z+Height+.51,Sign*(Ridge+.51),0.,Z+Height+1.42,.24);
        }
        A.Part(0x642318,0.,0.,Z-.29,W*1.86,D*1.83,.51);
        A.Part(Edge,0.,0.,Z+Height+.12,Ridge*2.+.91,.7,.52);
        A.Part(LitGold,0.,0.,Z+Height+.43,Ridge*2.+1.,.78,.084);
        const int Sets=Fine?18:9;
        for(int I=-Sets;I<=Sets;I++)
        {
            const double X=W*I*.87/Sets;
            for(int J=0;J<3;J++)
            {
                const double H0=Z-1.13+J*.266+.55*FMath::Pow(FMath::Abs(double(I)/Sets),5.);
                A.Part(J==1?0x298677:0x205057,X,D*.808+J*.27,H0,W*(.031+.007*J),.78,.27);
                A.Part(Edge,X,D*.808+J*.27+.411,H0,.22+J*.12,.07,.09);
            }
        }
    }

    void BeijingHall(const FBjPlot& A,double Z,double H,double W,double D,int Bays,bool Lanterns)
    {
        A.Part(0x861914,0.,0.,Z+H*.5,W,D,H);
        const double Pitch=W/Bays;
        for(int J=0;J<=Bays;J++)
        {
            const double X=-W*.5+Pitch*J;
            A.Part(0xb62818,X,D*.5+.18,Z+H*.5,.81,.81,H,Round);
            for(double V:{.46,H-.84})A.Part(0xffc05a,X,D*.5+.18,Z+V,.86,.86,.154,Round);
            if(J==Bays)continue;
            A.Part(0x36191b,X+.5*Pitch,D*.5+.04,Z+.44*H,Pitch-.81,.13,H*.68);
            for(int I=1;I<=7;I++)
            {
                A.Part(0xb62818,X+Pitch*I/8.,D*.5+.134,Z+.44*H,.102,.084,H*.68);
                if(I%2==1)A.Part(0xffc05a,X+Pitch*I/8.,D*.5+.182,Z+.53*H,.067,.054,H*.22);
            }
            if(Lanterns&&J)
            {
                A.Part(Gold,X,D*.5+1.,Z+H-1.52,.071,.071,1.7);
                A.Part(LitRed,X,D*.5+1.,Z+H-2.1,1.04,1.04,1.47,Ball);
                for(double V:{-2.84,-1.41})A.Part(LitGold,X,D*.5+1.,Z+H+V,.49,.49,.186,Round);
                A.Part(Gold,X,D*.5+1.,Z+H-3.22,.074,.074,.7);
            }
        }
        for(double V:{.14,.75,.88}) A.Part(0xffc05a,0.,D*.5+.2,Z+V*H,W,.18,.13);
        A.Part(0x245d54,0.,D*.5+.21,Z+H-.71,W,.37,.52);
    }

    void BeijingGate()
    {
        constexpr Ink Wall=0xb62818,Stone=0xe8cfaa,Shadow=0x270f11;
        const FBjPlot A(*this,7900.,-63.);
        A.Part(Stone,0.,0.,.68,116.4,22.8,1.39);
        A.Part(Wall,0.,0.,7.16,115.6,22.,12.05);
        A.Part(Stone,0.,0.,13.36,116.,22.41,.73);
        A.Part(LitGold,0.,11.22,12.94,115.9,.099,.124);
        // Hand-drawn strokes on the two illuminated friezes. Plain mesh
        // strokes remain readable even without a Chinese text-render font.
        auto Glyph=[&](double X,const char* Strokes)
        {
            auto G=[&](char X0,char Z0){return A.Pt(X+.304*(X0-'0'-4.5),11.36,11.84-.316*(Z0-'0'));};
            for(const char* P0=Strokes;*P0;){
                if(*P0==' '){++P0;continue;}
                const FVector Start=G(P0[0],P0[1]);P0+=2;
                if(*P0&&*P0!=' ')Bar(LitWhite,Start,G(P0[0],P0[1]),.221);
            }
        };
        static constexpr const char* WestText[]={
            "1217878212 4049", "3003 2225 5054658594 8134 0696 4549",
            "50442609 446699", "1911818414 1696 1938 44578998",
            "1282 3036 6066 0696 3709 6789", "4011 0343 2129 2307 2346 5258989252",
            "1019898010 2272 4247 2474 6576 2777", "0191 41452709 44847959",
            "11138381 4043 4407 3585572809 2637"};
        static constexpr const char* EastText[]={
            "0393 101888 40466660", "1115858111 1383 4145 4508 4598 3639 6669",
            WestText[2],WestText[3],"0393 40442709 446699",
            "300323 421636 0837 5292 7074 5494 5659999656",
            "1119898111 2474 626858 6427",WestText[7],WestText[8]};
        for(int Sign:{-1,1})
        {
            const double X=Sign*29.6;
            A.Part(0x7c1210,X,11.14,10.37,34.6,.26,3.91);
            for(int J=0;J<9;J++)Glyph(X+(J-4)*3.71,Sign==-1?WestText[J]:EastText[J]);
        }
        for(int I=-53;I<=53;I++)
            A.Part(Stone,I*1.07,11.,14.17,.31,.47,1.27);
        for(double H:{14.,14.54})A.Part(Stone,0.,11.,H,115.6,.21,.23);
        for(int J=-2;J<=2;J++)
        {
            const double X=J*12.45,D=J==0?2.93:2.13,H=J==0?4.72:3.92;
            A.Part(Shadow,X,11.46,H*.5,D*2.,.32,H);
            for(int E:{-1,1})A.Part(Stone,X+E*(D+.18),11.51,H*.5,.36,.34,H);
            for(int I=0;I<22;I++)
            {
                auto Arch=[&](int K){return A.Pt(X+D*FMath::Cos(UE_PI*K/22.),11.54,H+D*FMath::Sin(UE_PI*K/22.));};
                const FVector EdgeA=Arch(I),EdgeB=Arch(I+1),Base=A.Pt(X,11.54,H);
                Surfaces.FindOrAdd(Shadow).Face(EdgeB,Base,Base,EdgeA,0.,1.,1.,true);
                Bar(Stone,EdgeA,EdgeB,.34);
            }
            A.Part(0x511511,X,11.67,H*.46,1.63*D,.042,.86*H);
            for(int I=-3;I<=3;I++)A.Part(Shadow,X+D*.212*I,11.72,H*.46,.08,.064,.86*H);
        }
        BeijingHall(A,13.91,7.66,61.,15.3,11,true);
        BeijingHall(A,24.9,4.83,56.,13.7,11,false);
        BeijingRoof(A,21.56,36.,11.5,3.73,23.5,true);
        BeijingRoof(A,29.69,33.5,10.5,6.38,20.3,true);
        A.Part(0xffc05a,0.,11.67,21.12,3.1,.38,3.04,Ball);
        A.Part(0xb62818,0.,11.84,21.12,2.86,.38,2.81,Ball);
        for(int I=0;I<5;I++)
        {
            const double T=I*UE_TWO_PI/5.,U=T+.4*UE_TWO_PI;
            A.Line(LitGold,.63*FMath::Sin(T),12.07,21.51+.63*FMath::Cos(T),
                .63*FMath::Sin(U),12.07,21.51+.63*FMath::Cos(U),.139);
        }
        for(int E:{-1,1})
        {
            for(int J=0;J<5;J++)
            {
                const double X=E*(31.5+J*4.1);
                A.Part(Stone,X,9.7,16.17,.098,.098,4.93);
                auto Cloth=[&](double T,double Drop)
                {
                    return A.Pt(X+T*2.66,9.7+T*.36*FMath::Sin(8.*T+J),18.64-.24*T-1.48*Drop+.087*FMath::Cos(T*6.+J));
                };
                for(int K=0;K<9;K++)
                {
                    const double T=K/9.,V=(K+1)/9.;
                    Surfaces.FindOrAdd(LitRed).Face(Cloth(T,0.),Cloth(T,1.),Cloth(V,1.),Cloth(V,0.),0.,1.,1.,true);
                }
            }
            // White marble columns and coiling relief.
            const double X=E*37.7;
            A.Part(Stone,X,18.1,.71,3.41,3.41,1.51,Round);
            A.Part(Stone,X,18.1,6.46,1.11,1.11,10.48,Round);
            for(int I=0;I<34;I++)
            {
                auto Coil=[&](int K){return A.Pt(X+.59*FMath::Sin(K*.57),18.1+.59*FMath::Cos(K*.57),1.67+K*.28);};
                Bar(Cream,Coil(I),Coil(I+1),.15);
            }
            A.Part(Stone,X,18.1,10.78,4.19,.57,.68);
            for(int Sign:{-1,1})A.Part(Stone,X+Sign*1.83,18.1,10.87,.91,.62,1.,Ball);
            A.Part(Stone,X,18.1,11.8,1.62,1.62,.62,Round);
            A.Part(Cream,X,18.1,12.77,1.1,.97,1.51,Ball);
        }
        A.Part(0x143543,0.,28.,.064,205.,14.55,.12);
        for(double Y:{20.84,35.16})A.Part(Stone,0.,Y,.19,205.,.44,.39);
        for(int J=-3;J<=3;J++)
        {
            const double X=J*12.45,W=J==0?9.11:5.9;
            for(int I=0;I<=10;I++)
            {
                const double Y=16.+I*2.4,H=.82*FMath::Sin(UE_PI*I/10.);
                A.Part(Stone,X,Y,H-.16,W,2.412,.61);
                for(int Sign:{-1,1})
                {
                    const double Edge=X+Sign*.5*W;
                    A.Part(Stone,Edge,Y,H+.78,.238,.241,1.43);
                    A.Part(Cream,Edge,Y,H+1.54,.39,.38,.39,Ball);
                    if(I<10)for(double Z:{.47,1.29})
                        A.Line(Stone,Edge,Y,H+Z,Edge,Y+2.4,.82*FMath::Sin(UE_PI*(I+1)/10.)+Z,.14);
                }
            }
        }
        CommitSurfaces();
    }

    void BeijingSquare()
    {
        const Ink Stone=0xe8cfaa,Wall=0xb62818;
        // Zhongnanhai and the parks to the north of the avenue.
        for(double S=6630.;S<9030.;S+=30.)
        {
            const double Offset=FMath::Abs(S-7900.);
            if(Offset<74.||FMath::Abs(S-6990.)<42.)continue;
            const double Y=Offset<200.?-62.:-38.;
            Box(Wall,S,Y,2.76,30.04,1.31,5.61);
            Box(Stone,S,Y,.47,30.06,1.58,.93);
            Box(0xdf8222,S,Y,5.73,30.06,2.03,.34);
            Box(LitGold,S,Y+.95,5.61,30.06,.13,.12);
            for(int J=0;J<4;J++)
                Crown(P(S-12.+J*7.5,Y-R(5.,16.),-.2),R(4.,7.),R(9.,17.));
            if(Offset>260.)Box(LitGold,S,Y+1.,.95,1.6,.16,.18);
        }
        for(int D:{-1,1})
        {
            Box(Wall,7900.+D*185.,-49.9,2.67,1.53,25.71,5.45);
            Box(0xdf8222,7900.+D*185.,-49.9,5.57,2.06,25.81,.31);
        }
        FBjPlot Entry(*this,6990.,-39.71);
        Entry.Part(Stone,0.,0.,.71,62.,19.41,1.56);
        Entry.Part(Wall,0.,0.,4.15,61.,18.,6.37);
        for(int J=-1;J<=1;J++)Entry.Part(0x441516,9.*J,9.18,3.86,6.03,.39,4.88);
        BeijingHall(Entry,7.34,5.97,47.,13.8,9,true);
        BeijingRoof(Entry,13.29,29.,10.,5.34,17.,false);
        CommitSurfaces();
        // The opera dome reflects warm edge lights from the surrounding pool.
        FBjPlot Dome(*this,7185.,108.);
        Dome.Part(0x183243,0.,0.,.072,221.,166.,.129);
        Dome.Part(NightPane,0.,0.,-.38,188.,141.,88.,Ball);
        for(int I=-17;I<=17;I++)
        {
            const double U=I*(UE_PI/36.);
            auto Arc=[&](int K)
            {
                const double T=UE_PI*K/18.;
                return Dome.Pt(94.32*FMath::Sin(U),70.91*FMath::Cos(T)*FMath::Cos(U),
                    44.26*FMath::Sin(T)*FMath::Cos(U));
            };
            for(int K=0;K<18;K++)Bar(I%5==0?LitIce:Zinc,Arc(K),Arc(K+1),.16);
        }
        for(int I=0;I<30;I++)Dome.Part(LitGold,(I-14.5)*6.,79.,.48,.32,.35,.78);

        // Paired civic buildings frame the open axis of the plaza.
        for(int D:{-1,1})
        {
            const FBjPlot A(*this,7900.+D*247.,99.);
            const double Height=D<0?31.:25.;
            A.Part(Cream,0.,0.,Height*.5,208.,94.,Height);
            // The axial porticoes face the square. Drivers see this end
            // elevation well before they pass the longer northern facade.
            for(int E:{-1,1})
            {
                A.Part(NightPane,E*104.2,0.,Height*.52,.63,91.5,Height-5.6);
                A.Part(Stone,E*104.6,0.,1.28,1.74,94.,2.69);
                for(int I=-10;I<=10;I++)
                {
                    const double V=I*4.46;
                    A.Part(Stone,E*104.81,V,Height*.47,1.61,1.18,Height*.89);
                    A.Part(Cream,E*105.55,V,Height*.48,.33,.37,Height*.8);
                    A.Part(LitGold,E*105.66,V,2.69,.21,.77,.173);
                }
                for(double H:{.8,2.34,Height*.47,Height*.74,Height-2.84})
                    A.Part(Iron,E*104.57,0.,H,.26,93.27,.22);
                A.Part(Stone,E*105.08,0.,Height-.85,2.73,95.67,2.27);
                A.Part(Gold,E*106.3,0.,Height-.17,.89,96.03,.64);
                A.Part(LitGold,E*106.84,0.,Height-.48,.22,96.04,.13);
                A.Part(Stone,E*106.,0.,Height+1.22,5.27,96.86,.72);
                A.Part(Stone,E*113.,0.,Height+.08,15.9,55.82,2.87);
                A.Part(LitGold,E*121.,0.,Height+1.32,.12,55.84,.23);
                A.Part(Iron,E*121.,0.,Height-.66,.124,55.84,.42);
                A.Part(Stone,E*113.,0.,1.08,15.56,56.,2.25);
                for(int J=0;J<13;J++)
                    A.Part(J%2==0?Stone:Cream,E*(121.+.46*J),0.,2.09-.167*J,.51,56.26,.37);
                for(int J=-5;J<=5;J++)
                {
                    const double V=5.06*J;
                    A.Part(Stone,E*117.,V,Height*.51,2.24,2.24,Height-2.01,D<0?Round:Block);
                    for(double H:{2.8,Height-2.08})
                        A.Part(Cream,E*117.,V,H,3.04,3.04,1.18);
                    A.Part(Gold,E*118.23,V,Height*.51,.21,.19,Height-6.93);
                    A.Part(LitGold,E*118.84,V,2.49,.51,1.09,.25);
                }
                for(int I=0;I<7;I++)
                    A.Part(I==0?LitGold:0xdf8222,E*110.,0.,Height+1.64+.49*I,
                           24.-2.*I,56.18-2.*I,.54);
            }
            A.Part(NightPane,0.,46.91,.53*Height,204.,1.27,Height-6.3);
            for(int J=-22;J<=22;J++)
                A.Part(Stone,J*4.51,48.,Height*.5,1.36,1.82,Height-2.8);
            A.Part(Stone,0.,19.2,Height+1.,210.,62.3,2.44);
            A.Part(LitGold,0.,50.43,Height+.95,210.,.23,.41);
            A.Part(Stone,0.,5.,Height+3.64,134.,71.,6.04);
            A.Part(LitGold,0.,40.72,Height+6.47,134.31,.33,.28);
            for(int J=0;J<11;J++) A.Part(Stone,0.,60.-J*.69,.167*J,113.,11.36,.37);
            for(int J=-9;J<=9;J++)
            {
                const double X=J*5.62;
                A.Part(Stone,X,56.,Height*.5+1.15,1.85,1.85,Height-1.37,D<0?Round:Block);
                for(double H:{2.11,Height-.65})A.Part(Cream,X,56.,H,2.49,2.49,1.19);
                A.Part(LitGold,X,57.42,2.25,.75,.31,.16);
            }
            A.Part(Stone,0.,51.,Height+1.29,109.,17.,3.19);
            A.Part(LitGold,0.,59.57,Height+2.61,109.,.19,.28);
            A.Part(LitGold,0.,59.57,Height-.12,109.,.27,.19);
            for(int J=0;J<9;J++)A.Part(0xdf8222,0.,48.,Height+3.02+J*.4,111.-J*1.8,24.-J*2.4,.55);
        }
        // Low granite parterres, stone paving and bronze ground lights.
        for(int J=-15;J<=15;J++)Box(Iron,7900.+J*9.,83.,.044,.08,139.,.028);
        for(int J=0;J<15;J++)Box(Iron,7900.,14.+J*7.5,.044,258.,.086,.028);
        for(int D:{-1,1})for(int J=-11;J<=11;J++)
        {
            const double S=7900.+J*20.,Y=D*14.72;
            if(FMath::Abs(J)<2)continue;
            Box(Iron,S,Y,.22,14.72,2.46,.61);
            Box(Stone,S,Y,.51,14.78,2.57,.13);
            Box(Pine,S,Y,.74,14.47,2.36,.41);
            for(int E:{-1,1})Box(0xffc05a,S+4.75*E,Y-D*1.31,.49,1.91,.068,.057);
            for(int K=-5;K<=5;K++)
            {
                Crown(P(S+K*1.28,Y,.74),.99,.87+.17*FMath::Cos(K*2.+J));
                for(int E:{-1,1})
                {
                    const double H=1.02+.09*FMath::Sin(double(K*13+E+J));
                    Box((K+J)%4?Wall:0xdf8222,S+K*1.28+E*.29,Y-D*.91,H,.81,.72,.36,0.,0.,0.,Ball);
                }
            }
            for(int K:{-1,1})
            {
                const double X=S+K*8.27;
                Box(Iron,X,Y,.57,.31,.39,1.37);
                Box(LitWhite,X,Y,1.14,.34,.43,.28);
                Box(Gold,X,Y,1.31,.41,.47,.075);
            }
        }
        for(int J=-9;J<=9;J++)
        {
            const double S=7900.+J*14.;
            Crown(P(S,158.,-.26),7.31,13.+3.3*FMath::Sin(J*3.4));
            if(J%3==0)continue;
            const double H=24.+J%3*4.13;
            Box(NightPane,S,192.+J%2*11.,H*.5-.32,13.66,23.,H);
        }
        for(int E:{-1,1})for(int J=0;J<9;J++)
        {
            const double S=7900.+E*(82.+J*18.2);
            const double Y=J<4?31.:27.;
            Crown(P(S+5.,Y+5.,-.3),5.68,9.46+1.62*FMath::Cos(double(J)));
            Crown(P(S-5.,Y+4.96,-.23),4.85,7.31);
            if(J%2)continue;
            Box(Stone,S,Y,.55,1.39,1.38,1.27);
            Box(Iron,S,Y,5.34,.27,.27,9.44,0.,0.,0.,Round);
            Box(Iron,S,Y,9.92,3.17,.52,.37);
            for(int K=-2;K<=2;K++)
            {
                Box(Iron,S+K*.57,Y,10.58,.53,.41,1.09);
                Box(LitGold,S+K*.57,Y-.23,10.58,.41,.076,.88);
            }
        }
        CommitSurfaces();
        const FBjPlot Axis(*this,7900.,137.);
        for(int J=0;J<8;J++)Axis.Part(Stone,0.,0.,.51+J*.64,35.-J*2.57,28.-J*2.,1.03);
        Axis.Part(Stone,0.,0.,19.2,7.84,5.29,29.);
        Axis.Part(Cream,0.,2.68,19.9,5.6,.21,23.84);
        Axis.Part(Stone,0.,0.,34.,9.,6.31,1.67);
        Axis.Part(LitGold,0.,0.,34.96,9.16,6.47,.21);
        Axis.Part(Stone,0.,0.,36.,7.8,5.78,1.81);
        const FBjPlot Staff(*this,7900.,42.);
        Staff.Part(Stone,0.,0.,.66,13.,13.,1.34);
        Staff.Part(Zinc,0.,0.,14.59,.25,.25,29.5,Round);
        Staff.Part(LitGold,0.,0.,29.39,.49,.49,.49,Ball);
        for(int I=0;I<12;I++)
        {
            auto Flag=[&](int J,double H){
                const double T=J/12.;
                return Staff.Pt(T*5.,.48*FMath::Sin(T*9.),29.1-H-.73*T+.18*FMath::Sin(T*7.));
            };
            Surfaces.FindOrAdd(Wall).Face(Flag(I,0.),Flag(I,3.33),Flag(I+1,3.33),Flag(I+1,0.),0.,1.,1.,true);
        }
        CommitSurfaces();
        BeijingGate();
    }

    void BeijingFlyover(double S,double Degrees,bool Walk)
    {
        const FBjPlot A(*this,S,0.,Degrees);
        const double Half=Walk?2.76:8.41,Length=Walk?86.:245.,Z=Walk?7.52:8.68;
        A.Part(Iron,0.,0.,Z,Half*2.,Length,Walk?.62:1.36);
        if(Walk)
        {
            A.Part(NightPane,0.,0.,Z+1.88,Half*2.-.21,Length,3.28);
            A.Part(Cream,0.,0.,Z+3.72,Half*2.+1.13,Length+.34,.51);
            for(int I=-13;I<=13;I++)
                A.Part(Zinc,0.,I*3.2,Z+1.91,Half*2.+.16,.145,3.45);
        }
        for(int Sign:{-1,1})
        {
            A.Part(Zinc,Sign*Half,0.,Z+.41,.31,Length,.81);
            A.Part(Walk?LitGold:LitIce,Sign*(Half+.21),0.,Z+.23,.15,Length,.112);
            if(Walk)
            {
                A.Part(LitGold,Sign*Half,0.,Z+3.21,.24,Length,.154);
                for(int I=0;I<=18;I++)
                    A.Part(Cream,I*.48+3.18,Sign*31.,Z-.39*I,.53,3.2,.46);
            }
            else
            {
                A.Part(Zinc,Sign*Half,0.,Z+1.48,.13,Length,.097);
                for(int I=-40;I<=40;I++)
                    A.Part(Iron,Sign*Half,I*3.,Z+1.19,.089,.087,.69);
                for(int J=-5;J<=5;J++)
                {
                    const double Off=18.*J+6.;
                    A.Part(Iron,Sign*Half,Off,Z+4.42,.17,.17,8.02);
                    A.Line(Zinc,Sign*Half,Off,Z+8.31,Sign*(Half-2.43),Off,Z+8.95,.13);
                    A.Part(LitGold,Sign*(Half-2.51),Off,Z+8.97,1.36,.36,.16);
                }
            }
            for(int J=0;J<(Walk?2:5);J++)
            {
                const double Y=Sign*(17.58+J*(Walk?20.:24.));
                A.Part(0xb9ada2,0.,Y,Z*.46,Walk?1.86:3.26,2.21,Z*.94);
                A.Part(Zinc,0.,Y,Z-1.,Half*1.91,2.68,1.31);
                A.Part(LitGold,0.,Y,Z-1.74,Half*1.22,1.47,.14);
            }
        }
        if(!Walk)for(int J=-3;J<=3;J++)A.Part(LitWhite,0.,J*4.,Z-.73,8.7,.19,.09);
    }

    void BeijingClock()
    {
        const FBjPlot A(*this,5235.,-51.);
        A.Part(NightPane,0.,0.,14.21,139.,37.,28.58);
        for(double H:{.9,6.28,25.18,28.48})
        {
            A.Part(0xe8cfaa,0.,0.,H,140.16,38.45,.71);
            A.Part(LitGold,0.,19.29,H+.35,140.16,.17,.13);
        }
        for(int I=-14;I<=14;I++) A.Part(Cream,I*4.74,18.6,15.,1.46,1.21,25.);
        A.Part(0xe8cfaa,0.,10.,25.,19.,21.4,50.);
        A.Part(NightPane,0.,20.84,20.,14.84,.53,37.);
        for(int I=-2;I<=2;I++) A.Part(Cream,I*2.85,21.31,20.,1.15,.87,38.84);
        for(int D:{-1,1}) A.Part(LitGold,D*8.,20.8,20.,.19,.38,39.);
        A.Part(Iron,0.,21.,44.36,9.76,1.36,9.76,Ball);
        A.Part(LitWhite,0.,21.4,44.36,9.22,.98,9.22,Ball);
        for(int I=0;I<12;I++)
        {
            const double T=I*UE_PI/6.;
            A.Line(Navy,3.49*FMath::Cos(T),22.01,44.36+3.49*FMath::Sin(T),
                       4.13*FMath::Cos(T),22.01,44.36+4.13*FMath::Sin(T),.21);
        }
        A.Line(Navy,0.,22.1,44.36,2.94,22.1,46.12,.19);
        A.Line(Navy,0.,22.1,44.36,-2.13,22.1,45.66,.28);
        for(int J=0;J<4;J++)A.Part(J%2?LitGold:Iron,0.,10.,50.+J*.41,21.-J,23.-J,.44);
        A.Part(Iron,0.,10.,57.,.18,.19,13.);
        A.Part(LitRed,0.,10.,63.67,.46,.46,.46,Ball);
    }

    void BeijingTowers()
    {
        // Interlocking cantilever and diagonal steel exoskeleton at Guomao.
        const FBjPlot Loop(*this,13750.,-128.,-12.);
        for(int E:{-1,1})
        {
            auto Edge=[&](double U,double V,double T)
            {
                return Loop.Pt(E*(58.-22.*T)+U,E*21.+V,T*188.);
            };
            const FVector Bottom=Edge(0.,0.,0.),Top=Edge(0.,0.,1.);
            const double Pitch=E*FMath::RadiansToDegrees(FMath::Atan2(22.,188.));
            Solid(NightPane,Block,(Bottom+Top)*.5,FVector(46.,44.,190.),
                  Loop.Rotation*FRotator(Pitch,0.,0.).Quaternion());
            for(int K=0;K<12;K++)
            {
                const double T=K/12.,U=(K+1)/12.;
                for(int J=-1;J<=1;J+=2)
                {
                    Bar(Zinc,Edge(-23.*J,22.4,T),Edge(23.*J,22.4,U),1.02);
                    Bar(Iron,Edge(-23.5,-22.*J,T),Edge(-23.5,22.*J,U),.97);
                }
            }
            Bar(LitIce,Edge(-23.51,22.5,0.),Edge(-23.51,22.5,1.),.59);
        }
        Loop.Part(NightPane,0.,0.,184.,118.,86.,29.);
        Loop.Part(LitIce,0.,0.,198.54,118.5,86.5,.61);
        Loop.Part(Iron,0.,0.,168.,118.2,86.21,3.9);
        Loop.Part(NightPane,0.,0.,10.,174.,115.,20.);
        for(int I=-5;I<=5;I++)
            Loop.Line(Zinc,I*10.-5.,43.31,170.,I*10.+5.,43.31,198.,1.1);
        // Hourglass section of the China Zun skyline, stepped at floor plates.
        const FBjPlot Zun(*this,14420.,-184.,8.);
        auto Radius=[](double T){return 31.8+17.*FMath::Square((T-.56)*1.87);};
        for(int I=0;I<40;I++)
        {
            const double T=I/40.,U=(I+1)/40.,R1=Radius(T),R2=Radius(U);
            const double W=R1+R2,H=10.2;
            Zun.Part(NightPane,0.,0.,(I+.5)*H,W,W,H+.04);
            Zun.Part(Iron,0.,0.,I*H,W+.37,W+.37,.56);
            for(int D:{-1,1})for(int E:{-1,1})
                Zun.Line(LitIce,D*R1,E*R1,I*H,D*R2,E*R2,(I+1)*H,.96);
        }
        for(int J=0;J<7;J++)
            Zun.Part(J==6?LitGold:J%2?LitIce:NightPane,0.,0.,408.+J*2.,87.+J,87.+J,J%2||J==6?.53:3.8);
        const FBjPlot Spire(*this,14826.,98.);
        for(int J=0;J<5;J++)
        {
            const double W=73.-J*8.;
            Spire.Part(NightPane,0.,0.,24.8+J*49.6,W,W,49.6);
            Spire.Part(LitGold,0.,0.,49.6+J*49.6,W+.51,W+.51,.48);
            for(int I=-3;I<=3;I++)Spire.Part(Zinc,I*W*.147,W*.5,24.8+J*49.6,.39,.46,49.6);
        }
        Spire.Part(Zinc,0.,0.,261.,1.26,1.26,28.);
        Spire.Part(LitRed,0.,0.,275.,.91,.91,.93,Ball);
    }

    void BeijingShopName(const FBjPlot& A,const TCHAR* Label,double X,double Y,double Z)
    {
        auto* Text=NewPart<UTextRenderComponent>();
        Text->SetRelativeLocationAndRotation(A.Pt(X,Y,Z),A.Rotation*FRotator(0.,90.,0.).Quaternion());
        Text->SetWorldSize(62.f);
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetText(FText::FromString(FString(Label)));
        Text->SetTextRenderColor(FColor(253,229,188));
        Text->SetCastShadow(false);
        Text->SetCullDistance(13500.f);
        Text->RegisterComponent();
    }

    void BeijingArcade(const FBjPlot& A,int D,double W,double F,int Type,Ink Trim,bool Hero)
    {
        // Metal jambs, recessed shopfronts and an interrupted colonnade.
        // World-space windows start at pavement level. The shallow entry
        // steps stop clear of the public footway.
        const int Bays=FMath::Max(3,FMath::RoundToInt(W*2./13.9));
        const double Pitch=(W*2.-.42)/Bays;
        const int Door=Hero?Bays-2:Rand.RandRange(1,Bays-2);
        const int Side=D>0?1:-1;
        const Ink Bronze=0x9a7455;
        const Ink Mullion=Type%2?Iron:Bronze;
        A.Part(Iron,0.,0.,3.34,2.*W,2.*F,6.83);
        A.Part(Trim,0.,F+1.09,.072,W*2.+.58,2.93,.44);
        A.Part(Navy,0.,F+.45,4.45,W*2.+.19,1.17,1.08);
        A.Part(Zinc,0.,F+.41,5.11,W*2.+.56,1.31,.14);
        A.Part(Glass,0.,F+.2,5.83,W*2.-.31,.62,1.19);
        A.Part(Trim,0.,F+.18,6.61,W*2.+.93,1.07,.38);
        for(int I=0;I<Bays;I++)
        {
            const double X=Pitch*(I-(Bays-1)*.5);
            const bool Open=Hero||I==Door||Rand.FRand()>.23f;
            const double Setback=Open?R(.31,.69):.32;
            A.Part(Open?StoreGlass:Glass,X,F+Setback,2.02,Pitch-.32,.39,3.76);
            A.Part(Mullion,X-Pitch*.5,F+.66,3.35,.49,1.68,6.37);
            A.Part(Navy,X,F+Setback+.27,.47,Pitch-.11,.19,.37);
            for(int J=-1;J<=1;J++)
                A.Part(Iron,X+Pitch*.25*J,F+Setback+.26,2.21,.102,.15,3.44);
            if(I==Door)
            {
                const double Reach=Hero?4.83:R(3.14,4.69);
                for(int K=0;K<3;K++)
                    A.Part(K==2?Cream:Iron,X,F+Reach+.31-K*.46,.014+.106*K,Pitch+.51-K*.44,.51,.155);
                A.Part(Trim,X,F+Reach*.5,.058,Pitch-.2,Reach-.51,.54);
                A.Part(Navy,X,F+Reach*.51,4.01,Pitch+.14,Reach,.29);
                A.Part(Mullion,X,F+Reach,4.1,Pitch+.3,.17,.43);
                A.Part(0xffc05a,X,F+Reach+.11,3.97,Pitch-.15,.06,.053);
                A.Part(Glass,X,F+1.11,2.,3.23,.18,3.25);
                for(int E:{-1,1})
                {
                    A.Part(Bronze,X+E*.21,F+1.26,1.85,.074,.08,1.33);
                    A.Part(Trim,X+E*Pitch*.419,F+Reach-.44,2.05,.23,.32,3.72);
                    A.Part(LitWhite,X+E*Pitch*.32,F+Reach-.41,3.851,1.39,.12,.031);
                }
                if(Hero||Rand.FRand()<.105f)
                {
                    static const TCHAR* const Signs[]={TEXT("C O F F E E"),TEXT("G A L L E R Y"),TEXT("A T E L I E R"),TEXT("B O O K S"),TEXT("H O T E L"),TEXT("T E A")};
                    BeijingShopName(A,Signs[Hero?0:Type],X,F+1.092,4.67);
                }
            }
            else if(Open && (Hero||(I+Type)%3==0))
            {
                const Ink Fabric=Hero?0x803526:Type%2?0x193733:0x855341;
                A.Part(Fabric,X,F+1.97,3.67,Pitch-.64,2.41,.14);
                A.Part(Fabric,X,F+3.13,3.51,Pitch-.66,.14,.32);
                A.Part(0xe8cfaa,X,F+3.22,3.41,Pitch-.69,.059,.047);
                for(int E:{-1,1})A.Line(Iron,X+E*Pitch*.4,F+1.,4.41,X+E*Pitch*.4,F+3.08,3.77,.061);
            }
            else if(!Open)
                for(int J=0;J<4;J++)A.Part(Zinc,X,F+.58,1.17+J*.61,Pitch-.55,.13,.059);
            if(I==Door||Hero)A.Part(0xffc05a,X,F+1.07,4.92,Pitch*.79,.11,.078);
        }
        // End elevations are the side most visible from the chase camera.
        A.Part(StoreGlass,Side*(W+.2),.13,1.99,.49,F*2.-.65,3.83);
        A.Part(Navy,Side*(W+.42),0.,4.53,.98,F*2.+.97,1.25);
        A.Part(Mullion,Side*(W+.69),0.,3.91,.67,2.*F+.9,.132);
        for(int J=-4;J<=4;J++)
            A.Part(Mullion,Side*(W+.51),J*.24*F,2.01,.32,J%2?.091:.31,3.92);
        if(Type%3==1||Hero)
        {
            // Projecting slatted sunshade wraps around the corner.
            for(int K=0;K<5;K++)
                A.Part(Bronze,Side*(W+.95),F*.41,4.28+K*.26,1.92,F*1.22,.121);
            A.Part(0xffc05a,Side*(W+.88),F*.45,3.98,.14,F*1.04,.072);
        }
    }

    void BeijingBlock(double S,int D,double Width,int Style)
    {
        const bool Arcade=Style==1,Heritage=Style==2,East=Style==4;
        const bool Hero=S<65.&&S>=0.&&D>0;
        const int Type=Hero?2:Rand.RandRange(0,5);
        const Ink Trim=Heritage?0xe8cfaa:Type%3==0?Iron:Type%3==1?Zinc:Cream;
        const double Depth=R(19.,32.),W=Width*.5,F=Depth*.5;
        const double Front=Hero?23.8:R(24.,East?43.:36.);
        const double H=3.4*(Heritage?Rand.RandRange(4,8):Arcade?Rand.RandRange(5,10):
                       East?Rand.RandRange(6,17):Rand.RandRange(5,13));
        const FBjPlot A(*this,S,D*(Front+F),Hero?3.:R(-6.,6.));
        if(Heritage)
        {
            A.Part(NightPane,0.,0.,H*.5,Width,Depth,H);
            const int Qty=FMath::Max(5,FMath::RoundToInt(Width/4.3));
            for(int J=0;J<=Qty;J++)
                A.Part(Trim,-W+Width*J/Qty,F+.25,H*.46,.89,.91,H*.92);
            A.Part(Trim,0.,0.,H-1.41,Width+.61,Depth+.64,2.13);
            A.Part(Cream,0.,0.,H+1.86,Width*.51,Depth*.86,3.7);
            for(int J=0;J<5;J++)
                A.Part(J==0?0xffc05a:0xdf8222,0.,0.,H+3.73+.43*J,Width*.58-J*2.,Depth+.49-J*2.,.51);
            A.Part(Iron,0.,F+1.,2.48,Width*.34,2.41,4.96);
            A.Part(StoreGlass,0.,F+2.21,1.97,Width*.321,.23,3.86);
            A.Part(Trim,0.,F+3.1,4.33,Width*.39,6.27,.58);
            return;
        }
        BeijingArcade(A,D,W,F,Type,Trim,Hero);
        // Unequal wings leave roof gardens and service courts between the
        // streetwall and the tower. Floor plates are multiples of 3.4m.
        const int E=D>0?1:-1;
        const double Share=R(.54,.76),L=Width*Share;
        const double X=E*(Width-L)*.5,Other=-E*L*.5;
        const double Low=6.8+FMath::FloorToDouble((H-6.8)*R(.39,.81)/3.4)*3.4;
        const double Back=Type%3==0?4.9:Type==1?1.78:.51;
        A.Part(NightPane,X,-Back*.5,(H+6.8)*.5,L,Depth-Back,H-6.8);
        A.Part(NightPane,Other,-1.32,(Low+6.8)*.5,Width-L-.07,Depth-2.64,Low-6.8);
        A.Part(Trim,Other,-1.32,Low,Width-L+.23,Depth-2.34,.52);
        A.Part(Trim,X,-Back*.5,H,L+.45,Depth-Back+.53,.56);
        A.Part(Iron,X,-Back*.5,H+.5,L+.21,Depth-Back+.27,.55);
        A.Part(Trim,Other+E*(Width-L)*.31,-1.,Low+1.46,3.51,Depth*.51,2.74);
        if(Type==0||Type==3||Hero)
        {
            const double Wing=F*.61;
            A.Part(NightPane,E*(W-Wing*.96),F-Back,(H+6.8)*.5,Wing*1.94,10.,H-6.8,Round);
            A.Part(Iron,E*(W-Wing*.96),F-Back,6.73,Wing*1.98,10.25,.31,Round);
            A.Part(Trim,E*(W-Wing*.96),F-Back,H,Wing*2.,10.18,.47,Round);
            for(double Z=10.2;Z<H;Z+=6.8)
                A.Part(Iron,E*(W-Wing*.96),F-Back,Z,Wing*1.98,10.12,.21,Round);
        }
        if(Type<3)
        {
            for(double V=-L*.5;V<L*.5;V+=3.8)
                A.Part(Trim,X+V,F-Back+.31,.5*(H+6.8),.27,.69,H-6.8);
        }
        else
        {
            for(double Z=10.2;Z<H;Z+=3.4)
                A.Part(Type==4?Zinc:Iron,X,-Back*.5,Z,L+.53,Depth-Back+.58,.265);
        }
        if(Type==4||Arcade)
        {
            // Terraced upper gallery, lower steel fascia and partial awning.
            for(int J=0;J<3;J++)
            {
                const double Size=(Width-L)*(.87-J*.167);
                A.Part(J==1?Glass:NightPane,Other,J*1.01,Low+1.7+3.4*J,Size,Depth*.53,3.4);
                A.Part(Zinc,Other,J*1.01,Low+3.4+3.4*J,Size+.69,Depth*.53+.7,.31);
            }
        }
        if(Arcade||Type==3)
        {
            for(int J=-4;J<=4;J++)
                A.Angled(Trim,E*(W+.49),J*F*.162,.5*(H+6.8),1.41,.22,H-6.8,27.);
            return;
        }
        const double Rise=3.4*(East?Rand.RandRange(10,29):Rand.RandRange(3,13));
        const double T=R(.57,.88)*L;
        const double Shift=R(-.19,.19)*(L-T);
        const int Steps=Type==1?3:Type==5?2:1;
        const double StepH=3.4*FMath::Max(1.,FMath::FloorToDouble(Rise/(3.4*Steps)));
        for(int J=0;J<Steps;J++)
        {
            const double W0=T*(1.-J*.164),D0=(Depth-Back)*(.88-J*.112);
            const double H0=H+J*StepH,U=X+Shift-E*J*T*.062;
            A.Part(NightPane,U,-Back*.5,H0+.5*StepH,W0,D0,StepH);
            A.Part(Iron,U,-Back*.5,H0+StepH,W0+.71,D0+.81,.86);
            A.Part(Trim,U-E*W0*.39,-Back*.5,H0+StepH*.5,1.36,D0+.77,StepH);
            A.Part(Zinc,U+E*W0*.5,-Back*.5,H0+StepH*.5,.47,D0+.43,StepH);
        }
        const double Top=H+Steps*StepH;
        A.Part(Glass,X+Shift-E*T*.11,-Back*.5,Top+2.62,T*.47,(Depth-Back)*.33,5.22);
        if(Type==1||Type==5)
        {
            A.Part(Iron,X-E*T*.17,0.,Top+7.,.32,.32,13.3);
            A.Part(LitRed,X-E*T*.17,0.,Top+13.76,.36,.34,.39);
        }
        else for(int J=0;J<3;J++)
            A.Part(Zinc,X+Shift+T*.25,F*.46-J*F*.41,Top+1.19,T*.15,F*.26,2.52);
    }

    void BeijingBench(double X,double Y,double Facing)
    {
        for(int I=-1;I<=1;I++)
            Box(0xaf7a46,X,Y+I*.18,.43,2.44,.159,.067);
        for(int J=0;J<3;J++)
            Box(0x98693c,X,Y+Facing*.29,.61+.13*J,2.42,.061,.109);
        for(int E:{-1,1})
        {
            Box(Iron,X+E*.9,Y,.18,.096,.54,.5);
            Box(Iron,X+E*.9,Y+Facing*.32,.62,.087,.082,.62);
        }
    }
    void BeijingBusStop(double X,int D)
    {
        const double Y=D*13.42;
        Box(Iron,X,Y,.036,15.67,3.83,.25);
        Box(Cream,X,Y-D*1.85,.126,15.71,.18,.073);
        Box(Iron,X,Y,3.13,13.19,3.27,.19);
        Box(Zinc,X,Y,3.24,13.49,3.53,.054);
        Box(0x762a1c,X,Y-D*1.63,2.94,13.17,.19,.34);
        for(int I=-2;I<=2;I++)
        {
            Box(Iron,X+I*3.14,Y+D*1.23,1.58,.114,.19,2.93);
            Box(Zinc,X+I*3.14,Y,2.96,.107,3.01,.15);
        }
        for(int E:{-1,1})
        {
            Box(LitWhite,X+E*3.16,Y-D*.71,3.01,1.71,.16,.069);
            Box(Glass,X+E*1.57,Y+D*1.25,1.65,3.02,.084,2.37);
            Box(Navy,X+E*4.72,Y+D*1.14,1.67,2.98,.32,2.41);
            Box(StoreGlass,X+E*4.72,Y+D*.95,1.67,2.79,.13,2.16);
            BeijingBench(X+E*1.57,Y+D*.43,D);
        }
        Box(Iron,X-7.06,Y-D*1.25,1.44,.13,.13,2.96);
        Box(Snow,X-7.06,Y-D*1.25,2.16,.21,1.33,1.68);
        Box(0x802518,X-7.17,Y-D*1.25,2.59,.046,1.37,.61);
        for(int I=0;I<4;I++)
            Box(Iron,X-7.18,Y-D*1.25,1.53+.18*I,.057,1.12,.069);
    }
    void BeijingCycles(double X,int D)
    {
        // Docked commuter bikes, set back behind the pedestrian kerb.
        for(int I=0;I<4;I++)
        {
            if(I==2&&D<0)continue;
            const FBjPlot B(*this,X+I*.99,D*12.92,R(51.,60.));
            const Ink Frame=I==1?Teal:Gold;
            for(int E:{-1,1})
            {
                auto Rim=[&](int J) {
                    const double T=J*UE_TWO_PI/12.;
                    return B.Pt(.55*E+.326*FMath::Cos(T),0.,.258+.326*FMath::Sin(T));
                };
                for(int J=0;J<12;J++)
                    Bar(Iron,Rim(J),Rim(J+1),.046);
                B.Line(Frame,.55*E,0.,.255,-.116,0.,.3,.05);
            }
            B.Line(Frame,-.55,0.,.255,-.22,0.,.77,.046);
            B.Line(Frame,-.09,0.,.26,-.22,0.,.78,.073);
            B.Line(Frame,-.12,0.,.34,.42,0.,.69,.111);
            B.Line(Zinc,.55,0.,.26,.35,0.,.99,.063);
            B.Part(Iron,.35,0.,.965,.076,.55,.073);
            B.Part(Iron,-.21,0.,.82,.28,.196,.078);
            B.Part(Navy,.61,0.,.74,.31,.39,.18);
            B.Part(Frame,.61,0.,.83,.35,.43,.042);
            B.Part(Iron,.49,0.,.12,.31,.25,.42);
        }
    }
    void BeijingCafe(double X,int D)
    {
        const double Y=D*18.86;
        for(int I=-1;I<=1;I++)
        {
            const double U=X+I*3.59;
            Box(Iron,U,Y,.31,.121,.12,.97,0.,0.,0.,Round);
            Box(0xa3794e,U,Y,.78,.94,.94,.073,0.,0.,0.,Round);
            for(int E:{-1,1})
            {
                Box(0x784129,U+E*.86,Y,.46,.486,.53,.083);
                Box(0x784129,U+E*1.08,Y,.72,.078,.54,.52);
                for(int F:{-1,1})Box(Iron,U+E*.86,Y+F*.211,.18,.394,.063,.52);
            }
            if(I==0)continue;
            Box(Zinc,U,Y,1.41,.067,.067,3.1);
            const Ink Cloth=D<0?0x5d4532:0x963b27;
            const int Segments=10;
            for(int K=0;K<Segments;K++)
            {
                auto Rim=[&](int J,double H){
                    const double T=J*UE_TWO_PI/Segments;
                    return P(U+1.52*FMath::Cos(T),Y+1.52*FMath::Sin(T),H);
                };
                const FVector Tip=P(U,Y,2.94);
                Surfaces.FindOrAdd(Cloth).Face(Tip,Rim(K,2.36),Rim(K+1,2.36),Tip,0.,1.,1.,true);
                Surfaces.FindOrAdd(Cloth).Face(Rim(K,2.2),Rim(K,2.36),Rim(K+1,2.36),Rim(K+1,2.2),0.,1.,1.,true);
            }
        }
    }
    void Beijing()
    {
        Rand.Initialize(518379);
        BeijingSquare();
        BeijingClock();
        BeijingTowers();
        BeijingFlyover(620.,-16.,false);
        BeijingFlyover(3740.,7.,true);
        BeijingFlyover(9560.,-6.,true);
        BeijingFlyover(11690.,19.,false);
        BeijingFlyover(15240.,-21.,false);
        auto Crossing=[](double X,double Margin)
        {
            for(double S:{620.,3740.,9560.,11690.,15240.})
                if(FMath::Abs(X-S)<Margin)return true;
            return false;
        };
        for(int D:{-1,1})
        {
            if(D>0)BeijingBlock(23.,D,64.,0);
            for(double S=D>0?63.:-66.;S<Path.Length()+100.;)
            {
                const int Style=S<2710.?0:S<5150.?1:S<9170.?2:S<10210.?1:S<12250.?3:4;
                const double L=Style==2?R(67.,119.):Style==1?R(41.,76.):R(36.,86.);
                const double X=S+L*.5;
                S+=L+R(9.,23.)+(Rand.FRand()<.11f?R(12.,33.):0.);
                if(Crossing(X,L*.5+38.)||(D<0&&FMath::Abs(X-5235.)<L*.5+79.))continue;
                if(D<0&&X>6510.&&X<9080.)continue;
                if(D>0&&X>6980.&&X<8330.)continue;
                if(D<0&&FMath::Abs(X-13750.)<134.)continue;
                BeijingBlock(X,D,L,Style);
            }
            for(double S=-120.;S<16450.;S+=R(77.,129.))
            {
                if((S>=6150.&&S<=9240.)||Crossing(S,84.))continue;
                if(D<0&&(FMath::Abs(S-13750.)<156.||FMath::Abs(S-14420.)<125.))continue;
                if(D>0&&FMath::Abs(S-14826.)<94.)continue;
                const FBjPlot B(*this,S,D*R(116.,195.),R(-23.,24.));
                const double Height=R(61.,S<2700.?164.:S<11510.?109.:245.);
                const double Width=R(37.,69.),Depth=R(41.,65.);
                const int Kind=Rand.RandRange(0,3);
                const double Riser=R(.47,.77)*Height;
                B.Part(NightPane,0.,0.,Riser*.5,Width,Depth,Riser);
                B.Part(Iron,0.,0.,Riser,Width+1.,Depth+.67,.83);
                const double Offset=R(-.145,.145)*Width,Upper=Height-Riser;
                const Shape Form=Kind==1?Round:Block;
                B.Part(NightPane,Offset,0.,Riser+Upper*.5,Width*.72,Depth*.81,Upper,Form);
                B.Part(Kind==1?0xe8cfaa:Zinc,Offset,0.,Height,Width*.72+.91,Depth*.81+.58,1.06,Form);
                B.Part(Iron,Offset,0.,Height+2.2,Width*.45,Depth*.49,4.11,Form);
                if(Kind==2)
                {
                    B.Angled(NightPane,Offset,Depth*.26,Riser*.446,Width*.87,Depth*.62,Riser*.91,-16.);
                    B.Angled(Iron,Offset,Depth*.26,Riser*.905,Width*.89,Depth*.64,1.24,-16.);
                }
                if(Kind==3)
                {
                    B.Part(Zinc,0.,0.,Height+12.,.55,.53,21.);
                    B.Part(LitRed,0.,0.,Height+22.63,.71,.69,.83);
                }
            }
        }
        // Break street planting into short cullable blocks and leave the
        // open sight lines to the palace and the ceremonial forecourt.
        for(int K=0;K<16000;K+=320)
        {
            for(int D:{-1,1})for(int S=K+20;S<K+320;S+=40)
            {
                if(!Crossing(S,13.))BeijingLights(S,D);
                if(S>7640&&S<8150)continue;
                if(Crossing(S,24.))continue;
                const bool Park=S>6440&&S<9020;
                const bool Cafe=!Park&&((D==1&&S==20)||Rand.FRand()<.036f);
                const bool Station=!Park&&!Cafe&&((S+(D>0?120:0))%360==60);
                const double Y=D*(Park?19.4:R(15.48,16.91));
                const int Count=Park?4:Cafe?1:Rand.RandRange(1,3);
                for(int I=0;I<Count;I++)
                {
                    const double X=Station?S-15.+I*5.21:Cafe?S+14.81:S-16.+I*38./Count+R(-2.1,2.1);
                    const double H=R(6.2,Park?14.61:12.74);
                    Crown(P(X,Y+R(-.82,.82),-.18),H*R(.33,.47),H);
                    if(I==0&&Park)Crown(P(X+4.,Y+D*7.,-.14),5.68,H*1.22);
                }
                if(Cafe)BeijingCafe(S+1.5,D);
                if(Station)BeijingBusStop(S+8.,D);
                // Interrupt the planting beds at driveways and transit stops.
                // Dark stone copings replace continuous light strips.
                const int Layout=Park?1:Station?0:Cafe?3:Rand.RandRange(0,4);
                if(Layout<=2)
                {
                    const double L=Layout==0?R(8.7,12.9):R(14.5,22.3);
                    const double X=S+(Layout==0?-11.95:R(-4.,4.));
                    const double V=D*R(12.24,13.31);
                    const double H=R(.31,.74);
                    Box(Iron,X,V,H*.5-.05,L,1.93,H+.11);
                    Box(0xe8cfaa,X,V,H,L+.111,2.04,.111);
                    Box(Pine,X,V,H+.16,L-.23,1.8,.297);
                    const int N=FMath::CeilToInt(L*.54);
                    for(int I=0;I<N;I++)
                        Crown(P(X-L*.5+(I+.5)*L/N,V,H+.08),R(.98,1.48),R(.68,1.18));
                    if(!Park&&Layout==2)
                        for(int E:{-1,1})Box(0xffc05a,X+E*L*.38,V-D*1.01,H-.131,1.62,.07,.063);
                }
                else
                {
                    const double X=S+R(-6.,3.);
                    if(Cafe||S%400==20)BeijingCycles(S-15.,D);
                    BeijingBench(X,12.64*D,D);
                    Box(Iron,X-2.67,12.84*D,.48,.62,.61,1.14);
                    Box(Zinc,X-2.67,12.84*D,1.09,.67,.63,.108);
                    Box(Navy,X-2.67,12.51*D,.96,.41,.071,.13);
                    if(Layout==4)BeijingBench(X+4.15,12.64*D,D);
                    if(Cafe)
                    {
                        for(int E:{-1,1})
                        {
                            Box(0x684738,S+E*6.18,D*16.73,.51,1.25,1.53,1.23);
                            Crown(P(S+E*6.18,D*16.73,1.04),1.21,1.69);
                        }
                    }
                }
                if(!Park&&!Station&&S%200==60)
                {
                    for(int I=0;I<5;I++)
                    {
                        Box(Iron,S+10.+1.68*I,D*11.47,.34,.18,.18,.91,0.,0.,0.,Round);
                        Box(Cream,S+10.+1.68*I,D*11.47,.69,.185,.185,.092,0.,0.,0.,Round);
                    }
                }
            }
            CommitSurfaces();
        }
    }
