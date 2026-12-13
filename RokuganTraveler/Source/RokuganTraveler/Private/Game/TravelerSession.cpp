#include "Game/TravelerSession.h"

#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Misc/PackageName.h"

namespace
{
	constexpr int32 SlotCount = static_cast<int32>(ETravelerEquipSlot::Count);

	bool IsAccessorySlot(ETravelerEquipSlot Slot)
	{
		return Slot == ETravelerEquipSlot::Accessory1 || Slot == ETravelerEquipSlot::Accessory2;
	}

	/** Whether Item may sit in Slot on Character (used for starting equipment and saves). */
	bool FitsSlot(const UTravelerCharacterDefinition* Character, const UTravelerItemDefinition* Item, ETravelerEquipSlot Slot)
	{
		if (!Character || !Item || !Character->CanWear(Item))
		{
			return false;
		}
		const ETravelerEquipSlot Base = TravelerBaseSlotFor(Item->EquipType);
		return Base == Slot || (Base == ETravelerEquipSlot::Accessory1 && IsAccessorySlot(Slot));
	}

	FString NameOf(const UObject* Object)
	{
		return Object ? Object->GetPathName() : TEXT("(none)");
	}

	template <typename T>
	T* ResolvePath(const FSoftObjectPath& Path, const TCHAR* What, TArray<FString>& OutErrors)
	{
		if (Path.IsNull())
		{
			return nullptr;
		}
		UObject* Object = Path.ResolveObject();
		if (!Object && FPackageName::DoesPackageExist(Path.GetLongPackageName()))
		{
			Object = Path.TryLoad();
		}
		T* Typed = Cast<T>(Object);
		if (!Typed)
		{
			OutErrors.Add(FString::Printf(TEXT("%s %s can't be found"), What, *Path.ToString()));
		}
		return Typed;
	}
}

UTravelerSession::UTravelerSession()
{
	PartySlots.SetNum(PartySlotCount);
}

void UTravelerSession::Reset()
{
	Flags.Reset();
	Objective = FText();
	Money = 0;
	PartyCap = 4;
	PartySlots.Reset();
	PartySlots.SetNum(PartySlotCount);
	Characters.Reset();
	Inventory.Reset();
}

bool UTravelerSession::StartNewGame(const UTravelerNewGameDefinition* Definition, TArray<FString>& OutErrors)
{
	Reset();
	const int32 ErrorsBefore = OutErrors.Num();

	if (!Definition)
	{
		OutErrors.Add(TEXT("No new-game definition"));
		return false;
	}
	if (Definition->StartingParty.Num() == 0)
	{
		OutErrors.Add(TEXT("The starting party is empty"));
	}

	SetPartyCap(Definition->StartingPartyCap);
	TSet<const UTravelerCharacterDefinition*> Checked;
	for (UTravelerCharacterDefinition* Member : Definition->StartingParty)
	{
		bool bAlreadyChecked = false;
		Checked.Add(Member, &bAlreadyChecked);
		if (Member && !bAlreadyChecked)
		{
			for (const TPair<ETravelerEquipSlot, TObjectPtr<UTravelerItemDefinition>>& Pair : Member->StartingEquipment)
			{
				if (!FitsSlot(Member, Pair.Value, Pair.Key))
				{
					OutErrors.Add(FString::Printf(TEXT("%s can't start with %s in slot %d"), *NameOf(Member), *NameOf(Pair.Value),
						static_cast<int32>(Pair.Key)));
				}
			}
		}
		const ETravelerJoinResult Result = JoinParty(Member);
		if (Result != ETravelerJoinResult::Joined)
		{
			OutErrors.Add(FString::Printf(TEXT("Starting party member %s can't join (result %d)"), *NameOf(Member), static_cast<int32>(Result)));
		}
	}

	Money = FMath::Clamp(Definition->StartingMoney, 0, MaxMoney);

	for (const TPair<TObjectPtr<UTravelerItemDefinition>, int32>& Pair : Definition->StartingItems)
	{
		if (!Pair.Key || Pair.Value <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("Bad starting item %s x%d"), *NameOf(Pair.Key), Pair.Value));
			continue;
		}
		if (AddItem(Pair.Key, Pair.Value) != Pair.Value)
		{
			OutErrors.Add(FString::Printf(TEXT("Starting item %s x%d exceeds its stack limit"), *NameOf(Pair.Key), Pair.Value));
		}
	}

	if (OutErrors.Num() != ErrorsBefore)
	{
		Reset();
		return false;
	}

	OnMoneyChanged.Broadcast(Money);
	OnPartyChanged.Broadcast();
	OnInventoryChanged.Broadcast();
	return true;
}

// ------------------------------------------------------------------------------------------------ flags

int32 UTravelerSession::GetFlag(FName Flag) const
{
	const int32* Value = Flags.Find(Flag);
	return Value ? *Value : 0;
}

void UTravelerSession::SetFlag(FName Flag, int32 Value)
{
	if (Flag.IsNone() || GetFlag(Flag) == Value)
	{
		return;
	}
	if (Value == 0)
	{
		Flags.Remove(Flag);
	}
	else
	{
		Flags.Add(Flag, Value);
	}
	OnFlagChanged.Broadcast(Flag, Value);
}

int32 UTravelerSession::AddToFlag(FName Flag, int32 Delta)
{
	const int64 Sum = static_cast<int64>(GetFlag(Flag)) + Delta;
	SetFlag(Flag, static_cast<int32>(FMath::Clamp<int64>(Sum, MIN_int32, MAX_int32)));
	return GetFlag(Flag);
}

// ------------------------------------------------------------------------------------------------ journal

void UTravelerSession::SetObjective(const FText& NewObjective)
{
	if (!NewObjective.EqualTo(Objective))
	{
		Objective = NewObjective;
		OnObjectiveChanged.Broadcast(Objective);
	}
}

// ------------------------------------------------------------------------------------------------ money

int32 UTravelerSession::AddMoney(int32 Delta)
{
	const int32 NewMoney = static_cast<int32>(FMath::Clamp<int64>(static_cast<int64>(Money) + Delta, 0, MaxMoney));
	if (NewMoney != Money)
	{
		Money = NewMoney;
		OnMoneyChanged.Broadcast(Money);
	}
	return Money;
}

bool UTravelerSession::SpendMoney(int32 Amount)
{
	if (Amount < 0 || Money < Amount)
	{
		return false;
	}
	AddMoney(-Amount);
	return true;
}

// ------------------------------------------------------------------------------------------------ party

ETravelerJoinResult UTravelerSession::JoinParty(UTravelerCharacterDefinition* Character)
{
	if (!Character)
	{
		return ETravelerJoinResult::InvalidCharacter;
	}
	if (IsInParty(Character))
	{
		return ETravelerJoinResult::AlreadyInParty;
	}
	const int32 Free = PartySlots.IndexOfByKey(nullptr);
	if (GetPartySize() >= PartyCap || Free == INDEX_NONE)
	{
		return ETravelerJoinResult::PartyFull;
	}
	PartySlots[Free] = Character;
	FindOrAddCharacter(Character);
	FillLeaderSlot();
	OnPartyChanged.Broadcast();
	return ETravelerJoinResult::Joined;
}

bool UTravelerSession::LeaveParty(UTravelerCharacterDefinition* Character)
{
	const int32 Slot = GetPartySlot(Character);
	if (Slot == INDEX_NONE || GetPartySize() <= 1)
	{
		return false;
	}
	PartySlots[Slot] = nullptr;
	FillLeaderSlot();
	OnPartyChanged.Broadcast();
	return true;
}

bool UTravelerSession::SwapPartySlots(int32 From, int32 To)
{
	if (!PartySlots.IsValidIndex(From) || !PartySlots.IsValidIndex(To) || From == To || !PartySlots[From])
	{
		return false;
	}
	if (From == 0 && !PartySlots[To])
	{
		return false;
	}
	Swap(PartySlots[From], PartySlots[To]);
	FillLeaderSlot();
	OnPartyChanged.Broadcast();
	return true;
}

UTravelerCharacterDefinition* UTravelerSession::GetMemberInSlot(int32 Slot) const
{
	return PartySlots.IsValidIndex(Slot) ? PartySlots[Slot].Get() : nullptr;
}

TArray<UTravelerCharacterDefinition*> UTravelerSession::GetPartyMembers() const
{
	TArray<UTravelerCharacterDefinition*> Members;
	for (const TObjectPtr<UTravelerCharacterDefinition>& Member : PartySlots)
	{
		if (Member)
		{
			Members.Add(Member);
		}
	}
	return Members;
}

int32 UTravelerSession::GetPartySlot(const UTravelerCharacterDefinition* Character) const
{
	if (!Character)
	{
		return INDEX_NONE;
	}
	return PartySlots.IndexOfByPredicate([Character](const TObjectPtr<UTravelerCharacterDefinition>& Member) { return Member == Character; });
}

int32 UTravelerSession::GetPartySize() const
{
	int32 Size = 0;
	for (const TObjectPtr<UTravelerCharacterDefinition>& Member : PartySlots)
	{
		Size += Member ? 1 : 0;
	}
	return Size;
}

void UTravelerSession::SetPartyCap(int32 NewCap)
{
	PartyCap = FMath::Clamp(NewCap, 1, PartySlotCount);
}

void UTravelerSession::FillLeaderSlot()
{
	if (PartySlots[0])
	{
		return;
	}
	for (int32 Slot = 1; Slot < PartySlots.Num(); ++Slot)
	{
		if (PartySlots[Slot])
		{
			PartySlots[0] = PartySlots[Slot];
			PartySlots[Slot] = nullptr;
			return;
		}
	}
}

// ------------------------------------------------------------------------------------------------ characters

FTravelerCharacterState* UTravelerSession::FindOrAddCharacter(UTravelerCharacterDefinition* Character)
{
	if (!Character)
	{
		return nullptr;
	}
	if (FTravelerCharacterState* Existing = Characters.FindByPredicate(
			[Character](const FTravelerCharacterState& State) { return State.Definition == Character; }))
	{
		return Existing;
	}
	FTravelerCharacterState& State = Characters.AddDefaulted_GetRef();
	State.Definition = Character;
	State.Level = FMath::Clamp(Character->StartLevel, 1, FMath::Max(1, Character->MaxLevel));
	State.Equipment.SetNum(SlotCount);
	for (const TPair<ETravelerEquipSlot, TObjectPtr<UTravelerItemDefinition>>& Pair : Character->StartingEquipment)
	{
		// Misfits are reported by UTravelerCharacterDefinition::IsDataValid and by StartNewGame; they're left out here.
		if (FitsSlot(Character, Pair.Value, Pair.Key))
		{
			State.Equipment[static_cast<int32>(Pair.Key)] = Pair.Value;
		}
	}
	return &State;
}

const FTravelerCharacterState* UTravelerSession::FindCharacter(const UTravelerCharacterDefinition* Character) const
{
	if (!Character)
	{
		return nullptr;
	}
	return Characters.FindByPredicate([Character](const FTravelerCharacterState& State) { return State.Definition == Character; });
}

int64 UTravelerSession::ExperienceForLevel(int32 Level)
{
	const int64 L = FMath::Max(1, Level);
	return 10 * (L - 1) * L;
}

TArray<UTravelerCharacterDefinition*> UTravelerSession::AwardExperience(int32 Amount)
{
	TArray<UTravelerCharacterDefinition*> LevelledUp;
	if (Amount <= 0)
	{
		return LevelledUp;
	}
	for (UTravelerCharacterDefinition* Member : GetPartyMembers())
	{
		FTravelerCharacterState* State = FindOrAddCharacter(Member);
		State->Experience += Amount;
		const int32 Cap = FMath::Max(1, Member->MaxLevel);
		const int32 Before = State->Level;
		while (State->Level < Cap && State->Experience >= ExperienceForLevel(State->Level + 1))
		{
			++State->Level;
		}
		if (State->Level != Before)
		{
			LevelledUp.Add(Member);
		}
	}
	if (LevelledUp.Num() > 0)
	{
		OnPartyChanged.Broadcast();
	}
	return LevelledUp;
}

bool UTravelerSession::GetCharacterState(const UTravelerCharacterDefinition* Character, FTravelerCharacterState& OutState) const
{
	const FTravelerCharacterState* State = FindCharacter(Character);
	if (State)
	{
		OutState = *State;
	}
	return State != nullptr;
}

// ------------------------------------------------------------------------------------------------ inventory

int32 UTravelerSession::AddItem(UTravelerItemDefinition* Item, int32 Count)
{
	if (!Item || Count <= 0)
	{
		return 0;
	}
	int32 Kept = 0;
	if (Item->Category != ETravelerItemCategory::Equipment)
	{
		const int32 Limit = Item->GetStackLimit();
		FTravelerItemStack* Stack = Inventory.FindByPredicate([Item](const FTravelerItemStack& S) { return S.Item == Item; });
		if (!Stack)
		{
			Stack = &Inventory.AddDefaulted_GetRef();
			Stack->Item = Item;
		}
		const int32 Before = Stack->Count;
		Stack->Count = static_cast<int32>(FMath::Min<int64>(static_cast<int64>(Before) + Count, Limit));
		Kept = Stack->Count - Before;
	}
	else
	{
		for (int32 i = 0; i < Count; ++i)
		{
			FTravelerItemStack& Stack = Inventory.AddDefaulted_GetRef();
			Stack.Item = Item;
			Stack.Count = 1;
		}
		Kept = Count;
	}
	if (Kept > 0)
	{
		OnInventoryChanged.Broadcast();
	}
	return Kept;
}

bool UTravelerSession::RemoveItem(UTravelerItemDefinition* Item, int32 Count)
{
	if (!Item || Count <= 0 || !Item->bCanBeRemoved || CountInInventory(Item) < Count)
	{
		return false;
	}
	RemoveFromInventory(Item, Count);
	OnInventoryChanged.Broadcast();
	return true;
}

void UTravelerSession::RemoveFromInventory(UTravelerItemDefinition* Item, int32 Count)
{
	for (int32 i = 0; i < Inventory.Num() && Count > 0;)
	{
		FTravelerItemStack& Stack = Inventory[i];
		if (Stack.Item != Item)
		{
			++i;
			continue;
		}
		const int32 Taken = FMath::Min(Stack.Count, Count);
		Stack.Count -= Taken;
		Count -= Taken;
		if (Stack.Count <= 0)
		{
			Inventory.RemoveAt(i);
		}
		else
		{
			++i;
		}
	}
	check(Count == 0);
}

int32 UTravelerSession::CountInInventory(const UTravelerItemDefinition* Item) const
{
	int32 Count = 0;
	for (const FTravelerItemStack& Stack : Inventory)
	{
		Count += Stack.Item == Item ? Stack.Count : 0;
	}
	return Count;
}

int32 UTravelerSession::CountItem(const UTravelerItemDefinition* Item, bool bIncludeEquipped) const
{
	if (!Item)
	{
		return 0;
	}
	int32 Count = CountInInventory(Item);
	if (bIncludeEquipped)
	{
		for (const TObjectPtr<UTravelerCharacterDefinition>& Member : PartySlots)
		{
			if (const FTravelerCharacterState* State = FindCharacter(Member))
			{
				for (const TObjectPtr<UTravelerItemDefinition>& Worn : State->Equipment)
				{
					Count += Worn == Item ? 1 : 0;
				}
			}
		}
	}
	return Count;
}

TArray<FTravelerItemStack> UTravelerSession::GetInventoryInCategory(ETravelerItemCategory Category) const
{
	return Inventory.FilterByPredicate([Category](const FTravelerItemStack& Stack) { return Stack.Item && Stack.Item->Category == Category; });
}

// ------------------------------------------------------------------------------------------------ equipment

ETravelerEquipSlot UTravelerSession::GetSlotFor(const UTravelerCharacterDefinition* Character, const UTravelerItemDefinition* Item) const
{
	if (!Character || !Character->CanWear(Item))
	{
		return ETravelerEquipSlot::Count;
	}
	const ETravelerEquipSlot Base = TravelerBaseSlotFor(Item->EquipType);
	if (Base != ETravelerEquipSlot::Accessory1)
	{
		return Base;
	}
	const FTravelerCharacterState* State = FindCharacter(Character);
	auto IsFree = [State, Character](ETravelerEquipSlot Slot)
	{
		if (State)
		{
			return State->Equipment[static_cast<int32>(Slot)] == nullptr;
		}
		const TObjectPtr<UTravelerItemDefinition>* Start = Character->StartingEquipment.Find(Slot);
		return !Start || !*Start;
	};
	if (IsFree(ETravelerEquipSlot::Accessory2))
	{
		return ETravelerEquipSlot::Accessory2;
	}
	return IsFree(ETravelerEquipSlot::Accessory1) ? ETravelerEquipSlot::Accessory1 : ETravelerEquipSlot::Accessory2;
}

bool UTravelerSession::Equip(UTravelerCharacterDefinition* Character, UTravelerItemDefinition* Item)
{
	const ETravelerEquipSlot Slot = GetSlotFor(Character, Item);
	if (Slot == ETravelerEquipSlot::Count || CountInInventory(Item) < 1)
	{
		return false;
	}
	FTravelerCharacterState* State = FindOrAddCharacter(Character);
	UTravelerItemDefinition* Previous = State->Equipment[static_cast<int32>(Slot)];
	RemoveFromInventory(Item, 1);
	State->Equipment[static_cast<int32>(Slot)] = Item;
	if (Previous)
	{
		AddItem(Previous, 1);
	}
	OnInventoryChanged.Broadcast();
	OnEquipmentChanged.Broadcast(Character);
	return true;
}

bool UTravelerSession::Unequip(UTravelerCharacterDefinition* Character, ETravelerEquipSlot Slot)
{
	const int32 Index = static_cast<int32>(Slot);
	FTravelerCharacterState* State = Characters.FindByPredicate(
		[Character](const FTravelerCharacterState& S) { return Character && S.Definition == Character; });
	if (!State || Index < 0 || Index >= SlotCount || !State->Equipment[Index])
	{
		return false;
	}
	UTravelerItemDefinition* Previous = State->Equipment[Index];
	State->Equipment[Index] = nullptr;
	AddItem(Previous, 1);
	OnEquipmentChanged.Broadcast(Character);
	return true;
}

UTravelerItemDefinition* UTravelerSession::GetEquipped(const UTravelerCharacterDefinition* Character, ETravelerEquipSlot Slot) const
{
	const FTravelerCharacterState* State = FindCharacter(Character);
	const int32 Index = static_cast<int32>(Slot);
	return State && Index >= 0 && Index < SlotCount ? State->Equipment[Index].Get() : nullptr;
}

// ------------------------------------------------------------------------------------------------ saving

void UTravelerSession::WriteSave(FTravelerSessionSave& Out) const
{
	Out = FTravelerSessionSave();
	Out.Flags = Flags;
	Out.Objective = Objective;
	Out.Money = Money;
	Out.PartyCap = PartyCap;
	for (const TObjectPtr<UTravelerCharacterDefinition>& Member : PartySlots)
	{
		Out.PartySlots.Add(Member ? FSoftObjectPath(Member.Get()) : FSoftObjectPath());
	}
	for (const FTravelerCharacterState& State : Characters)
	{
		FTravelerCharacterSave& Saved = Out.Characters.AddDefaulted_GetRef();
		Saved.Definition = FSoftObjectPath(State.Definition.Get());
		Saved.Level = State.Level;
		Saved.Experience = State.Experience;
		for (const TObjectPtr<UTravelerItemDefinition>& Worn : State.Equipment)
		{
			Saved.Equipment.Add(Worn ? FSoftObjectPath(Worn.Get()) : FSoftObjectPath());
		}
	}
	for (const FTravelerItemStack& Stack : Inventory)
	{
		FTravelerItemStackSave& Saved = Out.Inventory.AddDefaulted_GetRef();
		Saved.Item = FSoftObjectPath(Stack.Item.Get());
		Saved.Count = Stack.Count;
	}
}

bool UTravelerSession::ReadSave(const FTravelerSessionSave& Save, TArray<FString>& OutErrors)
{
	const int32 ErrorsBefore = OutErrors.Num();
	UTravelerSession* Loaded = NewObject<UTravelerSession>(GetTransientPackage());

	for (const TPair<FName, int32>& Flag : Save.Flags)
	{
		if (!Flag.Key.IsNone() && Flag.Value != 0)
		{
			Loaded->Flags.Add(Flag.Key, Flag.Value);
		}
	}
	Loaded->Money = FMath::Clamp(Save.Money, 0, MaxMoney);
	Loaded->SetPartyCap(Save.PartyCap);

	for (const FTravelerCharacterSave& Saved : Save.Characters)
	{
		UTravelerCharacterDefinition* Definition = ResolvePath<UTravelerCharacterDefinition>(Saved.Definition, TEXT("Character"), OutErrors);
		if (!Definition)
		{
			if (Saved.Definition.IsNull())
			{
				OutErrors.Add(TEXT("A saved character has no definition"));
			}
			continue;
		}
		if (Loaded->FindCharacter(Definition))
		{
			OutErrors.Add(FString::Printf(TEXT("Character %s is saved twice"), *NameOf(Definition)));
			continue;
		}
		if (Saved.Equipment.Num() != SlotCount)
		{
			OutErrors.Add(FString::Printf(TEXT("Character %s has %d equipment slots, not %d"), *NameOf(Definition), Saved.Equipment.Num(), SlotCount));
			continue;
		}
		FTravelerCharacterState& State = Loaded->Characters.AddDefaulted_GetRef();
		State.Definition = Definition;
		State.Level = FMath::Clamp(Saved.Level, 1, FMath::Max(1, Definition->MaxLevel));
		State.Experience = FMath::Max<int64>(0, Saved.Experience);
		State.Equipment.SetNum(SlotCount);
		for (int32 Slot = 0; Slot < SlotCount; ++Slot)
		{
			UTravelerItemDefinition* Worn = ResolvePath<UTravelerItemDefinition>(Saved.Equipment[Slot], TEXT("Equipment"), OutErrors);
			if (Worn && !FitsSlot(Definition, Worn, static_cast<ETravelerEquipSlot>(Slot)))
			{
				OutErrors.Add(FString::Printf(TEXT("%s can't wear %s in slot %d"), *NameOf(Definition), *NameOf(Worn), Slot));
				continue;
			}
			State.Equipment[Slot] = Worn;
		}
	}

	if (Save.PartySlots.Num() != PartySlotCount)
	{
		OutErrors.Add(FString::Printf(TEXT("The save has %d party slots, not %d"), Save.PartySlots.Num(), PartySlotCount));
	}
	else
	{
		for (int32 Slot = 0; Slot < PartySlotCount; ++Slot)
		{
			UTravelerCharacterDefinition* Member = ResolvePath<UTravelerCharacterDefinition>(Save.PartySlots[Slot], TEXT("Party member"), OutErrors);
			if (!Member)
			{
				continue;
			}
			if (Loaded->IsInParty(Member))
			{
				OutErrors.Add(FString::Printf(TEXT("Party member %s is in two slots"), *NameOf(Member)));
				continue;
			}
			Loaded->PartySlots[Slot] = Member;
			Loaded->FindOrAddCharacter(Member);
		}
		if (Loaded->GetPartySize() == 0)
		{
			OutErrors.Add(TEXT("The saved party is empty"));
		}
		Loaded->FillLeaderSlot();
	}

	for (const FTravelerItemStackSave& Saved : Save.Inventory)
	{
		UTravelerItemDefinition* Item = ResolvePath<UTravelerItemDefinition>(Saved.Item, TEXT("Item"), OutErrors);
		if (!Item)
		{
			if (Saved.Item.IsNull())
			{
				OutErrors.Add(TEXT("A saved inventory entry has no item"));
			}
			continue;
		}
		if (Saved.Count <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("Item %s is saved with count %d"), *NameOf(Item), Saved.Count));
			continue;
		}
		// A stack limit lowered since the save was made trims the stack rather than refusing the save.
		Loaded->AddItem(Item, Saved.Count);
	}

	if (OutErrors.Num() != ErrorsBefore)
	{
		return false;
	}

	Flags = MoveTemp(Loaded->Flags);
	Objective = Save.Objective;
	Money = Loaded->Money;
	PartyCap = Loaded->PartyCap;
	PartySlots = MoveTemp(Loaded->PartySlots);
	Characters = MoveTemp(Loaded->Characters);
	Inventory = MoveTemp(Loaded->Inventory);
	Loaded->MarkAsGarbage();

	OnMoneyChanged.Broadcast(Money);
	OnPartyChanged.Broadcast();
	OnInventoryChanged.Broadcast();
	OnObjectiveChanged.Broadcast(Objective);
	return true;
}
