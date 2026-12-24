    // Miaofeng mountain route. All distances below are in metres, all Z
    // offsets in the local verge are relative to the road at that station.
    static double MtEase(double X)
    {
        const double T=FMath::Clamp(X,0.,1.);
        return T*T*(3.-2.*T);
    }
    static double MtCut(double S)
    {
        return MtEase(.47+.4*FMath::Sin(.031*S)+.28*FMath::Cos(.014*S)
                      +.12*FMath::Cos(.087*S));
    }
    static double MtTerrace(double S)
    {
        for(double X:{12.,2188.,4804.,7822.,9484.})
            if(FMath::Abs(S-X)<46.)return MtEase((46.-FMath::Abs(S-X))/25.);
        return 0.;
    }
    static double MtHeight(double S,double Y)
    {
        const double D=FMath::Abs(Y)-6.28;
        const double Toe=FMath::Clamp(D*.062,-.08,.13)-.033;
        const double U=FMath::Max(0.,D-1.2);
        const double Ripple=FMath::Sin(.11*S+.24*Y)+.53*FMath::Sin(.37*S-.55*Y)
                         +.32*FMath::Cos(1.15*S+.47*Y);
        const double Slope=.64+.18*FMath::Sin(.023*S+.014*Y)+.09*FMath::Cos(.052*S-.05*Y);
        const double Skirt=MtEase((D-39.)/21.);
        if(Y<0.)
        {
            // Broad toes and alternating wooded spurs tie the uphill side of
            // the next bend to the continuous terrain below both roads.
            const double Spur=MtEase(U/13.)*(3.4*FMath::Sin(.039*S+.085*Y)
                                           +1.3*FMath::Cos(.127*S-.24*Y));
            return Toe-U*(.25+.43*Slope)+Spur+.73*Ripple*MtEase(U*.22)-38.*Skirt;
        }
        // Carve the ledges directly into the cut. The strata step back
        // into the slope, without separate overhanging boulder meshes.
        const double Cut=MtCut(S);
        const double Strata=U+.63*FMath::Sin(.23*S)+.34*FMath::Cos(.49*S)+.4*Ripple;
        const double Rise=3.4*MtEase((Strata-.47)/1.84)+2.5*MtEase((Strata-2.96)/1.44)
                         +1.92*MtEase((Strata-5.2)/1.88);
        const double Wall=Cut*(Rise+.57*Ripple)*MtEase(U*.49);
        const double Foothill=U*Slope+MtEase(U/18.)*
                (3.65*FMath::Cos(.047*S-.23*Y)+1.17*Ripple+1.82*FMath::Sin(.08*Y+.021*S));
        const double Plateau=MtTerrace(S)*(1.-MtEase((U-22.)/13.));
        return Toe+FMath::Lerp(FMath::Lerp(Wall+Foothill,U*.19,Plateau),-93.,Skirt);
    }

    // Plant roots on the rendered bank rather than the unsampled height
    // function. Interpolate the same two-metre stations used by MtBank.
    static double MtFoot(double X,double Y)
    {
        const double A=FMath::FloorToDouble(X*.5)*2.;
        auto At=[&](double S)
        {
            const double D=FMath::Abs(Y),Sign=Y<0.?-1.:1.;
            const double Width=D<11.5?.76:D<17.?2.9:D<29.?4.6:6.;
            const double L=MtHeight(S,Y-Sign*Width*.42);
            const double R0=MtHeight(S,Y+Sign*Width*.42);
            return FMath::Min(MtHeight(S,Y),.5*(L+R0));
        };
        return FMath::Lerp(At(A),At(A+2.),(X-A)*.5);
    }

    // A world-space terrain under all turns. Its relief is blended against
    // the height of neighbouring switchbacks. This keeps ridges continuous
    // when the road doubles back, without extending road normals past a bend.
    void MtRanges()
    {
        TArray<FVector> Samples;
        FVector Minima(1.e8),Maxima(-1.e8);
        for(int I=-160;I<=Path.Length()+256;I+=54)
        {
            const FVector Pt=P(I,0.,0.)*.01;
            Samples.Add(Pt);
            Minima=Minima.ComponentMin(Pt);Maxima=Maxima.ComponentMax(Pt);
        }
        constexpr double Step=17.,Extent=1840.;
        const int32 NX=FMath::CeilToInt32((Maxima.X-Minima.X+2.*Extent)/Step)+1;
        const int32 NY=FMath::CeilToInt32((Maxima.Y-Minima.Y+2.*Extent)/Step)+1;
        TArray<FVector> Peaks;
        Peaks.Reserve(NX*NY);
        for(int J=0;J<NY;++J)for(int I=0;I<NX;++I)
        {
            const double X=Minima.X-Extent+Step*I,Y=Minima.Y-Extent+Step*J;
            double Sum=0.,W=0.,Nearest=1.e16,Ceiling=10000.;
            for(const FVector& A:Samples)
            {
                const double Dx=X-A.X,Dy=Y-A.Y,D2=Dx*Dx+Dy*Dy;
                Nearest=FMath::Min(Nearest,D2);
                const double T=1./(D2+7100.),Weight=T*T*T;
                W+=Weight;Sum+=Weight*A.Z;
                if(D2<4900.)Ceiling=FMath::Min(Ceiling,A.Z-17.);
            }
            const double D=FMath::Sqrt(Nearest);
            const double Far=MtEase((D-64.)/1250.),Mid=MtEase((D-42.)/325.);
            const double A=X+53.*FMath::Sin(.008*Y)+17.*FMath::Cos(.011*X-.022*Y);
            const double B=Y-74.*FMath::Cos(.0042*X)+13.*FMath::Sin(.018*Y);
            const double Ridge=.5+.5*FMath::Cos(A*.0129+B*.0078+.75*FMath::Sin(.008*Y));
            const double Form=89.*Ridge+52.*FMath::Sin(.0065*X-.009*B)
                              +36.*FMath::Cos(.013*A+.011*Y)+12.*FMath::Cos(.027*Y+.017*X)
                              +4.4*FMath::Cos(.036*X-.045*Y);
            const double Horizon=MtEase((D-1490.)/345.);
            const double Z=Sum/W-23.+Mid*(82.+Form)
                         +Far*(186.+106.*FMath::Sin(.0039*A+.0037*B)+.4*Form)-Horizon*310.;
            Peaks.Emplace(X,Y,FMath::Min(Ceiling,Z));
        }
        // A small symmetric filter softens the saddle between two nearest
        // switchbacks without introducing directional bias in the ridgeline.
        TArray<double> Heights;
        Heights.SetNumUninitialized(Peaks.Num());
        for(int Pass=0;Pass<2;Pass++)
        {
            for(int J=1;J+1<NY;J++)for(int I=1;I+1<NX;I++)
            {
                const int K=J*NX+I;
                Heights[K]=Peaks[K].Z*.5+.125*(Peaks[K+1].Z+Peaks[K-1].Z+
                                                  Peaks[K+NX].Z+Peaks[K-NX].Z);
            }
            for(int J=1;J+1<NY;J++)for(int I=1;I+1<NX;I++)Peaks[J*NX+I].Z=Heights[J*NX+I];
        }
        auto& G=Surfaces.FindOrAdd(Canopy);
        const int32 Base=G.Pos.Num();
        for(int J=0;J<NY;++J)for(int I=0;I<NX;++I)
        {
            const int32 K=J*NX+I;
            const FVector Pt=Peaks[K];
            const FVector U=Peaks[K+(I+1<NX)]-Peaks[K-(I>0)];
            const FVector V=Peaks[K+(J+1<NY?NX:0)]-Peaks[K-(J>0?NX:0)];
            const double Tone=.45+.135*FMath::Cos(.012*Pt.X+.018*Pt.Y)+.17*FMath::Sin(.026*Pt.Z);
            PlantVertex(G,Pt*100.,U^V,U,Pt.X/46.,Pt.Y/46.,LeafTint(Tone,.85));
            if(I&&J)PlantQuad(G,Base+K-NX-1,NX);
        }
        CommitSurfaces();
    }

    // Verge and cut rock sample at the same stations as the asphalt.
    // Each strip shares its boundary exactly with both adjoining surfaces.
    void MtBank(int Begin,int End,int Sign)
    {
        constexpr double Bands[]={6.07,6.53,7.14,7.56,8.12,8.75,9.44,10.14,10.92,13.9,17.,21.,26.,33.,40.,47.,52.,57.,62.,67.};
        const int32 Width=(End-Begin)/2+1;
        for(int J=0;J<3;J++)
        {
            const int First=J==0?0:J==1?3:8;
            const int Last=J==0?3:J==1?8:19;
            auto& G=Surfaces.FindOrAdd(J==0||(J==1&&Sign>0)?StoneRock:Canopy);
            const int32 Base=G.Pos.Num();
            for(int I=First;I<=Last;I++)for(int K=0;K<Width;K++)
            {
                const double S=Begin+2.*K;
                const int Band=Sign>0?I:Last+First-I;
                // Vary the limit of exposed stone with each shelf. Use the
                // same displacement on both sides of the material boundary.
                const double Edge=(MtCut(S)-.41)*2.1+.48*FMath::Sin(.27*S)+.3*FMath::Cos(.58*S);
                const double Blend=MtEase((Band-3.)/5.)*MtEase((11.-Band)/3.);
                const double Y=Sign*(Bands[Band]+Blend*Edge);
                const double Z=MtHeight(S,Y);
                const FVector U=P(S+1.,Y,MtHeight(S+1.,Y))-P(S-1.,Y,MtHeight(S-1.,Y));
                const FVector V=P(S,Y+.38,MtHeight(S,Y+.38))-P(S,Y-.38,MtHeight(S,Y-.38));
                const double Tint=.69+.13*FMath::Cos(.108*S+.54*Y)+.09*FMath::Sin(.249*S+.38*Y);
                const double Shade=.81+.12*FMath::Sin(.22*S+.17*Y)+.06*FMath::Cos(S*.39);
                const double Tone=J==0?.48:J==1?Tint*Shade:Tint*Shade*.79;
                PlantVertex(G,P(S,Y,Z),U^V,U,S/7.,(Y+Z*.51)/7.,LeafTint(Tone,J==2?.98:1.04));
                if(K&&I>First)PlantQuad(G,Base+(I-First-1)*Width+K-1,Width);
            }
        }
    }

    // Hip roofs with bowed eaves, rising corner ridges and small finials.
    // The upper hall and the open roadside shelters share this construction.
    void MtPavilion(double S,bool Temple,int Tiers)
    {
        constexpr Ink Lacquer=0x9b241a,Beam=0x633429,Tile=0x303736,Trim=0xc7964e,
                      Stone=0x918878,Porcelain=0xe1cbaa,Shade=0x233234;
        const double Y=Temple?(S<30.?18.:20.):-13.;
        const double Level=Temple?MtHeight(S,Y)+2.4:.24;
        const FVector V=P(S,Y,Level);
        const FQuat Q=FRotator(0.,Yaw(S)+(Temple?-13.:7.),0.).Quaternion();
        auto Pt=[&](double X,double B,double Z){return V+Q.RotateVector(FVector(X,B,Z)*100.);};
        auto Part=[&](Ink C,double X,double B,double Z,double L,double W,double H,Shape Form=Block)
        {
            Solid(C,Form,Pt(X,B,Z),FVector(L,W,H),Q);
        };
        const double L=Temple?9.4:6.2,W=Temple?6.6:5.8;
        if(Temple)
        {
            Part(Stone,0.,0.,-8.3,L*2.,W*2.,16.6);
            Part(Porcelain,0.,0.,-.32,L*2.+.42,W*2.+.35,.48);
            Part(Lacquer,0.,W-1.,1.33,L*1.96,.58,3.28);
            Part(Tile,0.,W-1.,3.09,L*2.1,.97,.36);
            for(int Side:{-1,1})
            {
                Part(Lacquer,Side*(L-.67),0.,1.33,.45,W*1.76,3.28);
                Part(Tile,Side*(L-.67),0.,3.09,.89,W*1.79,.36);
                for(int J=0;J<=7;++J)
                {
                    const double Z=.34*J+.52;
                    Part(Porcelain,Side*(1.97+.82*J),-W+.23,.66,.21,.22,1.63);
                    Part(Stone,Side*2.,-W-.27*J,1.-Z,.18,.28,1.84);
                }
                Part(Porcelain,Side*4.84,-W+.23,1.19,5.97,.22,.17);
            }
            for(int J=0;J<=7;++J)Part(Stone,0.,-W-.27*J,-.34*J-.73,3.96,.31,1.24);
        }
        else
        {
            Part(Stone,0.,0.,-.47,L*2.,W*2.,.8);
            Part(Porcelain,0.,0.,-.11,L*2.+.28,W*2.+.28,.19);
            for(int Side:{-1,1})
            {
                for(int I=-2;I<=2;++I)Part(Stone,I*2.5,4.1*Side,-8.27,.72,.8,16.29);
                for(int I=-4;I<=4;++I)Part(Beam,Side*L,W*I*.25,.58,.15,.15,1.16);
                for(double Z:{.48,1.13})Part(Lacquer,Side*L,0.,Z,.16,W*2.,.12);
            }
            for(int I=-6;I<=6;I++)Part(Beam,I*L/6.,-W,.58,.15,.15,1.16);
            for(double Z:{.48,1.13})Part(Lacquer,0.,-W,Z,L*2.,.16,.12);
        }
        double Base=0.;
        for(int Tier=0;Tier<Tiers;++Tier)
        {
            const double Scale=FMath::Pow(.77,double(Tier));
            const double X=(Temple?6.65:2.48)*Scale,B=(Temple?3.57:2.48)*Scale;
            const double Cap=Base+(Temple?4.56:3.19)*Scale;
            const double Ext=Temple?1.48:1.12;
            if(Temple)
            {
                Part(Lacquer,0.,0.,(Base+Cap)*.5,X*1.92,B*1.89,Cap-Base);
                for(int I=-2;I<=2;I++)
                {
                    Part(Shade,I*.375*X,-B+.03,(Base+Cap)*.5,X*.29,.23,(Cap-Base)*.72);
                    for(int J=-1;J<=1;J++)Part(Beam,I*.375*X+J*.079*X,-B-.092,(Base+Cap)*.5,
                                                 .068,.06,(Cap-Base)*.72);
                }
            }
            for(int A:{-1,1})for(int D:{-1,1})
            {
                Part(Lacquer,X*A,B*D,(Base+Cap)*.5,.39*Scale,.39*Scale,Cap-Base,Round);
                Part(Porcelain,X*A,B*D,Base+.17,.54,.54,.34,Round);
                Part(Trim,X*A,B*D,Cap-.48,.56,.56,.21);
                Part(Beam,X*A,B*D,Cap-.28,.92,.94,.27);
                if(Tier==0)
                {
                    Part(Trim,(X+.65)*A,(B+.57)*D,Cap-.41,.061,.061,.9,Round);
                    Part(0xdf3920,(X+.65)*A,(B+.57)*D,Cap-.76,.54,.54,.79,Ball);
                    Part(Trim,(X+.65)*A,(B+.57)*D,Cap-1.28,.06,.06,.33,Round);
                }
                if(Temple)Part(Lacquer,.4*X*A,B*D,(Base+Cap)*.5,.31,.31,Cap-Base,Round);
            }
            Part(Lacquer,0.,0.,Cap-.12,2.14*X,2.22*B,.37);
            Part(Trim,0.,0.,Cap+.06,2.17*X,2.26*B,.086);
            const double Top=Cap+Scale*(Temple?2.87:2.35);
            const bool Last=Tier+1==Tiers;
            const double EndX=Last?(Temple?X*.6:.04):X*.82;
            const double EndY=Last?.04:B*.83;
            auto Roof=[&](int Side,double F,double T)
            {
                const double Lx=FMath::Lerp(X+Ext,EndX,T);
                const double Ly=FMath::Lerp(B+Ext,EndY,T);
                const double Z=Cap+.09+(Top-Cap)*(.55*T+.45*T*T)
                              +FMath::Pow(F,4.)*.79*(1.-T)*(1.-T)*Scale;
                if(Side==0)return Pt(F*Lx,-Ly,Z);
                if(Side==1)return Pt(Lx,F*Ly,Z);
                if(Side==2)return Pt(-F*Lx,Ly,Z);
                return Pt(-Lx,-F*Ly,Z);
            };
            for(int Side=0;Side<4;Side++)
            {
                constexpr int Count=14;
                for(int I=0;I<Count;++I)
                {
                    const double F=-1.+I*2./Count,G=F+2./Count;
                    Bar(Trim,Roof(Side,F,0.),Roof(Side,G,0.),.096,.157);
                    for(int J=0;J<4;J++)
                    {
                        const double T=.25*J;
                        Surfaces.FindOrAdd(Tile).Face(Roof(Side,F,T),Roof(Side,F,T+.25),
                                                       Roof(Side,G,T+.25),Roof(Side,G,T));
                        if(I==0||I%2==0)
                            Bar(I==0?Trim:0x505858,Roof(Side,F,T),Roof(Side,F,T+.25),I==0?.19:.057);
                    }
                }
                Bar(Trim,Roof(Side,-1.,0.),Roof(Side,-1.,0.)+FVector(0.,0.,33.),.085);
            }
            if(Last)
            {
                if(Temple)
                {
                    Part(Tile,0.,0.,Top+.18,EndX*2.+.51,.42,.57);
                    for(int A:{-1,1})Part(Trim,A*EndX,0.,Top+.47,.34,.31,.84);
                }
                else
                {
                    Part(Trim,0.,0.,Top+.18,.46,.46,.46,Ball);
                    Part(Trim,0.,0.,Top+.56,.11,.11,.93,Round);
                }
            }
            Base=Top;
        }
    }

    // Triangular caution plates, raised amber reflectors and black-and-
    // yellow hazard bollards along exposed rock cuts.
    void MtWarning(double S,bool Rocks)
    {
        constexpr Ink Black=0x171916,Yellow=0xffbc15;
        const double Y=7.08;
        Box(Zinc,S,Y,1.32,.11,.11,2.88,0.,0.,0.,Round);
        for(int I=0;I<5;I++)Box(I%2?Yellow:Black,S,Y,.28+.23*I,.23,.23,.227);
        auto Plate=[&](Ink C,double X,double K)
        {
            const FVector A=P(X,Y-.81*K,2.93-.5*K),B=P(X,Y+.81*K,2.93-.5*K);
            const FVector Top=P(X,Y,2.93+.91*K);
            Surfaces.FindOrAdd(C).Face(A,B,Top,Top);
        };
        Plate(Black,S-.069,1.);
        Plate(Yellow,S-.088,.83);
        if(Rocks)
        {
            auto T=[&](double U,double V){return P(S-.115,Y+U,2.93+V);};
            Surfaces.FindOrAdd(Black).Face(T(.18,-.29),T(.44,-.29),T(.07,.33),T(.07,.33));
            for(int I=0;I<3;++I)
                Box(Black,S-.123,Y-.06-.105*I,3.12-.201*I,.043,.13,.12,0.,24.+42.*I);
        }
        else
        {
            Box(Black,S-.124,Y,3.095,.048,.135,.49);
            Box(Black,S-.125,Y,2.68,.047,.139,.14);
        }
    }
    void MtWire(double S0,double S1)
    {
        constexpr Ink Line=0x2d3032;
        auto Top=[&](double S,double D){return P(S,-8.34+D,8.65);};
        for(double S=S0;S<=S1;S+=33.)
        {
            Box(0x858079,S,-8.34,3.09,.27,.27,11.26,0.,0.,0.,Round);
            Box(Iron,S,-8.34,8.32,.14,2.06,.15);
            for(double D:{-.81,0.,.81})
            {
                Box(Glass,S,-8.34+D,8.54,.14,.14,.35,0.,0.,0.,Round);
                if(S==S0)continue;
                const FVector A=Top(S-33.,D),B=Top(S,D);
                auto Sag=[&](double T)
                {
                    return FMath::Lerp(A,B,T)-FVector::UpVector*(358.*T*(1.-T));
                };
                for(int I=0;I<6;I++)Bar(Line,Sag(I/6.),Sag((I+1)/6.),.039);
            }
        }
    }
    void MtForest(double S)
    {
        if(PassClearing(S))return;
        const double Fall=.27+.19*FMath::Sin(.021*S)+.12*FMath::Sin(.009*S);
        const double Rock=MtCut(S);
        const bool Clear=MtTerrace(S)>.1;
        const bool View=(FMath::Abs(S-425.)<16.||FMath::Abs(S-1875.)<16.||
                         FMath::Abs(S-3843.)<16.||FMath::Abs(S-5860.)<16.||
                         FMath::Abs(S-7514.)<16.||FMath::Abs(S-9179.)<16.);
        auto Tree=[&](double X,double Y,double Height)
        {
            const bool PineTree=Height>5.5&&R(0.,1.)<.31;
            const double Radius=FMath::Min((FMath::Abs(Y)-5.73)*.62,
                                          Height*(PineTree?R(.22,.35):R(.37,.63)));
            const Ink Kind=!PineTree&&R(0.,1.)<Fall?Autumn:Broadleaf;
            const bool Close=FMath::Abs(Y)<15.75&&Height>4.4;
            const double Foot=MtFoot(X,Y)-(Close?.077:.17)*Height;
            Crown(P(X,Y,Foot),Radius,Height,false,Kind,PineTree,Close);
        };
        if(!Clear)
        {
            if(Rock<.4)Tree(S+2.,R(10.4,12.3),R(5.6,8.6));
            Tree(S+R(-1.4,1.4),R(11.7,15.6),R(5.6,11.1));
            Tree(S+R(-3.,3.),R(17.,29.),R(8.1,13.5));
            // Interlocking groups of low scrub soften the hard toe of the
            // exposed rock. Keep the plants on the shelf rather than
            // attaching isolated trunks to the near-vertical face.
            if(R(0.,1.)<.75)
            {
                const double Offset=R(7.48,8.11),H=R(1.45,3.02);
                const FVector Root=P(S,Offset,MtFoot(S,Offset)-.18);
                Thicket(Root,1.23,H,6,S,1.02);
                Tuft(P(S-1.14,7.19,-.06),R(75.,135.),S,Rock>.52);
                const double X=S+R(-1.,1.),Y=R(10.4,11.7);
                Thicket(P(X,Y,MtFoot(X,Y)-.52),R(1.15,2.09),R(2.2,3.9),6,S+1.,.91);
            }
            if(R(0.,1.)<.5)Tuft(P(S+1.5,6.94,-.08),R(59.,97.),S*.52,true);
        }
        Tree(S+R(-2.,2.),R(35.,45.),R(6.9,14.8));
        if(R(0.,1.)<.83)Tree(S+R(-2.,2.),R(25.,34.),R(6.1,12.5));
        // Leave open windows along the valley side of the road.
        if(!View&&FMath::Sin(.031*S)+FMath::Sin(.007*S)>-.18)
        {
            Tree(S+R(-1.,1.),-R(12.,17.),R(7.,14.4));
            if(R(0.,1.)<.78)
            {
                const double Offset=-R(8.2,9.5);
                Thicket(P(S,Offset,MtFoot(S,Offset)-.16),R(1.03,1.65),R(1.6,3.25),5,S,.95);
                Tuft(P(S+.37,-7.18,-.07),R(77.,134.),S+1.,true);
            }
        }
        if(!View)Tree(S+R(-2.,2.),-R(12.8,19.),R(5.3,10.4));
        Tree(S+R(-3.,3.),-R(21.,35.),R(8.1,15.9));
    }
    void Mountain()
    {
        MtRanges();
        for(int Begin=-120;Begin<Path.Length()+300.;Begin+=160)
        {
            MtBank(Begin,Begin+160,-1);MtBank(Begin,Begin+160,1);
            for(double S=Begin+1.;S<Begin+160.;S+=R(3.7,6.2))MtForest(S);
            CommitSurfaces();
        }
        for(double S:{12.,2188.,4804.,7822.,9484.})
        {
            MtPavilion(S,true,S==9484.?3:(S==4804.?2:1));
            CommitSurfaces();
        }
        for(double S:{425.,1875.,3843.,5860.,7514.,9179.})
        {
            MtPavilion(S,false,1);
            CommitSurfaces();
        }
        int I=0;
        for(double S:{105.,427.,975.,1369.,1807.,2060.,2352.,2591.,2833.,3121.,3450.,
                      3865.,4176.,4469.,4843.,5146.,5457.,5828.,6210.,6495.,6757.,7121.,
                      7518.,7768.,8062.,8480.,8857.,9191.})
            MtWarning(S,(I++%3)==1);
        MtWire(2480.,3160.);MtWire(5140.,5910.);MtWire(8140.,8670.);
        CommitSurfaces();
    }
