#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "World/TravelerInteractable.h"
#include "TravelerExamine.generated.h"

class USphereComponent;
class UStaticMeshComponent;
class UTravelerDialogue;

/** Something to look at or use with confirm: a clue, a sign, a chest. Plays a short dialogue. */
UCLASS()
class ROKUGANTRAVELER_API ATravelerExamine : public AActor, public ITravelerInteractable
{
	GENERATED_BODY()

public:
	ATravelerExamine();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Examine")
	TObjectPtr<UTravelerDialogue> Dialogue;

	/** While this flag is set the spot can't be used and its marker hides (set it from the dialogue to make it one-time). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Examine")
	FName HideWhenFlag;

	/** Only usable while this flag is set (None: always). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Examine")
	FName RequiredFlag;

	virtual bool CanInteract_Implementation(APawn* User) const override;
	virtual bool Interact_Implementation(APawn* User) override;

protected:
	virtual void Tick(float DeltaSeconds) override;

	UPROPERTY(VisibleAnywhere, Category = "Examine")
	TObjectPtr<USphereComponent> Area;

	/** A small marker so the spot can be found until real props replace it. */
	UPROPERTY(VisibleAnywhere, Category = "Examine")
	TObjectPtr<UStaticMeshComponent> Marker;
};
