#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/TravelerInteractable.h"
#include "TravelerDoor.generated.h"

class UBoxComponent;

/**
 * A way to another place: a map edge, a doorway or a cave mouth. Walking into it (or using it, if
 * bRequireInteract) takes the player to the player start tagged TargetSpawn, in TargetLevel or, if that's
 * empty, in this level.
 */
UCLASS()
class ROKUGANTRAVELER_API ATravelerDoor : public AActor, public ITravelerInteractable
{
	GENERATED_BODY()

public:
	ATravelerDoor();

	/** The level to go to; empty means a spot in this level. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Door", meta = (AllowedClasses = "/Script/Engine.World"))
	FSoftObjectPath TargetLevel;

	/** The PlayerStartTag of the player start to arrive at. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Door")
	FName TargetSpawn;

	/** Needs the confirm button (a door) instead of walking in (a map edge). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Door")
	bool bRequireInteract = false;

	/** Takes the player through. False if the target can't be found. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Door")
	bool Travel(APawn* Traveler);

	virtual bool CanInteract_Implementation(APawn* User) const override;
	virtual bool Interact_Implementation(APawn* User) override;

	/** The option string that tells the game mode where to spawn after a level change. */
	static FString SpawnOption(FName Spawn);

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UPROPERTY(VisibleAnywhere, Category = "Door")
	TObjectPtr<UBoxComponent> Trigger;

private:
	/** Seconds after the level starts during which walk-in doors ignore the player, so arriving on one doesn't bounce back. */
	static constexpr float ArmDelay = 0.5f;
};
