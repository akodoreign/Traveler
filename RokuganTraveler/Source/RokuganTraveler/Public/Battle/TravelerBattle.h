#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "Battle/TravelerBattleTypes.h"
#include "Math/RandomStream.h"
#include "TravelerBattle.generated.h"

class UTravelerCharacterDefinition;
class UTravelerItemDefinition;
class UTravelerSession;

/** One fighter in a battle. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerCombatant
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Battle") FText Name;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bEnemy = false;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") FTravelerStats Stats;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 HP = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 MP = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") ETravelerDamageType AttackType = ETravelerDamageType::Sword;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") TArray<TObjectPtr<UTravelerSkillDefinition>> Skills;

	/** Enemies: shield points, their maximum, and what wears them down. */
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 Shields = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 MaxShields = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") TSet<ETravelerDamageType> Weaknesses;
	/** Enemy weaknesses the party has found by hitting them. */
	UPROPERTY(BlueprintReadOnly, Category = "Battle") TSet<ETravelerDamageType> RevealedWeaknesses;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bBroken = false;
	/** The round at whose start a broken enemy recovers its shields. */
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 RecoverRound = 0;

	/** Party: Void Points (spent to boost). */
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 VP = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bDefending = false;
	/** Boosted this round, so no VP next round. */
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bBoostedThisRound = false;

	UPROPERTY(BlueprintReadOnly, Category = "Battle") TObjectPtr<UTravelerCharacterDefinition> CharacterDefinition;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") TObjectPtr<UTravelerEnemyDefinition> EnemyDefinition;

	bool IsAlive() const { return HP > 0; }
};

UENUM(BlueprintType)
enum class ETravelerBattleState : uint8
{
	NotStarted,
	/** Waiting for a command for the party member GetCurrentActor(). */
	AwaitingCommand,
	Won,
	Lost,
	Fled,
};

UENUM(BlueprintType)
enum class ETravelerBattleEventType : uint8
{
	RoundStart,
	Turn,
	Damage,
	Miss,
	Heal,
	ShieldHit,
	Break,
	Recover,
	Defeated,
	Defend,
	Won,
	Lost,
	ItemUsed,
	FleeFailed,
	Fled,
};

/** Something that happened, for the battle scene to show. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerBattleEvent
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Battle") ETravelerBattleEventType Type = ETravelerBattleEventType::Turn;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 Source = INDEX_NONE;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 Target = INDEX_NONE;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") int32 Amount = 0;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bWeakness = false;
	UPROPERTY(BlueprintReadOnly, Category = "Battle") bool bCritical = false;
};

/**
 * A turn-based battle, without visuals. Each round everyone alive acts once, fastest first (defenders from last round
 * go first). The battle runs enemy turns itself and stops whenever a party member needs a command.
 *
 * Rules (Traveler's own, after the shape of the original):
 * - Damage: Attack (or Spirit for elemental types) x Power% per hit, less half the target's Defense (or Resistance),
 *   at least 1; then x1.25 on a weakness, x1.5 if the target is broken, x1.5 on a critical, x0.5 if it defends, and
 *   +/- 5% variance. Physical hits can miss (target's Evasion %); criticals use the attacker's Critical %.
 * - Shields: every weakness hit takes one shield; at zero the enemy breaks: it loses its next action, takes x1.5
 *   damage, and recovers its full shields at the start of the round after next.
 * - Void Points: party members start with 1, gain 1 each round (not after a round they boosted), hold up to 5, and
 *   spend up to 3 to boost: an attack hits once more per point; a skill's power is multiplied by 1 + points.
 */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerBattle : public UObject
{
	GENERATED_BODY()

public:
	static constexpr int32 MaxVP = 5;
	static constexpr int32 MaxBoost = 3;

	/** A party member's combatant from the session: level stats plus equipment, the equipped weapon's type, skills. */
	static FTravelerCombatant MakePartyMember(const UTravelerSession& Session, UTravelerCharacterDefinition* Character);
	static FTravelerCombatant MakeEnemy(UTravelerEnemyDefinition* Enemy);

	/** Starts a battle. Seed makes it repeatable. bVariance false removes the +/- 5% (for tests). */
	void Start(const TArray<FTravelerCombatant>& Party, const TArray<FTravelerCombatant>& Enemies, int32 Seed, bool bVariance = true);

	/** Items used in battle come out of this session's inventory. Without one, the item command is refused. */
	void SetSession(UTravelerSession* InSession) { Session = InSession; }

	/** Whether fleeing is allowed (story battles usually say no). */
	void SetCanFlee(bool bInCanFlee) { bCanFlee = bInCanFlee; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") bool CanFlee() const { return bCanFlee; }

	/** Chance to get away, in percent: 50, plus 2 per point the party's fastest member outpaces the fastest enemy, 10..90. */
	int32 GetFleeChance() const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") ETravelerBattleState GetState() const { return State; }
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") int32 GetRound() const { return Round; }
	/** Index of the party member waiting for a command, or INDEX_NONE. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") int32 GetCurrentActor() const;
	/** Who still acts this round, in order (the current actor first). */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") TArray<int32> GetTurnOrder() const;
	/** Who would act next round, in order, as things stand. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Battle") TArray<int32> GetNextRoundOrder() const;

	const TArray<FTravelerCombatant>& GetCombatants() const { return Combatants; }
	const FTravelerCombatant& GetCombatant(int32 Index) const { return Combatants[Index]; }

	/** Commands for the current party member. Each returns false (and does nothing) if it isn't allowed. */
	bool CommandAttack(int32 Target, int32 Boost = 0);
	bool CommandSkill(UTravelerSkillDefinition* Skill, int32 Target, int32 Boost = 0);
	bool CommandDefend();
	/** Uses one of Item from the session's inventory on the ally Target. */
	bool CommandItem(UTravelerItemDefinition* Item, int32 Target);
	/** Tries to run. On a failure the turn is spent. */
	bool CommandFlee();

	/** Events since the last call. */
	TArray<FTravelerBattleEvent> TakeEvents();

	/** Experience and money from defeated enemies. */
	int32 GetExperienceWon() const;
	int32 GetMoneyWon() const;

	/** Damage one hit would do before evasion, criticals and variance (for previews and tests). */
	int32 PreviewHit(int32 Source, int32 Target, ETravelerDamageType Type, int32 Power) const;

private:
	void BeginRound();
	/** Runs turns until a party member needs a command or the battle ends. */
	void Advance();
	void EndTurn();
	void EnemyTurn(int32 Index);
	TArray<int32> OrderFor(bool bNextRound) const;
	TArray<int32> TargetsFor(int32 Source, ETravelerSkillTarget TargetKind, int32 Chosen) const;
	void Hit(int32 Source, int32 Target, ETravelerDamageType Type, int32 Power);
	void Heal(int32 Source, int32 Target, int32 Power);
	bool SpendBoost(FTravelerCombatant& Actor, int32 Boost);
	bool CheckEnd();
	bool AnyAlive(bool bEnemies) const;
	void Emit(ETravelerBattleEventType Type, int32 Source = INDEX_NONE, int32 Target = INDEX_NONE, int32 Amount = 0,
		bool bWeakness = false, bool bCritical = false);

	TArray<FTravelerCombatant> Combatants;
	/** This round's remaining order. */
	TArray<int32> Queue;
	TArray<FTravelerBattleEvent> Events;
	FRandomStream Random;
	ETravelerBattleState State = ETravelerBattleState::NotStarted;
	UPROPERTY()
	TObjectPtr<UTravelerSession> Session;
	bool bCanFlee = true;
	int32 Round = 0;
	bool bUseVariance = true;
};
