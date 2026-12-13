#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Engine/Texture2D.h"

#if WITH_EDITOR
#include "Misc/DataValidation.h"
#endif

const FPrimaryAssetType UTravelerItemDefinition::AssetType(TEXT("TravelerItem"));
const FPrimaryAssetType UTravelerCharacterDefinition::AssetType(TEXT("TravelerCharacter"));

ETravelerEquipSlot TravelerBaseSlotFor(ETravelerEquipType Type)
{
	switch (Type)
	{
	case ETravelerEquipType::Unarmed:
	case ETravelerEquipType::Tanto:
	case ETravelerEquipType::Katana:
	case ETravelerEquipType::Yari:
	case ETravelerEquipType::Axe:
	case ETravelerEquipType::Bo:
	case ETravelerEquipType::Yumi:
	case ETravelerEquipType::Tetsubo:
		return ETravelerEquipSlot::Weapon;
	case ETravelerEquipType::Hat:
	case ETravelerEquipType::Helmet:
		return ETravelerEquipSlot::Head;
	case ETravelerEquipType::Clothes:
	case ETravelerEquipType::LightArmour:
	case ETravelerEquipType::HeavyArmour:
		return ETravelerEquipSlot::Body;
	case ETravelerEquipType::Accessory:
		return ETravelerEquipSlot::Accessory1;
	default:
		return ETravelerEquipSlot::Count;
	}
}

int32 UTravelerItemDefinition::GetStackLimit() const
{
	return Category == ETravelerItemCategory::Equipment ? 1 : FMath::Max(1, MaxStack);
}

FPrimaryAssetId UTravelerItemDefinition::GetPrimaryAssetId() const
{
	return FPrimaryAssetId(AssetType, GetFName());
}

bool UTravelerCharacterDefinition::CanWear(const UTravelerItemDefinition* Item) const
{
	if (!Item || !Item->IsEquipment())
	{
		return false;
	}
	return AllowedEquipTypes.Num() == 0 || AllowedEquipTypes.Contains(Item->EquipType);
}

TSoftObjectPtr<UTexture2D> UTravelerCharacterDefinition::GetPortrait(ETravelerEmotion Emotion, FName Outfit) const
{
	auto Find = [](const FTravelerPortraitSet* Set, ETravelerEmotion Wanted) -> const TSoftObjectPtr<UTexture2D>*
	{
		const TSoftObjectPtr<UTexture2D>* Found = Set ? Set->ByEmotion.Find(Wanted) : nullptr;
		return Found && !Found->IsNull() ? Found : nullptr;
	};
	const FTravelerPortraitSet* OutfitSet = Outfit.IsNone() ? nullptr : OutfitPortraits.Find(Outfit);
	for (const TSoftObjectPtr<UTexture2D>* Candidate : {Find(OutfitSet, Emotion), Find(OutfitSet, ETravelerEmotion::Neutral),
			 Find(&Portraits, Emotion), Find(&Portraits, ETravelerEmotion::Neutral)})
	{
		if (Candidate)
		{
			return *Candidate;
		}
	}
	return TSoftObjectPtr<UTexture2D>();
}

FPrimaryAssetId UTravelerCharacterDefinition::GetPrimaryAssetId() const
{
	return FPrimaryAssetId(AssetType, GetFName());
}

#if WITH_EDITOR
EDataValidationResult UTravelerItemDefinition::IsDataValid(FDataValidationContext& Context) const
{
	EDataValidationResult Result = Super::IsDataValid(Context);
	const bool bEquipment = Category == ETravelerItemCategory::Equipment;
	if (bEquipment != (EquipType != ETravelerEquipType::None))
	{
		Context.AddError(FText::FromString(bEquipment ? TEXT("Equipment needs an equip type.") : TEXT("Only equipment has an equip type.")));
		Result = EDataValidationResult::Invalid;
	}
	if (DisplayName.IsEmpty())
	{
		Context.AddError(FText::FromString(TEXT("The item has no display name.")));
		Result = EDataValidationResult::Invalid;
	}
	return Result;
}

EDataValidationResult UTravelerCharacterDefinition::IsDataValid(FDataValidationContext& Context) const
{
	EDataValidationResult Result = Super::IsDataValid(Context);
	if (DisplayName.IsEmpty())
	{
		Context.AddError(FText::FromString(TEXT("The character has no display name.")));
		Result = EDataValidationResult::Invalid;
	}
	if (StartLevel > MaxLevel)
	{
		Context.AddError(FText::FromString(TEXT("StartLevel is above MaxLevel.")));
		Result = EDataValidationResult::Invalid;
	}
	for (const TPair<ETravelerEquipSlot, TObjectPtr<UTravelerItemDefinition>>& Pair : StartingEquipment)
	{
		const UTravelerItemDefinition* Item = Pair.Value;
		const ETravelerEquipSlot Base = Item ? TravelerBaseSlotFor(Item->EquipType) : ETravelerEquipSlot::Count;
		const bool bAccessory = Base == ETravelerEquipSlot::Accessory1
			&& (Pair.Key == ETravelerEquipSlot::Accessory1 || Pair.Key == ETravelerEquipSlot::Accessory2);
		if (!Item || !CanWear(Item) || (Base != Pair.Key && !bAccessory))
		{
			Context.AddError(FText::FromString(FString::Printf(TEXT("Starting equipment %s can't go in slot %s."),
				Item ? *Item->GetName() : TEXT("(none)"), *UEnum::GetValueAsString(Pair.Key))));
			Result = EDataValidationResult::Invalid;
		}
	}
	return Result;
}
#endif
