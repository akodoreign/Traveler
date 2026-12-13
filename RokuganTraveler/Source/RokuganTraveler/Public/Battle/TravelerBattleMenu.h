#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "TravelerBattleMenu.generated.h"

class UTravelerBattle;
class UTravelerItemDefinition;
class UTravelerSession;
class UTravelerSkillDefinition;
struct FTravelerBattleEvent;

UENUM(BlueprintType)
enum class ETravelerBattleMenuStage : uint8
{
	/** Attack, Skills, Items, Defend, Flee. */
	Command,
	Skill,
	Item,
	Target,
	/** Nothing to choose: the battle isn't waiting for a command. */
	Idle,
};

/**
 * The battle command menu's logic: what's listed, where the cursor is, how much Void is being boosted, and what
 * confirming does. The widget shows it and forwards input; this does the rest.
 */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerBattleMenu : public UObject
{
	GENERATED_BODY()

public:
	enum ECommand : int32 { Attack, Skills, Items, Defend, Flee, CommandCount };

	/** The most battle-log lines kept. */
	static constexpr int32 LogLength = 6;

	void Bind(UTravelerBattle* InBattle, UTravelerSession* InSession);

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") ETravelerBattleMenuStage GetStage() const;
	/** The entries listed at this stage. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") TArray<FText> GetOptions() const;
	/** Whether each listed entry can be chosen now (unaffordable skills and a forbidden flee are greyed out). */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") TArray<bool> GetOptionsEnabled() const;
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") int32 GetCursor() const { return Cursor; }
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") int32 GetBoost() const { return Boost; }
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") TArray<FText> GetLog() const { return Log; }

	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle") void MoveCursor(int32 Delta);
	/** Raises or lowers the boost, within what the current member holds (and at most 3). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle") void AdjustBoost(int32 Delta);
	/** Chooses the entry under the cursor. True if something was chosen or done. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle") bool Confirm();
	/** Steps back a level. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Battle") void Back();

	/** Adds the battle's new events to the log. Called after each command (and once at the start). */
	void CollectEvents();

	/** A readable line for an event, or empty for events the log doesn't show. */
	FText Describe(const FTravelerBattleEvent& Event) const;

private:
	void Reset();
	TArray<int32> TargetCandidates() const;
	TArray<UTravelerItemDefinition*> UsableItems() const;
	bool Execute(int32 Target);

	UPROPERTY() TObjectPtr<UTravelerBattle> Battle;
	UPROPERTY() TObjectPtr<UTravelerSession> Session;
	UPROPERTY() TObjectPtr<UTravelerSkillDefinition> PendingSkill;
	UPROPERTY() TObjectPtr<UTravelerItemDefinition> PendingItem;

	ETravelerBattleMenuStage Stage = ETravelerBattleMenuStage::Command;
	/** The command or list the target stage returns to. */
	ETravelerBattleMenuStage ReturnStage = ETravelerBattleMenuStage::Command;
	int32 PendingCommand = Attack;
	int32 Cursor = 0;
	int32 Boost = 0;
	int32 BoostOwner = INDEX_NONE;
	TArray<FText> Log;
};
