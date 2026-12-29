using UnrealBuildTool;
public class Rush : ModuleRules
{
 public Rush(ReadOnlyTargetRules Target) : base(Target){
  PCHUsage=PCHUsageMode.UseExplicitOrSharedPCHs;
  PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","InputCore","ProceduralMeshComponent","RenderCore","RHI","Slate","SlateCore","ApplicationCore","Json"});
 }
}
