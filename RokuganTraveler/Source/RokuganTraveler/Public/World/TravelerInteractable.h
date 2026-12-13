#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "TravelerInteractable.generated.h"

UINTERFACE(BlueprintType)
class ROKUGANTRAVELER_API UTravelerInteractable : public UInterface
{
	GENERATED_BODY()
};

/** Something the player can talk to or examine with the confirm button (main's "Check"). */
class ROKUGANTRAVELER_API ITravelerInteractable
{
	GENERATED_BODY()

public:
	/** Whether it can be used right now. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Traveler|Interaction")
	bool CanInteract(APawn* User) const;

	/** Does whatever using it does. True if something happened. */
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category = "Traveler|Interaction")
	bool Interact(APawn* User);
};

namespace TravelerInteraction
{
	/**
	 * Which candidate the player at Origin, facing Forward, would use: the nearest within Range whose direction is
	 * within the facing cone (dot product at least MinDot, ignoring height). INDEX_NONE if none qualifies.
	 */
	ROKUGANTRAVELER_API int32 PickTarget(const FVector& Origin, const FVector& Forward, const TArray<FVector>& Candidates,
		float Range, float MinDot);
}
