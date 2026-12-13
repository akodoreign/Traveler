#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "TravelerBattleTypes.generated.h"

/** What a hit is made with. Enemies are weak to some of these; weakness hits wear down their shields. */
UENUM(BlueprintType)
enum class ETravelerDamageType : uint8
{
	Sword,
	Spear,
	Dagger,
	Club,
	Bow,
	Staff,
	Fire,
	Water,
	Air,
	Earth,
	Void,
	Count UMETA(Hidden),
};

/** A combatant's numbers. Used for base stats, growth per level and equipment bonuses alike. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerStats
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 MaxHP = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 MaxMP = 0;
	/** Weapon attacks and physical skills. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Attack = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Defense = 0;
	/** Elemental skills and spells. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Spirit = 0;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Resistance = 0;
	/** Turn order. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Speed = 0;
	/** Chance in percent to take no damage from a physical hit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Evasion = 0;
	/** Chance in percent for a hit to be critical. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Stats") int32 Critical = 0;

	FTravelerStats& operator+=(const FTravelerStats& Other);
	/** Every field times Factor, rounded down. */
	FTravelerStats Scaled(float Factor) const;
};

UENUM(BlueprintType)
enum class ETravelerSkillTarget : uint8
{
	OneEnemy,
	AllEnemies,
	OneAlly,
	AllAllies,
	Self,
};

/** A battle skill or spell. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerSkillDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill") FText DisplayName;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill", meta = (MultiLine = true)) FText Description;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill", meta = (ClampMin = 0)) int32 MPCost = 0;
	/** Percent of the user's Attack (physical types) or Spirit (elements) per hit; for heals, of Spirit. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill", meta = (ClampMin = 0)) int32 Power = 100;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill", meta = (ClampMin = 1, ClampMax = 9)) int32 Hits = 1;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill") ETravelerDamageType DamageType = ETravelerDamageType::Sword;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill") ETravelerSkillTarget Target = ETravelerSkillTarget::OneEnemy;
	/** Restores HP instead of dealing damage. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Skill") bool bHeals = false;
};

/** A battle to fight: who's on the other side. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerEncounterDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Encounter") TArray<TObjectPtr<class UTravelerEnemyDefinition>> Enemies;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Encounter") bool bCanFlee = true;
};

/** A foe. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerEnemyDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy") FText DisplayName;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy") FTravelerStats Stats;
	/** Shield points: weakness hits remove one each; at zero the enemy breaks. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy", meta = (ClampMin = 1, ClampMax = 20)) int32 Shields = 2;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy") TSet<ETravelerDamageType> Weaknesses;
	/** The type its plain attack deals. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy") ETravelerDamageType AttackType = ETravelerDamageType::Club;
	/** Skills it may use instead of attacking (chosen at random, half the time, when it can pay for them). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Enemy") TArray<TObjectPtr<UTravelerSkillDefinition>> Skills;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Rewards", meta = (ClampMin = 0)) int32 Experience = 0;
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Rewards", meta = (ClampMin = 0)) int32 Money = 0;
};
