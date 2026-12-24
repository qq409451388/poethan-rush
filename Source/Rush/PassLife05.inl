    // Short sightline breaks in the existing forest. Coordinates are road
    // stations, not world X, so both verges stay clear through switchbacks.
    static bool PassClearing(double S)
    {
        constexpr double Sites[][2]={{815.,11.},{1390.,31.},{2654.,18.},{3220.,54.},
            {4300.,14.},{5430.,26.},{6450.,27.},{7020.,22.},{8820.,24.}};
        for(const auto& Site:Sites)if(FMath::Abs(S-Site[0])<=Site[1])return true;
        return false;
    }
    struct FPassPlot
    {
        FCourse& C;
        double S;
        FVector O;
        FQuat Q;
        FPassPlot(FCourse& In,double Station):C(In),S(Station),O(In.P(S,0,0)),
            Q(FRotator(0.,In.Yaw(S),0.).Quaternion()){}
        FVector Pt(double X,double Y,double Z)const
        {
            return O+Q.RotateVector(FVector(X,Y,Z)*100.);
        }
        void Piece(Ink K,double X,double Y,double Z,double L,double W,double H,
                   Shape Mesh=Block,double Turn=0.,double Roll=0.,double Pitch=0.)const
        {
            C.Solid(K,Mesh,Pt(X,Y,Z),FVector(L,W,H),Q*FRotator(Pitch,Turn,Roll).Quaternion());
        }
        void Rod(Ink K,double U,double V,double W,double X,double Y,double Z,double Size)const
        {
            C.Bar(K,Pt(U,V,W),Pt(X,Y,Z),Size);
        }
        void Pier(Ink K,double X,double Y,double Top,double Width,double Depth)const
        {
            const double Bottom=FMath::Min(Top-1.,C.MtFoot(S+X,Y)-3.4+
                C.Path.Elevation(S+X)-C.Path.Elevation(S));
            Piece(K,X,Y,(Bottom+Top)*.5,Width,Depth,Top-Bottom);
        }
    };
    void PassCableway()
    {
        constexpr Ink Cable=0x282f31, Truss=0x546c68;
        FPassPlot A(*this,815.);
        // The uphill bank is about 19 metres above the road here. The two
        // truss towers and the curved haul ropes share the same endpoints.
        for(int End=0;End<2;++End)
        {
            const double Y=End?26.:-35.,H=End?34.:14.;
            const double Foot=MtFoot(815.,Y)+2.;
            A.Pier(0x706e63,0,Y,Foot,5.5,4.9);
            for(int E:{-1,1})
            {
                for(int J:{-1,1})A.Rod(Truss,E*2.,Y+J*1.8,Foot,E*.8,Y+J*.61,H,.31);
                const int Count=End?5:8;
                for(int J=0;J<Count;++J)
                {
                    const double T=J/double(Count),B=(J+1.)/Count;
                    const double Z=Foot+(H-Foot)*T;
                    A.Rod(Zinc,-2.+1.2*T,Y+E*(1.8-1.19*T),Z,2.-1.2*B,Y+E*(1.8-1.19*B),Foot+(H-Foot)*B,.11);
                    A.Rod(Truss,-2.+1.2*T,Y+E*(1.8-1.19*T),Z,2.-1.2*T,Y+E*(1.8-1.19*T),Z,.16);
                }
                A.Piece(Iron,E*2.1,Y,H,.37,2.4,.39);
                A.Piece(0xbf3923,E*2.62,Y,H+.36,.33,.31,.32,Round);
            }
            A.Piece(Zinc,0,Y,H-.29,5.9,1.74,.72);
        }
        auto CableHeight=[](double T){return 14.+20.*T-17.*T*(1.-T);};
        for(int E:{-1,1})
        {
            const double X=E*2.1;
            for(int J=0;J<30;++J)
            {
                const double T=J/30.,B=(J+1)/30.;
                A.Rod(Cable,X,-35.+T*61.,CableHeight(T),X,-35.+B*61.,CableHeight(B),.096);
            }
            for(double T:{E<0?.32:.14,E<0?.87:.625})
            {
                const double Y=-35.+T*61.,Z=CableHeight(T);
                const Ink Color=E<0?0xc8391e:0xe69b23;
                A.Piece(Cable,X,Y,Z,.19,.83,.15);
                A.Rod(Iron,X,Y,Z,X+.54,Y,Z-.77,.133);
                A.Rod(Iron,X+.54,Y,Z-.77,X,Y,Z-1.84,.149);
                A.Piece(Iron,X,Y,Z-1.85,2.39,2.35,.19);
                A.Piece(Color,X,Y,Z-2.04,2.48,2.43,.24);
                A.Piece(Glass,X,Y,Z-2.77,2.31,2.29,1.27);
                A.Piece(Color,X,Y,Z-3.73,2.32,2.33,.69);
                A.Piece(Cable,X,Y,Z-4.12,2.14,2.17,.12);
                for(int Sign:{-1,1})
                {
                    for(int J=-1;J<=1;++J)
                        A.Piece(Cable,X+1.143*Sign,Y+J*1.112,Z-2.78,.079,.072,1.25);
                    A.Piece(Cream,X+1.17*Sign,Y,Z-3.52,.029,2.19,.102);
                }
            }
        }
    }
    void PassMarket()
    {
        constexpr Ink Timber=0x59301f, Tiles=0x374147;
        constexpr Ink Cloth[]={0xc74325,0x345c51,0xe6b160,0xa63624,0xcfb989,0x386169,0xa53323};
        for(int J=0;J<7;++J)
        {
            FPassPlot A(*this,1369.+7.*J);
            const double H=3.75+(J%3)*.46;
            A.Pier(0x736a5d,0,-14.,.61,7.62,11.5);
            A.Piece(0xb5a794,0,-14.,.704,7.64,11.68,.21);
            A.Piece(J%2?Cream:0xc5b7a3,0,-15.6,(H+.8)*.5,6.31,6.91,H-.8);
            for(int E:{-1,1})
            {
                A.Piece(Tiles,0,-15.6+E*2.,H+.5,6.94,4.36,.25,Block,0.,E*18.);
                A.Piece(Timber,E*3.06,-12.08,(H+.77)*.5,.20,.29,H-.76);
                A.Piece(Timber,E*2.86,-8.85,2.05,.102,.117,2.5);
                A.Piece(0xe63821,E*2.43,-8.61,2.86,.45,.45,.58,Ball);
                A.Piece(0xeaa943,E*2.43,-8.61,2.47,.069,.069,.29,Round);
            }
            A.Piece(Tiles,0,-15.6,H+1.23,.38,.38,7.14,Round,0.,0.,90.);
            A.Piece(Timber,0,-12.03,2.37,5.85,.22,3.02);
            for(int I=-2;I<=2;++I)
                A.Piece(Glass,I*1.057,-11.91,2.34,.971,.078,2.44);
            A.Piece(Cloth[J],0,-10.34,3.41,5.95,3.85,.114,Block,0.,9.);
            A.Piece(Cloth[J],0,-8.48,2.997,5.96,.086,.29);
            A.Piece(Timber,0,-9.5,1.29,5.21,1.38,.93);
            for(int I=-2;I<=2;++I)
            {
                A.Piece(0x9b7049,I*1.01,-9.46,1.86,.94,1.11,.27);
                for(int K=0;K<3;++K)
                    A.Piece((I+J)%2?0xcc461e:0xdd8a29,I*1.01+(K-1)*.266,-9.31,2.036,.27,.39,.245,Ball);
            }
        }
    }
    void PassGallery()
    {
        // Follow both verge elevations, including through the tight turn.
        // All columns are beyond the guardrail and the soffit clears 6 m.
        constexpr Ink Concrete=0x8b8981, Charcoal=0x353634;
        for(int J=0;J<=16;++J)
        {
            const double S=3172.+6.*J;
            for(int E:{-1,1})
            {
                const double Y=6.82*E;
                Box(Concrete,S,Y,3.,.75,.82,7.2);
                Bar(Concrete,P(S,Y,4.98),P(S,E*5.42,6.48),.81,.71);
                if(J==0||J==16)
                    for(int I=0;I<8;++I)
                        Box(I%2?Charcoal:0xf5b029,S,Y,.89+I*.24,.78,.844,.239);
            }
            Box(Charcoal,S,0,6.55,.54,14.34,.43);
            Box(Lamp,S,0,6.29,.13,3.5,.095);
            if(J==16)break;
            for(int E:{-1,1})
            {
                const double Y=E*7.5;
                Bar(Concrete,P(S,Y,7.21),P(S+6.,Y,7.21),.59,1.23);
                Bar(Iron,P(S,Y,7.97),P(S+6.,Y,7.97),.19,.21);
            }
            auto& Roof=Surfaces.FindOrAdd(Concrete);
            Roof.Face(P(S,-7.54,7.32),P(S,7.54,7.32),P(S+6.,7.54,7.32),P(S+6.,-7.54,7.32));
            Roof.Face(P(S,7.54,6.71),P(S,-7.54,6.71),P(S+6.,-7.54,6.71),P(S+6.,7.54,6.71));
            if(J==0||J==15)
                Box(Concrete,J==0?S:S+6.,0,7.15,.38,15.47,.96);
        }
        CommitSurfaces();
    }
    void PassFootbridge()
    {
        FPassPlot A(*this,4300.);
        constexpr Ink RedOxide=0xba4128, Frame=0x502c24;
        for(int Side:{-1,1})
        {
            const double Y=Side*12.;
            A.Pier(0x665f55,0.,Y,7.88,3.92,1.69);
            for(int E:{-1,1})
            {
                A.Piece(RedOxide,E*1.47,Y,11.87,.46,.63,8.48);
                A.Piece(0xc9904a,E*1.47,Y,16.18,.61,.75,.21);
            }
            A.Piece(RedOxide,0.,Y,15.25,3.28,.59,.44);
            A.Piece(RedOxide,0.,Y,12.83,3.28,.59,.28);
        }
        A.Piece(Frame,0.,0.,8.05,2.8,44.4,.31);
        for(int E:{-1,1})
        {
            const double X=E*1.47;
            auto CableAt=[](double Y){return 10.25+5.75*Y*Y/144.;};
            for(int I=-12;I<=12;++I)
            {
                A.Rod(Iron,X,I,8.11,X,I,CableAt(I),.064);
                if(I<12)A.Rod(RedOxide,X,I,CableAt(I),X,I+1.,CableAt(I+1.),.157);
            }
            A.Rod(RedOxide,X,-12.,16.,X,-22.,8.17,.182);
            A.Rod(RedOxide,X,12.,16.,X,22.,8.17,.182);
            for(int J=0;J<2;++J)A.Piece(J?RedOxide:Iron,X,0.,8.58+.63*J,.083,44.34,.093);
            for(int J=-22;J<=22;J+=2)
            {
                A.Piece(Iron,X,J,8.63,.073,.097,1.25);
                if(J%4==0)A.Piece(0xf1a22d,X,J,7.88,.28,.27,.24,Ball);
            }
        }
        // Stair landing on the rising bank and a braced view tower over the ravine.
        A.Pier(0x6a6155,0.,21.8,8.07,4.44,3.33);
        A.Piece(Frame,0.,-22.,8.04,5.7,5.7,.38);
        for(int E:{-1,1})for(int D:{-1,1})
        {
            const double X=2.34*E,Y=-22.+2.34*D;
            A.Pier(Iron,X,Y,8.17,.37,.38);
            A.Rod(Frame,X,Y,.06,-X,Y,7.92,.19);
            A.Rod(Frame,X,Y,.06,X,-22.-2.34*D,7.92,.19);
        }
    }
    void PassTerraces()
    {
        constexpr Ink Stone=0x777162;
        for(int Tier=0;Tier<5;++Tier)
        {
            const double Y=8.56+Tier*2.72;
            const double Deck=1.85+Tier*2.55;
            for(int D:{-1,1})
            {
                const double S=5430.+D*(7.53-.34*Tier);
                const double Length=12.53-Tier*.68;
                Box(Stone,S,Y,Deck-3.11,Length,2.86,6.22);
                Box(0x9d9278,S,Y,Deck,Length+.11,2.93,.18);
                for(int J=0;J<6;++J)
                {
                    const double T=S+Length*(J-2.5)/6.;
                    Box((J+Tier)%2?0x597030:0x405d32,T,Y-.31,Deck+.39,
                        Length*.218,1.81,1.02+.09*FMath::Sin(T),0.,0.,0.,Ball);
                }
            }
            for(int J=0;J<10;++J)
            {
                const double From=Tier==0?.0:Deck-2.55;
                const double H=FMath::Lerp(From,Deck,(J+1)*.1);
                Box(0x9d9278,5430.,Y-1.61+J*.272,H-.82,2.41,.281,1.64);
            }
            for(int D:{-1,1})
            {
                const double X=5430.+D*1.21;
                const double Z=Tier==0?.89:Deck-1.66;
                Box(0x6f4a32,X,Y-1.61,Z-.53,.108,.108,1.11);
                Bar(0x6f4a32,P(X,Y-1.61,Z),P(X,Y+1.11,Deck+.89),.118);
            }
        }
    }
    void PassPoint(double Station,bool Leaves)
    {
        FPassPlot A(*this,Station);
        constexpr Ink Timber=0x624531;
        const double Y=Leaves?-12.4:-14.3;
        for(int D:{-1,1})for(int E:{-1,1})
        {
            A.Pier(Timber,D*6.5,Y+E*2.48,.76,.41,.41);
            A.Rod(Timber,D*6.5,Y+E*2.48,-2.57,D*6.5,Y-E*2.48,.57,.21);
        }
        A.Piece(Timber,0,Y,.57,14.7,6.26,.57);
        for(int I=0;I<28;++I)
            A.Piece(I%2?0x795339:0x896344,-7.12+I*.525,Y,.85,.494,6.14,.08);
        for(int E:{-1,1})
        {
            A.Piece(Timber,7.15*E,Y,1.89,.127,6.21,.131);
            for(int I=-3;I<=3;++I)A.Piece(Iron,7.14*E,Y+I,1.41,.082,.082,1.03);
        }
        A.Piece(Timber,0,Y-3.,1.96,14.48,.128,.129);
        for(int I=-7;I<=7;++I)A.Piece(Iron,I,Y-3.,1.44,.085,.083,1.16);
        if(Leaves)
        {
            for(int E:{-1,1})
            {
                const double X=6.16*E;
                A.Piece(0x9e3821,X,Y,3.12,.23,.31,4.71);
                A.Piece(0xe6b672,X,Y,5.32,.33,.44,.178);
                for(int J=0;J<4;++J)
                {
                    const double S=Station+E*(10.2+2.28*J);
                    const double V=-11.84-1.2*(J%3);
                    Crown(P(S,V,MtFoot(S,V)-1.45),3.17,9.32+1.21*(J%3),false,Autumn,false,true);
                }
            }
            A.Piece(0x9e3821,0,Y,5.62,13.26,.36,.42);
            A.Piece(Timber,0,Y,5.94,14.32,.58,.18);
        }
        else for(int D:{-1,1})
        {
            A.Piece(Iron,D*3.,Y,1.64,.146,.146,1.51,Round);
            A.Piece(Snow,D*3.,Y,2.43,.45,.45,1.06,Round,0.,-71.);
            A.Piece(Iron,D*3.,Y-.49,2.62,.51,.51,.18,Round,0.,-71.);
        }
    }
    void PassSculpture()
    {
        constexpr Ink Copper=0xaf582d;
        for(int J=0;J<3;++J)
        {
            FPassPlot A(*this,6438.+12.*J);
            const double H=J==1?13.9:9.3;
            A.Pier(0x625e58,0,-11.,.83,3.34,3.29);
            A.Piece(Iron,0,-11.,H*.5,.38,.38,H,Round);
            A.Piece(Copper,0,-11.,H,1.,1.,1.,Ball);
            for(int K=0;K<9;++K)
            {
                const double T=K*UE_TWO_PI/9.+J*.57,R=H*.39;
                auto Fan=[&](double F,double Turn,double Depth)
                {
                    return A.Pt(Depth,-11.+F*R*FMath::Cos(T+Turn),H+F*R*FMath::Sin(T+Turn));
                };
                auto& Blade=Surfaces.FindOrAdd(K%2?Copper:0xe9a742);
                Blade.Face(Fan(.08,0.,-.22),Fan(.63,.07,-.67),
                    Fan(1.,.49,-.33),Fan(.52,.48,-.12),0.,1.,1.,true);
                Bar(Copper,Fan(.03,0.,-.19),Fan(.63,.07,-.67),.074);
            }
        }
        CommitSurfaces();
    }
    void PassDome()
    {
        FPassPlot A(*this,8820.);
        A.Pier(0x736c63,0,-19.,1.2,19.7,18.91);
        A.Piece(Cream,0,-19.,4.6,15.11,15.11,7.1,Round);
        A.Piece(Glass,0,-19.,7.72,15.46,15.46,1.10,Round);
        A.Piece(Iron,0,-19.,8.46,16.1,16.1,.57,Round);
        A.Piece(Snow,0,-19.,8.17,15.1,15.1,15.1,Ball);
        for(int J=0;J<14;++J)
        {
            auto Roof=[&](int I,double X)
            {
                const double T=I*UE_DOUBLE_PI/14.;
                return A.Pt(X,-19.+7.59*FMath::Cos(T),8.17+7.59*FMath::Sin(T));
            };
            Surfaces.FindOrAdd(Navy).Face(Roof(J,-.93),Roof(J,.93),
                Roof(J+1,.93),Roof(J+1,-.93),0.,1.,1.,true);
            for(int E:{-1,1})Bar(Iron,Roof(J,E*.94),Roof(J+1,E*.94),.17);
        }
        A.Piece(Iron,0,-14.85,13.29,1.34,1.34,7.19,Round,0.,39.);
        A.Piece(Zinc,0,-12.65,16.04,1.54,1.54,.64,Round,0.,39.);
        A.Piece(Glass,0,-12.42,16.32,1.31,1.31,.087,Round,0.,39.);
        for(int I=0;I<24;++I)
        {
            const double T=I*UE_TWO_PI/24.;
            A.Piece(Iron,7.69*FMath::Cos(T),-19.+7.69*FMath::Sin(T),7.75,.14,.14,1.25);
        }
        CommitSurfaces();
    }
    void PassLife()
    {
        if(Path.Id!=2)return;
        PassCableway();
        PassMarket();
        PassPoint(2654.,false);
        PassGallery();
        PassFootbridge();
        PassTerraces();
        PassSculpture();
        PassPoint(7020.,true);
        PassDome();
    }
