#include "RushVersion.h"
#include "RushDrive.h"
#include "RushTrackBundle.h"
#include "TrainingGround.h"
#include "CanvasItem.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "Engine/Font.h"
#include "Engine/World.h"
#include "GlobalRenderResources.h"
#include "Styling/CoreStyle.h"

namespace RushScreen
{
using Ink=FLinearColor;
const Ink Navy(.003f,.011f,.028f,1.f);
const Ink White(.97f,.99f,1.f,1.f);
const Ink Blue(.51f,.69f,.81f,1.f);
const Ink Lime(.74f,1.f,.025f,1.f);
const Ink Red(1.f,.028f,.045f,1.f);
const Ink Amber(1.f,.40f,.034f,1.f);
const Ink Cyan(.018f,.805f,1.f,1.f);
struct FRouteLabel
{
    const TCHAR* Name;
    const TCHAR* City;
    const TCHAR* Grade;
    const TCHAR* Distance;
    int32 Difficulty;
};
static constexpr FRouteLabel Courses[]={
    {TEXT("北京长安街夜景"),TEXT("BEIJING"),TEXT("简单"),TEXT("16.0 KM"),1},
    {TEXT("三亚海岸"),TEXT("SANYA"),TEXT("中等"),TEXT("12.0 KM"),2},
    {TEXT("妙峰山山路"),TEXT("MIAOFENG"),TEXT("困难"),TEXT("9.6 KM"),3},
    {TEXT("沈阳中街"),TEXT("SHENYANG"),TEXT("中等"),TEXT("10.5 KM"),2},
    {TEXT("汽车训练场"),TEXT("TRAINING"),TEXT("自由"),TEXT("FREE"),0},
    {TEXT("中关村（预览）"),TEXT("ZHONGGUANCUN"),TEXT("测试"),TEXT("8.6 KM"),3}
};
static_assert(UE_ARRAY_COUNT(Courses)==FRushTrack::Count);
const FRouteLabel& Course(const ARushMode& Mode)
{
    return Courses[FMath::Clamp(int32(Mode.Track.Id),0,int32(UE_ARRAY_COUNT(Courses))-1)];
}

Ink Fade(Ink C,float Alpha) { C.A=Alpha; return C; }
FString Timer(double Seconds)
{
    const int32 MS=FMath::Max(0,FMath::RoundToInt32(Seconds*1000.));
    return FString::Printf(TEXT("%02d:%02d.%03d"),MS/60000,MS/1000%60,MS%1000);
}

// Virtual coordinates remain anchored to the viewport edges on wide screens.
struct FOverlay
{
    UCanvas* Surface;
    float Scale,W,H;
    TArray<FCanvasUVTri> Tris;
    explicit FOverlay(UCanvas* InSurface) : Surface(InSurface)
    {
        Scale=FMath::Min(Surface->SizeX/1920.f,Surface->SizeY/1080.f);
        W=Surface->SizeX/Scale;
        H=Surface->SizeY/Scale;
        Tris.Reserve(96);
    }
    FVector2D P(float X,float Y) const { return FVector2D(X*Scale,Y*Scale); }
    void Flush()
    {
        if (!Tris.Num()) return;
        FCanvasTriangleItem Shape(Tris,GWhiteTexture);
        Shape.BlendMode=SE_BLEND_Translucent;
        Surface->DrawItem(Shape);
        Tris.Reset();
    }
    void Tri(FVector2D A,FVector2D B,FVector2D C,Ink ACol,Ink BCol,Ink CCol)
    {
        FCanvasUVTri& Face=Tris.AddDefaulted_GetRef();
        Face.V0_Pos=A; Face.V1_Pos=B; Face.V2_Pos=C;
        Face.V0_UV=Face.V1_UV=Face.V2_UV=FVector2D::ZeroVector;
        Face.V0_Color=ACol; Face.V1_Color=BCol; Face.V2_Color=CCol;
    }
    void Panel(float X,float Y,float Width,float Height,Ink A,Ink B,Ink C,Ink D,float Slant=0)
    {
        const FVector2D TL=P(X+Slant,Y), TR=P(X+Width+Slant,Y);
        const FVector2D BL=P(X,Y+Height), BR=P(X+Width,Y+Height);
        Tri(TL,TR,BR,A,B,C); Tri(TL,BR,BL,A,C,D);
    }
    void Bar(float X,float Y,float Width,float Height,Ink C,float Slant=0)
    {
        if (Width>0 && Height>0) Panel(X,Y,Width,Height,C,C,C,C,Slant);
    }
    void Stroke(float X,float Y,float U,float V,float Thick,Ink C)
    {
        const FVector2D A=P(X,Y), B=P(U,V);
        const FVector2D N=FVector2D(Y-V,U-X).GetSafeNormal()*(Scale*Thick*.5f);
        Tri(A+N,A-N,B-N,C,C,C); Tri(A+N,B-N,B+N,C,C,C);
    }
    void Label(const FString& Value,float X,float Y,float Size,Ink C,bool Center=false,
               const TCHAR* Face=TEXT("Bold"),int32 Tracking=0)
    {
        Flush();
        FSlateFontInfo Font=FCoreStyle::GetDefaultFontStyle(FName(Face),Size*Scale*.75f);
        Font.LetterSpacing=Tracking;
        FCanvasTextItem Item(P(X,Y),FText::FromString(Value),Font,C);
        Item.Font=GEngine->GetMediumFont();
        Item.bCentreX=Center;
        Item.bCentreY=true;
        Surface->DrawItem(Item);
    }
    void Mark(float X,float Y,float Size,bool Release=false)
    {
        for (int32 J=0;J<3;++J)
            Bar(X+J*.155f*Size,Y-.34f*Size,.104f*Size,.71f*Size,
                Fade(Lime,.36f+J*.32f),.18f*Size);
        Label(Release?FString(TEXT("RUSH "))+RushVersion::Release():FString(TEXT("RUSH")),X+.60f*Size,Y,Size,White,false,TEXT("BlackItalic"),-50);
    }
    void MenuButton(const ARushMode& Mode,int Action,const TCHAR* Text,bool Primary=false)
    {
        const auto Box=FRushMenu::Bounds(Action,W,H);
        const bool Hot=Mode.Menu.Hover==Action;
        Bar(Box.Min.X,Box.Min.Y,Box.GetSize().X,Box.GetSize().Y,Hot?White:Primary?Lime:Fade(Navy,.88f),7);
        Label(Text,Box.GetCenter().X,Box.GetCenter().Y,24,Hot||Primary?Navy:White,true);
    }
    #include "Garage.inl"
    void Graphics(const ARushMode& Mode)
    {
        using UI=FRushMenu;
        const auto& M=Mode.Menu;
        const float L=W*.5f-412,Y=H*.5f-364;
        Bar(0,0,W,H,Fade(Navy,.63f));
        Bar(L,Y,824,728,Fade(Navy,.97f));
        Bar(L,Y,115,6,Lime);
        Label(TEXT("画质设置"),L+54,Y+70,42,White);
        Label(RushVersion::Full(),L+54,Y+124,20,Blue);
        Label(FString(TEXT("当前   /   "))+UI::Title(M.Active),L+675,Y+70,22,Lime,true);
        const TCHAR* Details[]={TEXT("85%   ·   优先帧率，降低阴影与雾采样"),
            TEXT("120%   ·   原版屏幕空间反射与间接光"),
            TEXT("135%   ·   提高渲染分辨率与间接光采样"),
            TEXT("120%   ·   高画质配置（样板仅历史诊断）")};
        for(int I=UI::Balanced;I<=UI::Extreme;I++){
            const auto Box=UI::Bounds(I,W,H);
            const bool Selected=M.Pending==I;
            const auto Mid=Box.GetCenter();
            Bar(Box.Min.X,Box.Min.Y,716,80,Selected?Lime:Fade(White,M.Hover==I?.19f:.064f),6);
            Label(UI::Title(I),L+84,Mid.Y,26,Selected?Navy:White);
            Label(Details[I-UI::Balanced],L+249,Mid.Y,21,Selected?Navy:Blue);
        }
        const bool Restart=(M.Active==UI::Extreme)!=(M.Pending==UI::Extreme);
        Label(M.WriteError?TEXT("保存失败，请检查 Saved 目录权限"):Restart?
            (M.Pending==M.Saved?TEXT("已保存。退出后用项目启动脚本重启生效"):TEXT("切换极致档需保存并重启游戏")):
            TEXT("保存后立即生效"),L+60,Y+578,22,Restart||M.WriteError?Amber:Blue);
        MenuButton(Mode,UI::Back,TEXT("返回"));
        MenuButton(Mode,UI::Apply,Restart?TEXT("保存设置"):TEXT("应用并返回"),true);
    }
    void Intro(const ARushMode& Mode)
    {
        const Ink Clear=Fade(Navy,0);
        Panel(0,0,985,H,Fade(Navy,.66f),Clear,Clear,Fade(Navy,.98f));
        Panel(0,H-770,780,770,Fade(Navy,.28f),Clear,Clear,Fade(Navy,.67f));
        Panel(0,H-380,W,380,Clear,Clear,Fade(Navy,.30f),Fade(Navy,.74f));
        const float L=95, Y=H-813;
        Label(RushTrackBundle::Requested()?TEXT("场景候选预览 / 不计成绩"):TEXT("单人计时    /    自由练车"),L+6,Y,21,Lime,false,TEXT("Bold"),92);
        Mark(L,Y+95,105,true);
        Label(TEXT("M4 COMPETITION"),L+5,Y+194,41,White,false,TEXT("BlackItalic"),-10);
        Label(TEXT("选择赛道"),L+6,Y+275,24,White);
        Label(TEXT("点击切换"),L+397,Y+275,21,Blue);
        for(int32 J=0;J<RushCourses::SelectableCount;++J)
        {
            const int32 Id=RushCourses::IdAtRow(J);
            const bool Active=Mode.Track.Id==Id;
            const bool Available=!RushTrackBundle::Requested()||RushTrackBundle::HasRegistry(Id);
            const float Row=Y+334+J*68.f;
            const Ink Main=Active ? Navy : Available?White:Fade(White,.42f);
            const Ink Sub=Active ? Navy : Blue;
            Bar(L,Row-31,503,62,Active ? Lime : Mode.Menu.Hover==J?Fade(Cyan,.39f):Fade(Navy,.66f),12);
            Bar(L+58,Row-15,2,30,Fade(Main,.24f),6);
            Label(FString::FromInt(J+1),L+33,Row,26,Active ? Navy : Lime,true,TEXT("BlackItalic"));
            Label(Courses[Id].Name,L+81,Row,26,Main);
            for(int32 K=0;K<3;++K)
                Bar(L+297+K*8.f,Row+9-(K+1)*6,5,(K+1)*6,K<Courses[Id].Difficulty?Main:Fade(Main,.22f),2);
            Label(Available?Courses[Id].Grade:TEXT("未接入"),L+330,Row,21,Sub);
            Label(Courses[Id].Distance,L+443,Row,23,Main,true,TEXT("BlackItalic"));
        }
        MenuButton(Mode,FRushMenu::Start,TEXT("开始驾驶"),true);
        MenuButton(Mode,FRushMenu::Settings,TEXT("画质设置"));
        MenuButton(Mode,FRushMenu::Garage,TEXT("车库调校"));
        if(Mode.Trial.Best()>0)Label(FString(TEXT("个人最佳   "))+Timer(Mode.Trial.Best()),L+540,Y+194,23,Cyan);
        MenuButton(Mode,FRushMenu::Help,TEXT("操作说明"));
        MenuButton(Mode,FRushMenu::Practice,Mode.Track.IsTraining()?TEXT("直线测试"):TEXT("练习路段"));
        MenuButton(Mode,FRushMenu::Quit,TEXT("退出"));
    }
    // View the upcoming road along the current tangent. No turn numbers or
    // precomputed track image to keep in sync when a route is retuned.
    void RoadPreview(const ARushMode& Mode)
    {
        constexpr int32 Steps=60;
        constexpr float Span=360.f;
        FVector2D Path[Steps+1];
        const double A=Mode.Track.Heading(Mode.S);
        const double C=FMath::Cos(A), S=FMath::Sin(A);
        const FVector Origin=Mode.Track.At(Mode.S);
        const float X=208, Y=H-258;
        const float Remain=float(Mode.Track.Length()-Mode.S);
        const float Count=FMath::Clamp(Remain*Steps/Span,0.f,float(Steps));
        const int32 Last=FMath::CeilToInt(Count);
        float Width=0.f;
        for(int32 I=0;I<=Last;++I)
        {
            const double Station=FMath::Min(Mode.Track.Length(),Mode.S+I*6.);
            const FVector D=Mode.Track.At(Station)-Origin;
            const float Right=float((D.Y*C-D.X*S)*.0045);
            Width=FMath::Max(Width,FMath::Abs(Right));
            Path[I]=FVector2D(X+Right,Y-(D.X*C+D.Y*S)*.0045);
        }
        // Fade out on long straights, avoiding an empty vertical ruler.
        const float Alpha=FMath::Clamp((Width-2.f)/13.f,0.f,1.f);
        if(Alpha<.02f)return;
        for(int32 Pass=0;Pass<2;++Pass)
        {
            for(int32 I=1;I<=Last;++I)
            {
                const float T=I/float(Steps);
                const Ink Color=Pass ? (I<10?Lime:White) : Navy;
                const float Opacity=Alpha*(Pass?.94f:.8f)*(1.f-T*T*T);
                const auto& A0=Path[I-1];
                const auto& B0=Path[I];
                const FVector2D Pad=(B0-A0).GetSafeNormal()*.48;
                Stroke(float(A0.X-Pad.X),float(A0.Y-Pad.Y),float(B0.X+Pad.X),float(B0.Y+Pad.Y),
                    Pass?5.f:10.f,Fade(Color,Opacity));
            }
        }
        const double Delta=Mode.Car.heading-A;
        const FVector2D Front(FMath::Sin(Delta),-FMath::Cos(Delta)),Right(-Front.Y,Front.X);
        for(int32 J=0;J<2;++J)
        {
            const Ink Color=Fade(J?Lime:Navy,Alpha);
            const double R=J?10.:14.;
            const auto Tip=P(X,Y)+Front*(1.55*R*Scale);
            const auto Back=P(X,Y)-Front*(R*Scale);
            Tri(Tip,Back-Right*(R*Scale),Back+Right*(R*Scale),Color,Color,Color);
        }
    }
    void Bend(const ARushMode& Mode)
    {
        const double End=Mode.Track.Length();
        const double Horizon=FMath::Min(End-Mode.S,
            FMath::Clamp(Mode.Car.speed*(Mode.Track.Id==2 ? 5.1 : 4.2),145.,415.));
        auto Side=[](double K){return K>.00006?1:K<-.00006?-1:0;};
        // Keep the current cue just past turn-in. A direct left-to-right
        // chicane also registers if no sample lands on the tangent between.
        const double Tail=FMath::Clamp(Mode.Car.speed*.68,15.,46.);
        int32 Previous=Side(Mode.Track.Curve(FMath::Max(0.,Mode.S-Tail)));
        for(double D=-Tail+3.;D<=Horizon;D+=3.)
        {
            const double Start=Mode.S+D;
            if(Start<0.)continue;
            const int32 Turn=Side(Mode.Track.Curve(Start));
            if(!Turn||Turn==Previous){Previous=Turn;continue;}
            Previous=Turn;
            double Peak=0.,Arc=0.;
            for(double At=Start;At<=FMath::Min(Start+380.,End);At+=5.)
            {
                const double K=Mode.Track.Curve(At);
                if(Side(K)!=Turn)break;
                Peak=FMath::Max(Peak,FMath::Abs(K));
                Arc+=5.*FMath::Abs(K);
            }
            const bool Hairpin=Arc>2.12;
            const bool Sharp=Hairpin||Peak>=.0074;
            const float X=W*.5f, Dir=float(Turn), CX=X-116;
            const Ink Tint=Hairpin?Ink(1.f,.19f,.07f,1.f):Sharp?Amber:(D<FMath::Max(66.,Mode.Car.speed*1.5)?Lime:White);
            Bar(X-165,65,315,73,Fade(Navy,.88f),15);
            Bar(X-165,65,5,73,Tint,15);
            if(Hairpin)
            {
                Stroke(CX-Dir*14,121,CX-Dir*14,91,5,Tint);
                Stroke(CX-Dir*15,92,CX-Dir*5,83,5,Tint);
                Stroke(CX-Dir*6,84,CX+Dir*7,84,5,Tint);
                Stroke(CX+Dir*5,83,CX+Dir*15,92,5,Tint);
                Stroke(CX+Dir*14,91,CX+Dir*14,114,5,Tint);
                Stroke(CX+Dir*4,103,CX+Dir*15,115,5,Tint);
                Stroke(CX+Dir*13,115,CX+Dir*24,103,5,Tint);
            }
            else
            {
                Stroke(CX-Dir*13,121,CX-Dir*13,91,5,Tint);
                Stroke(CX-Dir*15,92,CX+Dir*22,92,5,Tint);
                Stroke(CX+Dir*10,80,CX+Dir*24,93,5,Tint);
                Stroke(CX+Dir*24,91,CX+Dir*10,104,5,Tint);
            }
            Label(Turn>0?(Sharp?TEXT("急右弯"):TEXT("右弯")):(Sharp?TEXT("急左弯"):TEXT("左弯")),
                X-39,100,24,Tint,true);
            if(D>4.)
                Label(FString::Printf(TEXT("%d m"),5*FMath::RoundToInt32(D/5.)),X+83,100,32,White,true,TEXT("BlackItalic"));
            else
                Label(TEXT("入弯"),X+83,100,25,Tint,true);
            return;
        }
    }
    // Both mechanical dials use the same degree scale and calibrated needle.
    FVector2D SweepVector(float Fraction) const
    {
        const float Angle=FMath::DegreesToRadians(144.f+252.f*Fraction);
        return FVector2D(FMath::Cos(Angle),FMath::Sin(Angle));
    }
    void RingStrip(FVector2D Origin,float Start,float End,float Inner,float Outer,Ink In,Ink Out)
    {
        if(End<=Start)return;
        const int32 Steps=FMath::Max(1,FMath::CeilToInt((End-Start)*Outer*.57f));
        FVector2D A=SweepVector(Start)*Scale;
        for(int32 J=1;J<=Steps;++J)
        {
            const FVector2D B=SweepVector(FMath::Lerp(Start,End,J/float(Steps)))*Scale;
            if(Inner>0.f)Tri(Origin+A*Inner,Origin+B*Outer,Origin+B*Inner,In,Out,In);
            Tri(Origin+A*Inner,Origin+A*Outer,Origin+B*Outer,In,Out,Out);
            A=B;
        }
    }
    void Needle(float X,float Y,float Amount,float Radius)
    {
        const FVector2D D=SweepVector(Amount);
        const FVector2D U=D*Scale,V(-U.Y,U.X),Mid=P(X,Y);
        const float Factor=Radius>100.f?1.f:.72f;
        auto Shaft=[&](float Tip,float HalfWidth,Ink Base,Ink Head)
        {
            const FVector2D Pivot=Mid-U*(16.f*Factor);
            const FVector2D Point=Mid+U*Tip;
            const FVector2D Back=V*(HalfWidth*Factor);
            const FVector2D Front=Back*.34;
            Tri(Pivot-Back,Pivot+Back,Point+Front,Base,Base,Head);
            Tri(Pivot-Back,Point+Front,Point-Front,Base,Head,Head);
        };
        const Ink Orange(1.f,.101f,.011f,1.f);
        Shaft(Radius+5,17,Fade(Red,.09f),Fade(Red,.16f));
        Shaft(Radius+3,10,Fade(Red,.32f),Fade(Red,.28f));
        Shaft(Radius+1,5,Red,Orange);
        Shaft(Radius,2.35f,Orange,Ink(1.f,.66f,.21f,1.f));
        // Concentric machined spindle with a warm reflected centre.
        const float R=13.f*Factor;
        const int32 Count=24;
        for(int32 J=0;J<Count;++J)
        {
            const FVector2D A=SweepVector((360.f/252.f)*J/Count)*(R*Scale);
            const FVector2D B=SweepVector((360.f/252.f)*(J+1)/Count)*(R*Scale);
            Tri(Mid,Mid+A,Mid+B,Navy,Blue,Blue);
            Tri(Mid,Mid+A*.83,Mid+B*.83,Fade(Orange,.90f),Navy,Navy);
            Tri(Mid,Mid+A*.33,Mid+B*.33,White,Orange,Orange);
        }
    }
    // Seven individual bevel-ended segments, including the faint unlit LCD.
    void Readout(float X,float Y,int32 Speed)
    {
        const Ink Frost(.39f,.75f,1.f,.93f), Edge(.105f,.41f,.84f,.92f);
        Bar(X-109,Y-39,214,78,Fade(Cyan,.13f),5);
        Bar(X-105,Y-36,206,72,Fade(Navy,.94f),5);
        Panel(X-102,Y-33,200,66,Frost,Frost,Edge,Edge,5);
        Bar(X-96,Y-32,197,2,Fade(White,.83f));
        const int32 Bits[]={0x3f,0x06,0x5b,0x4f,0x66,0x6d,0x7d,0x07,0x7f,0x6f};
        for(int32 Slot=0;Slot<3;++Slot)
        {
            const int32 Divisor=Slot==0?100:Slot==1?10:1;
            const int32 Mask=Slot<2&&Speed<Divisor?0:Bits[(Speed/Divisor)%10];
            const float L=X-86+Slot*39.f;
            auto Segment=[&](int32 Bit,float AX,float AY,float BX,float BY)
            {
                const Ink Color=Fade(Navy,Mask&(1<<Bit)?.98f:.068f);
                const FVector2D A=P(L+AX-AY*.08f,Y+AY),B=P(L+BX-BY*.08f,Y+BY);
                const FVector2D Along=(B-A).GetSafeNormal()*(Scale*3.0f);
                const FVector2D Across(-Along.Y,Along.X);
                Tri(A,A+Along+Across,A+Along-Across,Color,Color,Color);
                Tri(B,B-Along-Across,B-Along+Across,Color,Color,Color);
                Tri(A+Along+Across,A+Along-Across,B-Along+Across,Color,Color,Color);
                Tri(B-Along+Across,A+Along-Across,B-Along-Across,Color,Color,Color);
            };
            Segment(0,1,-23,26,-23);
            Segment(1,27,-22,27,-1);
            Segment(2,27,1,27,22);
            Segment(3,1,23,26,23);
            Segment(4,0,1,0,22);
            Segment(5,0,-22,0,-1);
            Segment(6,1,0,26,0);
        }
        Label(TEXT("KM/H"),X+62,Y+3,21,Navy,true,TEXT("BlackItalic"),22);
    }
    void Dial(const ARushMode& Mode)
    {
        const FM4Dynamics& Car=Mode.Car;
        const float BaseScale=Scale;
        const float Sizing=Surface->SizeY<850?.87f:.84f;
        Scale*=Sizing;
        const float X=W/Sizing-257.f,Y=H/Sizing-243.f;
        const float NX=X-298,NY=Y+69;
        const Ink Ice(.54f,.79f,1.f,1.f), Hot(1.f,.092f,.046f,1.f);
        const float RPM=FMath::Clamp(float(Car.rpm)/8000.f,0.f,1.f);
        const int32 Charges=Car.NitroCharges();
        const float Partial=static_cast<float>(Car.NitroFraction());
        const bool Active=Car.nitro>0, Full=!Active && (Car.large?Car.fuel>0:Charges>0);
        const float Fill=Car.large?float(Car.fuel/3.):Active ? FMath::Clamp(float(Car.nitro/Car.Duration(Car)),0.f,1.f)
                                : (Full ? 1.f : Partial);
        const float Pulse=Full ? .71f+.29f*FMath::Cos(static_cast<float>(Mode.UiTime)*3.5f) : 1.f;
        const Ink Gauge=Fade(Active||Full ? Red : Cyan,Pulse);
        Tris.Reserve(2400);
        auto Face=[&](float CX,float CY,float R,int32 Ticks)
        {
            const auto O=P(CX,CY);
            const bool Small=Ticks<40;
            constexpr float Circle=360.f/252.f;
            const float Shade=Mode.Track.Id==0?.30f:.59f;
            RingStrip(O,0.f,Circle,0,R*.78f,Fade(Navy,Mode.Track.Id==0?.18f:.32f),Fade(Navy,Shade));
            RingStrip(O,0.f,Circle,R*.78f,R+32,Fade(Navy,Shade),Fade(Navy,0.f));
            RingStrip(O,0,1,R-34,R+1,Fade(Blue,.01f),Fade(Blue,.10f));
            RingStrip(O,0,1,R+1,R+10,Fade(Blue,.14f),Fade(Blue,0.f));
            RingStrip(O,0,1,R+1,R+3,Fade(Ice,Small?.88f:.27f),Fade(Blue,.12f));
            if(!Small)
            {
                RingStrip(O,.85f,1,R-26,R,Fade(Red,.01f),Fade(Red,.62f));
                RingStrip(O,.85f,1,R,R+5,Hot,Red);
            }
            for(int32 I=0;I<=Ticks;++I)
            {
                const float T=I/float(Ticks);
                const bool Major=I%(Small?5:10)==0, Half=I%5==0;
                const FVector2D D=SweepVector(T);
                const float Inner=R-(Major?24.f:Half?16.f:10.f)*(Small?.66f:1.f);
                const Ink Tick=Small?Ice:T>=.85f?Hot:Ice;
                auto TickLine=[&](float Width,Ink Color){
                    Stroke(CX+float(D.X)*Inner,CY+float(D.Y)*Inner,
                        CX+float(D.X)*(R-3),CY+float(D.Y)*(R-3),Width,Color);
                };
                if(Half)TickLine(7,Fade(Tick,.20f));
                TickLine(Major?4.3f:Half?2.85f:1.4f,Fade(Tick,Half?1.f:.56f));
            }
        };
        Face(X,Y,182,80);
        Face(NX,NY,87,20);
        for(int32 I=0;I<=8;++I)
        {
            const auto D=SweepVector(I/8.f)*136.;
            const float TX=X+float(D.X),TY=Y+float(D.Y);
            const FString Number=FString::FromInt(I);
            Label(Number,TX+1,TY+2,33,Fade(Navy,.74f),true,TEXT("BlackItalic"));
            Label(Number,TX,TY,37,Fade(I>=7?Red:Cyan,.19f),true,TEXT("BlackItalic"));
            Label(Number,TX,TY,31,I>=7?Hot:Ice,true,TEXT("BlackItalic"));
        }
        Label(TEXT("RPM  × 1000"),X,Y-73,17,Ice,true,TEXT("Bold"),38);
        const FString GearText=Car.reverse?FString(TEXT("R")):FString::FromInt(Car.gear);
        Label(GearText,X+1,Y+50,51,Fade(Navy,.80f),true,TEXT("BlackItalic"));
        Label(GearText,X,Y+48,49,Ink(1.f,.32f,.12f,1.f),true,TEXT("BlackItalic"));
        Label(TEXT("GEAR"),X,Y+83,15,Ice,true,TEXT("Bold"),106);
        Label(TEXT("E"),NX-49,NY+36,20,Ice,true,TEXT("BlackItalic"));
        Label(TEXT("F"),NX+49,NY+36,20,Ice,true,TEXT("BlackItalic"));
        Label(TEXT("NITRO"),NX,NY+33,18,Ice,true,TEXT("BlackItalic"),53);
        Needle(X,Y,RPM,165);
        Needle(NX,NY,Fill,77);
        Bar(NX-29,NY-47,58,24,Fade(Navy,.82f));
        Label(Active ? FString::Printf(TEXT("%.1f s"),Car.nitro)
                     : FString::Printf(TEXT("%d%%"),FMath::FloorToInt(100.f*Fill)),NX,NY-35,19,White,true);
        Readout(X,Y+143,FMath::RoundToInt32(Car.speed*3.6));
        // The running charge has already been removed from the reserve.
        Bar(NX-107,NY+55,207,85,Fade(Navy,.88f),7);
        Bar(NX-91,NY+87,178,11,Fade(White,.18f),3);
        Bar(NX-91,NY+87,178*Fill,11,Gauge,3);
        Bar(NX-88,NY+87,178*Fill,1,Fade(White,.41f*Pulse));
        const bool Ready=Active&&(Car.extended>0||Car.large);
        FString State=Car.large?TEXT("按住 C   连续喷射"):Full?TEXT("C   消耗 1 格"):TEXT("过弯集气");
        if(Active&&!Car.large){
            Bar(NX-91,NY+102,178*FMath::Min(1.f,float(Car.pending)),4,Cyan,1);
            State=FString::Printf(TEXT("续时 +%.1fs   待存 %.2f"),Car.extended,Car.pending);
        }
        if(Car.large)Bar(NX-42,NY+115,129*Fill,14,Cyan,4);
        else
        for(int32 I=0;I<FM4Dynamics::NitroCapacity;++I)
        {
            const float Left=NX-42+45.f*I;
            const float Level=I<Charges ? 1.f : I==Charges ? Partial : 0.f;
            Bar(Left,NY+115,39,14,Fade(White,.20f),4);
            Bar(Left,NY+115,39*Level,14,I<Charges ? Fade(Red,Pulse) : Cyan,4);
            Bar(Left+4,NY+115,39*Level,1,Fade(White,.44f*Pulse));
        }
        Label(State,NX,NY+70,19,Ready ? Lime : White,true);
        Label(Car.large?FString::Printf(TEXT("%.0f%%"),Car.fuel*100./3.):FString::Printf(TEXT("%d / 3"),Charges),
              NX-70,NY+122,20,White,true,TEXT("BlackItalic"));
        Scale=BaseScale;
    }
    // Station and side are measured along the course. Negative is to the
    // driver's left, zero marks an overhead structure or a neighbourhood.
    void Landmark(const ARushMode& Mode)
    {
        struct FSite { double S; const TCHAR* Name; int32 Side; };
        static constexpr FSite Beijing[]={
            {620,TEXT("西段立交"),0},{3740,TEXT("西单过街桥"),0},{5235,TEXT("长安街钟楼"),-1},
            {6990,TEXT("新华门"),-1},{7185,TEXT("国家大剧院"),1},{7653,TEXT("人民大会堂"),1},
            {7900,TEXT("天安门"),-1},{8147,TEXT("国家博物馆"),1},{9560,TEXT("东单天桥"),0},
            {11690,TEXT("建国门立交"),0},{13280,TEXT("国贸中心"),0},{13750,TEXT("央视总部大楼"),-1},
            {14420,TEXT("中国尊"),-1},{15240,TEXT("东段立交"),0}
        };
        static constexpr FSite Coast[]={
            {0,TEXT("海滨赛车场"),0},{460,TEXT("椰风沙滩"),-1},{898,TEXT("冲浪营地"),-1},
            {1424,TEXT("灯塔角"),-1},{2113,TEXT("临海机场"),1},{2850,TEXT("观海栈桥"),-1},
            {3070,TEXT("海鲜集市"),-1},{3660,TEXT("海岸高架桥"),0},{4045,TEXT("海湾摩天轮"),-1},
            {4598,TEXT("浪帆连廊"),-1},{5590,TEXT("岛礁湾"),-1},{6200,TEXT("海蚀拱门"),-1},
            {7042,TEXT("珊瑚沙滩"),-1},{7850,TEXT("滨海度假区"),1},{8960,TEXT("渔港码头"),-1},
            {9630,TEXT("帆影酒店"),-1},{10620,TEXT("日落海岸"),-1},{11674,TEXT("冲刺看台"),1}
        };
        static constexpr FSite Mountain[]={
            {12,TEXT("山脚古殿"),1},{425,TEXT("山口观景亭"),-1},{815,TEXT("跨谷缆车"),0},
            {1390,TEXT("山村市集"),-1},{1875,TEXT("临谷亭"),-1},{2188,TEXT("林间古殿"),1},
            {2654,TEXT("峡谷望远台"),-1},{3172,TEXT("落石防护廊"),0},{3843,TEXT("山腰观景亭"),-1},
            {4300,TEXT("山谷悬索桥"),0},{4804,TEXT("双层山殿"),1},{5430,TEXT("茶园步道"),1},
            {5860,TEXT("山脊观景亭"),-1},{6450,TEXT("风之雕塑"),-1},{7020,TEXT("红叶摄影台"),-1},
            {7514,TEXT("望峰亭"),-1},{7822,TEXT("山中古殿"),1},{8820,TEXT("山巅观星台"),-1},
            {9179,TEXT("峰顶观景亭"),-1},{9484,TEXT("山顶三层殿"),1}
        };
        static constexpr FSite Shenyang[]={
            {0,TEXT("老北市"),0},{1760,TEXT("西关"),1},{2950,TEXT("怀远门"),0},
            {3760,TEXT("沈阳故宫"),-1},{4200,TEXT("中街西口"),0},{4800,TEXT("中街钟楼"),-1},
            {5500,TEXT("中街东口"),0},{6250,TEXT("张氏帅府"),1},{7180,TEXT("抚近门"),0},
            {8220,TEXT("东中街"),-1},{9200,TEXT("大悦城"),1},{10400,TEXT("黎明广场"),0}
        };
        static constexpr FSite Zhongguancun[]={
            {75,TEXT("微软大厦"),1},{95,TEXT("互联网金融中心"),-1},{172,TEXT("丹棱 SOHO"),-1},
            {260,TEXT("中国电子大厦"),1},{1136,TEXT("中关村街区"),0},{1997,TEXT("北大东侧路段"),0},
            {2733,TEXT("清华西路段"),0},{4012,TEXT("颐和园路段"),0},{5508,TEXT("立交预览"),0},
            {8095,TEXT("时代网络大厦"),1},{8600,TEXT("冲线"),0}
        };
        const auto Sites=Mode.Track.IsPreview()?MakeArrayView(Zhongguancun):
            Mode.Track.Id==0?MakeArrayView(Beijing):Mode.Track.Id==1?MakeArrayView(Coast):
            Mode.Track.Id==2?MakeArrayView(Mountain):MakeArrayView(Shenyang);
        for(int32 J=0;J<Sites.Num();++J)
        {
            const FSite& Site=Sites[J];
            const double Distance=Site.S-Mode.S;
            if(Distance>230.)return;
            if(Distance< -115.)continue;
            // Prevent a later landmark from obscuring the nearer one. The
            // closely spaced landmarks around the square share the interval.
            const double Before=J==0?230.:FMath::Min(230.,(Site.S-Sites[J-1].S)*.68);
            const double After=J+1==Sites.Num()?115.:FMath::Min(115.,(Sites[J+1].S-Site.S)*.32);
            if(Distance>Before||Distance< -After)continue;
            const float A=float(FMath::Clamp(FMath::Min((Before-Distance)/31.,(After+Distance)/24.),0.,1.));
            const float X=W-425+(1-A)*15.f, Y=53;
            const auto BG=Fade(Navy,.68f*A), Clear=Fade(Navy,0.f);
            const Ink Highlight=Fade(Lime,A);
            Panel(X-74,Y-9,86,102,Clear,BG,BG,Clear,12);
            Panel(X+12,Y-9,370,102,BG,Fade(Navy,.48f*A),Fade(Navy,.48f*A),BG,12);
            Panel(X+382,Y-9,43,102,Fade(Navy,.48f*A),Clear,Clear,Fade(Navy,.48f*A),12);
            Bar(X+348,Y+7,4,68,Highlight,11);
            // A hollow location pin, kept distinct from the central turn arrow.
            const float PX=X+38,PY=Y+35;
            for(int32 K=0;K<16;++K)
            {
                const float B=K*UE_TWO_PI/16.f,C=(K+1)*UE_TWO_PI/16.f;
                Stroke(PX+14*FMath::Cos(B),PY+14*FMath::Sin(B),PX+14*FMath::Cos(C),PY+14*FMath::Sin(C),3,Highlight);
            }
            Bar(PX-3,PY-3,6,6,Highlight);
            Tri(P(PX-10,PY+10),P(PX+10,PY+10),P(PX,PY+26),Highlight,Highlight,Highlight);
            const TCHAR* Side=Site.Side<0?TEXT("左侧"):Site.Side>0?TEXT("右侧"):
                Distance>18.?TEXT("前方"):TEXT("沿线");
            Label(FString::Printf(TEXT("地标   %02d / %02d     ·     %s"),J+1,Sites.Num(),Side),
                X+76,Y+17,18,Highlight,false,TEXT("Bold"),44);
            Label(Site.Name,X+75,Y+57,30,Fade(White,A));
            if(Distance>7.)
                Label(FString::Printf(TEXT("%d m"),5*FMath::RoundToInt32(Distance/5.)),
                    X+294,Y+56,25,Fade(White,A),true,TEXT("BlackItalic"));
            else Label(Distance< -22.?TEXT("已驶过"):TEXT("途经"),X+294,Y+56,21,Fade(Blue,A),true);
            return;
        }
    }
    void SprintResults(const RushGround::SprintRun& Run,float X,float Y)
    {
        Bar(X,Y,399,221,Fade(Navy,.87f));
        const Ink Status=Run.Invalid?Amber:Run.Complete()?Lime:Cyan;
        Bar(X,Y,6,221,Status);
        Label(Run.TimingFault?TEXT("计时异常    F1 重试"):Run.Invalid?TEXT("偏离直道    F1  重试"):Run.Complete()?TEXT("测试完成    F1  重测"):
              Run.Time>0?TEXT("直线测试中"):TEXT("W / ↑    起步计时"),X+23,Y+29,22,Status);
        Label(Run.Boosted?TEXT("含喷射"):TEXT("无喷射"),X+337,Y+29,17,Blue,true);
        Bar(X+23,Y+52,351,1,Fade(Blue,.44f));
        const TCHAR* Names[]={TEXT("0 – 100 KM/H"),TEXT("100 – 200 KM/H"),TEXT("400 M"),TEXT("冲线速度")};
        const double Values[]={Run.To100,Run.From100(),Run.To400m,Run.TrapKmh};
        for(int J=0;J<4;J++){
            const float Row=Y+77+J*39;
            Label(Names[J],X+24,Row,20,Blue);
            const FString Value=Run.TimingFault||Values[J]<=0?FString(TEXT("—")):J==3?
                FString::Printf(TEXT("%.1f KM/H"),Values[J]):FString::Printf(TEXT("%.3f s"),Values[J]);
            Label(Value,X+295,Row,24,Values[J]>0?White:Blue,true,TEXT("BlackItalic"));
        }
    }

    void Training(const ARushMode& Mode)
    {
        using namespace RushGround;
        const double X=Mode.S,Y=Mode.Side;
        const int32 Next=(Mode.Station+1)%StationCount;
        const TCHAR* Area=TEXT("自由练车");
        if(FMath::Abs(Y-StraightY)<14.)Area=X>FinishX?TEXT("制动区"):TEXT("直线加速");
        else if(FMath::Abs(LoopOffset(X,Y))<=LaneHalf)Area=TEXT("高速环线");
        else if(X>=480&&X<715&&FMath::Abs(Y-BumpY)<8)Area=TEXT("悬挂测试");
        else if(X>560&&X<1130&&Y>-245&&Y<-55)Area=TEXT("发卡弯");
        else if(FMath::Abs(X)<=500&&FMath::Abs(Y)<=500){
            if(Y>300&&X<320)Area=TEXT("连续 S 弯");
            else if(Y<-300&&Y>-360&&X<260)Area=TEXT("绕桩");
            else if(std::hypot(X+200.,Y-100.)<120)Area=TEXT("定圆");
            else if(FMath::Abs(X-220)<95&&FMath::Abs(Y-170)<155)Area=TEXT("八字");
            else Area=TEXT("自由广场");
        }
        Bar(40,40,399,186,Fade(Navy,.83f));
        Bar(40,40,6,186,Lime);
        Label(Area,65,75,29,White);
        Label(TEXT("M4"),360,75,18,Cyan,true,TEXT("Bold"),70);
        Label(FString::Printf(TEXT("里程    %.2f KM"),Mode.DistanceDriven*.001),65,120,21,White);
        Label(FString::Printf(TEXT("制动    %.1f M"),Mode.BrakeDistance),254,120,21,Mode.MeasuringBrake?Amber:White);
        Label(FString::Printf(TEXT("前轮    %+.1f°"),Mode.Car.FrontWheelDegrees()),65,156,21,Blue);
        Label(FString::Printf(TEXT("峰值    %.0f KM/H"),Mode.MaxKmh),254,156,21,Blue);
        Label(FString::Printf(TEXT("T    前往%s      /      R    回广场"),UTF8_TO_TCHAR(Stations[Next].Name)),65,199,20,Lime);

        Bar(40,231,399,95,Fade(Navy,.78f));
        Label(TEXT("F1    直线测试          F2    高速环线"),65,258,21,White);
        Label(TEXT("F3    绕桩练习          F4    定圆练习"),65,297,21,White);
        if(Mode.OnStrip())SprintResults(Mode.Sprint,40,332);

        // Fixed orientation. The arrow points along the bonnet even in reverse.
        const float CX=240,CY=H-225;
        constexpr float K=.102f;
        Bar(CX-190,CY-90,380,180,Fade(Navy,.78f));
        auto Line=[&](double AX,double AY,double BX,double BY,float Width,Ink Tint){
            Stroke(CX+float(AX)*K,CY+float(AY)*K,CX+float(BX)*K,CY+float(BY)*K,Width,Tint);
        };
        Line(StartX,StraightY,FinishX,StraightY,3,Amber);
        for(int D:{-1,1}){
            Line(-Tangent,D*Radius,Tangent,D*Radius,3,Blue);
            for(int I=0;I<32;I++){
                const double A=(I-16)*UE_DOUBLE_PI/64.,B=A+UE_DOUBLE_PI/64.;
                Line(D*(Tangent+Radius*FMath::Cos(A)),Radius*FMath::Sin(A),
                     D*(Tangent+Radius*FMath::Cos(B)),Radius*FMath::Sin(B),3,Blue);
            }
        }
        for(int I=0;I<StationCount;I++){
            const auto& Gate=Stations[I];
            Bar(CX+float(Gate.X)*K-3,CY+float(Gate.Y)*K-3,6,6,I==Next?Lime:Cyan);
        }
        const double A=Mode.Car.heading;
        const FVector2D Front(FMath::Cos(A),FMath::Sin(A)),Right(-Front.Y,Front.X);
        const FVector2D Here=P(CX+float(X)*K,CY+float(Y)*K);
        for(int I=0;I<2;I++){
            const double Size=Scale*(I?7.:10.);
            const Ink Tint=I?Lime:Navy;
            Tri(Here+Front*(1.8*Size),Here-(Front+Right)*Size,Here-(Front-Right)*Size,Tint,Tint,Tint);
        }
    }

    void TimeTrial(const ARushMode& Mode)
    {
        const Ink Clear=Fade(Navy,0);
        Panel(0,0,720,350,Fade(Navy,.95f),Clear,Clear,Clear);
        Panel(0,0,420,230,Fade(Navy,.74f),Fade(Navy,.38f),Fade(Navy,.38f),Fade(Navy,.49f));
        Panel(420,0,148,230,Fade(Navy,.38f),Clear,Clear,Fade(Navy,.38f));
        Panel(0,230,420,74,Fade(Navy,.49f),Fade(Navy,.38f),Clear,Clear);
        Panel(420,230,148,74,Fade(Navy,.38f),Clear,Clear,Clear);
        const float Progress=static_cast<float>(FMath::Clamp(Mode.S/Mode.Track.Length(),0.,1.));
        Bar(57,56,6,29,Lime,7);
        const FRouteLabel& Route=Course(Mode);
        Label(Route.Name,83,70,24,White);
        Label(Route.Grade,284,70,19,Lime,true);
        Label(Route.City,377,71,17,Blue,true,TEXT("Bold"),70);
        Label(Timer(Mode.Race.Elapsed),55,125,49,Mode.Race.Truncated?Amber:White,false,TEXT("BlackItalic"));
        if(RushTrackBundle::Requested())Label(TEXT("场景候选预览 / 不计成绩"),55,264,22,Amber);
        else if(!Mode.Race.Eligible())Label(Mode.Race.Truncated?TEXT("计时异常 · 成绩无效"):TEXT("练习路段"),55,264,22,Amber);
        else if(Mode.Trial.Best()>0)Label(FString(Mode.ShowGhost?TEXT("幽灵  /  "):TEXT("最佳  /  "))+Timer(Mode.Trial.Best()),55,264,22,Cyan);
        Bar(58,169,335,6,Fade(White,.29f));
        Bar(58,169,335*Progress,6,Lime);
        Label(FString::Printf(TEXT("%.2f  /  %.2f KM"),Mode.S*.001,Mode.Track.Length()*.001),58,200,20,White);
        Label(FString::Printf(TEXT("%d%%"),FMath::FloorToInt(Progress*100.f)),368,200,20,Lime,true);
        Bend(Mode);
        RoadPreview(Mode);
        Landmark(Mode);

        if(FMath::Cos(Mode.Car.heading-Mode.Track.Heading(Mode.S))*Mode.Car.SignedSpeed()<-2.)
            Label(TEXT("逆向行驶"),W*.5f,240,30,Amber,true);
    }

    void Telemetry(const ARushMode& Mode)
    {
        const FM4Dynamics& Car=Mode.Car;
        const Ink Clear=Fade(Navy,0);
        if(Mode.Track.IsTraining())Training(Mode);
        else TimeTrial(Mode);
        Dial(Mode);
        if(Car.wipeout>0||Car.impactCooldown>0){
            const TCHAR* Note=Car.wipeout>0?TEXT("失控   /   R 复位"):Car.impact==FM4Dynamics::Brush?
                TEXT("擦碰"):Car.impact==FM4Dynamics::SideHit?TEXT("侧撞"):TEXT("正面碰撞");
            Label(Note,W*.5f,H-106,26,Amber,true);
        }else if (Car.drift || Car.mini>0 || Car.window>0) {
            FString Action;
            if (Car.SlideReady() || Car.window>0)
                Action=Car.WaitingForGas() ? TEXT("再按 W / ↑    小喷") : TEXT("松开再按 W / ↑    小喷");
            else if (Car.mini>0)
                Action=Car.chain>1 ? FString::Printf(TEXT("%d 连喷"),Car.chain) : FString(TEXT("小喷"));
            else Action=TEXT("漂移中   /   补油控角");
            Bar(W*.5f-155,H-130,310,49,Fade(Navy,.84f),10);
            Label(Action,W*.5f,H-106,22,Lime,true);
        }
        const TCHAR* Types[]={TEXT("舒适"),TEXT("运动"),TEXT("赛道")};
        Panel(0,H-147,405,147,Clear,Clear,Fade(Navy,.77f),Fade(Navy,.97f));
        Panel(405,H-147,165,147,Clear,Clear,Clear,Fade(Navy,.77f));
        Label(FString::Printf(TEXT("X   %s悬挂     /     H   帮助%s"),Types[FMath::Clamp(Car.suspension,0,2)],
            Mode.Muted ? TEXT("     /     M   静音") : TEXT("")),55,H-62,21,White);
    }
    void Sheet(const ARushMode& Mode)
    {
        const float L=W*.5f-412, Y=H*.5f-364;
        Bar(0,0,W,H,Fade(Navy,.54f));
        Bar(L,Y,824,728,Fade(Navy,.95f));
        Bar(L,Y,115,6,Lime);
        const FRouteLabel& Route=Course(Mode);
        Label(Mode.Track.IsTraining()?FString(TEXT("汽车训练场    /    自由练车")):FString::Printf(TEXT("%s    /    %s    /    %.1f KM"),Route.Name,Route.Grade,
            Mode.Track.Length()*.001),L+61,Y+60,21,Lime,false,TEXT("Bold"),72);
        Mark(L+640,Y+58,39);
        Label(Mode.ShowHelp ? TEXT("驾驶操作") : Mode.Done ? TEXT("冲过终点") : TEXT("已暂停"),L+58,Y+128,45,White);
        Bar(L+60,Y+180,704,2,Fade(Blue,.26f));
        if (Mode.ShowHelp) {
            struct FHelpRow { const TCHAR* Keys; const TCHAR* Text; };
            static const FHelpRow Rows[]={
                {TEXT("1  /  2  /  3  /  4"),TEXT("1 中关村预览，2–3 计时赛，4 训练场")},
                {TEXT("↑ ↓ ← →   /   WASD"),TEXT("加速、左右转向，刹停后按住 S / ↓ 倒车")},
                {TEXT("Shift  +  A / D  或  ← / →"),TEXT("起漂，反打收车，空格手刹")},
                {TEXT("W  /  ↑"),TEXT("大角度补油续漂，回正补油小喷")},
                {TEXT("Ctrl  /  C"),TEXT("三格点按，大瓶按住，松开保留")},
                {TEXT("轻刹  /  快速反向"),TEXT("入弯起漂，抓地或漂移过弯集气")},
                {TEXT("F1  /  F2  /  F3  /  F4"),TEXT("直线测试、环线、绕桩、定圆")},
                {TEXT("X   /   V"),TEXT("切换悬挂  /  切换视距")},
                {TEXT("T"),TEXT("计时赛跳至练习点，训练场切换练习区")},
                {TEXT("R   /   M   /   G"),TEXT("复位、声音、幽灵车")},
                {TEXT("Esc  /  P"),TEXT("暂停或继续")},
                {TEXT("Q"),TEXT("暂停或完赛时退出游戏")}
            };
            float Row=Y+214;
            for (const auto& Info:Rows) {
                Label(Info.Keys,L+65,Row,22,Lime);
                Label(Info.Text,L+329,Row,22,White);
                Row+=36;
            }
            MenuButton(Mode,FRushMenu::Back,TEXT("关闭操作说明"),true);
            Label(RushVersion::Release(),L+734,Y+668,20,Blue,true,TEXT("BlackItalic"));
        } else if(Mode.OnStrip()){
            SprintResults(Mode.Sprint,L+60,Y+216);
            Label(TEXT("F1    回起点重测       R    回广场       T    下一练习区"),L+60,Y+504,22,White);


        } else {
            Label(Timer(Mode.Race.Elapsed),L+58,Y+259,83,White,false,TEXT("BlackItalic"));
            Label(FString::Printf(TEXT("最高时速   %d KM/H"),FMath::RoundToInt32(Mode.MaxKmh)),L+64,Y+343,25,Lime);
            Label(Mode.Track.IsTraining()?FString::Printf(TEXT("已行驶 %.2f KM"),Mode.DistanceDriven*.001):
                FString::Printf(TEXT("%.2f  /  %.2f KM"),Mode.S*.001,Mode.Track.Length()*.001),
                L+637,Y+343,23,White,true,TEXT("BlackItalic"));
            if(Mode.Trial.writeError)Label(TEXT("个人最佳写入失败"),L+64,Y+416,21,Amber);
            else if(Mode.Trial.improved)Label(TEXT("刷新个人最佳 · 已保存幽灵车"),L+64,Y+416,21,Lime);
            else if(Mode.Race.Truncated)
                Label(FString::Printf(TEXT("成绩无效    /    模拟超时 %d 次，丢失 %.1f ms"),Mode.Race.Truncated,Mode.Race.Lost*1000),L+64,Y+416,21,Amber);
            else Label(Mode.Race.Practice?TEXT("练习路段    /    不计成绩"):Mode.Assisted?TEXT("含加速辅助"):TEXT("加速用时"),L+64,Y+416,21,Blue);
            const int32 Targets[]={100,200,290};
            for (int32 J=0;J<3;++J) {
                const float X=L+64+J*235.f;
                Label(FString::Printf(TEXT("0 — %d KM/H"),Targets[J]),X,Y+473,20,Blue);
                Label(Mode.Split[J]>0 ? FString::Printf(TEXT("%.2f s"),Mode.Split[J]) : FString(TEXT("—")),
                    X,Y+517,36,White,false,TEXT("BlackItalic"));
            }
            Bar(L+60,Y+592,704,2,Fade(Blue,.26f));
            Label(TEXT("1 – 4   计时赛      /      5   训练场"),L+64,Y+567,20,Blue);
        }
        if(!Mode.ShowHelp){
            MenuButton(Mode,FRushMenu::Resume,Mode.Done?TEXT("返回主界面"):TEXT("继续驾驶"),true);
            MenuButton(Mode,FRushMenu::Reset,TEXT("重新开始"));
            MenuButton(Mode,FRushMenu::SheetQuit,TEXT("退出"));
        }
    }
};
}

void ARushHUD::DrawHUD()
{
    Super::DrawHUD();
    if (!Canvas || Canvas->SizeX<=0 || Canvas->SizeY<=0 || !GetWorld()) return;
    const ARushMode* Mode=GetWorld()->GetAuthGameMode<ARushMode>();
    if (!Mode) return;
    RushScreen::FOverlay Layout(Canvas);
    if(Mode->Menu.InGarage)Layout.Garage(*Mode);
    else if (Mode->Menu.Open) Layout.Graphics(*Mode);
    else if (Mode->ShowHelp || Mode->Paused || Mode->Done) Layout.Sheet(*Mode);
    else if (Mode->Ready) Layout.Intro(*Mode);
    else if(!FParse::Param(FCommandLine::Get(),TEXT("ZJClean"))) Layout.Telemetry(*Mode);
    Layout.Flush();
}
