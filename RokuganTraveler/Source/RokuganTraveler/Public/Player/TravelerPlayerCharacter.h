#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "TravelerPlayerCharacter.generated.h"

class UCameraComponent;
class USpringArmComponent;
class UStaticMeshComponent;

/**
 * The party leader walking the field. Movement follows the original: 5 m/s walking relative to the camera's
 * direction, automatic step-up onto ledges up to 0.55 m, and a jump about 2 m high. The camera is a fixed-angle
 * high view in the HD-2D style, set per level by ATravelerLevelSettings.
 */
UCLASS()
class ROKUGANTRAVELER_API ATravelerPlayerCharacter : public ACharacter
{
	GENERATED_BODY()

public:
	static constexpr float WalkSpeed = 500.f;
	static constexpr float StepHeight = 55.f;
	static constexpr float JumpHeight = 200.f;

	ATravelerPlayerCharacter();

	/** Moves by stick or key input: X right, Y forward, relative to the camera. */
	void MoveInput(const FVector2D& Input);

	/** The interactable the player would use now, or null. */
	AActor* FindInteractTarget() const;

	/** Uses FindInteractTarget. True if something happened. */
	bool TryInteract();

	/** Frames the field camera as Settings describes. */
	void ApplyCameraSettings(const class ATravelerLevelSettings& Settings);

	float GetCameraYaw() const { return CameraYaw; }

	/** World direction for Input given the camera yaw (unit length or zero). */
	static FVector MoveDirection(const FVector2D& Input, float CameraYaw);

	/** How far away something can be used from, in cm. */
	UPROPERTY(EditAnywhere, Category = "Interaction")
	float InteractRange = 180.f;

	/** Minimum dot product between facing and the direction to the target (0.35 is about 70 degrees either side). */
	UPROPERTY(EditAnywhere, Category = "Interaction")
	float InteractMinDot = 0.35f;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Camera")
	TObjectPtr<USpringArmComponent> CameraBoom;

	UPROPERTY(VisibleAnywhere, Category = "Camera")
	TObjectPtr<UCameraComponent> FieldCamera;

	/** Stand-in body until the character models are imported. */
	UPROPERTY(VisibleAnywhere, Category = "Placeholder")
	TObjectPtr<UStaticMeshComponent> PlaceholderBody;

private:
	float CameraYaw = 0.f;
};
