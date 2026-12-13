#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/TravelerEmotion.h"
#include "Data/TravelerItemDefinition.h"
#include "TravelerCharacterDefinition.generated.h"

class UTexture2D;

/** One outfit's portraits, by emotion. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerPortraitSet
{
	GENERATED_BODY()

	/** Neutral should always be present; it stands in for missing emotions. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Portrait")
	TMap<ETravelerEmotion, TSoftObjectPtr<UTexture2D>> ByEmotion;
};

class UTravelerSkillDefinition;

/** A skill learned on reaching a level. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerLearnedSkill
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skill", meta = (ClampMin = 1)) int32 Level = 1;
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Skill") TObjectPtr<UTravelerSkillDefinition> Skill;
};

/** A character who can join the party. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerCharacterDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	static const FPrimaryAssetType AssetType;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Character")
	FText DisplayName;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Character", meta = (MultiLine = true))
	FText Description;

	/** Everyday portraits, by emotion. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Portrait")
	FTravelerPortraitSet Portraits;

	/** Portraits for other outfits (Travel, Court, Night, Bath...), used when a scene or line names the outfit. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Portrait")
	TMap<FName, FTravelerPortraitSet> OutfitPortraits;

	/**
	 * The portrait for Emotion in Outfit. Falls back in order: the outfit's neutral, the everyday emotion, the everyday
	 * neutral. Null if the character has no portraits.
	 */
	UFUNCTION(BlueprintPure, Category = "Portrait")
	TSoftObjectPtr<UTexture2D> GetPortrait(ETravelerEmotion Emotion, FName Outfit) const;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Progression", meta = (ClampMin = 1))
	int32 StartLevel = 1;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Progression", meta = (ClampMin = 1))
	int32 MaxLevel = 99;

	/** Stats at level 1, before equipment. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Battle")
	FTravelerStats BaseStats;

	/** Added for each level after the first. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Battle")
	FTravelerStats GrowthPerLevel;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Battle")
	TArray<FTravelerLearnedSkill> Skills;

	/** Stats at Level before equipment: base plus growth for every level after the first. */
	FTravelerStats StatsAtLevel(int32 Level) const;

	/** The skills known at Level, in the order listed. */
	TArray<UTravelerSkillDefinition*> SkillsAtLevel(int32 Level) const;

	/** Equipment types this character can wear. Empty means every type. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Equipment")
	TSet<ETravelerEquipType> AllowedEquipTypes;

	/** What the character wears when first met. Each item must fit the slot it's listed under. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Equipment")
	TMap<ETravelerEquipSlot, TObjectPtr<UTravelerItemDefinition>> StartingEquipment;

	UFUNCTION(BlueprintPure, Category = "Equipment")
	bool CanWear(const UTravelerItemDefinition* Item) const;

	virtual FPrimaryAssetId GetPrimaryAssetId() const override;
#if WITH_EDITOR
	virtual EDataValidationResult IsDataValid(FDataValidationContext& Context) const override;
#endif
};

/** How a new game starts. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerNewGameDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	/** Party members in slot order. The first leads. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "New Game")
	TArray<TObjectPtr<UTravelerCharacterDefinition>> StartingParty;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "New Game", meta = (ClampMin = 0))
	int32 StartingMoney = 100;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "New Game")
	TMap<TObjectPtr<UTravelerItemDefinition>, int32> StartingItems;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "New Game", meta = (ClampMin = 1, ClampMax = 8))
	int32 StartingPartyCap = 4;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "New Game")
	TSoftObjectPtr<UWorld> StartingLevel;
};
