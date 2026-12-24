#include "RushPaint.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/Material.h"
UMaterialInterface* RushPaint(UObject* Owner,const FLinearColor& Color,float Rough,float Metal,float Glow)
{
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/Surface.Surface"));
    if(!Base)return UMaterial::GetDefaultMaterial(MD_Surface);
    auto* M=UMaterialInstanceDynamic::Create(Base,Owner);
    M->SetVectorParameterValue(TEXT("Paint"),Color);
    M->SetScalarParameterValue(TEXT("Rough"),Rough);
    M->SetScalarParameterValue(TEXT("Metal"),Metal);
    M->SetScalarParameterValue(TEXT("Glow"),Glow);
    return M;
}
UMaterialInterface* RushAsphalt(UObject* Owner)
{
    auto* Base=LoadObject<UMaterialInterface>(nullptr,TEXT("/Game/RushArt/Tar.Tar"));
    return Base?Base:RushPaint(Owner,FLinearColor(.065f,.07f,.073f));
}
