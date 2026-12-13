using UnrealBuildTool;

public class RokuganTravelerEditorTarget : TargetRules
{
	public RokuganTravelerEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("RokuganTraveler");
	}
}
