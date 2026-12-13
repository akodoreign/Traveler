#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "TravelerLevelSettings.generated.h"

class UTravelerNewGameDefinition;

/**
 * Per-level presentation settings. Place one in each level; without one the defaults apply.
 *
 * The camera uses the original's per-map terms (map.json "camwork"): yaw and downward pitch, a vertical field of
 * view, and the height of the view at the player. The original's three common setups are: outdoors 30 / 38 / 15 m
 * (the default), interiors 30 / 38 / 8 m, and close low-angle scenes 26 / 16 / 4.6 m.
 */
UCLASS()
class ROKUGANTRAVELER_API ATravelerLevelSettings : public AInfo
{
	GENERATED_BODY()

public:
	/** Compass direction the field camera looks toward, in degrees (camwork hpb[0]). Movement is relative to it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera")
	float CameraYaw = 0.f;

	/** How far the camera looks down, in degrees (camwork hpb[1]). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = 0, ClampMax = 89))
	float CameraPitchDown = 38.f;

	/** Vertical field of view in degrees (camwork fovy). Kept the same whatever the window's shape. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = 5, ClampMax = 120))
	float VerticalFieldOfView = 30.f;

	/** Height of the scene visible at the player, in cm (camwork viewport, in metres there). Sets the distance. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = 100))
	float ViewHeight = 1500.f;

	/** The camera aims this far above the player's feet, in cm (camwork yoffs). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera")
	float AimHeight = 50.f;

	/** Started when this level is opened with no game in progress (playing it straight from the editor or a test). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Testing")
	TObjectPtr<UTravelerNewGameDefinition> NewGameForTesting;

	/** The settings actor in World, or null. */
	static const ATravelerLevelSettings* Find(const UWorld* World);

	/** Camera distance that shows ViewHeight with a vertical field of view of VerticalFov degrees. */
	static float DistanceForViewHeight(float ViewHeight, float VerticalFov);

	/** Horizontal field of view, in degrees, that has VerticalFov at AspectRatio (width / height). */
	static float HorizontalFov(float VerticalFov, float AspectRatio);
};
