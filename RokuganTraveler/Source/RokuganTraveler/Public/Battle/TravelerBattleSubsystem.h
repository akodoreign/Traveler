#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "TravelerBattleSubsystem.generated.h"

class UTravelerBattle;
class UTravelerBattleMenu;
class UTravelerEncounterDefinition;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerBattleEnded, bool, bWon);

/**
 * Runs battles in the level: those a conversation asks for, and any started directly. Builds the battle from the
 * party and the encounter, drives the battle menu, and when it ends pays out experience and money on a win and
 * hands the result back to the conversation.
 */
UCLASS()
class ROKUGANTRAVELER_API UTravelerBattleSubsystem : public UWorldSubsystem
{
	GENERATED_BODY()

public:
	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

	/** Starts a battle against Encounter. False if one is already running or the party is empty. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle")
	bool StartBattle(UTravelerEncounterDefinition* Encounter);

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle")
	bool IsInBattle() const { return Battle != nullptr; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle")
	UTravelerBattle* GetBattle() const { return Battle; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle")
	UTravelerBattleMenu* GetMenu() const { return Menu; }

	/** Call after every command: if the battle has ended, pays out a win's rewards (once) and shows the result. */
	void CheckFinished();

	/** The battle has ended and its result is showing. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle")
	bool IsShowingResult() const { return bEnded; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle")
	bool WasWon() const { return bWon; }

	/** Closes the result and returns to the field (and to the conversation, if one started the battle). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle")
	void Dismiss();

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Battle")
	FTravelerBattleEnded OnBattleEnded;

	/** Random seed for the next battle; 0 picks one from the clock. Tests and scripted runs set it. */
	int32 NextSeed = 0;

private:
	UFUNCTION()
	void HandleDialogueBattle(UTravelerEncounterDefinition* Encounter);

	UPROPERTY()
	TObjectPtr<UTravelerBattle> Battle;

	UPROPERTY()
	TObjectPtr<UTravelerBattleMenu> Menu;

	bool bFromDialogue = false;
	bool bEnded = false;
	bool bWon = false;
};
