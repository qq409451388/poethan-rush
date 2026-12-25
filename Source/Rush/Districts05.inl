// Each lot has a primary construction, a complementary activity and
    // a third (street-facing) object. Identity is structural, independent
    // of paint, scale, streaming cell, orientation, location and track.
    struct FStreetGroup
    {
        FCourse& G;
        double X,Y,Base;
        int D;
        Ink Accent,Trim;
        void B(Ink C,double U,double V,double H,double L,double W,double Z,
               double Angle=0.,double Roll=0.,double Pitch=0.,Shape Kind=Block)const
        {
            G.Box(C,X+U,Y+D*V,Base+H-(G.Path.Id==2?G.Path.Elevation(X+U)-G.Path.Elevation(X):0.),L,W,Z,D*Angle,D*Roll,Pitch,Kind);
        }
        void Pole(Ink C,double U,double V,double H,double Dia=.09)const
        {
            B(C,U,V,H*.5-.11,Dia,Dia,H+.22,0.,0.,0.,Round);
        }
        void CanopyRoof(double H,double Span,bool Canvas)const
        {
            for(double E:{-1.,1.}){
                Pole(Trim,E*(Span*.5-.21),.39,H);
                B(Trim,E*(Span*.5-.21),0.,H-.13,.072,1.44,.081,0.,9.);
            }
            if(Canvas){
                for(int J=0;J<9;J++){
                    const double U=(J-4)*Span/9.;
                    B(J%3?Accent:Cream,U,-.07,H,Span/9.,1.64,.072,0.,10.);
                    B(J%3?Accent:Cream,U,-.86,H-.219,Span/9.,.052,.18);
                }
            }else{
                B(Trim,0,0,H,Span,1.69,.128);
                B(Accent,0,-.847,H-.065,Span,.08,.2);
                B(Lamp,0,-.63,H-.078,Span-.47,.046,.039);
            }
        }
        void Bench(double U,double H=.5)const
        {
            for(double A:{-.78,.78})B(Iron,U+A,-.07,.18,.13,.51,.64);
            for(int K=0;K<4;K++)B(Stem,U,-.32+K*.152,H,1.98,.128,.096);
            for(double A:{-.8,.8})B(Iron,U+A,.24,.78,.077,.087,.81,0.,8.);
            for(int K=0;K<3;K++)B(Stem,U,.2+.02*K,.79+K*.146,2.,.062,.128,0.,8.);
        }
        void Boards(double U,int N,bool Coastal)const
        {
            for(int K=0;K<N;K++)
            {
                const double A=U+(K-.5*(N-1))*.44;
                B(K%2?Cream:Accent,A,0.,1.17,.397,.145,1.92+K*.11,7.*K,12.,-4.,Coastal?Ball:Block);
                B(Trim,A,-.081,.72,.365,.093,.09,7.*K,12.,-4.);
            }
            for(int E:{-1,1})B(Stem,U,.24*E,.47,N*.5,.083,.145);
        }
        void Planter(double U,bool Flower)const
        {
            B(Trim,U,0,.29,1.86,.88,.79);
            B(Cream,U,0,.68,1.94,.96,.065);
            for(int J=0;J<5;J++){
                const double X0=U-.71+J*.35;
                B(J%2?Leaf:Fern,X0,.041,.862+(J%3)*.065,.56,.69,.51+.15*(J%2),0,0,0,Ball);
                if(Flower)B(J%3?Accent:Snow,X0,-.17,1.074+(J%3)*.065,.35,.31,.278,0,0,0,Ball);
            }
        }
        void Stand05(double U,bool Wheels)const
        {
            B(Trim,U,0,.67,2.31,1.16,.83);
            B(Accent,U,-.56,.68,2.2,.062,.57);
            B(Cream,U,0,1.11,2.42,1.28,.092);
            for(int E:{-1,1}){
                if(Wheels){
                    B(Navy,U+E*.76,-.48,.27,.61,.61,.167,0.,90.,0.,Round);
                    B(Zinc,U+E*.76,-.58,.27,.30,.30,.09,0.,90.,0.,Round);
                }else B(Iron,U+E*.86,0,.12,.12,1.21,.6);
            }
            for(int J=0;J<4;J++){
                B(Stem,U+J*.55-.84,0,1.245,.51,.86,.19,0.,-9.);
                for(int K=-1;K<=1;K++)B(J%2?Orange:Gold,U+J*.55-.84+K*.143,-.18,1.378,.172,.28,.18,0.,0.,0.,Ball);
            }
        }
        void Table(double U,bool Parasol)const
        {
            Pole(Iron,U,.03,.91,.116);
            B(Stem,U,0.,.91,1.15,1.15,.084,0,0,0,Round);
            for(int E:{-1,1}){
                B(Trim,U+E*.88,0.,.21,.34,.41,.54);
                B(Accent,U+E*.88,0.,.5,.51,.49,.082);
                B(Accent,U+E*1.09,0.,.76,.081,.49,.59,0.,0.,-6.*E);
            }
            if(Parasol){
                Pole(Stem,U,.08,2.67,.063);
                B(Accent,U,.08,2.37,2.32,1.78,.46,0.,0.,0.,Ball);
                B(Cream,U,.08,2.24,2.35,1.8,.06,0,0,0,Round);
            }
        }
        void Display(double Width,bool GlassRoof)const
        {
            B(Navy,0.,.16,1.58,Width,.91,3.47);
            B(DisplayPane,0.,-.312,1.66,Width-.156,.1,3.07);
            for(double E:{-1.,1.})B(Trim,E*(Width*.5-.048),-.37,1.57,.11,.19,3.45);
            B(Accent,0.,-.4,3.21,Width,.21,.136);
            if(GlassRoof)CanopyRoof(3.48,Width+.28,false);
        }
        void Sculpture(double U,int Variant)const
        {
            B(Trim,U,0.,.222,1.8,1.23,.67);
            B(Zinc,U,0.,.59,1.87,1.28,.1);
            if(Variant==0){
                for(int J=-2;J<=2;J++){
                    const double H=3.46-.6*FMath::Abs(J);
                    B(J%2?Accent:Zinc,U+J*.33,.075*J,H*.5+.63,.24,.51,H,21.*J,0.,-J*6.);
                }
            }else if(Variant==1){
                for(int J=0;J<13;J++)
                    B(J%3?Trim:Accent,U+.32*FMath::Sin(J*.39),0.,.703+J*.195,1.43,.64,.162,J*16.);
            }else{
                for(int J=0;J<18;J++){
                    const double A=UE_TWO_PI*J/18.;
                    B(J%4?Accent:Trim,U+1.1*FMath::Sin(A),0.,1.77+1.1*FMath::Cos(A),
                      .42,.31,.128,0.,0.,-J*20.);
                }
                B(Zinc,U,0.,1.77,.776,.75,.776,0.,0.,0.,Ball);
            }
        }
        void Shelter(bool Wood)const
        {
            CanopyRoof(2.78,4.62,false);
            if(Wood){
                for(int K=-6;K<=6;K++)B(Stem,K*.31,.49,1.32,.147,.16,2.76,21.);
            }else {
                B(Glass,0.,.51,1.37,4.24,.088,2.59);
                B(Accent,0.,.418,1.13,4.29,.06,.125);
            }
            Bench(0.);
        }
        void Kiosk(bool Roof)const
        {
            B(Trim,0.,0.,1.36,3.71,1.19,2.93);
            B(ArcadeGlass,0.,-.612,1.54,3.41,.063,2.41);
            B(Accent,0.,-.66,2.75,3.72,.18,.36);
            B(Cream,0.,-.735,1.04,3.73,.64,.114);
            if(Roof)CanopyRoof(3.07,4.12,true);
            else {
                for(int E:{-1,1})B(Stem,0.,E*.41,3.09,4.18,1.,.16,0.,-E*22.);
                B(Iron,0.,0.,3.29,4.22,.21,.19);
            }
        }
        void Beacon(double U,int J)const
        {
            if(J==0){
                B(Iron,U,0,.51,.69,.7,1.26);
                B(Zinc,U,0,1.17,.77,.76,.09);
                B(Navy,U,-.36,.938,.49,.028,.17);
            }else if(J==1){
                Pole(Trim,U,.09,3.44);
                B(Accent,U+.37,.09,2.44,.69,.053,1.66,13.);
                B(Cream,U+.37,.09,2.96,.74,.061,.12,13.);
            }else if(J==2){
                B(Stem,U,.08,.19,1.,.82,.54);
                for(int E:{-1,1})B(Accent,U+E*.18,.08,.98,.12,.94,1.34,0.,0.,-E*14.);
                B(Trim,U,.08,1.68,.34,1.,.06);
            }else if(J==3){
                for(int K=0;K<3;K++)B(K==1?Accent:Stem,U,.1,.165+K*.446,.87,.85,.44,K*17.);
            }else if(J==4){
                Pole(Iron,U,0.,2.53);
                for(int K=0;K<3;K++)B(K%2?Accent:Cream,U+(K%2?-.23:.23),0.,1.66+K*.376,1.27,.096,.31,K%2?-22.:18.);
            }else if(J==5){
                Pole(Trim,U,.17,2.01,.116);
                B(Trim,U,.17,1.94,.74,.74,.068);
                B(Lamp,U,.17,2.29,.44,.44,.69);
                B(Trim,U,.17,2.68,.69,.69,.118);
            }else if(J==6){
                for(int K=-1;K<=1;K++){
                    Pole(Trim,U+.39*K,.04,1.-K*.16,.169);
                    B(Accent,U+.39*K,.04,.86-K*.16,.192,.192,.091);
                }
            }else{
                B(Iron,U,0.,.83,.74,.78,1.9);
                B(Accent,U,-.4,1.12,.59,.049,.71);
                B(Navy,U,-.446,1.25,.46,.045,.27);
                B(Zinc,U,0.,1.79,.74,.8,.075);
            }
        }

        void Build(int A,int J,int K)const
        {
            switch(A){
                case 0: Display(4.34,true);break;
                case 1: Display(2.51,false);Planter(2.35,true);break;
                case 2: Kiosk(true);break;
                case 3: Kiosk(false);break;
                case 4: CanopyRoof(2.62,4.15,true);Stand05(0.,true);break;
                case 5: Stand05(0.,false);CanopyRoof(2.47,3.72,false);break;
                case 6: Shelter(false);break;
                case 7: Shelter(true);break;
                case 8: Table(-1.45,true);Table(1.42,false);break;
                case 9: CanopyRoof(2.67,5.39,true);Table(-1.21,false);Table(1.27,false);break;
                case 10: Bench(-1.24);Planter(1.05,true);break;
                case 11: Planter(-1.51,false);Planter(1.46,true);break;
                case 12: Sculpture(0.,0);break;
                case 13: Sculpture(0.,1);break;
                case 14: Sculpture(0.,2);break;
                case 15: Boards(0.,7,true);CanopyRoof(2.87,4.33,true);break;
                case 16: Boards(-1.22,4,true);Table(1.16,true);break;
                case 17: CanopyRoof(2.85,4.6,false);Boards(0.,5,false);break;
                case 18: Bench(-1.18);Bench(1.19);break;
                case 19: Planter(-1.53,true);Sculpture(1.,0);break;
                case 20: Boards(-1.37,4,false);Stand05(1.23,true);break;
                case 21: Bench(-1.61);Table(1.02,true);break;
                case 22: Stand05(-1.52,true);Stand05(1.38,false);break;
                case 23: CanopyRoof(2.93,4.36,true);Bench(0.);break;
                case 24: Table(-1.36,false);Stand05(1.31,true);break;
                case 25: Planter(-1.44,false);Sculpture(1.,2);break;
                case 26: Boards(-1.43,3,false);Bench(1.03);break;
                default: Planter(-1.56,true);Table(1.02,true);break;
            }
            switch(J){
                case 0: Bench(4.81);break;
                case 1: Planter(4.25,false);break;
                case 2: Planter(4.91,true);break;
                case 3: Table(4.51,false);break;
                case 4: Boards(4.76,4,G.Path.Id==1);break;
                case 5: Stand05(4.7,true);break;
                case 6: Table(4.64,true);break;
                case 7: Sculpture(4.78,1);break;
                case 8: Boards(4.33,2,false);BeaconPair(5.74);break;
                case 9: Bench(4.47);Beacon(6.23,5);break;
                case 10: Stand05(4.46,false);break;
                default: Planter(4.77,true);Beacon(6.42,1);break;
            }
            Beacon(-4.1,K);
        }
        void BeaconPair(double U)const{Beacon(U,3);Beacon(U+1.11,0);}
    };
    void Districts()
    {
        // The complete deck is partitioned by recipe. A switch to another
        // course cannot reuse an entire assembly from the first course.
        const int Map=Path.Id;
        constexpr Ink Palette[][5]={
            {0x993522,0x17436b,0xc58f46,0x266961,0x633f37},
            {Teal,0xe45324,0x2799bb,Gold,0xc34a32},
            {0x9c3e22,0x6d4b2f,0xce8b3b,0x567c52,0x7c3a2b},
            {0xaa301f,0xe49638,0x623126,0x842d36,0x22706b}};
        constexpr int Themes[][14]={
          {0,1,2,6,8,9,10,12,13,14,17,18,19,25},
          {4,5,8,9,10,11,15,16,18,21,22,23,24,27},
          {3,4,5,7,10,11,12,13,17,18,19,20,22,26},
          {0,1,2,3,4,5,6,7,9,12,14,20,22,24}};
        FRandomStream Draw(5327109+Map);
        TSet<int32> Used;
        int32 Total=0, Batches=0;
        const int ScoreBefore=Parts.Num();
        auto Free=[&](double X){
            if(Map==0){
                if(X>6600.&&X<8580.)return false;
                for(double Site:{620.,3740.,5235.,9560.,11690.,13280.,13750.,14420.,15240.})
                    if(FMath::Abs(Site-X)<44.)return false;
            }
            if(Map==1){
                if(X<340.||X>11500.)return false;
                for(double Site:{641.,898.,1590.,2784.,3011.,3044.,3139.,3660.,4227.,4450.,6452.,7325.,8810.,8970.,9230.,10576.})
                    if(FMath::Abs(Site-X)<37.)return false;
                if(X>4500.&&X<4700.)return false;
            }
            if(Map==2){
                if(PassClearing(X)||MtTerrace(X)>.03)return false;
                for(double Site:{425.,1875.,3843.,5860.,7514.,9179.})
                    if(FMath::Abs(Site-X)<26.)return false;
            }
            if(Map==3){
                for(double Site:{109.,1760.,2950.,3760.,4207.,4800.,5507.,6250.,7187.,8220.,9200.,10400.})
                    if(FMath::Abs(Site-X)<51.)return false;
            }
            return true;
        };
        const int Lots=FMath::FloorToInt((Path.Length()-35.)/40.);
        for(int I=1;I<Lots;I++)
        {
            // Retail corridors have clusters. Scenic lookouts are separated
            // by long unbuilt windows, so a whole bay remains visible.
            for(int D:{-1,1}){
                const int District=I/9;
                if(Map==2&&D==1)continue;
                if(Map==2&&Draw.FRand()<.27)continue;
                if(Map==1&&D<0&&(District%4==0||District%6==2))continue;
                if(Map==0&&Draw.FRand()<(District%5==1?.57:.23))continue;
                if(Map==3&&Draw.FRand()<(District%5==1?.59:.25))continue;
                if(Map==1&&Draw.FRand()<.16)continue;
                const double S=I*40.+Draw.FRandRange(-7.f,6.f);
                if(!Free(S))continue;
                if(FMath::Abs(FMath::Fmod(S+125.,250.)-125.)<9.&&D<0)continue;
                int Pick=-1,A=0,B=0,C=0;
                for(int T=0;T<1024;T++){
                    const int Focus=(District*3+Map*4)%14;
                    const int Id=T<11?(Focus+Draw.RandRange(0,4))%14:Draw.RandRange(0,13);
                    A=Themes[Map][Id];
                    B=Draw.RandRange(0,11);
                    C=Draw.RandRange(0,7);
                    const int Candidate=(A*12+B)*8+C;
                    // Divide ownership only across maps using this anchor.
                    int Owners[4]={0,0,0,0};int N=0;
                    for(int M=0;M<4;M++)for(int K:Themes[M])if(K==A){Owners[N++]=M;break;}
                    if(!N||Owners[(A+7*B+3*C)%N]!=Map||Used.Contains(Candidate))continue;
                    Pick=Candidate;break;
                }
                if(Pick<0)continue;
                const double Y=Map==2?-8.65:Map==1?D*(D<0?12.61:11.62):D*(Map==3?11.46:10.77);
                const double Z=Map==2?.28:Map==1?.096:.073;
                const Ink H=Palette[Map][(Draw.RandRange(0,2)+District)%5];
                const Ink Trim=Map==2?Stem:Map==3&&S<7350.?0x4a2e25:Map==1?Cream:Iron;
                if(Replaced(S,9.)){Used.Add(Pick);continue;}
                FStreetGroup Group{*this,S,Y,Z,D,H,Trim};
                if(Map==2){
                    // The platform is rigid, level along the valley edge
                    // and on stilt footings that meet the cut bank.
                    for(int K=-5;K<=7;K+=2){
                        const double Slope=Path.Elevation(S+K)-Path.Elevation(S);
                        Box(Stem,S+K,Y,Z-.118-Slope,2.03,2.82,.236);
                        for(int E:{-1,1}){
                            const double V=Y+E*1.01;
                            const double Foot=MtFoot(S+K,V)-.52;
                            const double Ht=FMath::Max(.22,Z-Slope-Foot);
                            Box(Iron,S+K,V,Z-Slope-Ht*.5,.27,.27,Ht);
                        }
                    }
                }else if(Map==1&&D<0){
                    Group.B(Stem,1.12,0.,-.57,13.42,2.56,1.14);
                }else Group.B(Map==1?Cream:Zinc,1.12,0.,-.134,12.72,2.21,.269);
                Group.Build(A,B,C);
                Used.Add(Pick);Total++;
                if(!(Total%40))Batches++;
            }
        }
        UE_LOG(LogTemp,Display,TEXT("RUSH streets id=%d placed=%d unique=%d palettes=%d clusters=%d"),
               Map,Total,Used.Num(),Parts.Num()-ScoreBefore,Batches);
    }
