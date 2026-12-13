// Phase 3 tests: field rules that don't need a running level.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Game/TravelerGameMode.h"
#include "Player/TravelerPlayerCharacter.h"
#include "World/TravelerDoor.h"
#include "World/TravelerInteractable.h"
#include "World/TravelerLevelSettings.h"

namespace TravelerFieldTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;
}

namespace TravelerFieldTests
{

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerInteractPickTest, "Traveler.Field.InteractTarget", Flags)
bool FTravelerInteractPickTest::RunTest(const FString& Parameters)
{
	const FVector Origin(0.f, 0.f, 0.f);
	const FVector Forward(1.f, 0.f, 0.f);
	constexpr float Range = 180.f;
	constexpr float MinDot = 0.35f;

	TestEqual(TEXT("nothing to pick"), TravelerInteraction::PickTarget(Origin, Forward, {}, Range, MinDot), INDEX_NONE);
	TestEqual(TEXT("one ahead"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(100, 0, 0)}, Range, MinDot), 0);
	TestEqual(TEXT("behind isn't picked"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(-100, 0, 0)}, Range, MinDot), INDEX_NONE);
	TestEqual(TEXT("out of range"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(181, 0, 0)}, Range, MinDot), INDEX_NONE);
	TestEqual(TEXT("at the edge of range"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(180, 0, 0)}, Range, MinDot), 0);
	TestEqual(TEXT("off to the side beyond the cone"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(20, 100, 0)}, Range, MinDot),
		INDEX_NONE);
	TestEqual(TEXT("diagonal inside the cone"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(100, 100, 0)}, Range, MinDot), 0);
	TestEqual(TEXT("height is ignored (someone on a step)"),
		TravelerInteraction::PickTarget(Origin, Forward, {FVector(100, 0, 60)}, Range, MinDot), 0);
	TestEqual(TEXT("the nearest of several"),
		TravelerInteraction::PickTarget(Origin, Forward, {FVector(150, 0, 0), FVector(-50, 0, 0), FVector(90, 20, 0)}, Range, MinDot), 2);
	TestEqual(TEXT("right on top counts"), TravelerInteraction::PickTarget(Origin, Forward, {FVector(0, 0, 0)}, Range, MinDot), 0);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSpawnPickTest, "Traveler.Field.SpawnPoint", Flags)
bool FTravelerSpawnPickTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("no starts"), ATravelerGameMode::PickStart({}, TEXT("Gate")), INDEX_NONE);
	const TArray<FName> Tags = {TEXT("East"), NAME_None, TEXT("Gate")};
	TestEqual(TEXT("the requested start"), ATravelerGameMode::PickStart(Tags, TEXT("Gate")), 2);
	TestEqual(TEXT("no request: the untagged start"), ATravelerGameMode::PickStart(Tags, NAME_None), 1);
	TestEqual(TEXT("unknown request: the untagged start"), ATravelerGameMode::PickStart(Tags, TEXT("Nowhere")), 1);
	TestEqual(TEXT("unknown request, all tagged: the first"), ATravelerGameMode::PickStart({TEXT("A"), TEXT("B")}, TEXT("C")), 0);

	TestEqual(TEXT("door option"), ATravelerDoor::SpawnOption(TEXT("Gate")), FString(TEXT("Spawn=Gate")));
	TestEqual(TEXT("no spawn, no option"), ATravelerDoor::SpawnOption(NAME_None), FString());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerCameraFramingTest, "Traveler.Field.CameraFraming", Flags)
bool FTravelerCameraFramingTest::RunTest(const FString& Parameters)
{
	// The original's outdoor camwork: fovy 30, viewport 15 m -> 7.5 / tan(15 deg) = 27.99 m back.
	TestEqual(TEXT("outdoor distance"), ATravelerLevelSettings::DistanceForViewHeight(1500.f, 30.f), 2799.04f, 0.1f);
	// Interiors: viewport 8 m -> 14.93 m.
	TestEqual(TEXT("interior distance"), ATravelerLevelSettings::DistanceForViewHeight(800.f, 30.f), 1492.82f, 0.1f);
	// Close scenes: fovy 26, viewport 4.6 m -> 2.3 / tan(13 deg) = 9.96 m.
	TestEqual(TEXT("close distance"), ATravelerLevelSettings::DistanceForViewHeight(460.f, 26.f), 996.24f, 0.1f);
	TestEqual(TEXT("30 deg vertical is 50.94 deg horizontal at 16:9"), ATravelerLevelSettings::HorizontalFov(30.f, 16.f / 9.f), 50.94f, 0.01f);
	TestEqual(TEXT("square aspect keeps the angle"), ATravelerLevelSettings::HorizontalFov(30.f, 1.f), 30.f, 0.001f);

	const ATravelerLevelSettings* Defaults = GetDefault<ATravelerLevelSettings>();
	TestEqual(TEXT("default pitch is the original's 38"), Defaults->CameraPitchDown, 38.f);
	TestEqual(TEXT("default fov 30"), Defaults->VerticalFieldOfView, 30.f);
	TestEqual(TEXT("default view height 15 m"), Defaults->ViewHeight, 1500.f);
	TestEqual(TEXT("default aim 0.5 m up"), Defaults->AimHeight, 50.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerMoveDirectionTest, "Traveler.Field.MoveDirection", Flags)
bool FTravelerMoveDirectionTest::RunTest(const FString& Parameters)
{
	auto Near = [this](const TCHAR* What, const FVector& Got, const FVector& Want)
	{
		TestTrue(FString::Printf(TEXT("%s: got %s, want %s"), What, *Got.ToString(), *Want.ToString()), Got.Equals(Want, 1e-4f));
	};
	Near(TEXT("forward with the camera facing +X"), ATravelerPlayerCharacter::MoveDirection(FVector2D(0, 1), 0.f), FVector(1, 0, 0));
	Near(TEXT("right with the camera facing +X"), ATravelerPlayerCharacter::MoveDirection(FVector2D(1, 0), 0.f), FVector(0, 1, 0));
	Near(TEXT("forward with the camera turned 90 degrees"), ATravelerPlayerCharacter::MoveDirection(FVector2D(0, 1), 90.f), FVector(0, 1, 0));
	Near(TEXT("back"), ATravelerPlayerCharacter::MoveDirection(FVector2D(0, -1), 0.f), FVector(-1, 0, 0));
	const FVector Diagonal = ATravelerPlayerCharacter::MoveDirection(FVector2D(1, 1), 0.f);
	TestEqual(TEXT("diagonals aren't faster"), Diagonal.Size(), 1.0, 1e-4);
	const FVector Half = ATravelerPlayerCharacter::MoveDirection(FVector2D(0, 0.5f), 0.f);
	TestEqual(TEXT("a half-tilted stick walks at half speed"), Half.Size(), 0.5, 1e-4);
	TestTrue(TEXT("no input, no movement"), ATravelerPlayerCharacter::MoveDirection(FVector2D::ZeroVector, 30.f).IsNearlyZero());

	const ATravelerPlayerCharacter* Defaults = GetDefault<ATravelerPlayerCharacter>();
	TestEqual(TEXT("walk speed 5 m/s, as the original"), ATravelerPlayerCharacter::WalkSpeed, 500.f);
	TestEqual(TEXT("step height 55 cm (the original's STEPUP 0.55 m)"), ATravelerPlayerCharacter::StepHeight, 55.f);
	TestTrue(TEXT("defaults construct"), Defaults != nullptr);
	return true;
}

} // namespace TravelerFieldTests

#endif
