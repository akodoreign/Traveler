#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "TravelerLevelSettings.generated.h"

/** Per-level presentation settings. Place one in each level; without one the defaults apply. */
UCLASS()
class ROKUGANTRAVELER_API ATravelerLevelSettings : public AInfo
{
	GENERATED_BODY()

public:
	/** Compass direction the field camera looks toward, in degrees. Movement is relative to it. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera")
	float CameraYaw = 0.f;

	/** Downward tilt of the field camera, in degrees (negative looks down). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = -89, ClampMax = 0))
	float CameraPitch = -40.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = 100))
	float CameraDistance = 1100.f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Camera", meta = (ClampMin = 10, ClampMax = 120))
	float FieldOfView = 34.f;

	/** The settings actor in World, or null. */
	static const ATravelerLevelSettings* Find(const UWorld* World);
};
