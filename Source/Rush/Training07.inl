// Included in FCourse. Paint the exercises onto one connected apron so any
// line can be crossed in either direction without triggering a route change.
void TrainingGround()
{
    using namespace RushGround;
    constexpr Ink Asphalt=0x343d47, Aqua=0x10c6c3;
    auto Stripe=[&](Ink C,double X,double Y,double L,double W,double A=0.){
        Box(C,X,Y,.021,L,W,.012,A);
    };
    auto Arc=[&](Ink C,double X,double Y,double Rad,double Start,double Sweep,double Width,int N){
        for(int I=0;I<N;I++){
            const double T=Start+Sweep*(I+.5)/N;
            Stripe(C,X+Rad*FMath::Cos(T),Y+Rad*FMath::Sin(T),Rad*Sweep/N+.024,Width,
                   FMath::RadiansToDegrees(T)+90.);
        }
    };
    auto Chevron=[&](double X,double Y,Ink C){
        for(int D:{-1,1})Stripe(C,X,Y+D*1.2,4.2,.58,-D*37.);
    };
    auto Cone=[&](double X,double Y){
        Box(Navy,X,Y,.04,.52,.52,.08);
        for(int I=0;I<5;I++){
            const double W=.38-.061*I;
            Box(I==2?Snow:Orange,X,Y,.15+.14*I,W,W,.14,0,0,0,Round);
        }
    };

    // A tiled surface keeps texture coordinates small at the distant ends.
    for(int X=-1800;X<1800;X+=100)for(int Y=-800;Y<800;Y+=100)
        Surfaces.FindOrAdd(Road).Face(P(X,Y,0),P(X,Y+100,0),P(X+100,Y+100,0),P(X+100,Y,0),0,25,25);

    // 7.30 km oval. Outside kerbs alternate colours; dashed centre lines
    // and contrasting shoulders remain readable in either direction.
    for(int D:{-1,1}){
        const double Y=D*Radius;
        Box(Asphalt,0,Y,.006,2*Tangent,2*LaneHalf,.009);
        for(int Side:{-1,1}){
            const double Rad=Radius+Side*LaneHalf;
            Stripe(WhiteLine,0,D*Rad,2*Tangent,.32);
            Arc(WhiteLine,D*Tangent,0,Rad,D<0?UE_HALF_PI:-UE_HALF_PI,UE_PI,.32,256);
        }
        for(int I=0;I<256;I++){
            const double A=(D<0?UE_HALF_PI:-UE_HALF_PI)+UE_PI*(I+.5)/256;
            const double C=FMath::Cos(A),S=FMath::Sin(A);
            auto Band=[&](Ink Color,double Rad,double Width,double Z){
                Box(Color,D*Tangent+C*Rad,S*Rad,Z,Width,UE_PI*(Rad+Width*.5)/256+.02,.009,
                    FMath::RadiansToDegrees(A));
            };
            Band(Asphalt,Radius,2*LaneHalf,.006);
            Band((I/2)%2?Orange:Snow,Radius+LaneHalf+1.,1.6,.022);
            if(I%3==0)Band(WhiteLine,Radius,.24,.022);
        }
        for(int X=-950;X<960;X+=20)Stripe(WhiteLine,X,Y,7,.24);
        for(int X=-900;X<=900;X+=100){
            Stripe(Aqua,X,Y+D*14,22,1.);
            Stripe(Aqua,X,Y-D*14,22,1.);
        }
    }

    // Acceleration straight and the final braking section.
    for(int D:{-1,1}){
        Stripe(WhiteLine,0,StraightY+StripHalf*D,3000,.38);
        Stripe(YellowLine,0,StraightY+12*D,3000,.24);
    }
    for(int X=-1490;X<1500;X+=20)Stripe(WhiteLine,X,StraightY,7,.24);
    for(int I=0;I<=30;I++){
        const double X=StartX+I*100;
        for(int D:{-1,1}){
            const double Y=StraightY+D*15;
            Stripe(I>=26?Orange:Aqua,X,Y,2.,5.);
            if(I%5==0 || I==4){
                Box(Navy,X,Y,1.72,.26,5.,3.44);
                Box(I==30?Orange:Aqua,X,Y,3.52,.29,5.,.16);
                Caption(FString::FromInt(I*100)+TEXT(" M"),X-.15,Y,1.8,1.15);
            }
        }
    }
    for(double X:{StartX,TimingLine}){
        Stripe(X==StartX?WhiteLine:Aqua,X,StraightY,.42,2*StripHalf);
        for(int D:{-1,1}){
            Box(Navy,X,StraightY+D*12,3,.5,.5,6);
            Box(Aqua,X,StraightY+D*12,5.75,.62,.62,1.5);
        }
    }
    for(int I=0;I<44;I++)for(int J=0;J<3;J++)
        Stripe((I+J)%2?Snow:Navy,FinishX+.5*J,StraightY+(I-21.5)*.5,.50,.50);
    for(int I=0;I<8;I++)Stripe(Orange,FinishX+12+I*11,StraightY,1.,20.);

    // Open square, reference grid and slalom. Cones are soft markers.
    for(int I=-500;I<=500;I+=50)for(int J=-500;J<=500;J+=50){
        Stripe(Zinc,I,J,2.4,.12);
        Stripe(Zinc,I,J,.12,2.4);
    }
    for(int D:{-1,1})for(int I=-480;I<=480;I+=40){
        Stripe(Aqua,I,500*D,25,.45);
        Stripe(Aqua,500*D,I,.45,25);
    }
    for(int I=0;I<19;I++){
        const double X=-365+I*31;
        Cone(X,-330);
        Chevron(X,-330+(I%2?5:-5),I%2?Aqua:Orange);
    }
    for(int D:{-1,1})Stripe(WhiteLine,-85,-330+11*D,650,.23);
    for(double R0:{30.,60.,100.})Arc(R0==60?YellowLine:WhiteLine,-200,100,R0,0,UE_TWO_PI,.42,128);
    for(int D:{-1,1}){
        Arc(D<0?Aqua:Orange,220,170+D*74,74,0,UE_TWO_PI,.56,128);
        Arc(WhiteLine,220,170+D*74,64,0,UE_TWO_PI,.22,128);
    }
    // Three linked bends and a 180-degree hairpin.
    for(int D:{-1,1}){
        for(int I=0;I<180;I++){
            const double X=-430+I*4.,T=UE_TWO_PI*(I+.5)/120.;
            const double Slope=42.*UE_TWO_PI/480.*FMath::Cos(T);
            Stripe(D<0?WhiteLine:YellowLine,X+2,370+42*FMath::Sin(T)+D*10,
                4.1*FMath::Sqrt(1+Slope*Slope),.35,FMath::RadiansToDegrees(FMath::Atan(Slope)));
        }
        const double R0=65.+D*10.;
        Arc(D<0?Orange:WhiteLine,1030,-150,R0,-UE_HALF_PI,UE_PI,.42,96);
        for(int K:{-1,1})Stripe(D<0?Orange:WhiteLine,810,-150+K*R0,440,.42);
    }
    for(int I=0;I<BumpCount;I++){
        const double Start=BumpX+I*BumpSpacing;
        for(int J=0;J<10;J++){
            const double X=Start+BumpWidth*J/10.,End=X+BumpWidth/10.;
            const double A=Bump(X,BumpY)+.005,B=Bump(End,BumpY)+.005;
            Surfaces.FindOrAdd(I%2?Orange:YellowLine).Face(P(X,BumpY-5,A),P(X,BumpY+5,A),
                P(End,BumpY+5,B),P(End,BumpY-5,B));
        }
    }
    for(int D:{-1,1})Stripe(WhiteLine,590,BumpY+6*D,220,.3);
    for(int I=1;I<StationCount;I++){
        const auto& Gate=Stations[I];
        Chevron(Gate.X+10,Gate.Y,Aqua);
    }
    // Keep all buildings outside the bounds. Colour bands distinguish sides.
    for(int D:{-1,1}){
        for(int I=-175;I<175;I++){
            const double X=I*10+5;
            Box(I%3==0?(D<0?Orange:Teal):Snow,X,D*(LimitY+.4),.67,10,.8,1.34);
            if(I%10==0){
                Box(Iron,X,D*(LimitY+3),8,.35,.35,16);
                Box(Navy,X,D*(LimitY+3),16,6,1.2,1.3);
                Box(Lamp,X,D*(LimitY+2.35),16,5.7,.12,.92);
            }
        }
        for(int I=-76;I<76;I++)Box(I%2?Orange:Navy,D*(LimitX+.4),I*10+5,.67,.8,10,1.34);
        ControlTower(D*380,D*815,1.6);
        for(int I=-8;I<=8;I++){
            const double X=I*140,Y=D*860,H=R(13.,38.);
            Box(Cream,X,Y,H*.5,118,75,H);
            Box(Glass,X,Y-D*38.,H*.7,114,1.5,4.);
            Box(D>0?Teal:Orange,X,Y,H,121,78,1.);
        }
    }
    CommitSurfaces();
    CommitParts();
}
