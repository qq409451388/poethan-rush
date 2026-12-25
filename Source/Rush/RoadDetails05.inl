    // Separate batches for silhouettes and close-up hardware. All linear
    // dimensions use track metres. The collision envelope remains unchanged.
    void RoadDetails05(int32 Goal)
    {
        const bool City=Path.Id==0, Pass=Path.Id==2, OldTown=Path.Id==3;
        const double Width=Path.Half();
        constexpr Ink Granite=0x848582, Aged=0x877e70, TarJoint=0x292a2b;
        constexpr Ink Vitreous=0xd4d4c8;
        FRandomStream Wear(51901+Path.Id);
        TMap<Ink,FSurface> Close;
        auto Finish=[&](TMap<Ink,FSurface>& Group, bool Fine)
        {
            if(!Group.Num())return;
            auto* Mesh=NewPart<UProceduralMeshComponent>();
            Mesh->SetCastShadow(!Fine);
            Mesh->SetCullDistance(Fine?18200.f:67500.f);
            int32 Section=0;
            for(auto& Item:Group)
            {
                FSurface& G=Item.Value;
                Mesh->CreateMeshSection(Section,G.Pos,G.Index,G.Norm,G.UV,G.Color,G.Tangent,false);
                Mesh->SetMaterial(Section++,Mat(Item.Key));
            }
            Mesh->RegisterComponent();
            Group.Reset();
        };
        // Cut and refit a narrow gutter at the edge of the driving surface.
        auto Stripe=[&](TMap<Ink,FSurface>& Group,Ink C,double Start,double Stop,
                        double Left,double Right,double Height)
        {
            if(Left>Right)Swap(Left,Right);
            Group.FindOrAdd(C).Face(P(Start,Left,Height),P(Start,Right,Height),
                P(Stop,Right,Height),P(Stop,Left,Height),.25*Start,.25*(Stop-Start),.25*(Right-Left));
        };
        for(int32 Base=-64;Base<Goal+112;Base+=160)
        {
            const int32 End=FMath::Min(Goal+112,Base+160);
            for(int32 S=Base;S<End;S+=4)
            {
                if(Replaced(S))continue;
                for(int32 Dir:{-1,1})
                {
                    auto Edge=[&](double Run,double Offset,double Height)
                    {
                        return P(S+Run,Dir*(Width+Offset),Height);
                    };
                    // Offset increases away from the road. Reverse corner
                    // order on the left so both road-facing sides are lit.
                    auto Fold=[&](Ink Color,double A,double Z0,double B,double Z1)
                    {
                        if(Dir<0){Swap(A,B);Swap(Z0,Z1);}
                        Surfaces.FindOrAdd(Color).Face(Edge(0,A,Z0),Edge(0,B,Z1),
                            Edge(4,B,Z1),Edge(4,A,Z0),S*.25,1.,Z1-Z0);
                    };
                    const double Y=Dir*(Width+.205);
                    const double Top=City||OldTown?.16:.069;
                    Fold(Granite,-.09,.003,-.09,Top-.022);
                    Fold(Granite,-.09,Top-.022,-.061,Top);
                    Fold(Granite,-.061,Top,.456,Top);
                    Fold(Iron,.456,Top,.456,-.04);
                    Stripe(Close,TarJoint,S,S+.018,Dir*(Width-.06),Dir*(Width+.45),Top+.003);
                    if(OldTown)
                    {
                        // The market has a low stone edge instead of the
                        // boulevard's white fence. Keep the shopfronts clear.
                        const bool Market=S>=4200&&S<5560;
                        constexpr Ink Bronze=0xb17a47,Lacquer=0x542922,Rail=0x3b4047;
                        if(Market)
                        {
                            Fold(0x66625c,.038,.158,.038,.456);
                            Fold(0xae9f8e,.038,.456,.077,.508);
                            Fold(0xae9f8e,.077,.508,.396,.508);
                            Fold(0x66625c,.396,.508,.396,.155);
                            for(int32 Piece=0;Piece<4;++Piece)
                            {
                                const double T=Piece+.046;
                                Close.FindOrAdd(Iron).Face(Edge(T,.034,.17),Edge(T,.034,.449),
                                    Edge(T+.016,.034,.449),Edge(T+.016,.034,.17));
                                Stripe(Close,Iron,S+T,S+T+.016,Dir*(Width+.076),Dir*(Width+.398),.512);
                            }
                            Box(Lacquer,S,Y,.644,.17,.17,.31);
                            Box(Bronze,S,Y,.794,.207,.202,.043);
                            Box(Bronze,S,Y,.538,.231,.224,.06);
                            if(S%8==0)Box(LitGold,S,Y-Dir*.089,.68,.082,.014,.047);
                        }
                        else
                        {
                            Fold(Rail,.162,.307,.162,.371);
                            Fold(Iron,.162,.371,.245,.371);
                            Fold(Rail,.146,.715,.146,.804);
                            Fold(Bronze,.146,.804,.265,.804);
                            for(double T:{0.,2.})
                            {
                                Box(Rail,S+T,Y,.503,.115,.115,.698);
                                Box(Iron,S+T,Y,.219,.184,.181,.122);
                                Box(Bronze,S+T,Y,.852,.129,.126,.048);
                            }
                            // A stepped bronze insert recalls the woodwork of
                            // the storefronts without using emissive signage.
                            for(double T:{.38,1.10,2.38,3.10})
                            {
                                auto& Grille=Close.FindOrAdd(Bronze);
                                for(double U:{T,T+.46})
                                    Grille.Face(Edge(U,.171,.357),Edge(U,.171,.722),
                                        Edge(U+.037,.171,.722),Edge(U+.037,.171,.357));
                                Grille.Face(Edge(T,.169,.535),Edge(T,.169,.568),
                                    Edge(T+.497,.169,.568),Edge(T+.497,.169,.535));
                            }
                        }
                    }
                    else if(City)
                    {
                        // Low white enamel boulevard fencing and periodic
                        // champagne-coloured collars along the ceremonial axis.
                        const bool Plaza=S>=6540&&S<=8920;
                        const double H=Plaza?.80:.93;
                        Fold(Vitreous,.154,H-.068,.154,H);
                        Fold(Snow,.154,H,.252,H);
                        Fold(Vitreous,.178,.289,.178,.348);
                        Fold(Snow,.178,.348,.232,.348);
                        Box(Snow,S,Y,(H+.114)*.5,.109,.117,H-.026);
                        Box(Iron,S,Y,.211,.205,.198,.105);
                        Box(Plaza?0xcb9f57:Zinc,S,Y,H+.038,.139,.138,.066);
                        // Folded vertical strips read from both the forward
                        // and broadside angles, batched by 160 m of roadway.
                        auto& Bars=Close.FindOrAdd(Vitreous);
                        for(int32 Slot=0;Slot<8;++Slot)
                        {
                            const double T=.25+.5*Slot;
                            const FVector A=Edge(T-.019,.219,.34);
                            const FVector B=Edge(T+.019,.181,.34);
                            const FVector Up(0.,0.,(H-.399)*100.);
                            if(Dir<0)Bars.Face(A+Up,A,B,B+Up);
                            else Bars.Face(A,A+Up,B+Up,B);
                        }
                        if(S%12==0)
                        {
                            Box(Gold,S-.061,Y,H-.19,.015,.083,.153);
                            Box(Gold,S,Y-Dir*.062,H-.19,.077,.012,.153);
                        }
                    }
                    else
                    {
                        // Galvanized W-beam. The two raised flutes, stamped
                        // channel and turned lips continue through bends.
                        const Ink Beam=Wear.FRand()<.064f?Granite:Zinc;
                        Fold(Iron,.172,.424,.103,.448);
                        Fold(Beam,.103,.448,.039,.497);
                        Fold(Beam,.039,.497,.039,.539);
                        Fold(Beam,.039,.539,.126,.609);
                        Fold(Iron,.126,.609,.126,.646);
                        Fold(Beam,.126,.646,.039,.711);
                        Fold(Beam,.039,.711,.039,.752);
                        Fold(Beam,.039,.752,.106,.808);
                        Fold(Beam,.106,.808,.185,.818);
                        Box(Iron,S,Y,.428,.116,.145,.786);
                        Box(Zinc,S,Y,.091,.262,.253,.064);
                        Box(Iron,S,Y,.818,.143,.174,.027);
                        const Ink Washer=Wear.FRand()<.13f?Aged:Iron;
                        for(double H:{.518,.731})
                        {
                            // A lap seam and shallow raised bolt heads.
                            Close.FindOrAdd(Iron).Face(Edge(-.011,.036,H-.021),
                                Edge(-.011,.036,H+.021),Edge(.009,.036,H+.021),Edge(.009,.036,H-.021));
                            for(double T:{-.071,.071})
                            {
                                const FVector A=Edge(T-.014,.034,H-.014),B=Edge(T-.014,.034,H+.014);
                                const FVector C=Edge(T+.014,.034,H+.014),D=Edge(T+.014,.034,H-.014);
                                const FVector Center=Edge(T,.018,H);
                                Close.FindOrAdd(Washer).Face(A,B,C,D);
                                Close.FindOrAdd(Zinc).Face(B,Center,D,C);
                            }
                        }
                        if(Wear.FRand()<.19f)
                        {
                            const double T=.17+1.3*Wear.FRand(),L=.38+1.86*Wear.FRand();
                            const double H=Wear.FRand()<.52f?.519:.727;
                            Close.FindOrAdd(Washer).Face(Edge(T,.033,H),Edge(T+.058,.033,H+.011),
                                Edge(T+L,.033,H+.017),Edge(T+L-.37,.033,H+.006));
                        }
                        if(S%16==0)
                        {
                            Box(Iron,S,Y,.895,.086,.128,.185);
                            Box(Dir<0?Gold:Snow,S-.049,Y,.927,.026,.115,.099);
                        }
                    }
                    // Flush cast-iron rainwater grates with a recessed centre.
                    if((S+Dir*8)%36==0)
                    {
                        const double Z=.009,X=S+1.62;
                        auto Gutter=[&](Ink Color,double A,double B,double L,double Rgt,double Lift)
                        {
                            Stripe(Close,Color,X+A,X+B,Dir*(Width-L),Dir*(Width-Rgt),Z+Lift);
                        };
                        Gutter(Iron,0,.86,.104,.411,0);
                        Gutter(TarJoint,.042,.815,.128,.387,.003);
                        for(int32 BarNo=0;BarNo<9;++BarNo)
                            Gutter(Granite,.069+.083*BarNo,.100+.083*BarNo,.123,.391,.006);
                    }
                    // Raised road studs with a sloped reflector, rather than
                    // bright floating lights along both shoulders.
                    if(S%(Pass?12:20)==0)
                    {
                        const double A=Dir>0?-.859:-.710,B=Dir>0?-.710:-.859;
                        const double L=A+.015*Dir,Rgt=B-.017*Dir;
                        Close.FindOrAdd(Iron).Face(Edge(0.,A,.006),Edge(0.,B,.006),
                            Edge(.153,B,.011),Edge(.153,A,.011));
                        Close.FindOrAdd(OldTown?LitGold:City?LitIce:Snow).Face(Edge(.021,L,.012),
                            Edge(.021,Rgt,.012),Edge(.080,Rgt,.034),Edge(.080,L,.034));
                        Close.FindOrAdd(Iron).Face(Edge(.08,L,.034),Edge(.08,Rgt,.034),
                            Edge(.149,Rgt,.012),Edge(.149,L,.012));
                    }
                }
                // Small irregular road repairs with matching aggregate and
                // dark bitumen seams. Leave all lane paint untouched.
                if(S>20&&S<Goal-30&&Wear.FRand()<.032f)
                {
                    const double T=S+.07,L=1.21+2.50*Wear.FRand(),W=.57+1.26*Wear.FRand();
                    const double Mid=(Wear.FRand()<.5f?-1.:1.)*(1.71+.93*Wear.FRand());
                    const double A=Mid-W*.5,B=Mid+W*.5;
                    Close.FindOrAdd(Road).Face(P(T,A,.005),P(T,B,.005),P(T+L,B,.005),
                        P(T+L,A,.005),FMath::Fmod(T,160.)*.25+12.13,L*.263,W*.203);
                    Stripe(Close,TarJoint,T,T+.027,A,B,.007);
                    Stripe(Close,TarJoint,T+L-.027,T+L,A,B,.007);
                    Stripe(Close,TarJoint,T,T+L,A,A+.023,.007);
                    Stripe(Close,TarJoint,T,T+L,B-.027,B,.007);
                }
                if(S>30&&S<Goal-100&&Wear.FRand()<.018f)
                {
                    const double X=S+.45;
                    for(double D:{-1.,1.})Stripe(Close,TarJoint,X,X+.045,.29*D,D*(Width-.71),.006);
                }
            }
            Finish(Surfaces,false);
            Finish(Close,true);
        }
        if(Pass)return;
        auto Advance=[&](double At,double Y)
        {
            Stripe(Surfaces,WhiteLine,At-2.8,At+.05,Y-.125,Y+.125,.017);
            Surfaces.FindOrAdd(WhiteLine).Face(P(At+.05,Y-.72,.017),P(At+.05,Y+.72,.017),
                P(At+2.62,Y+.044,.017),P(At+2.62,Y-.044,.017));
        };
        auto Junction=[&](double Station,bool Walk)
        {
            for(double D:{-1.,1.})
            {
                Advance(Station-29.,2.31*D);
                Advance(Station-29.,6.52*D);
                if(!Walk)continue;
                Stripe(Surfaces,WhiteLine,Station-3.8,Station-3.44,D*.29,D*8.32,.021);
                for(int32 K=0;K<8;++K)
                    Stripe(Surfaces,WhiteLine,Station-1.94,Station+1.94,D*(.56+K),D*(1.06+K),.022);
            }
            Finish(Surfaces,true);
        };
        if(OldTown)
        {
            for(double S:{362.,1250.,2106.,3170.,4124.,5636.,6654.,7554.,8730.,9420.,10170.})
                Junction(S,true);
        }
        else if(City)
        {
            for(double S:{354.,1590.,2638.,3618.,4780.,5640.,6352.,7470.,8420.,9950.,11204.,12038.,13334.,14520.,15750.})
                Junction(S,true);
        }
        else
        {
            for(double S:{368.,1426.,2046.,3884.,5060.,6478.,8144.,10062.,11410.})
                Junction(S,false);
        }
    }
