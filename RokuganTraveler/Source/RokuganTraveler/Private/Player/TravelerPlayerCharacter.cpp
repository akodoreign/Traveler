#include "Player/TravelerPlayerCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/OverlapResult.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "World/TravelerInteractable.h"
#include "World/TravelerLevelSettings.h"
#include "World/TravelerPlaceholder.h"

ATravelerPlayerCharacter::ATravelerPlayerCharacter()
{
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw = false;
	bUseControllerRotationRoll = false;

	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);

	UCharacterMovementComponent* Movement = GetCharacterMovement();
	Movement->MaxWalkSpeed = WalkSpeed;
	Movement->MaxStepHeight = StepHeight;
	// v = sqrt(2 g h) reaches JumpHeight under default gravity (980 cm/s^2).
	Movement->JumpZVelocity = FMath::Sqrt(2.f * 980.f * JumpHeight);
	Movement->bOrientRotationToMovement = true;
	Movement->RotationRate = FRotator(0.f, 720.f, 0.f);
	Movement->BrakingDecelerationWalking = 4000.f;
	Movement->GroundFriction = 12.f;

	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->SetUsingAbsoluteRotation(true);
	CameraBoom->bUsePawnControlRotation = false;
	CameraBoom->bDoCollisionTest = false;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 8.f;

	FieldCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FieldCamera"));
	FieldCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FieldCamera->bUsePawnControlRotation = false;

	PlaceholderBody = TravelerPlaceholder::CreateBody(this);

	// The camera's field of view is horizontal at a 16:9 aspect; keeping Y constant holds the vertical view the
	// original specified on any window shape.
	FieldCamera->SetAspectRatio(16.f / 9.f);
	FieldCamera->bOverrideAspectRatioAxisConstraint = true;
	FieldCamera->AspectRatioAxisConstraint = EAspectRatioAxisConstraint::AspectRatio_MaintainYFOV;
	ApplyCameraSettings(*GetDefault<ATravelerLevelSettings>());
}

void ATravelerPlayerCharacter::BeginPlay()
{
	Super::BeginPlay();
	TravelerPlaceholder::Refresh(this, PlaceholderBody, FLinearColor(0.15f, 0.35f, 0.9f));
	if (const ATravelerLevelSettings* Settings = ATravelerLevelSettings::Find(GetWorld()))
	{
		ApplyCameraSettings(*Settings);
	}
}

void ATravelerPlayerCharacter::ApplyCameraSettings(const ATravelerLevelSettings& Settings)
{
	CameraYaw = Settings.CameraYaw;
	CameraBoom->SetRelativeRotation(FRotator(-Settings.CameraPitchDown, Settings.CameraYaw, 0.f));
	// The boom sits at the capsule's centre; aim at the feet plus AimHeight.
	CameraBoom->SetRelativeLocation(FVector(0.f, 0.f, Settings.AimHeight - GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight()));
	CameraBoom->TargetArmLength = ATravelerLevelSettings::DistanceForViewHeight(Settings.ViewHeight, Settings.VerticalFieldOfView);
	FieldCamera->SetFieldOfView(ATravelerLevelSettings::HorizontalFov(Settings.VerticalFieldOfView, 16.f / 9.f));
}

FVector ATravelerPlayerCharacter::MoveDirection(const FVector2D& Input, float Yaw)
{
	const FRotator YawRotation(0.f, Yaw, 0.f);
	const FVector Forward = YawRotation.RotateVector(FVector::ForwardVector);
	const FVector Right = YawRotation.RotateVector(FVector::RightVector);
	const FVector Direction = Forward * Input.Y + Right * Input.X;
	// Diagonals aren't faster than straight lines.
	return Direction.SizeSquared() > 1.f ? Direction.GetSafeNormal() : Direction;
}

void ATravelerPlayerCharacter::MoveInput(const FVector2D& Input)
{
	const FVector Direction = MoveDirection(Input, CameraYaw);
	if (!Direction.IsNearlyZero())
	{
		AddMovementInput(Direction.GetSafeNormal(), Direction.Size());
	}
}

AActor* ATravelerPlayerCharacter::FindInteractTarget() const
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return nullptr;
	}
	TArray<FOverlapResult> Overlaps;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(TravelerInteract), false, this);
	World->OverlapMultiByObjectType(Overlaps, GetActorLocation(), FQuat::Identity,
		FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllObjects), FCollisionShape::MakeSphere(InteractRange), Params);

	TArray<AActor*> Actors;
	TArray<FVector> Locations;
	for (const FOverlapResult& Overlap : Overlaps)
	{
		AActor* Actor = Overlap.GetActor();
		if (Actor && !Actors.Contains(Actor) && Actor->Implements<UTravelerInteractable>()
			&& ITravelerInteractable::Execute_CanInteract(Actor, const_cast<ATravelerPlayerCharacter*>(this)))
		{
			Actors.Add(Actor);
			Locations.Add(Actor->GetActorLocation());
		}
	}
	const int32 Picked = TravelerInteraction::PickTarget(GetActorLocation(), GetActorForwardVector(), Locations, InteractRange, InteractMinDot);
	return Picked == INDEX_NONE ? nullptr : Actors[Picked];
}

bool ATravelerPlayerCharacter::TryInteract()
{
	AActor* Target = FindInteractTarget();
	return Target && ITravelerInteractable::Execute_Interact(Target, this);
}
