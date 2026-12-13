#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/TravelerItemDefinition.h"
#include "TravelerCharacterDefinition.generated.h"

class UTexture2D;

/** A character who can join the party. Battle stats and level curves are added with the battle system. */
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

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Character")
	TSoftObjectPtr<UTexture2D> Portrait;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Progression", meta = (ClampMin = 1))
	int32 StartLevel = 1;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Progression", meta = (ClampMin = 1))
	int32 MaxLevel = 99;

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
