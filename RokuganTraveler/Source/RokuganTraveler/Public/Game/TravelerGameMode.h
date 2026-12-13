#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "TravelerGameMode.generated.h"

class UTravelerNewGameDefinition;

/** The field game mode: Traveler's player character and controller, arriving at the spawn a door asked for. */
UCLASS()
class ROKUGANTRAVELER_API ATravelerGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ATravelerGameMode();

	/** Started automatically when a level is opened with no game in progress (playing a level straight from the editor). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Traveler")
	TObjectPtr<UTravelerNewGameDefinition> NewGameForTesting;

	virtual void InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage) override;
	virtual AActor* ChoosePlayerStart_Implementation(AController* Player) override;

	/** The index in StartTags of the start to use: the one tagged Wanted, else the first untagged, else 0. INDEX_NONE if empty. */
	static int32 PickStart(const TArray<FName>& StartTags, FName Wanted);

private:
	FName RequestedSpawn;
};
