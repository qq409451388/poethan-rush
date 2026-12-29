#include "RushTrackBundle.h"
#include "RushTrack.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInterface.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "HAL/FileManager.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
namespace RushTrackBundle {
bool Requested(){return FParse::Param(FCommandLine::Get(),TEXT("RushTrackBundle"));}
bool Supported(int32 C){return C==RushCourses::Miaofeng||C==RushCourses::Sanya;}
bool HasRegistry(int32 C){
 if(!Supported(C))return false;
 const TCHAR* Name=C==RushCourses::Miaofeng?TEXT("Miaofeng"):TEXT("Sanya");
 const FString File=FPaths::ProjectContentDir()/TEXT("TrackBundleRegistry")/(FString(Name)+TEXT(".json"));
 return IFileManager::Get().FileExists(*File);
}

namespace {
struct FStage{UStaticMesh* Mesh=nullptr;bool Prototype=false;FVector Pivot;TArray<FTransform> Instances;};
bool Array(const FJsonObject& O,const TCHAR* Key,int32 Size,TArray<double>& A){
 const TArray<TSharedPtr<FJsonValue>>* V=nullptr;
 if(!O.TryGetArrayField(Key,V)||!V||V->Num()!=Size)return false;
 A.Reset(Size);
 for(auto& E:*V){double X;if(!E.IsValid()||!E->TryGetNumber(X)||!FMath::IsFinite(X))return false;A.Add(X);}return true;
}
bool Vec(const FJsonObject& O,const TCHAR* Key,FVector& V,double Limit){
 TArray<double>A;if(!Array(O,Key,3,A))return false;
 for(double X:A)if(FMath::Abs(X)>Limit)return false;V=FVector(A[0],A[1],A[2]);return true;
}
bool Token(const FString& S){if(S.IsEmpty()||S.Len()>128)return false;for(TCHAR C:S)if(!FChar::IsAlnum(C)&&C!='_')return false;return true;}
template<class T>T* Part(AActor* Owner){
 auto* P=NewObject<T>(Owner);P->SetupAttachment(Owner->GetRootComponent());P->SetMobility(Owner->GetRootComponent()->GetMobility());
 P->SetCanEverAffectNavigation(false);P->SetCollisionEnabled(ECollisionEnabled::NoCollision);P->SetGenerateOverlapEvents(false);Owner->AddInstanceComponent(P);return P;
}
}
bool LoadComplete(AActor* Owner,const FRushTrack& Track,FString& Error){
 auto Fail=[&](const FString& Why){Error=Why;return false;};
 if(!Owner||!Owner->GetRootComponent()||!Supported(Track.Id))return Fail(TEXT("unsupported owner/course"));
 const TCHAR* Name=Track.Id==RushCourses::Miaofeng?TEXT("Miaofeng"):TEXT("Sanya");
 const TCHAR* HashExpected=Track.Id==RushCourses::Miaofeng?TEXT("c83a281689815707d27cd0c5e5a69840d0507f3524e5d78c9850ba3e35238535"):TEXT("73375170908780079d30b049ad3c621f81a0e76401ee823f30e48ea07c7f0501");
 const FString Folder=FString::Printf(TEXT("/Game/TrackBundles/%s/"),Name);
 const FString File=FPaths::ProjectContentDir()/TEXT("TrackBundleRegistry")/(FString(Name)+TEXT(".json"));
 FString Json;
 if(!FFileHelper::LoadFileToString(Json,*File))return Fail(TEXT("missing verified editor registry: ")+File);
 if(Json.Len()>100000000)return Fail(TEXT("registry too large"));
 TSharedPtr<FJsonObject> Root;auto Reader=TJsonReaderFactory<>::Create(Json);
 if(!FJsonSerializer::Deserialize(Reader,Root)||!Root.IsValid())return Fail(TEXT("invalid registry"));
 double Schema=0,Course=0,Length=0,Count=0,PC=0;FString State,Hash;
 if(!Root->TryGetNumberField(TEXT("schema_version"),Schema)||Schema!=1||
 !Root->TryGetNumberField(TEXT("course_id"),Course)||Course!=Track.Id||
 !Root->TryGetNumberField(TEXT("route_length_m"),Length)||Length!=Track.Length()||
 !Root->TryGetStringField(TEXT("source_route_sha256"),Hash)||Hash!=HashExpected||
 !Root->TryGetStringField(TEXT("status"),State)||State!=TEXT("editor_import_verified_candidate")||
 !Root->TryGetNumberField(TEXT("asset_count"),Count)||Count<1||Count>10000||
 !Root->TryGetNumberField(TEXT("instance_count"),PC)||PC<0||PC>1000000)
 return Fail(TEXT("registry identity/editor verification invalid"));
 TArray<double> Coverage;if(!Array(*Root,TEXT("coverage_m"),2,Coverage)||Coverage[0]!=0||Coverage[1]!=Track.Length())return Fail(TEXT("incomplete coverage"));
 const TArray<TSharedPtr<FJsonValue>> *Assets=nullptr,*Instances=nullptr;
 if(!Root->TryGetArrayField(TEXT("assets"),Assets)||!Assets||Assets->Num()!=Count||
 !Root->TryGetArrayField(TEXT("instances"),Instances)||!Instances||Instances->Num()!=PC)return Fail(TEXT("registry asset/instance count mismatch"));
 TMap<FString,FStage> Meshes;
 for(const auto& V:*Assets){
 if(!V.IsValid()||V->Type!=EJson::Object)return Fail(TEXT("invalid asset row"));
 auto O=V->AsObject();FString Id,Kind;
 if(!O->TryGetStringField(TEXT("asset_id"),Id)||!Token(Id)||Meshes.Contains(Id)||!O->TryGetStringField(TEXT("kind"),Kind)||(Kind!=TEXT("static")&&Kind!=TEXT("prototype")))return Fail(TEXT("bad asset id/kind"));
 FStage S;S.Prototype=Kind==TEXT("prototype");
 if(!Vec(*O,TEXT("pivot_game_m"),S.Pivot,50000.)||(S.Prototype&&S.Pivot!=FVector::ZeroVector))return Fail(TEXT("invalid pivot: ")+Id);
 S.Mesh=LoadObject<UStaticMesh>(nullptr,*(Folder+Id+TEXT(".")+Id));
 if(!S.Mesh)return Fail(TEXT("missing mesh: ")+Id);
 const auto& Slots=S.Mesh->GetStaticMaterials();const TArray<TSharedPtr<FJsonValue>>* Names=nullptr;
 if(!O->TryGetArrayField(TEXT("slots"),Names)||!Names||Names->Num()!=Slots.Num()||Slots.IsEmpty())return Fail(TEXT("slot count mismatch: ")+Id);
 TSet<FString> Seen;
 for(const auto& N:*Names){FString X;if(!N.IsValid()||!N->TryGetString(X)||!Token(X)||Seen.Contains(X))return Fail(TEXT("invalid slot: ")+Id);Seen.Add(X);}
 for(const auto& Slot:Slots){FString N=Slot.MaterialSlotName.ToString();if(!Seen.Remove(N)||!Slot.MaterialInterface||
 Slot.MaterialInterface->GetPathName()!=Folder+TEXT("M_")+N+TEXT(".M_")+N)return Fail(TEXT("material invalid: ")+Id+TEXT("/")+N);}
 FVector Min,Max;auto B=S.Mesh->GetBoundingBox();
 if(!Vec(*O,TEXT("bounds_min_cm"),Min,5000000.)||!Vec(*O,TEXT("bounds_max_cm"),Max,5000000.)||!Min.Equals(B.Min,3.)||!Max.Equals(B.Max,3.))return Fail(TEXT("bounds mismatch: ")+Id);
 Meshes.Add(Id,MoveTemp(S));
 }
 for(const auto& V:*Instances){
 if(!V.IsValid()||V->Type!=EJson::Object)return Fail(TEXT("invalid placement row"));
 auto O=V->AsObject();FString Id;if(!O->TryGetStringField(TEXT("asset_id"),Id))return Fail(TEXT("missing placement id"));
 auto* S=Meshes.Find(Id);FVector P,K;TArray<double> Q;
 if(!S||!S->Prototype||!Vec(*O,TEXT("position_m"),P,50000.)||!Vec(*O,TEXT("scale"),K,100.)||K.GetAbsMin()<.0001||!Array(*O,TEXT("rotation_xyzw"),4,Q))return Fail(TEXT("invalid placement: ")+Id);
 FQuat R(Q[0],Q[1],Q[2],Q[3]);if(FMath::Abs(R.SizeSquared()-1.)>1.e-4)return Fail(TEXT("invalid quaternion: ")+Id);S->Instances.Emplace(R,P*100.,K);
 }
 int32 StaticCount=0;for(const auto& P:Meshes)if(P.Value.Prototype){if(P.Value.Instances.IsEmpty())return Fail(TEXT("unplaced prototype: ")+P.Key);}else ++StaticCount;
 if(!StaticCount)return Fail(TEXT("missing static route"));
 // No legacy visual components are created; gameplay remains analytic.
 for(auto& Pair:Meshes){auto& S=Pair.Value;
 if(S.Prototype){auto* P=Part<UHierarchicalInstancedStaticMeshComponent>(Owner);P->SetStaticMesh(S.Mesh);P->AddInstances(S.Instances,false,false,false);P->RegisterComponent();if(!P->IsRegistered()||P->GetStaticMesh()!=S.Mesh||P->GetInstanceCount()!=S.Instances.Num())return Fail(TEXT("instance registration failed: ")+Pair.Key);}
 else{auto* P=Part<UStaticMeshComponent>(Owner);P->SetStaticMesh(S.Mesh);P->SetRelativeLocation(S.Pivot*100.);P->RegisterComponent();if(!P->IsRegistered()||P->GetStaticMesh()!=S.Mesh)return Fail(TEXT("mesh registration failed: ")+Pair.Key);}
 }
 UE_LOG(LogTemp,Display,TEXT("RUSH bundle candidate | %s | %d assets | %d instances | practice only, visual review pending"),Name,Meshes.Num(),Instances->Num());
 return true;
}
}
