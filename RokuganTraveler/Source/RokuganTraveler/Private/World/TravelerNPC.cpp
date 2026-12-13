#include "World/TravelerNPC.h"

#include "Components/CapsuleComponent.h"
#include "Engine/GameInstance.h"
#include "Game/TravelerGameSubsystem.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "World/TravelerPlaceholder.h"

namespace
{
	UTravelerGameSubsystem* GameSubsystem(const AActor* Actor)
	{
		const UGameInstance* GameInstance = Actor ? Actor->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<UTravelerGameSubsystem>() : nullptr;
	}
}

ATravelerNPC::ATravelerNPC()
{
	GetCapsuleComponent()->InitCapsuleSize(34.f, 88.f);
	GetCharacterMovement()->MaxWalkSpeed = 300.f;
	GetCharacterMovement()->bOrientRotationToMovement = true;
	GetCharacterMovement()->RotationRate = FRotator(0.f, 540.f, 0.f);
	bUseControllerRotationYaw = false;
	AutoPossessAI = EAutoPossessAI::PlacedInWorldOrSpawned;
	PlaceholderBody = TravelerPlaceholder::CreateBody(this);
}

void ATravelerNPC::BeginPlay()
{
	Super::BeginPlay();
	TravelerPlaceholder::Refresh(this, PlaceholderBody, FLinearColor(0.9f, 0.45f, 0.1f));
	if (UTravelerGameSubsystem* Game = GameSubsystem(this))
	{
		Game->GetSession()->OnPartyChanged.AddDynamic(this, &ATravelerNPC::RefreshPresence);
	}
	RefreshPresence();
}

void ATravelerNPC::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTravelerGameSubsystem* Game = GameSubsystem(this))
	{
		Game->GetSession()->OnPartyChanged.RemoveDynamic(this, &ATravelerNPC::RefreshPresence);
	}
	Super::EndPlay(Reason);
}

void ATravelerNPC::RefreshPresence()
{
	const UTravelerGameSubsystem* Game = GameSubsystem(this);
	const bool bHide = bHideWhileInParty && Character && Game && Game->GetSession()->IsInParty(Character);
	SetActorHiddenInGame(bHide);
	SetActorEnableCollision(!bHide);
}

bool ATravelerNPC::CanInteract_Implementation(APawn* User) const
{
	return Dialogue != nullptr && !IsHidden();
}

bool ATravelerNPC::Interact_Implementation(APawn* User)
{
	UTravelerGameSubsystem* Game = GameSubsystem(this);
	if (!Game || !CanInteract_Implementation(User) || !Game->StartConversation(Dialogue))
	{
		return false;
	}
	if (bFaceSpeaker && User)
	{
		const FVector ToUser = User->GetActorLocation() - GetActorLocation();
		SetActorRotation(FRotator(0.f, ToUser.Rotation().Yaw, 0.f));
	}
	return true;
}
