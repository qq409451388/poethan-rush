using UnrealBuildTool;
public class RushEditorTarget : TargetRules
{
 public RushEditorTarget(TargetInfo Target) : base(Target){
  Type = TargetType.Editor;
  DefaultBuildSettings = BuildSettingsVersion.V8;
  IncludeOrderVersion = EngineIncludeOrderVersion.Unreal5_9;
  ExtraModuleNames.Add("Rush");
 }
}
