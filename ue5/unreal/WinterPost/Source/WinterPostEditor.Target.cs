using UnrealBuildTool;

public class WinterPostEditorTarget : TargetRules
{
	public WinterPostEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("WinterPost");
	}
}
