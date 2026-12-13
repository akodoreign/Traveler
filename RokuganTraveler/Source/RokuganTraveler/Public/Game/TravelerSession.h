#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "Data/TravelerItemDefinition.h"
#include "TravelerSession.generated.h"

class UTravelerCharacterDefinition;
class UTravelerNewGameDefinition;

/** One inventory entry. Equipment entries always hold exactly one. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerItemStack
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Inventory")
	TObjectPtr<UTravelerItemDefinition> Item = nullptr;

	UPROPERTY(BlueprintReadOnly, Category = "Inventory")
	int32 Count = 0;
};

/** A character's progress. Kept for everyone met, in the party or not. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerCharacterState
{
	GENERATED_BODY()

	UPROPERTY(BlueprintReadOnly, Category = "Character")
	TObjectPtr<UTravelerCharacterDefinition> Definition = nullptr;

	UPROPERTY(BlueprintReadOnly, Category = "Character")
	int32 Level = 1;

	UPROPERTY(BlueprintReadOnly, Category = "Character")
	int64 Experience = 0;

	/** Indexed by ETravelerEquipSlot; always ETravelerEquipSlot::Count long. */
	UPROPERTY(BlueprintReadOnly, Category = "Character")
	TArray<TObjectPtr<UTravelerItemDefinition>> Equipment;
};

UENUM(BlueprintType)
enum class ETravelerJoinResult : uint8
{
	Joined,
	AlreadyInParty,
	PartyFull,
	InvalidCharacter,
};

// ------------------------------------------------------------------------------------------------ save data

USTRUCT()
struct ROKUGANTRAVELER_API FTravelerItemStackSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	FSoftObjectPath Item;

	UPROPERTY(SaveGame)
	int32 Count = 0;
};

USTRUCT()
struct ROKUGANTRAVELER_API FTravelerCharacterSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	FSoftObjectPath Definition;

	UPROPERTY(SaveGame)
	int32 Level = 1;

	UPROPERTY(SaveGame)
	int64 Experience = 0;

	/** Indexed by ETravelerEquipSlot; an empty path is an empty slot. */
	UPROPERTY(SaveGame)
	TArray<FSoftObjectPath> Equipment;
};

/** Everything in a session that a save file records. */
USTRUCT()
struct ROKUGANTRAVELER_API FTravelerSessionSave
{
	GENERATED_BODY()

	UPROPERTY(SaveGame)
	TMap<FName, int32> Flags;

	UPROPERTY(SaveGame)
	int32 Money = 0;

	UPROPERTY(SaveGame)
	int32 PartyCap = 4;

	/** PartySlotCount entries; an empty path is an empty slot. */
	UPROPERTY(SaveGame)
	TArray<FSoftObjectPath> PartySlots;

	UPROPERTY(SaveGame)
	TArray<FTravelerCharacterSave> Characters;

	UPROPERTY(SaveGame)
	TArray<FTravelerItemStackSave> Inventory;

	UPROPERTY(SaveGame)
	FText Objective;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FTravelerFlagChanged, FName, Flag, int32, Value);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerMoneyChanged, int32, Money);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FTravelerPartyChanged);
DECLARE_DYNAMIC_MULTICAST_DELEGATE(FTravelerInventoryChanged);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerObjectiveChanged, const FText&, Objective);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerEquipmentChanged, UTravelerCharacterDefinition*, Character);

/**
 * The state of one play-through: story flags, money, the party, every character met, and the inventory.
 *
 * Rules follow the original game (main, version 175):
 * - Money stays within 0..MaxMoney.
 * - The party has PartySlotCount slots: 0-3 the front row, 4-7 the second row. At most PartyCap are filled (4 until
 *   the finale raises it to 8). A joiner takes the first free slot. Slot 0 leads and is never left empty while anyone
 *   is in the party; when its member leaves, the first remaining member steps into it.
 * - One stack per stackable item; whatever exceeds the stack limit is lost. Equipment takes one entry per copy.
 * - Items with bCanBeRemoved false can't be removed (equipping still moves them).
 *
 * One deliberate difference: the last party member can't leave, so there's always a leader.
 */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerSession : public UObject
{
	GENERATED_BODY()

public:
	static constexpr int32 PartySlotCount = 8;
	static constexpr int32 FrontRowSlots = 4;
	static constexpr int32 MaxMoney = 99999999;

	UTravelerSession();

	/** Clears everything and applies Definition. Returns false, leaving an empty session, if Definition is invalid. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Session")
	bool StartNewGame(const UTravelerNewGameDefinition* Definition, TArray<FString>& OutErrors);

	UFUNCTION(BlueprintCallable, Category = "Traveler|Session")
	void Reset();

	// -------------------------------------------------------------------------------------------- flags

	/** A flag's value; 0 if never set. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Flags")
	int32 GetFlag(FName Flag) const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Flags")
	bool IsFlagSet(FName Flag) const { return GetFlag(Flag) != 0; }

	/** Setting 0 removes the flag, so unset and 0 are the same. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Flags")
	void SetFlag(FName Flag, int32 Value = 1);

	UFUNCTION(BlueprintCallable, Category = "Traveler|Flags")
	int32 AddToFlag(FName Flag, int32 Delta);

	// -------------------------------------------------------------------------------------------- journal

	/** What the player is meant to do next (shown in the field). Empty when there's nothing in particular. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Journal")
	FText GetObjective() const { return Objective; }

	UFUNCTION(BlueprintCallable, Category = "Traveler|Journal")
	void SetObjective(const FText& NewObjective);

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerObjectiveChanged OnObjectiveChanged;

	// -------------------------------------------------------------------------------------------- money

	UFUNCTION(BlueprintPure, Category = "Traveler|Money")
	int32 GetMoney() const { return Money; }

	/** Adds Delta (may be negative), clamped to 0..MaxMoney. Returns the new amount. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Money")
	int32 AddMoney(int32 Delta);

	/** Takes Amount if there's enough; otherwise changes nothing and returns false. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Money")
	bool SpendMoney(int32 Amount);

	// -------------------------------------------------------------------------------------------- party

	UFUNCTION(BlueprintCallable, Category = "Traveler|Party")
	ETravelerJoinResult JoinParty(UTravelerCharacterDefinition* Character);

	/** False if Character isn't in the party or is its only member. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Party")
	bool LeaveParty(UTravelerCharacterDefinition* Character);

	/** Swaps two slots. From must be occupied, and slot 0 can't be swapped with an empty slot. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Party")
	bool SwapPartySlots(int32 From, int32 To);

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	UTravelerCharacterDefinition* GetMemberInSlot(int32 Slot) const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	UTravelerCharacterDefinition* GetLeader() const { return GetMemberInSlot(0); }

	/** The party in slot order, without empty slots. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	TArray<UTravelerCharacterDefinition*> GetPartyMembers() const;

	/** Character's slot, or INDEX_NONE. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	int32 GetPartySlot(const UTravelerCharacterDefinition* Character) const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	bool IsInParty(const UTravelerCharacterDefinition* Character) const { return GetPartySlot(Character) != INDEX_NONE; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	int32 GetPartySize() const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	int32 GetPartyCap() const { return PartyCap; }

	/** Clamped to 1..PartySlotCount. Members already in the party stay even if they exceed it. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Party")
	void SetPartyCap(int32 NewCap);

	UFUNCTION(BlueprintPure, Category = "Traveler|Party")
	static bool IsSecondRowSlot(int32 Slot) { return Slot >= FrontRowSlots && Slot < PartySlotCount; }

	// -------------------------------------------------------------------------------------------- characters

	/** The character's state, creating it (start level, starting equipment) on first use. Null for a null character. */
	FTravelerCharacterState* FindOrAddCharacter(UTravelerCharacterDefinition* Character);

	const FTravelerCharacterState* FindCharacter(const UTravelerCharacterDefinition* Character) const;

	/** Total experience needed to reach Level: 10 x (Level - 1) x Level (20 for level 2, 60 for 3, 900 for 10). */
	static int64 ExperienceForLevel(int32 Level);

	/** Gives Amount experience to everyone in the party. Returns those who levelled up (each once). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Characters")
	TArray<UTravelerCharacterDefinition*> AwardExperience(int32 Amount);

	UFUNCTION(BlueprintPure, Category = "Traveler|Characters")
	bool GetCharacterState(const UTravelerCharacterDefinition* Character, FTravelerCharacterState& OutState) const;

	// -------------------------------------------------------------------------------------------- inventory

	/** Adds Count of Item and returns how many were kept (stack overflow is lost). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Inventory")
	int32 AddItem(UTravelerItemDefinition* Item, int32 Count = 1);

	/** Removes Count of Item from the inventory (not from equipment). All or nothing. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Inventory")
	bool RemoveItem(UTravelerItemDefinition* Item, int32 Count = 1);

	/** How many of Item the party owns, including what's equipped by party members if bIncludeEquipped. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Inventory")
	int32 CountItem(const UTravelerItemDefinition* Item, bool bIncludeEquipped = true) const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Inventory")
	TArray<FTravelerItemStack> GetInventory() const { return Inventory; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Inventory")
	TArray<FTravelerItemStack> GetInventoryInCategory(ETravelerItemCategory Category) const;

	// -------------------------------------------------------------------------------------------- equipment

	/**
	 * The slot Item would go in on Character, or ETravelerEquipSlot::Count if Character can't wear it.
	 * Accessories go in Accessory2 if it's free, else Accessory1 if that's free, else they replace Accessory2.
	 */
	UFUNCTION(BlueprintPure, Category = "Traveler|Equipment")
	ETravelerEquipSlot GetSlotFor(const UTravelerCharacterDefinition* Character, const UTravelerItemDefinition* Item) const;

	/** Moves one Item from the inventory onto Character; whatever was in the slot goes back to the inventory. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Equipment")
	bool Equip(UTravelerCharacterDefinition* Character, UTravelerItemDefinition* Item);

	/** Moves the item in Slot back to the inventory. False if the slot is empty. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Equipment")
	bool Unequip(UTravelerCharacterDefinition* Character, ETravelerEquipSlot Slot);

	UFUNCTION(BlueprintPure, Category = "Traveler|Equipment")
	UTravelerItemDefinition* GetEquipped(const UTravelerCharacterDefinition* Character, ETravelerEquipSlot Slot) const;

	// -------------------------------------------------------------------------------------------- saving

	void WriteSave(FTravelerSessionSave& Out) const;

	/** Replaces this session with Save. On any unresolvable asset, returns false and leaves the session unchanged. */
	bool ReadSave(const FTravelerSessionSave& Save, TArray<FString>& OutErrors);

	// -------------------------------------------------------------------------------------------- events

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerFlagChanged OnFlagChanged;

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerMoneyChanged OnMoneyChanged;

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerPartyChanged OnPartyChanged;

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerInventoryChanged OnInventoryChanged;

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Events")
	FTravelerEquipmentChanged OnEquipmentChanged;

private:
	/** Moves the first member into slot 0 if it's empty. */
	void FillLeaderSlot();
	void RemoveFromInventory(UTravelerItemDefinition* Item, int32 Count);
	int32 CountInInventory(const UTravelerItemDefinition* Item) const;

	UPROPERTY()
	TMap<FName, int32> Flags;

	UPROPERTY()
	int32 Money = 0;

	UPROPERTY()
	int32 PartyCap = 4;

	/** Always PartySlotCount long; null is an empty slot. */
	UPROPERTY()
	TArray<TObjectPtr<UTravelerCharacterDefinition>> PartySlots;

	UPROPERTY()
	TArray<FTravelerCharacterState> Characters;

	UPROPERTY()
	TArray<FTravelerItemStack> Inventory;

	UPROPERTY()
	FText Objective;
};
