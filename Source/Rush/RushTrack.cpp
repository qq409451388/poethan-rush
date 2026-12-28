#include "RushTrack.h"
#include "RushZgcRouteData.h"
#include "Materials/MaterialParameterCollection.h"
#include "RushPaint.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Zhongjie.h"
#include "Components/SpotLightComponent.h"
#include "TrainingGround.h"
#include "GameFramework/Actor.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshResources.h"
#include "Engine/TextureCube.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Materials/MaterialInterface.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "ProceduralMeshComponent.h"

static_assert(RushCourses::ZhongguancunLength==RushZgc::Length);

FRushTrack::FRushTrack()
{
    Select(1);
}
void FRushTrack::Select(int32 Course)
{
    Id=FMath::Clamp(Course,0,Count-1);
    Centre.Reset();Angles.Reset();
    if(IsTraining())return;
    if(IsPreview()){
        for(const auto& P:RushZgc::Samples){
            Centre.Add(FVector2D(P.X,P.Y));
            Angles.Add(P.Heading);
        }
        return;
    }
    Centre.Add(FVector2D::ZeroVector);
    Angles.Add(0.);
    for(int32 I=0; I<Length(); ++I)
    {
        const double A=Angles.Last(), K=Curve(I+.5);
        const FVector2D Next=Centre.Last()+FVector2D(FMath::Cos(A+K*.5), FMath::Sin(A+K*.5));
        Centre.Add(Next);
        Angles.Add(A+K);
    }
}

double FRushTrack::Curve(double S) const
{
    if(IsTraining())return 0.;
    if(IsPreview()){
        S=FMath::Clamp(S,0.,Length());
        const int32 I=FMath::Min(RushZgc::Length-1,static_cast<int32>(S));
        return FMath::Lerp(RushZgc::Samples[I].Curve,RushZgc::Samples[I+1].Curve,S-I);
    }
    // Ease curvature in and out; no instantaneous steering steps on entry.
    // Start, end, transition length, integrated heading change (degrees).
    static constexpr double Beijing[][4]={
        {810,1420,149,18},{1810,2480,170,-28},{2730,3320,162,10},
        {3990,4580,144,-16},{4830,5550,179,31},{6040,6590,121,-15},
        {9020,9690,148,20},{10100,10900,194,-34},{11240,11780,135,14},
        {12510,12990,116,11},{13400,14040,122,-28},{14480,15100,178,17}
    };
    static constexpr double Coast[][4]={
        {390,730,86,32},{890,1300,94,-55},{1460,1730,74,23},
        {2160,2550,93,-38},{2650,3130,115,64},{3250,3540,74,-26},
        {4000,4390,100,46},{4440,5040,116,-92},{5100,5550,95,72},
        {5600,5850,77,-42},{5890,6200,84,28},{6530,6870,90,-36},
        {6940,7370,118,64},{7610,7980,88,-52},{8180,8460,70,20},
        {8610,8950,82,36},{9010,9480,110,-75},{9550,9870,83,39},
        {10110,10380,60,-28},{10450,10870,100,63},{10980,11290,86,-43}
    };
    static constexpr double Pass[][4]={
        {186,415,48,-47},{477,730,58,98},{790,949,41,15},
        {1050,1355,56,-147},{1430,1765,66,151},{1830,2020,47,-53},
        {2130,2350,43,-62},{2400,2590,50,73},{2650,2820,36,-54},
        {2910,3110,43,102},{3170,3430,51,-134},{3500,3810,64,138},
        {3940,4160,54,-72},{4240,4450,54,-75},{4530,4830,61,146},
        {4910,5130,52,-67},{5190,5410,51,54},{5530,5810,55,-135},
        {5890,6180,56,152},{6280,6470,48,-69},{6540,6740,56,54},
        {6820,7110,58,-140},{7170,7490,64,151},{7560,7760,42,-73},
        {7810,8060,54,-62},{8140,8460,65,142},{8550,8840,62,-140},
        {8930,9170,50,106},{9210,9410,41,-55}
    };
    static constexpr double Shenyang[][4]={
        {305,684,88,34},{774,1138,83,-58},{1275,1644,81,24},
        {1850,2194,72,-45},{2240,2610,80,72},{2650,2845,43,-27},
        {3130,3355,58,34},{3400,3655,62,-42},{3860,4095,48,8},
        {5625,5960,74,-62},{6000,6215,55,35},{6330,6660,83,68},
        {6730,7060,80,-41},{7310,7730,90,48},{7810,8120,65,-59},
        {8310,8580,60,33},{8645,9020,80,-69},{9320,9710,90,73},
        {9740,10090,72,-26}
    };
    const auto Bends = Id==0?MakeArrayView(Beijing):Id==1?MakeArrayView(Coast):Id==2?MakeArrayView(Pass):MakeArrayView(Shenyang);
    for(const auto& B:Bends)
    {
        if(S<B[0]) break;
        if(S<B[1])
        {
            const double T=FMath::Min(1.,FMath::Min(S-B[0],B[1]-S)/B[2]);
            return FMath::DegreesToRadians(B[3])/(B[1]-B[0]-B[2])*T*T*(3.-2.*T);
        }
    }
    return 0.;
}
double FRushTrack::Elevation(double S) const
{
    if(IsPreview()){
        S=FMath::Clamp(S,0.,Length());
        const int32 I=FMath::Min(RushZgc::Length-1,static_cast<int32>(S));
        return FMath::Lerp(RushZgc::Samples[I].Z,RushZgc::Samples[I+1].Z,S-I);
    }
    if(Id!=2)return 0.;
    const double A=UE_TWO_PI*S/9600.;
    return .05*S+6.*FMath::Sin(6.*A)+3.9*FMath::Sin(13.*A);
}
double FRushTrack::Grade(double S) const
{
    if(IsPreview()){
        S=FMath::Clamp(S,0.,Length());
        const int32 I=FMath::Min(RushZgc::Length-1,static_cast<int32>(S));
        return FMath::Lerp(RushZgc::Samples[I].Grade,RushZgc::Samples[I+1].Grade,S-I);
    }
    if(Id!=2)return 0.;
    const double A=UE_TWO_PI*S/9600.;
    return .05+UE_TWO_PI/9600.*(36.*FMath::Cos(6.*A)+50.7*FMath::Cos(13.*A));
}

double FRushTrack::Heading(double S) const
{
    if(IsTraining())return 0.;
    S=FMath::Clamp(S,0.,Length());
    const int32 I=FMath::Min(Angles.Num()-2,static_cast<int32>(S));
    return FMath::Lerp(Angles[I],Angles[I+1],S-I);
}

FVector FRushTrack::At(double S,double Side) const
{
    if(IsTraining())return FVector(S*100.,Side*100.,0.);
    const int32 I=FMath::Clamp(static_cast<int32>(S),0,Centre.Num()-2);
    const FVector2D P=FMath::Lerp(Centre[I],Centre[I+1],S-I);
    const double A=Heading(S);
    return FVector((P.X-Side*FMath::Sin(A))*100.,(P.Y+Side*FMath::Cos(A))*100.,100.*Elevation(S));
}

namespace RushScenery
{
using Ink=uint32;
constexpr Ink Road=0, Snow=0xedece2, Navy=0x112737, Teal=0x06a69b, Orange=0xeb552a,
    Zinc=0x9ea9af, Iron=0x52636a, Cream=0xe8ddc7, Glass=0x285876, Sand=0xe9c592,
    Gold=0xffbd3a, Lamp=0xfff4cd, Water=0x087d9a, Shallows=0x20b4b0, Surf=0xa5ebe1,
    Pine=0x245139, Leaf=0x638343, Fern=0x386731, Stem=0x785437, Grass=0x8d9750;
constexpr Ink Canopy=1, Broadleaf=2, Frond=3, StoneRock=4, Autumn=5, NightPane=6,
    LitGold=7,LitIce=8,LitRed=9,LitWhite=10,LitBlue=11,WhiteLine=12,YellowLine=13,
    Branch=14, StoreGlass=15, ArcadeGlass=16, DisplayPane=17, MarketRoad=18;
enum Shape : uint8 { Block, Round, Ball };

struct FSurface
{
    TArray<FVector> Pos,Norm;
    TArray<int32> Index;
    TArray<FVector2D> UV;
    TArray<FColor> Color;
    TArray<FProcMeshTangent> Tangent;
    void Face(const FVector& A,const FVector& B,const FVector& C,const FVector& D,
              double U=0.,double W=1.,double H=1.,bool DoubleSided=false)
    {
        const int32 N=Pos.Num();
        const FVector X=(D-A).GetSafeNormal();
        const FVector Z=(X^(B-A)).GetSafeNormal();
        Pos.Append({A,B,C,D});
        UV.Append({{U,0.},{U,H},{U+W,H},{U+W,0.}});
        Index.Append({N,N+1,N+2,N,N+2,N+3});
        for(int32 I=0;I<4;I++){ Norm.Add(Z);Color.Add(FColor::White);Tangent.Emplace(X,false); }
        if(DoubleSided)Index.Append({N,N+2,N+1,N,N+3,N+2});
    }
};

struct FCourse
{
    const FRushTrack& Path;
    AActor* Owner;
    FRandomStream Rand{916021};
    TMap<Ink,UMaterialInterface*> Paints;
    TMap<uint32,TArray<FTransform>> Parts;
    TMap<Ink,FSurface> Surfaces;
    FCourse(const FRushTrack& InPath,AActor* InOwner):Path(InPath),Owner(InOwner){}
    double R(double A,double B){return A+(B-A)*Rand.FRand();}
    FVector P(double S,double Y,double Z)const {return Path.At(S,Y)+FVector(0.,0.,100.*Z);}
    double Yaw(double S)const {return FMath::RadiansToDegrees(Path.Heading(S));}
    UMaterialInterface* Mat(Ink C)
    {
        UMaterialInterface*& M=Paints.FindOrAdd(C);
        if(!M)
        {
            if(C==MarketRoad)
            {
                M=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/Zhongjie/MI_Road.MI_Road"));
                if(!M)M=RushAsphalt(Owner);
                return M;
            }
            const bool Wet=C==Water||C==Shallows||C==Surf;
            const bool Metal=C==Iron||C==Zinc;
            const FColor RGB((C>>16)&255,(C>>8)&255,C&255);
            const FLinearColor Base=FLinearColor::FromSRGBColor(RGB);
            const bool City=Path.Id==0||Path.Id==3;
            if(C>=LitGold&&C<=LitBlue)
            {
                constexpr uint32 Bulbs[]={0xffbd63,0x99c7ff,0xff2315,0xffedd7,0x2898ff};
                auto L=Bulbs[C-LitGold];
                FLinearColor Tint=FLinearColor::FromSRGBColor(FColor((L>>16)&255,(L>>8)&255,L&255));
                return M=RushPaint(Owner,Tint,.31f,.08f,City?(C==LitWhite?8.f:4.6f):1.25f);
            }
            const bool Line=C==WhiteLine||C==YellowLine;
            const bool Wall=C==Cream||C==Snow||Metal;
            const TCHAR* Name=C==Road?TEXT("Tar05"):C==NightPane?TEXT("Windows05"):
                C==Branch?TEXT("Bough05"):C==StoreGlass?TEXT("Store05"):
                C==ArcadeGlass?TEXT("Shopfront05"):C==DisplayPane?TEXT("Display05"):
                C==Frond?TEXT("Frond04"):C==Broadleaf?TEXT("Leaves05"):
                C==Canopy?TEXT("Canopy04"):C==Autumn?TEXT("Autumn04"):
                C==StoneRock?TEXT("Stone04"):C==Stem?TEXT("Bark04"):C==Grass?TEXT("Lawn04"):
                C==Sand?TEXT("Sand04"):Wet?TEXT("Tide04"):Line?TEXT("Mark04"):Wall?TEXT("Facade04"):nullptr;
            if(Name)
            {
                const FString Asset=FString::Printf(TEXT("/Game/RushArt/%s.%s"),Name,Name);
                if(auto* Source=LoadObject<UMaterialInterface>(nullptr,*Asset))
                {
                    if(!Wall&&!Line&&!Wet&&C!=Road)return M=Source;
                    auto* MID=UMaterialInstanceDynamic::Create(Source,Owner);
                    if(C==Road)
                    {
                        MID->SetScalarParameterValue(TEXT("Wet"),Sample?.24f:Path.Id==3?.84f:City?.98f:Path.Id==1?.32f:.14f);
                        MID->SetScalarParameterValue(TEXT("Festival"),Path.Id==3&&!Sample?1.f:0.f);
                        MID->SetScalarParameterValue(TEXT("Lane"),Path.Id==2?5.8f:4.5f);
                    }
                    if(Wall||Wet)MID->SetVectorParameterValue(TEXT("Paint"),Wet?Base*.76f:Base);
                    if(Wall&&Metal){
                        MID->SetScalarParameterValue(TEXT("Rough"),.34f);
                        MID->SetScalarParameterValue(TEXT("Metal"),.63f);
                    }
                    if(Line){
                        MID->SetScalarParameterValue(TEXT("Glow"),Sample?0.f:City?.044f:.008f);
                        MID->SetVectorParameterValue(TEXT("Paint"),C==WhiteLine?
                           FLinearColor(.80f,.79f,.71f):FLinearColor(.94f,.44f,.037f));
                    }
                    return M=MID;
                }
            }
            const float Glow=C==Lamp?3.8f:Sample||!City?0.f:C==0xb62818?.65f:C==0xdf8222?.60f:
                C==0xffc05a?.90f:C==0xe8cfaa?.22f:C==Gold||C==Teal||C==Orange?.29f:.04f;
            M=C==Road?RushAsphalt(Owner):RushPaint(Owner,FLinearColor::FromSRGBColor(RGB),
                Wet?.22f:C==Glass?.117f:Metal?.36f:.76f,
                Metal?.54f:C==Glass?.57f:Wet?.14f:0.f,Glow);
        }
        return M;
    }
    template<class T> T* NewPart()
    {
        T* Part=NewObject<T>(Owner);
        Part->SetupAttachment(Owner->GetRootComponent());
        Part->SetMobility(Owner->GetRootComponent()->GetMobility());
        Part->SetCanEverAffectNavigation(false);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetGenerateOverlapEvents(false);
        Owner->AddInstanceComponent(Part);
        return Part;
    }
    void Solid(Ink C,Shape Form,const FVector& Mid,const FVector& Size,const FQuat& Q)
    {
        Parts.FindOrAdd((uint32(Form)<<24)|C).Emplace(Q,Mid,Size);
    }
    void Box(Ink C,double S,double Y,double Z,double L,double W,double H,
             double Heading=0.,double Roll=0.,double Pitch=0.,Shape Form=Block)
    {
        Solid(C,Form,P(S,Y,Z),FVector(L,W,H),FRotator(Pitch,Yaw(S)+Heading,Roll).Quaternion());
    }
    void Bar(Ink C,const FVector& A,const FVector& B,double Width,double Depth=0.,Shape Form=Block)
    {
        const FVector D=B-A;
        Solid(C,Form,(A+B)*.5,FVector(Width,Depth>0.?Depth:Width,D.Size()*.01),
              FRotationMatrix::MakeFromZ(D).ToQuat());
    }
    void Caption(const FString& Label,double S,double Y,double Z,double Height,double Angle=0.)
    {
        auto* Text=NewPart<UTextRenderComponent>();
        Text->SetRelativeLocationAndRotation(P(S,Y,Z),FRotator(0.,Yaw(S)+180.+Angle,0.));
        Text->SetWorldSize(float(Height*100.));
        Text->SetHorizontalAlignment(EHTA_Center);
        Text->SetVerticalAlignment(EVRTA_TextCenter);
        Text->SetText(FText::FromString(Label));
        Text->SetTextRenderColor(FColor::White);
        Text->SetCastShadow(false);
        Text->SetCullDistance(46000.f);
        Text->RegisterComponent();
    }
    void CommitSurfaces(bool PavementOnly=false)
    {
        if(!Surfaces.Num())return;
        auto* Mesh=NewPart<UProceduralMeshComponent>();
        if(PavementOnly&&Sample)Mesh->SetCastShadow(false);
        int32 Section=0;
        for(auto& Pair:Surfaces)
        {
            FSurface& G=Pair.Value;
            Mesh->CreateMeshSection(Section,G.Pos,G.Index,G.Norm,G.UV,G.Color,G.Tangent,false);
            Mesh->SetMaterial(Section++,Mat(Pair.Key));
        }
        Mesh->RegisterComponent();
        Surfaces.Reset();
    }
    void CommitParts()
    {
        UStaticMesh* Shapes[]={
            LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cube.Cube")),
            LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Cylinder.Cylinder")),
            LoadObject<UStaticMesh>(nullptr,TEXT("/Engine/BasicShapes/Sphere.Sphere"))
        };
        int32 Instances=0,Groups=0;
        for(auto& Pair:Parts)
        {
            UStaticMesh* Mesh=Shapes[Pair.Key>>24];
            if(!Mesh)continue;
            auto Register=[&](const TArray<FTransform>& Transforms)
            {
                auto* Inst=NewPart<UInstancedStaticMeshComponent>();
                Inst->SetStaticMesh(Mesh);
                Inst->SetMaterial(0,Mat(Pair.Key&0xffffff));
                Inst->SetCullDistances(100000,125000);
                Inst->AddInstances(Transforms,false,false,false);
                Inst->RegisterComponent();
                Instances+=Transforms.Num();
                ++Groups;
            };
            // The legacy street groups by material across 10.5 km. Bound
            // large ISMs spatially so a local VSM or ray tracing pass can
            // reject whole cells. Preserve transforms and fade distances.
            if(!Sample||Pair.Value.Num()<512)
            {
                Register(Pair.Value);
                continue;
            }
            TMap<FIntPoint,TArray<FTransform>> Cells;
            for(const FTransform& T:Pair.Value)
            {
                const FVector V=T.GetLocation()/51200.;
                Cells.FindOrAdd(FIntPoint(FMath::FloorToInt(V.X),FMath::FloorToInt(V.Y))).Add(T);
            }
            for(const auto& Cell:Cells)Register(Cell.Value);
        }
        if(Sample)UE_LOG(LogTemp,Display,TEXT("ZJ legacy instances=%d materials=%d cells=%d"),Instances,Parts.Num(),Groups);
        Parts.Reset();
    }
    // Shared vertices let the canopy, fronds and bark shade continuously.
    static void PlantVertex(FSurface& G,const FVector& Pt,const FVector& Normal,
                            const FVector& U,double Tx,double Ty,const FColor& Tint)
    {
        const FVector N=Normal.GetSafeNormal();
        G.Pos.Add(Pt);G.Norm.Add(N);G.UV.Emplace(Tx,Ty);
        G.Color.Add(Tint);
        G.Tangent.Emplace((U-N*(N|U)).GetSafeNormal(),false);
    }
    static void PlantQuad(FSurface& G,int32 Start,int32 Stride)
    {
        const int32 Next=Start+Stride;
        G.Index.Append({Start,Next,Next+1,Start,Next+1,Start+1});
    }
    static FColor LeafTint(double Light,double Warmth=1.)
    {
        auto Channel=[](double X){return uint8(FMath::Clamp(X*255.,0.,255.));};
        return FColor(Channel(Light*Warmth),Channel(Light),Channel(Light*(1.97-Warmth)),255);
    }
    // Rolling ridgeline, spurs and gullies, all in metres. The far skirt
    // stays inside the minimum radius of the road's right-hand bends.
    double Terrain(double S,double Y) const
    {
        auto Ease=[](double X){const double T=FMath::Clamp(X,0.,1.);return T*T*(3.-2.*T);};
        const double Crest=166.+12.*FMath::Sin(.019*S)+6.*FMath::Cos(.043*S);
        const double Base=81.+7.*FMath::Cos(.011*S);
        const double Silhouette=Ease((Y-Base)/(Crest-Base))*Ease((220.-Y)/(220.-Crest));
        const double X=S+.26*Y+11.*FMath::Sin(.047*Y+.008*S);
        const double Mass=57.+18.*FMath::Sin(.013*X)+12.*FMath::Cos(.022*X+.9)
                        +7.*FMath::Cos(.045*X)+4.*FMath::Sin(.083*X-.031*Y);
        const double Folds=5.1*FMath::Sin(.056*Y+.028*S)+2.6*FMath::Cos(.11*Y-.112*X)
                        +1.25*FMath::Sin(.147*S+.24*Y)+.64*FMath::Cos(.32*X-.19*Y);
        return -.27+Silhouette*Mass+FMath::Sqrt(Silhouette)*Folds;
    }
    void Outcrop(const FVector& Base,double Radius,double Height)
    {
        auto& G=Surfaces.FindOrAdd(StoneRock);
        const int32 Start=G.Pos.Num();
        const double Phase=R(0.,6.28),Slope=R(-.22,.22),Width=R(.59,1.17);
        const FVector Lean=FVector(R(-.4,.4),R(-.36,.36),0.)*(100.*Radius);
        const double Size[]={.81,1.,.84,.51};
        const double Level[]={-.29,.31,.77,.96};
        for(int I=0;I<4;++I)for(int J=0;J<8;++J)
        {
            const double A=Phase+J*(UE_TWO_PI/8.)+R(-.12,.12);
            const double X=FMath::Cos(A),Y=FMath::Sin(A),D=Size[I]*R(.8,1.14);
            const FVector V=Base+Lean*Level[I]+100.*FVector(X*D*Radius,Y*D*Radius*Width,
                                Height*(Level[I]+Slope*X*D+R(-.065,.065)));
            const FVector N(X*Size[I]-Slope,Y*Size[I]/Width,Level[I]-.32+(I==3?.6:0.));
            PlantVertex(G,V,N,FVector(-Y,X,0.),X*D,Y*D,LeafTint(.47+I*.16));
            if(I==0)continue;
            const int32 A0=Start+(I-1)*8+J,A1=Start+(I-1)*8+(J+1)%8;
            G.Index.Append({A0,A0+8,A1+8,A0,A1+8,A1});
        }
        const int32 Top=G.Pos.Num();
        PlantVertex(G,Base+Lean+FVector(0.,0.,101.*Height),FVector(-Slope,0.,1.),
                    FVector::ForwardVector,0.,0.,LeafTint(.97));
        for(int J=0;J<8;++J)G.Index.Append({Start+24+J,Top,Start+24+(J+1)%8});
    }
    // Tapered stems and wooden forks, with a root flare that extends below
    // the local ground. All dimensions here are in centimetres.
    void Twig(const FVector& Base,const FVector& Tip,double Root,double End,int Count)
    {
        auto& G=Surfaces.FindOrAdd(Stem);
        const int32 First=G.Pos.Num();
        const FVector Axis=(Tip-Base).GetSafeNormal();
        const FVector X=(Axis^FVector::RightVector).GetSafeNormal(),Y=Axis^X;
        for(int J=0;J<2;J++)for(int I=0;I<Count;++I)
        {
            const double A=I*UE_TWO_PI/Count;
            const FVector N=X*FMath::Cos(A)+Y*FMath::Sin(A);
            PlantVertex(G,(J?Tip:Base)+N*(J?End:Root),N,Axis^N,double(I)/Count,J,
                        LeafTint(J?.86:.5));
            if(J)
            {
                const int32 K=First+I,L=First+(I+1)%Count;
                G.Index.Append({K,K+Count,L+Count,K,L+Count,L});
            }
        }
    }
    // Sweep an individual bough out from its wooden joint. A curved
    // centre vein, rolled edges and changing pitch break up the silhouette.
    void Bough(const FVector& Joint,double Angle,double Reach,double Rise,
               double Spread,double Light,double Warmth,bool Fold)
    {
        auto& G=Surfaces.FindOrAdd(Branch);
        const int32 First=G.Pos.Num();
        const FVector U(FMath::Cos(Angle),FMath::Sin(Angle),0.),Side(-U.Y,U.X,0.);
        const double Roll=.5*FMath::Sin(Angle*4.57);
        const FVector Blade=FVector::UpVector*Spread+Side*(Roll*Spread);
        const FVector Leading=U*Reach+FVector::UpVector*Rise;
        const int Segments=Fold?2:1;
        for(int J=0;J<2;++J)for(int I=0;I<=Segments;++I)
        {
            const double T=double(I)/Segments,V=.71-J;
            const FVector Offset=Blade*(V-.33*T)+Side*(Spread*.26*(V+T));
            const FVector Pt=Joint+Leading*T+Offset+
                           FVector::UpVector*(Spread*.57*T*(1.-T));
            const FVector N=Side*.61+U*(.33+.37*T)+FVector::UpVector*(.74+.46*V);
            PlantVertex(G,Pt,N,U,T,J,LeafTint(Light*(.47+.31*T+.26*V),Warmth));
            if(J&&I)PlantQuad(G,First+I-1,Segments+1);
        }
    }
    // Small roadside plants are separate sprays, not scaled canopy trees.
    void Thicket(const FVector& Base,double Radius,double Height,int Count,double Phase,double Warmth)
    {
        for(int I=0;I<Count;++I)
        {
            const double A=Phase+I*2.39996;
            const double Scale=.84+.19*FMath::Sin(A*3.671);
            Bough(Base,A,Radius*Scale*108.,Height*(42.+27.*FMath::Cos(A*1.33)),
                  Height*Scale*83.,.85+.13*FMath::Sin(A*.7),Warmth,I==0);
        }
    }
    void Crown(const FVector& Base,double Radius,double Height,bool Stone=false,
               Ink Species=Broadleaf,bool Conifer=false,bool Near=false)
    {
        if(Stone){Outcrop(Base,Radius,Height);return;}
        const bool Shrub=Height<3.6;
        const bool Hero=Near||(Path.Id==0&&Height>4.8);
        const double Phase=R(-1.54,1.54);
        const double Warm=Species==Autumn?R(.72,1.18):R(.69,1.06);
        const double Light=R(.46,.78);
        if(Shrub&&(Near||Height<1.93))
        {
            Thicket(Base,Radius,Height,Near?5:4,Phase*2.,Warm);
            return;
        }
        const FVector Lean=FVector(R(-.22,.22),R(-.22,.22),0.)*(Radius*100.);
        const double Depth=R(.36,.59),Stump=Shrub?.80:Hero?.775:1.;
        const double Lift=Hero?(Conifer?.21:.33):0.;
        const double Trunk=Height*100.;
        if(Hero)
        {
            const double W=FMath::Clamp(Trunk*.022,7.,27.);
            const FVector Knee=Base+Lean*.22+FVector::UpVector*(Trunk*.205);
            const FVector Fork=Base+Lean*.49+FVector::UpVector*(Trunk*.492);
            Twig(Base-FVector::UpVector*(Trunk*.15),Knee,W*1.95,W,6);
            Twig(Knee-FVector::UpVector*W,Fork,W*1.04,W*.54,5);
            if(!Conifer)
            {
                const double Hue=Species==Autumn?1.44:Warm;
                for(int I=0;I<6;++I)
                {
                    const double A=Phase*2.+I*2.39996,T=(I+.5)/6.;
                    const FVector Radial(FMath::Cos(A),FMath::Sin(A),0.);
                    const FVector Root=FMath::Lerp(Knee,Fork,.33+.65*T);
                    const FVector Joint=Root+Radial*(Radius*(37.-13.*T))
                                       +FVector::UpVector*(Trunk*(.072+.122*T));
                    if(I<3)Twig(Root,Joint,W*.62,W*.18,4);
                    else Bough(Root,A,Radius*.39,Trunk*.16,Trunk*.17,.67,Hue,false);
                    Bough(Joint,A,Radius*(83.-27.*T+12.*FMath::Sin(4.84*A)),
                          Trunk*(.067+.16*T),Trunk*(.338-.084*T),.81+.17*T,Hue,true);
                }
            }
        }
        auto& G=Surfaces.FindOrAdd(Species);
        for(int Layer=0;Layer<2;++Layer)
        {
            const int32 Start=G.Pos.Num();
            const double A=Phase+Layer*1.57;
            const FVector Into(FMath::Cos(A),FMath::Sin(A),0.),Right(-Into.Y,Into.X,0.);
            const double W=Radius*(Hero&&!Conifer?74.:100.)*R(.86,1.11),H=Trunk*R(.89,1.05);
            const double Flip=R(0.,1.)<.5?-1.:1.,Skew=R(-.13,.13);
            for(int Row=0;Row<3;++Row)for(int Col=0;Col<3;++Col)
            {
                const double X=Col-1.,Rise=1.-Row*.5;
                const double Bend=(X*X-.51)*Depth*(Row==1?1.:.35)*(Hero?1.:Rise);
                const double Shoulder=Rise+(1.-Rise)*Lift;
                const FVector V=Base+Lean*Rise+(Right*X+Into*Bend)*W+
                        FVector(0.,0.,H*(Shoulder*(1.+Skew*X)-(Shrub?.14:.045)));
                const FVector Normal=-Into*.23+Right*(X*.48)+FVector(0.,0.,1.-Row*.29);
                const double Tx=Conifer?.833+.157*X*Flip:.5+.165*X*Flip;
                PlantVertex(G,V,Normal,Right,Tx,.002+.994*Stump*(1.-Rise),
                            LeafTint(Light*(.53+.6*Rise),Warm));
                if(Row&&Col)PlantQuad(G,Start+(Row-1)*3+Col-1,3);
            }
        }
    }
    void Hillside(double S)
    {
        auto& G=Surfaces.FindOrAdd(Canopy);
        const int32 Start=G.Pos.Num();
        for(int Row=0;Row<=37;Row++)for(int Col=0;Col<=2;Col++)
        {
            const double X=S+4.*Col,Y=72.+Row*4.;
            const double Z=Terrain(X,Y),H=Path.Heading(X);
            const FVector Along(FMath::Cos(H),FMath::Sin(H),0.),Across(-Along.Y,Along.X,0.);
            const double Stretch=FMath::Max(.22,1.-Y*Path.Curve(X));
            const double Dx=(Terrain(X+4.,Y)-Terrain(X-4.,Y))/(8.*Stretch);
            const double Dy=(Terrain(X,Y+4.)-Terrain(X,Y-4.))*.125;
            const FVector Normal=FVector::UpVector-Along*Dx-Across*Dy;
            const double Tone=.71+.15*FMath::Sin(.036*X+.061*Y)+.09*FMath::Cos(.117*X-.112*Y);
            PlantVertex(G,P(X,Y,Z),Normal,Along,X/29.,Y/29.,LeafTint(Tone,.91));
            if(Row&&Col)PlantQuad(G,Start+(Row-1)*3+Col-1,3);
        }
        // Break up the skyline with clusters. Root depth masks differences
        // between the continuous terrain and the 4 m mesh samples.
        for(double Layer:{92.,128.,158.,177.})
        {
            const double X=S+R(-1.,9.),Y=Layer+R(-10.,10.);
            const double H=R(5.9,12.4);
            Crown(P(X,Y,Terrain(X,Y)-H*.29),H*R(.43,.78),H);
        }
        if(R(0.,1.)<.21)
        {
            const double Y=R(114.,161.);
            for(int I=0;I<3;I++)
            {
                const double X=S+R(-7.,7.),Offset=Y+R(-4.,4.);
                Crown(P(X,Offset,Terrain(X,Offset)-4.),R(4.5,8.),R(5.9,11.4),true);
            }
        }
    }
    #include "Zhongjie.inl"
    void Pavement()
    {
        auto Shore=[](double S){return -24.+3.9*FMath::Sin(S*.011)+2.3*FMath::Sin(S*.037);};
        const double Width=Path.Half();
        for(int32 J=Path.IsPreview()?-20:-120;J<Path.Length()+(Path.IsPreview()?20:300);J+=2)
        {
            const double S=J,T=J+2.;
            auto Strip=[&](Ink C,double Y0,double Y1,double Z0,double Z1)
            {
                Surfaces.FindOrAdd(C).Face(P(S,Y0,Z0),P(S,Y1,Z1),P(T,Y1,Z1),P(T,Y0,Z0),
                                            (S-160.*FMath::FloorToDouble(S/160.))*.25,.5,(Y1-Y0)*.25);
            };
            // Beishi shares the calibrated binder during the title orbit.
            // Keep the original strip positions. Align UV0 in metres and
            // continue the existing dash phase without repeating sample repairs.
            const bool Market=Sample&&S>=-24.&&S<60.;
            if(Market)
            {
                auto& G=Surfaces.FindOrAdd(MarketRoad);
                G.Face(P(S,-Width,0),P(S,Width,0),P(T,Width,0),P(T,-Width,0),S-94.,2.,2.*Width);
                for(int32 I=G.UV.Num()-4;I<G.UV.Num();++I)G.UV[I].Y+=1.-Width;
            }
            else if(!Replaced(S))Strip(Road,-Width,Width,0.,0.);
            // The Extreme road shades paint and aggregate in the same pass.
            if(!Market&&!Replaced(S))for(double D:{-1.,1.})
            {
                const double Edge=D*(Width-.54),Mark=D*4.5;
                Strip(WhiteLine,Edge-.09,Edge+.09,.012,.012);
                if(Path.Id!=2&&(J+120)%10<4)Strip(WhiteLine,Mark-.078,Mark+.078,.014,.014);
                Strip(YellowLine,D*.17-.075,D*.17+.075,.013,.013);
            }
            if(!Replaced(S))for(double D:{-1.,1.})
                Strip(Zinc,D*(Width+.24)-.24,D*(Width+.24)+.24,-.012,-.012);
            if(Path.Id!=1)
            {
                if(Path.IsPreview()){
                    // Never use the 240 m old boulevard offsets on a 32 m radius.
                    Strip(0x777773,-22.,-9.48,-.14,-.075);
                    Strip(0x777773,9.48,22.,-.075,-.14);
                }else if(Path.Id==0||Path.Id==3){
                    Strip(0x525662,-240.,-9.48,-.28,-.075);
                    Strip(0x525662,9.48,240.,-.075,-.28);
                }
                if((J+120)%240==238)CommitSurfaces(true);
                continue;
            }
            Strip(Grass,9.48,96.,-.025,-.19);
            const double L=Shore(S),M=Shore(T);
            Surfaces.FindOrAdd(Sand).Face(P(S,L,-1.7),P(S,-9.48,-.02),P(T,-9.48,-.02),P(T,M,-1.7));
            Surfaces.FindOrAdd(Shallows).Face(P(S,L-13.,-1.64),P(S,L+.5,-1.63),P(T,M+.5,-1.63),P(T,M-13.,-1.64));
            const double Swash=1.2+.41*FMath::Sin(S*.9);
            Surfaces.FindOrAdd(Surf).Face(P(S,L-Swash,-1.61),P(S,L+.46,-1.61),P(T,M+.46,-1.61),P(T,M-Swash,-1.61));
            if(J%8==0)Hillside(S);
            if((J+120)%240==238)CommitSurfaces(true);
        }
        CommitSurfaces(true);
        if(Path.Id!=1)return;
        auto& Sea=Surfaces.FindOrAdd(Water);
        Sea.Face(FVector(-350000.,-600000.,-166.),FVector(-350000.,400000.,-166.),
                 FVector(1660000.,400000.,-166.),FVector(1660000.,-600000.,-166.));
        CommitSurfaces();
    }
    void Gantry(double S,const FString& Name,Ink Accent,bool Checkered)
    {
        for(int D:{-1,1})
        {
            Box(Navy,S,D*9.78,3.79,1.24,.7,7.58);
            Box(Accent,S-.65,D*9.78,3.9,.08,.4,6.18);
            Box(Zinc,S,D*9.78,.73,1.48,.89,1.46);
            for(int E:{-1,1})
            {
                Box(Iron,S+.57*E,D*9.46,4.1,.14,.16,5.54);
                Bar(Iron,P(S+.42*E,D*9.51,4.86),P(S+.42*E,D*8.12,6.31),.14);
                for(double Z:{1.4,3.15,4.91})Box(Zinc,S+.62*E,D*9.78,Z,.16,.72,.084);
            }
            for(int J=0;J<6;J++)
            {
                Box(J%3==1?Snow:Accent,S-.591,D*(5.29+J*.711),7.35,.08,.39,1.35,0.,-19.);
            }
        }
        Box(Navy,S,0.,7.35,1.04,20.35,2.1);
        Box(Accent,S,0.,6.31,1.1,20.35,.16);
        Box(Zinc,S,0.,8.43,1.18,20.41,.12);
        Box(Iron,S,0.,8.97,.082,20.3,.056);
        for(int J=-6;J<=6;J++)
        {
            Box(Iron,S,J*1.66,8.72,.063,.063,.51);
            if(J%2==0)
            {
                Bar(Iron,P(S-.53,J*1.66,8.41),P(S-1.28,J*1.66,8.56),.072);
                Box(Iron,S-1.28,J*1.66,8.51,.23,.74,.13);
                Box(Lamp,S-1.25,J*1.66,8.44,.18,.63,.045);
            }
        }
        Caption(Name,S-.58,0.,7.39,1.42);
        if(Checkered)
        {
            const int Count=Path.Id==2?22:36;
            for(int J=0;J<Count;J++)for(int I=0;I<3;I++)
                Box((J+I)%2==0?Snow:Navy,S+.5*(I-1),(.5+J-.5*Count)*.5,.021,.5,.5,.014,
                    0.,0.,FMath::RadiansToDegrees(FMath::Atan(Path.Grade(S))));
            for(int J=-2;J<=2;J++)
            {
                Box(Iron,S,J*.6,5.94,.52,.53,.64);
                Box(Lamp,S-.29,J*.6,5.94,.09,.33,.33,0.,0.,0.,Ball);
            }
        }
    }
    #include "RoadDetails05.inl"
    void Markers()
    {
        const int Goal=int(Path.Length());
        const bool OldTown=Path.Id==3;
        const Ink EventAccent=OldTown?0xbd4227:Orange;
        const double Margin=Path.Half()+1.9;
        for(int32 S=0;S<Goal;S+=250)
        {
            if(S==0 || (Path.Id==1 && S%2000==0))
            {
                const FString Title=S==0?TEXT("RUSH"):
                    FString::Printf(TEXT("%d KM"),S/1000);
                Gantry(S,Title,OldTown?EventAccent:S%4000==0?Teal:Orange,S==0);
            }
            else if(!(Path.Id==0&&S>7670&&S<8140) && (Path.Id!=2||S%500==0) &&
                    (!OldTown || (S%500==0&&(S<4100||S>5600))))
            {
                Box(Zinc,S,-Margin,1.41,.16,.16,2.82);
                Box(Navy,S,-Margin,2.64,.2,3.08,1.17);
                Box(OldTown?EventAccent:Teal,S-.113,-Margin-1.42,2.64,.041,.19,1.17);
                Caption(FString::Printf(TEXT("%.2f km"),S*.001),S-.125,-Margin+.06,2.64,.64);
            }
        }
        Gantry(Goal,TEXT("FINISH"),EventAccent,true);
        for(int32 D:{1000,500,200,100,50})
        {
            Box(Iron,Goal-D,Margin,1.39,.16,.16,2.78);
            Box(EventAccent,Goal-D,Margin,2.67,.2,3.27,1.21);
            Caption(FString::Printf(TEXT("%d m"),D),Goal-.13-D,Margin,2.67,.83);
        }
        RoadDetails05(Goal);
        for(int32 S=0;S<Goal+112;S+=24)
        {
            if(OldTown && S>=4150 && S<=5600)continue;
            for(int D:{-1,1})
            {
                if(Path.Curve(S)*D<-.00125)
                {
                    const double X=D*(Path.Half()+1.13);
                    Box(Zinc,S,X,1.23,.085,.085,2.46);
                    Box(Zinc,S,X,2.26,.083,1.32,1.53);
                    Box(Navy,S-.048,X,2.26,.033,1.245,1.455);
                    for(double Sign:{-1.,1.})
                        Box(Gold,S-.076,X,2.26+.253*Sign,.037,.23,.871,0.,Sign*D*47.);
                }
            }
        }
        if(Path.Id!=1)return;
        for(int32 S=22;S<Goal;S+=42)
        {
            const int D=(S/42)%2==0?-1:1;
            const double Y=D*9.86;
            Box(Zinc,S,Y,4.63,.17,.17,9.26,0.,0.,0.,Round);
            Box(Iron,S,Y,.53,.34,.34,1.06);
            Bar(Zinc,P(S,Y,9.18),P(S,D*7.88,9.76),.135);
            Box(Iron,S,D*7.42,9.75,.41,1.56,.145);
            Box(Lamp,S,D*7.42,9.667,.29,1.28,.051);
            if(S<460||(S>3320&&S<3970)||S>6510)
            {
                const Ink Banner=(S/42)%3==0?Orange:Teal;
                Box(Navy,S,D*10.49,5.54,.057,1.21,3.8);
                for(int E:{-1,1})Box(Iron,S,D*10.49,5.54+E*1.91,.09,1.42,.063);
                Box(Banner,S-.042,D*10.49,4.33,.054,1.21,1.39);
                for(int J=0;J<3;J++)Box(J==0?Snow:Banner,S-.054,D*10.49,5.4+J*.35,.042,.89,.147,0.,-23.);
                Caption(TEXT("RUSH"),S-.092,D*10.49,6.88,.31);
            }
        }
    }
    // The rachis of each palm leaf arches in 3D. The two sides droop
    // independently and use the entire alpha-cut frond along the bend.
    void Palm(double S,double Y,double H)
    {
        const FVector Base=P(S,Y,Y<0.?-1.68:-.21);
        const double Size=H*100.,Length=Size+(Y<0.?168.:21.);
        const double Sway=Y>10.&&Y<12.?.22:FMath::Min(1.,H*.092);
        const bool Close=FMath::Abs(Y)<21.;
        const FVector Lean(R(-148.,148.)*Sway,R(-133.,133.)*Sway,0.);
        const FVector Arch(R(-51.,51.)*Sway,R(-60.,60.)*Sway,0.);
        const FVector Hub=Base+Lean+FVector(0.,0.,Length);
        const double Radius=FMath::Clamp(Size*.0172,11.,22.);
        auto& Bark=Surfaces.FindOrAdd(Stem);
        const int32 Start=Bark.Pos.Num();
        for(int I=0;I<=10;I++)
        {
            const double T=I*.1;
            const FVector Center=Base+Lean*T+Arch*(4.*T*(1.-T))+FVector(0.,0.,T*Length);
            const double Width=Radius*(1.24-.57*T+(I==0?.37:I==9?.17:0.));
            for(int K=0;K<=8;K++)
            {
                const double A=K*UE_TWO_PI/8.;
                const FVector Radial(FMath::Cos(A),FMath::Sin(A),0.);
                const FVector Axis(-Radial.Y,Radial.X,0.);
                PlantVertex(Bark,Center+Radial*Width,Radial,Axis,K*.125,T*Length*.01,
                            LeafTint(I==0||I==10?.55:.88));
                if(I&&K)PlantQuad(Bark,Start+(I-1)*9+K-1,9);
            }
        }
        const double Phase=R(0.,6.28);
        const double Span=FMath::Clamp(Size*.44,227.,519.)*R(.88,1.11);
        auto& Leaves=Surfaces.FindOrAdd(Frond);
        // Adding the leaf section may have reallocated the surface map.
        auto& Stalk=Surfaces.FindChecked(Stem);
        const int Blades=Close?20:13,Steps=Close?6:4;
        for(int K=0;K<Blades;++K)
        {
            const int32 First=Leaves.Pos.Num();
            const double A=K*2.39996+Phase+R(-.15,.15);
            const FVector Along(FMath::Cos(A),FMath::Sin(A),0.),Across(-Along.Y,Along.X,0.);
            const double Tier=double(K)/(Blades-1);
            const double Aim=1.1-Tier*2.12+R(-.17,.17);
            const double Bend=R(.31,.54);
            const double Reach=Span*R(.84,1.13)*(1.-.46*Aim*Aim);
            const double Tilt=R(-.41,.41),Wind=R(-.2,.2);
            const double Hue=R(.83,1.)+Tier*.13,Light=R(.79,1.)-.24*Tier;
            const double Width=Span*R(.14,.198);
            const FVector Tip=Hub+Along*(Reach*.127)+Across*(Reach*Wind/36.)+
                              FVector::UpVector*(Reach/6.*(Aim+3.333*Bend));
            const FVector Root=Hub-FVector::UpVector*(5.+K*.9);
            Stalk.Face(Root-Across*4.2,Root+Across*4.2,Tip+Across*1.9,Tip-Across*1.9);
            for(int J=-1;J<=1;J++)for(int I=0;I<=Steps;I++)
            {
                const double T=double(I)/Steps,Side=double(J),Lift=Aim+4.*Bend*(1.-2.*T);
                const FVector V=Hub+Along*((T-.04)*Reach)+Across*(Side*Width+Reach*Wind*T*T)+
                    FVector::UpVector*(Reach*T*(Aim+4.*Bend*(1.-T))+
                                       Width*(Side*Tilt-.54*FMath::Abs(Side)));
                const FVector AlongLeaf=Along+Across*(2.*T*Wind)+FVector::UpVector*Lift;
                const FVector WidthAxis=Across+FVector::UpVector*(Tilt-.7*Side);
                const FVector Normal=AlongLeaf^WidthAxis;
                PlantVertex(Leaves,V,Normal,AlongLeaf,T,(Side+1.)*.5,
                            LeafTint(Light*(.56+.54*FMath::Min(T*2.,1.)),Hue));
                if(I&&J>-1)PlantQuad(Leaves,First+J*(Steps+1)+I-1,Steps+1);
            }
        }
    }
    // Arching clumps sit a little below the verge surface. Use the entire
    // blade texture, orient each spray around the root in world space.
    void Tuft(const FVector& Base,double H,double Phase,bool GoldTips)
    {
        auto& G=Surfaces.FindOrAdd(Frond);
        for(int I=0;I<5;I++)
        {
            const double A=Phase+I*2.4,Size=H*(.86+.22*FMath::Sin(A*1.79));
            const FVector U(FMath::Cos(A),FMath::Sin(A),0.),V(-U.Y,U.X,0.);
            const int32 Start=G.Pos.Num();
            const double Hue=GoldTips?1.27:.9;
            for(int J=0;J<2;J++)for(int K=0;K<3;K++)
            {
                const double T=K*.5;
                const FVector Pt=Base+Size*(U*(T*(.54+.16*I))+V*((J-.5)*.52)+
                                      FVector::UpVector*(T*(2.-1.35*T-.1*I)));
                PlantVertex(G,Pt,FVector::UpVector-U*(1.-T),U+FVector::UpVector*.7,
                            T,J,LeafTint(.33+.57*T,Hue));
                if(K&&J)PlantQuad(G,Start+K-1,3);
            }
        }
    }
    void Grove()
    {
        for(int32 Start=0;Start<Path.Length()+160.;Start+=200)
        {
            for(double S=Start+3.;S<Start+200.;S+=R(8.,16.))
            {
                // Behind the garages, leave the pit lane and overhead
                // crossings clear while breaking up the straight roofline.
                if(S<260.||S>Path.Length()-690.)
                {
                    const double Y=R(39.,49.);
                    if(R(0.,1.)<.6)Palm(S,Y,R(11.4,16.8));
                    Crown(P(S+R(-4.,4.),Y+5.,-.32),R(3.8,6.7),R(7.3,13.7));
                    continue;
                }
                if(FMath::Abs(S-641.)<9.||FMath::Abs(S-1590.)<9.||
                   FMath::Abs(S-2784.)<11.||FMath::Abs(S-3660.)<9.||
                   FMath::Abs(S-6452.)<10.||FMath::Abs(S-7325.)<12.||
                   FMath::Abs(S-9230.)<11.)continue;
                const double BeachEdge=24.-3.9*FMath::Sin(S*.011)-2.3*FMath::Sin(S*.037);
                const bool Beach=(S>255&&S<790)||(S>1260&&S<1720)||(S>2420&&S<2800)
                    ||(S>3600&&S<4410)||(S>4900&&S<5340)||(S>5950&&S<6790)
                    ||(S>7120&&S<8040)||(S>8200&&S<8690)||(S>9190&&S<9670)
                    ||(S>9990&&S<10390)||(S>10890&&S<11230);
                const bool Infield=(S>330&&S<1730)||(S>2600&&S<3410)||(S>3650&&S<6520)
                    ||(S>6910&&S<9080)||(S>9490&&S<11170);
                if(Beach)
                {
                    const double Offset=R(12.7,17.5);
                    Palm(S,-Offset,R(7.4,14.4));
                    const double Root=-.09-1.68*(Offset-9.48)/(BeachEdge-9.48);
                    Tuft(P(S,-Offset,Root),R(68.,111.),S,true);
                    if(R(0.,1.)<.34)
                        for(int I=0;I<4;I++)
                        {
                            const double B=R(11.6,13.2);
                            Thicket(P(S+R(-3.4,3.4),-B,-.19-1.68*(B-9.48)/(BeachEdge-9.48)),
                                    R(.7,1.54),R(.86,1.98),5,S+I,.94);
                        }
                }
                if(Infield&&(FMath::Sin(S*.053)>.14||R(0.,1.)<.42))
                {
                    const double Y=R(12.4,20.);
                    Palm(S,Y,R(7.5,15.6));
                    Tuft(P(S,Y,-.16),R(116.,178.),S,false);
                    Thicket(P(S+.28,Y-.44,-.14),1.58,1.84,5,S,.96);
                }
                if(Infield)
                {
                    for(int I=0;I<4;I++)
                        Tuft(P(S+R(-3.,3.),R(9.9,11.9),-.11),R(49.,116.),S+I,I==0);
                    if(R(0.,1.)<.59)
                        Crown(P(S+2.,R(14.,18.),-.28),R(2.9,4.1),R(5.3,8.2),false,Broadleaf,false,true);
                }
                if(S>320&&!(S>1720&&S<2570))
                {
                    const double Side=R(20.,31.)+4.*FMath::Sin(S*.037);
                    for(int I=0;I<8;I++)
                    {
                        const double Y=Side+R(-4.,8.);
                        Crown(P(S+R(-7.,7.),Y,-.36),R(1.1,3.7),R(1.5,3.9)+(Y-Side+4.)*.16);
                    }
                    if(R(0.,1.)<.29)
                    {
                        Palm(S-2.6,Side+2.5,R(4.8,8.7));
                        Palm(S+2.3,Side+1.4,R(3.7,6.2));
                    }
                    const bool Hotels=(S>848.&&S<1380.)||(S>2900.&&S<3560.)||
                                      (S>4480.&&S<4580.)||(S>6260.&&S<6385.)||
                                      (S>7560.&&S<8130.)||(S>9960.&&S<10470.);
                    for(int I=0;I<5;I++)
                    {
                        const double Height=R(5.1,12.4);
                        Crown(P(S+R(-8.,8.),Hotels?R(29.,36.):R(36.,76.),-.32),
                              Height*R(.43,.72),Height);
                    }
                    if(Infield&&R(0.,1.)<.61)
                        for(int I=0;I<4;I++)
                            Crown(P(S+R(-3.,3.),R(12.6,15.5),-.1),R(.57,1.28),R(.57,1.64));
                }
            }
            CommitSurfaces();
        }
    }
    void Pits(double S,int N,Ink Accent)
    {
        const double L=6.*N;
        // Deep service bays below an ocean-facing hospitality gallery.
        Box(Cream,S,26.3,.055,L,18.8,.25);
        Box(Iron,S,29.65,2.54,L,5.3,5.08);
        Box(Glass,S,24.74,7.44,L,15.54,3.86);
        Box(Navy,S,16.79,6.12,L,.26,.96);
        Box(Zinc,S,16.58,6.59,L,.32,.1);
        Box(Iron,S,16.94,8.74,L,.19,.086);
        Box(Stem,S,16.95,9.27,L,.26,.23);
        Box(Navy,S,16.98,4.6,L+.14,.58,.83);
        Box(Iron,S,16.51,4.99,L+.23,.59,.095);
        Box(Accent,S,16.62,4.21,L+.13,.26,.06);
        for(int J=0;J<=N;J++)
        {
            const double X=S-L*.5+6.*J;
            Box(Cream,X,24.89,2.58,.32,14.8,5.04);
            Box(Iron,X,17.34,2.16,.47,.91,4.24);
            Box(Zinc,X,16.88,2.21,.3,.14,4.03);
            Box(Navy,X,16.81,.43,.39,.21,.62);
            Box(Snow,X,16.75,7.56,.19,.58,3.98);
        }
        for(int J=0;J<N;J++)
        {
            const double X=S-L*.5+3.+6.*J;
            const bool Open=(J%7==2||J%7==4||J%7==5);
            const double Lift=Open?(J%7==5?2.48:3.47):.17;
            Box(J%4==1?Zinc:Iron,X,17.44,(Lift+4.23)*.5,5.8,.19,4.23-Lift);
            for(double H=Lift+.23;H<4.22;H+=.235)
                Box(J%4==1?Iron:Navy,X,17.34,H,5.76,.063,.021);
            Box(Navy,X,17.4,Lift+.04,5.69,.23,.093);
            if(!Open)
            {
                Box(Navy,X,17.29,2.32,5.68,.12,.71);
                for(int I=-2;I<=2;I++)
                    Box(Glass,X+I*1.1,17.21,2.32,1.04,.074,.58);
                Box(Accent,X,17.21,1.84,5.66,.11,.115);
            }
            else
            {
                // Ceiling battens, equipment lockers and wheeled tool drawers.
                for(double Y:{19.,22.,25.})
                {
                    Box(Navy,X,Y,4.87,5.54,.36,.24);
                    Box(Lamp,X,Y,4.72,4.93,.16,.052);
                }
                Box(Navy,X,25.73,1.42,5.68,2.35,2.56);
                Box(Accent,X,24.52,1.78,5.59,.18,.36);
                Box(Lamp,X,24.51,2.81,4.7,.09,.056);
                for(int I=0;I<=5;I++) Box(Iron,X-2.5+I,24.52,1.49,.055,.18,2.23);
                const double T=X+(J%2?1.33:-1.33);
                Box(J%2?Orange:Accent,T,18.22,.82,1.36,.79,1.06);
                Box(Navy,T,18.22,1.4,1.45,.91,.13);
                for(int I=0;I<5;I++) Box(Zinc,T,17.81,.52+.17*I,1.24,.08,.039);
                for(int D:{-1,1})Box(Iron,T+.54*D,18.,.27,.19,.16,.19,0.,90.,0.,Round);
                for(int I=0;I<5;I++)
                {
                    const double Z=.32+I*.29;
                    Box(0x222426,2.*X-T,17.72,Z,.73,.73,.274,0.,0.,0.,Round);
                    Box(I==2?Gold:Iron,2.*X-T,17.72,Z+.052,.737,.737,.017,0.,0.,0.,Round);
                }
            }
            Box(Accent,X-2.17,16.61,4.61,1.19,.19,.73);
            Caption(FString::Printf(TEXT("%02d"),J+1),X-2.17,16.49,4.61,.58,90.);
            for(int I=0;I<4;I++) Box(Iron,X+.71,16.65,4.47+.087*I,3.78,.16,.031);
            Box(Open?Lamp:Zinc,X+2.66,16.56,4.62,.18,.18,.3);
            for(int I=-1;I<=1;I++)
                Box(Iron,X+I*1.5,16.91,7.98,.072,.26,2.88);
            if(J%2==0)
            {
                Box(Snow,X,13.32,2.57,.24,.31,5.14);
                Box(Iron,X,13.32,.46,.29,.37,.71);
                Bar(Snow,P(X,13.32,3.84),P(X,14.83,5.11),.12);
            }
        }
        for(double Z:{5.23,9.74})
        {
            Box(Snow,S,23.1,Z,L+.7,19.6,.42);
            Box(Stem,S,14.9,Z-.236,L+.58,3.08,.063);
            Box(Iron,S,13.2,Z-.13,L+.79,.26,.136);
            Box(Accent,S,13.23,Z+.13,L+.76,.21,.074);
        }
        for(double Z:{5.75,6.03,6.31,6.55})
            Box(Iron,S,13.51,Z,L,.052,Z>6.4?.083:.031);
        Box(Cream,S,13.44,.056,L,7.72,.21);
        Box(Iron,S,10.02,.147,L,.27,.05);
        Box(Snow,S,10.3,.17,L,.082,.028);
        for(int J=0;J<N;J++)
        {
            const double X=S-L*.5+3.+6.*J;
            for(int D=-1;D<2;D++)Box(Zinc,X+D*2.,13.52,6.,.054,.076,1.12);
            Box(Navy,X,15.06,4.92,3.42,.31,.13);
            Box(Lamp,X,15.06,4.84,3.26,.16,.036);
            for(int D:{-1,1}) Box(Stem,X+D*1.48,15.1,9.38,.091,3.33,.24);
            if(J%5==1)
            {
                Box(Navy,X,13.11,5.48,5.88,.29,.93);
                Box(Accent,X-2.73,12.94,5.48,.19,.11,.81);
                Caption(J%10==1?TEXT("SANYA"):TEXT("PIT  LANE"),X,12.93,5.48,.59,90.);
            }
            if(J%3==1)
            {
                for(int K=0;K<14;K++)
                    Box(Stem,X-2.08+K*.321,14.59,7.44,.094,.49,3.99,27.);
            }
            else
            {
                Box(Cream,X,14.29,5.71,4.8,1.,.58);
                for(int K=0;K<8;K++)
                    Crown(P(X-2.1+K*.6,14.27,5.93),R(.26,.52),R(.29,.74));
            }
            if(J%3==0)
            {
                Box(Navy,X,11.53,.37,4.9,1.39,.58);
                Box(Cream,X,11.53,.66,5.,1.46,.092);
                for(int K=0;K<7;K++)
                    Crown(P(X-2.04+K*.68,11.54,.68),R(.43,.69),R(.54,1.17));
                if(J%6==0)Palm(X,11.43,R(6.71,8.31));
            }
        }
        CommitSurfaces();
        Box(Navy,S-L*.5-.15,25.,3.16,.3,13.6,3.);
        Caption(TEXT("RUSH   /   SANYA"),S-L*.5-.34,25.,3.16,1.65);
    }
    void Stand(double S,double L,int D,Ink Accent)
    {
        const int Sections=FMath::RoundToInt(L/13.);
        const double Span=L/Sections;
        for(int I=0;I<12;I++)
        {
            const double Y=D*(12.4+I*.83);
            const double H=2.04+I*.472;
            Box(Zinc,S,Y,H*.5,L,.83,H);
            for(int J=0;J<Sections;J++)
            {
                const double X=S-L*.5+Span*(J+.5);
                const Ink Seat=(J*3+I)%7==0?Snow:(J+I)%11==3?Navy:Accent;
                Box(Seat,X,Y,H+.18,Span-1.26,.47,.136);
                const int Qty=FMath::FloorToInt((Span-1.26)/.56);
                const double Pitch=(Span-1.26)/Qty;
                for(int K=0;K<Qty;K++)
                    Box(Seat,X+(K-.5*(Qty-1))*Pitch,Y+D*.21,H+.38,Pitch-.046,.09,.43,0.,D*8.);
                if(J>0)Box(Cream,X-Span*.5,Y-D*.58,H-.107,1.12,.43,.237);
            }
        }
        Box(Navy,S,D*11.95,1.26,L,.15,1.6);
        Box(Accent,S,D*11.84,1.93,L,.091,.16);
        for(double Z:{2.39,2.68,3.06})Box(Iron,S,D*11.93,Z,L,.068,.065);
        for(double X=S-L*.5;X<S+L*.5;X+=2.47)Box(Zinc,X,D*11.96,2.52,.065,.11,1.1);
        for(int J=1;J<Sections;J++)
        {
            const double X=S-L*.5+Span*J;
            for(int E:{-1,1})
            {
                Bar(Iron,P(X+E*.56,D*12.2,3.13),P(X+E*.56,D*21.69,8.49),.066);
                for(int I=0;I<12;I+=3)
                    Box(Iron,X+E*.56,D*(12.4+I*.83),2.59+I*.472,.073,.075,1.2);
            }
        }
        for(double X=S-L*.5+2.;X<S+L*.5;X+=8.)
        {
            Box(Iron,X,D*22.7,5.6,.42,.42,11.2);
            Box(Navy,X,D*17.5,10.74,.22,14.,.29,0.,D*5.);
            Bar(Iron,P(X,D*22.7,7.88),P(X,D*14.42,10.89),.27);
            Bar(Zinc,P(X,D*22.7,11.),P(X,D*14.42,12.63),.089);
            Bar(Iron,P(X,D*14.42,11.32),P(X,D*14.42,12.63),.089);
            Bar(Zinc,P(X,D*14.42,12.63),P(X,D*10.63,11.64),.083);
            Box(Iron,X,D*11.52,11.12,2.77,.59,.19);
            for(int J=-1;J<=1;J++)Box(Lamp,X+.84*J,D*11.49,11.02,.72,.44,.043);
        }
        Box(Snow,S,D*17.5,11.,L+1.,14.,.28,0.,D*5.);
        Box(Iron,S,D*10.6,11.5,L+1.,.24,.65);
        Box(Accent,S,D*10.46,11.72,L+1.,.12,.15);
    }
    void Bridge(double S,double Angle,Ink Accent)
    {
        const FVector C=P(S,0.,8.12);
        const FQuat Q=FRotator(0.,Yaw(S)+Angle,0.).Quaternion();
        auto Deck=[&](Ink Color,double X,double Y,double Z,double L,double W,double H)
        {
            Solid(Color,Block,C+Q.RotateVector(100.*FVector(X,Y,Z)),FVector(L,W,H),Q);
        };
        Deck(Zinc,0.,34.,0.,11.,110.,1.18);
        for(int J=-4;J<=4;J+=2)Deck(Iron,J,34.,-.82,.32,110.,.59);
        for(int J=-19;J<88;J+=5)
        {
            Deck(Zinc,0.,J,-.93,10.92,.17,.49);
            if(J>=-10&&J<=10)Deck(Lamp,0.,J,-1.19,4.21,.14,.036);
        }
        for(int D:{-1,1})
        {
            Deck(Snow,D*5.4,34.,.38,.41,110.,1.);
            Deck(Accent,D*5.63,34.,.4,.09,110.,.28);
            for(double Z:{1.19,1.52,1.86})Deck(Iron,D*5.4,34.,Z,.081,110.,.071);
            for(int J=-20;J<90;J+=2)Deck(Iron,D*5.4,J,1.37,.093,.09,1.06);
            for(int J=-19;J<86;J+=8)
            {
                Deck(Iron,D*5.4,J,3.46,.139,.142,5.96);
                Deck(Iron,D*4.69,J,6.4,1.8,.23,.18);
                Deck(Lamp,D*4.33,J,6.29,.97,.21,.064);
            }
        }
        for(int J:{-16,16,45,74})
        {
            Deck(Cream,0.,J,-4.67,3.42,2.23,8.4);
            Deck(Iron,0.,J,-1.13,8.76,4.3,1.08);
        }
    }
    void ControlTower(double S,double Y,double K)
    {
        Box(Cream,S,Y,K*11.,6.*K,5.*K,22.*K);
        Box(Iron,S,Y-2.58*K,K*11.,2.92*K,.33*K,22.*K);
        for(int I=0;I<6;I++)Box(Glass,S-3.04*K,Y,K*(3.+I*3.),.21*K,2.31*K,1.62*K);
        auto Ring=[&](Ink C,double Z,double W,double H)
        {
            Box(C,S,Y,Z*K,W*K,W*K,H*K,0.,0.,0.,Round);
        };
        Ring(Navy,21.,11.,1.);Ring(Glass,23.,10.,3.4);Ring(Snow,25.,12.,1.);
        Ring(Orange,25.63,10.,.35);Ring(Zinc,26.56,5.,1.6);
        Ring(Iron,20.33,8.2,.44);Ring(Zinc,19.85,6.9,.64);
        Ring(Navy,24.51,11.76,.13);Ring(Zinc,21.46,11.32,.16);
        for(int I=-1;I<=1;I++)Box(Snow,S-I*K,Y,28.*K,.14*K,.14*K,(6.+I*1.85)*K);
        Box(Lamp,S-K,Y,32.*K,.21*K,.21*K,.21*K,0.,0.,0.,Ball);
        for(double Offset:{-1.95,1.95})
            Box(Stem,S+Offset*K,Y-2.52*K,9.8*K,.33*K,.31*K,19.6*K);
        for(int I=0;I<18;I++)
        {
            const double A=I*UE_TWO_PI/18.;
            Box(Navy,S+5.*K*FMath::Cos(A),Y+5.*K*FMath::Sin(A),23.*K,.18*K,.18*K,3.45*K);
            auto Edge=[&](double T,double Z){
                return P(S+5.53*K*FMath::Cos(T),Y+5.53*K*FMath::Sin(T),Z*K);
            };
            Bar(Iron,Edge(A,21.4),Edge(A,22.4),.083*K);
            Bar(Iron,Edge(A,22.4),Edge(A+UE_TWO_PI/18.,22.4),.08*K);
        }
    }
    void Aerodrome()
    {
        ControlTower(285.,23.5,1.);
        ControlTower(2113.,49.,1.62);
        Box(Zinc,2130.,53.,-.1,754.,80.,.18);
        for(int S:{1852,1916,2209,2286,2348,2412})
        {
            Box(Zinc,S,63.,5.,50.,29.,10.);
            for(int D:{-1,1})Box(Snow,S+13.*D,63.,11.43,27.,32.,.49,0.,0.,-D*6.);
            for(int D:{-1,1})
            {
                Box(Iron,S+24.*D,47.99,5.,.53,1.24,10.);
                Box(Navy,S+D*12.4,48.16,10.12,25.,.59,1.34,0.,0.,-D*3.);
                Bar(Iron,P(S,47.44,12.51),P(S+D*24.,47.44,10.04),.19);
            }
            Box(Navy,S,47.51,10.71,11.4,.33,1.97);
            Caption(FString::Printf(TEXT("H   %02d"),1+(S-1852)/60),S,47.3,10.72,1.39,90.);
            for(int J=-3;J<=3;J++)
            {
                Box(Iron,S+6.*J,48.4,4.87,5.88,.32,9.74);
                Box(Glass,S+6.*J,48.2,7.54,5.49,.2,1.45);
                Box(Zinc,S+6.*J,48.06,7.54,.12,.14,1.45);
                Box(Cream,S+6.*J,48.15,2.4,5.88,.22,.41);
                Box(Zinc,S+6.*J,48.05,.47,5.88,.16,.18);
            }
            Box(Orange,S,48.,9.6,45.,.29,.75);
        }
        for(double S:{349.,1677.,1840.,2014.,2314.,2605.,3530.})
        {
            Box(Iron,S,15.,5.,.16,.16,10.);
            for(int J=0;J<5;J++)
            {
                const double D=1.18-J*.147;
                Bar(J%2?Snow:Orange,P(S+.32*J,15.+J*.95,10.-J*.21),
                    P(S+.32*(J+1),15.+(J+1)*.95,10.-(J+1)*.21),D,D,Round);
            }
        }
    }
    void Marina()
    {
        for(double S:{532.,794.,892.,1036.,1151.,1583.,1884.,2186.,2622.,3016.,3187.,
                          3367.,3555.,3823.,4510.,4708.,4813.,5470.,5612.,5850.,6316.,6494.,
                          7010.,7580.,7994.,8820.,8860.,8930.,9010.,9070.,9920.,10800.,11370.})
        {
            const double Y=-R(47.,90.),K=R(.8,1.72);
            Box(Snow,S,Y,-1.45,K*11.8,K*3.3,K*1.87,0.,0.,0.,Ball);
            Box(Navy,S,Y,-1.36,K*10.2,K*3.4,K*.66,0.,0.,0.,Ball);
            Box(Snow,S,Y,-.89,K*4.6,K*1.78,K*1.5);
            Box(Iron,S,Y,K*6.,.11,.11,K*13.51);
            for(int D:{-1,1})
            {
                const double H=D==-1?12.33:10.57;
                auto Sail=[&](double U,double V)
                {
                    return P(S+D*K*U,Y+D*K*U*.37,K*V);
                };
                Surfaces.FindOrAdd(D==-1?Snow:Teal).Face(Sail(.26,1.),Sail(.26,H),Sail(.45,H),Sail(4.63,1.2),0.,1.,1.,true);
            }
            CommitSurfaces();
        }
        // Staggered small swells break up the flat expanse of the bay.
        for(int Start=0;Start<12000;Start+=300)
        {
            for(int J=0;J<186;J++)
            {
                const double S=Start+R(0.,300.),Y=-R(34.,148.),End=S+R(2.,13.);
                const double Rise=R(.04,.23),Skew=R(-1.8,2.1);
                const double X=(S+End)*.5;
                const double Y1=Y+Skew*.5+.32,Z=-1.62+Rise;
                const FVector A=P(S,Y,-1.625),B=P(End,Y+Skew,-1.625);
                const FVector C=P(X,Y1,Z),D=P(X,Y1+.32,Z-.023);
                Surfaces.FindOrAdd(Y>-48.?Shallows:0x289bb0)
                    .Face(A,P(X,Y1+1.,-1.64),B,C);
                if(J%3==0)Surfaces.FindOrAdd(Surf).Face(A,D,B,C);
            }
            for(int J=0;J<4;J++)
            {
                const double S=Start+R(35.,265.),Y=-R(30.,63.);
                for(int I=0;I<3;I++)
                    Crown(P(S+R(-2.,2.),Y+R(-1.,1.),-2.4),R(1.1,3.8),R(1.,2.7),true);
            }
            CommitSurfaces();
        }
    }
    void Resort(double S,double Y,int Storeys,double Angle)
    {
        const FQuat Q=FRotator(0.,Yaw(S)+Angle,0.).Quaternion();
        auto Wing=[&](Ink C,double X,double Offset,double Z,double L,double W,double H)
        {
            Solid(C,Block,P(S,Y,Z)+Q.RotateVector(100.*FVector(X,Offset,0.)),FVector(L,W,H),Q);
        };
        const double Height=Storeys*3.46;
        const bool WhiteWing=Storeys%3==1;
        const bool Stepped=Storeys%2==0;
        const Ink Trim=WhiteWing?Snow:Cream;
        Wing(Glass,0.,0.,Height*.5,27.,16.,Height);
        Wing(Iron,0.,0.,1.76,29.,17.,3.62);
        Wing(Glass,0.,-8.59,1.92,26.4,.26,3.12);
        Wing(Trim,0.,-10.22,3.65,18.,7.,.34);
        for(int I=-3;I<=3;I++)Wing(Stem,I*2.76,-12.88,1.77,.25,.4,3.54);
        for(int I=0;I<=Storeys;I++)
        {
            const double Z=I*3.46;
            const double Out=Stepped?.58*FMath::Sin(I*.97):0.;
            Wing(I%5?Trim:Snow,0.,-.43-Out*.5,Z,28.2,19.+Out,I%5?.28:.53);
            if(I==Storeys || !I)continue;
            Wing(Stem,0.,-9.64-Out,Z-.17,27.96,.48,.1);
            Wing(Glass,0.,-9.67-Out,Z+.61,27.56,.091,.82);
            Wing(Zinc,0.,-9.67-Out,Z+1.09,27.61,.108,.084);
            for(int J=-3;J<=3;J++)
            {
                Wing(Trim,J*4.,-8.77,Z+1.73,.156,1.63,3.21);
                if((J+I+Storeys)%5==1)
                {
                    Wing(Stem,J*4.+1.03,-8.36,Z+1.73,1.77,.26,3.31);
                    for(int K=0;K<3;K++)
                        Wing(Iron,J*4.+.44+K*.57,-8.52,Z+1.73,.076,.15,3.31);
                }
            }
        }
        for(int D:{-1,1})
        {
            Wing(Cream,D*12.56,0.,Height*.5,1.65,19.,Height);
            Wing(Stem,D*12.56,-9.61,Height*.5,.54,.31,Height);
        }
        for(int I=0;I<6;I++)Wing(Zinc,I*4.18-10.45,-8.13,Height*.5,.22,.34,Height);
        Wing(Glass,0.,0.,Height+1.53,13.,11.,3.06);
        Wing(Trim,0.,0.,Height+3.17,16.,12.,.27);
        for(int I=-5;I<=5;I++)Wing(Stem,I*1.41,-7.2,Height+3.04,.15,4.11,.24);
        for(int D:{-1,1})
        {
            Wing(Iron,D*7.11,-7.71,Height+1.51,.17,.17,3.15);
            for(int J=-2;J<=2;J++)Wing(Trim,D*13.56,J*3.31,Height*.5,.3,.21,Height);
        }
    }
    #include "Beijing04.inl"
    #include "Shenyang05.inl"
    #include "CoastLife05.inl"
    #include "Mountain04.inl"
    #include "PassLife05.inl"
    #include "Districts05.inl"
    #include "Training07.inl"
    #include "ZhongguancunPreview.inl"
    void Build()
    {
        if(Path.IsTraining()){TrainingGround();return;}
        if(Path.IsPreview()){
            Pavement();
            Gantry(0.,TEXT("RUSH  /  ZGC PREVIEW"),Teal,true);
            Gantry(Path.Length(),TEXT("FINISH"),Orange,true);
            for(int32 S=250;S<Path.Length();S+=250){
                Box(Zinc,S,-11.,1.41,.16,.16,2.82);
                Box(Navy,S,-11.,2.64,.2,3.08,1.17);
                Caption(FString::Printf(TEXT("%.2f km"),S*.001),S-.125,-10.94,2.64,.64);
            }
            CommitSurfaces();CommitParts();
            ZhongguancunPreviewAssets();
            CommitParts();
            return;
        }
        Sample=BuildZhongjie();
        Pavement();
        Markers();
        if(Path.Id!=1){
            if(Path.Id==0)Beijing();
            else if(Path.Id==3)Shenyang();
            else {Mountain();PassLife();}
            Districts();
            CommitSurfaces();
            CommitParts();
            return;
        }
        Pits(59.,22,Teal);Pits(194.,19,Orange);
        Stand(39.,106.,-1,0x3479bd);Stand(169.,126.,-1,Teal);
        Aerodrome();
        Bridge(641.,17.,Teal);Bridge(1590.,-12.,Orange);
        Bridge(2784.,-21.,Teal);Bridge(3660.,8.,Orange);Bridge(6452.,-16.,Teal);
        Grove();
        Marina();
        CoastLife();
        Districts();
        CommitSurfaces();
        for(int J=0;J<6;J++)
        {
            Resort(888.+J*89.,R(50.,82.),Rand.RandRange(8,17),R(-31.,25.));
            Resort(2950.+J*114.,R(54.,81.),Rand.RandRange(4,15),R(-19.,25.));
        }
        Resort(4504.,63.,13,-17.);Resort(4552.,69.,16,-8.);
        Resort(6290.,60.,14,17.);Resort(6355.,77.,18,-16.);
        Bridge(7325.,12.,Teal);Bridge(9230.,-16.,Orange);
        for(int J=0;J<5;J++){
            Resort(7620.+J*96.,R(57.,77.),Rand.RandRange(5,13),R(-18.,25.));
            Resort(10012.+J*91.,R(65.,88.),Rand.RandRange(10,19),R(-23.,22.));
        }
        Stand(11674.,153.,1,Orange);Stand(11862.,143.,-1,0x256cb2);
        Stand(12024.,128.,-1,Teal);Pits(11888.,28,Teal);
        ControlTower(11994.,24.,1.16);
        CommitParts();
    }
};
} // namespace RushScenery

bool FRushTrack::Build(AActor* Owner)
{
    if(!Owner||!Owner->GetRootComponent())return false;
    RushScenery::FCourse Scene(*this,Owner);
    Scene.Build();
    return Scene.Sample;
}
