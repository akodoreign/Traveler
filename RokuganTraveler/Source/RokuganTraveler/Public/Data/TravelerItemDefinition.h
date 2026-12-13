#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Battle/TravelerBattleTypes.h"
#include "TravelerItemDefinition.generated.h"

class UTexture2D;

/** Which part of the inventory an item belongs to. */
UENUM(BlueprintType)
enum class ETravelerItemCategory : uint8
{
	/** Usable and sellable goods: medicine, food, trade goods, ammunition. */
	Consumable,
	/** Story items. Shown on their own page; usually not sellable. */
	KeyItem,
	/** Weapons, headgear, body armour and accessories. One per inventory entry, never stacked. */
	Equipment,
};

/**
 * What kind of equipment an item is. It decides the slot the item goes in (see UTravelerItemDefinition::GetSlotFor)
 * and which characters may wear it. Shields and hair ornaments from the original aren't wearable there either, so
 * they aren't listed.
 */
UENUM(BlueprintType)
enum class ETravelerEquipType : uint8
{
	None,
	Unarmed,
	Tanto,
	Katana,
	Yari,
	Axe,
	Bo,
	Yumi,
	Tetsubo,
	Hat,
	Helmet,
	Clothes,
	LightArmour,
	HeavyArmour,
	Accessory,
};

/** The five equipment slots, in the original's order. */
UENUM(BlueprintType)
enum class ETravelerEquipSlot : uint8
{
	Weapon,
	Accessory1,
	Head,
	Body,
	Accessory2,
	Count UMETA(Hidden),
};

/** The damage a weapon of this type deals (Sword for anything that isn't a weapon). */
ROKUGANTRAVELER_API ETravelerDamageType TravelerDamageTypeFor(ETravelerEquipType Type);

/** Where an equip type goes: Weapon, Head or Body, or Accessory1 for every accessory (see the accessory rule). */
ROKUGANTRAVELER_API ETravelerEquipSlot TravelerBaseSlotFor(ETravelerEquipType Type);

/** An item that can be held in the inventory. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerItemDefinition : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	static const FPrimaryAssetType AssetType;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item")
	FText DisplayName;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item", meta = (MultiLine = true))
	FText Description;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item")
	TSoftObjectPtr<UTexture2D> Icon;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item")
	ETravelerItemCategory Category = ETravelerItemCategory::Consumable;

	/** How many fit in one stack. Anything added past this is lost, as in the original. Ignored for equipment. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item", meta = (ClampMin = 1, EditCondition = "Category != ETravelerItemCategory::Equipment"))
	int32 MaxStack = 99;

	/** Shop price in zeni. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item", meta = (ClampMin = 0))
	int32 Price = 0;

	/** Consumables: HP restored when used in battle (0 for none). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Use", meta = (ClampMin = 0, EditCondition = "Category == ETravelerItemCategory::Consumable"))
	int32 RestoreHP = 0;

	/** Consumables: MP restored when used in battle (0 for none). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Use", meta = (ClampMin = 0, EditCondition = "Category == ETravelerItemCategory::Consumable"))
	int32 RestoreMP = 0;

	UFUNCTION(BlueprintPure, Category = "Item")
	bool IsUsableInBattle() const { return Category == ETravelerItemCategory::Consumable && (RestoreHP > 0 || RestoreMP > 0); }

	/** False for items the player may never lose by selling, using or story removal (Mitsue's costumes). */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Item")
	bool bCanBeRemoved = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Equipment", meta = (EditCondition = "Category == ETravelerItemCategory::Equipment"))
	ETravelerEquipType EquipType = ETravelerEquipType::None;

	/** Added to the wearer's stats. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Equipment", meta = (EditCondition = "Category == ETravelerItemCategory::Equipment"))
	FTravelerStats Bonus;

	/** The most of this item one inventory entry can hold: 1 for equipment, otherwise MaxStack. */
	UFUNCTION(BlueprintPure, Category = "Item")
	int32 GetStackLimit() const;

	UFUNCTION(BlueprintPure, Category = "Item")
	bool IsEquipment() const { return Category == ETravelerItemCategory::Equipment && EquipType != ETravelerEquipType::None; }

	virtual FPrimaryAssetId GetPrimaryAssetId() const override;
#if WITH_EDITOR
	virtual EDataValidationResult IsDataValid(FDataValidationContext& Context) const override;
#endif
};
