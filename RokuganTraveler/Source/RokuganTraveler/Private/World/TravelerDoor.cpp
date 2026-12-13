#include "World/TravelerDoor.h"

#include "Components/BoxComponent.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"

ATravelerDoor::ATravelerDoor()
{
	Trigger = CreateDefaultSubobject<UBoxComponent>(TEXT("Trigger"));
	Trigger->SetBoxExtent(FVector(60.f, 120.f, 120.f));
	Trigger->SetCollisionProfileName(TEXT("Trigger"));
	RootComponent = Trigger;
}

void ATravelerDoor::BeginPlay()
{
	Super::BeginPlay();
	Trigger->OnComponentBeginOverlap.AddDynamic(this, &ATravelerDoor::HandleOverlap);
}

FString ATravelerDoor::SpawnOption(FName Spawn)
{
	return Spawn.IsNone() ? FString() : FString::Printf(TEXT("Spawn=%s"), *Spawn.ToString());
}

bool ATravelerDoor::Travel(APawn* Traveler)
{
	if (!Traveler || !Traveler->IsPlayerControlled())
	{
		return false;
	}
	if (!TargetLevel.IsNull())
	{
		UGameplayStatics::OpenLevel(this, FName(*TargetLevel.GetLongPackageName()), true, SpawnOption(TargetSpawn));
		return true;
	}
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		if (It->PlayerStartTag == TargetSpawn)
		{
			Traveler->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
			return true;
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("%s: no player start tagged %s in this level"), *GetName(), *TargetSpawn.ToString());
	return false;
}

bool ATravelerDoor::CanInteract_Implementation(APawn* User) const
{
	return bRequireInteract;
}

bool ATravelerDoor::Interact_Implementation(APawn* User)
{
	return bRequireInteract && Travel(User);
}

void ATravelerDoor::HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	if (bRequireInteract || GetWorld()->GetTimeSeconds() < ArmDelay)
	{
		return;
	}
	Travel(Cast<APawn>(OtherActor));
}
