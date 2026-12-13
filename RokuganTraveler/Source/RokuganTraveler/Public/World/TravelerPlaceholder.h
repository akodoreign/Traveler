#pragma once

#include "CoreMinimal.h"

class ACharacter;
class UStaticMeshComponent;

namespace TravelerPlaceholder
{
	/**
	 * Call from a character's constructor: a capsule-sized cylinder with a nose showing which way it faces, shown only
	 * while the character has no skeletal mesh. Stands in until the character models are imported.
	 */
	ROKUGANTRAVELER_API UStaticMeshComponent* CreateBody(ACharacter* Owner);

	/** Call from BeginPlay: tints the body and shows it only if Owner has no skeletal mesh. */
	ROKUGANTRAVELER_API void Refresh(ACharacter* Owner, UStaticMeshComponent* Body, const FLinearColor& Color);
}
