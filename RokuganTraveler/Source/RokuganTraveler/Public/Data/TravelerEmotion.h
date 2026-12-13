#pragma once

#include "CoreMinimal.h"
#include "TravelerEmotion.generated.h"

/** The portrait expressions every main character has (main's bust set). */
UENUM(BlueprintType)
enum class ETravelerEmotion : uint8
{
	Neutral,
	Happy,
	Sad,
	Angry,
	Surprised,
	Worried,
	Determined,
	Hurt,
};
