using UnrealBuildTool;

public class WinterPostTarget : TargetRules
{
	public WinterPostTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("WinterPost");
	}
}
