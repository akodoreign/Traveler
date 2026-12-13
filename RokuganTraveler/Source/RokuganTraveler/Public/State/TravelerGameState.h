#pragma once

#include "CoreMinimal.h"
#include "Core/TravelerValue.h"
#include "Math/RandomStream.h"
#include "State/TravelerObjects.h"

class FTravelerDatabase;

/** Outcome of reading or writing a game variable. */
enum class ETravelerVarResult : uint8
{
	/** Read: OutValue holds the value. Write: the value was stored (or, as in the original, ignored for a read-only variable). */
	Ok,
	/** The original returns `undefined` for this key: no accessor claims it (unknown G id, unknown item id, ...). */
	Undefined,
	/** The key is valid in the original, but the system it reads isn't ported yet. Never guess a value. */
	NotPorted,
	/** The value can't be converted the way the original converts it for this variable's type. */
	BadValue,
};

/** Which bag an item id goes to (RPGState.itemlistOf). */
enum class ETravelerItemList : uint8
{
	None,
	Items,
	KeyItems,
	Weapons,
	Armors,
	Storage,
};

using FTravelerItemList = TArray<TSharedPtr<FTravelerItem>>;

/**
 * The saved state of one play-through: a port of RPGState (src/rpg/RPGObjects.sk) and of the variable accessors in
 * src/rpg/setting/VarAccessors.sk.
 *
 * Event-local variables (W, X, Y, Z work variables; A-D event variables) belong to the event interpreter, not here.
 * The cross-save shared state (::sharedstat: its own discover map and shared variables) is not ported yet.
 */
class ROKUGANTRAVELER_API FTravelerGameState
{
public:
	/** Port of RPGState.newGame(). RandomSeed seeds the generator used for item seeds (the original seeds from the clock). */
	void NewGame(const FTravelerDatabase& Database, int32 RandomSeed = 0);

	// ------------------------------------------------------------------------------------------ variables

	/** Read a variable by its event name ("G817", "MONEY", "REMAPID", "NUM_I010", "NUM_E004", ...). */
	ETravelerVarResult GetVar(const FString& Key, FTravelerValue& OutValue) const;

	/** Write a variable, converting the value the way the original accessor does. */
	ETravelerVarResult SetVar(const FString& Key, const FTravelerValue& Value);

	// ------------------------------------------------------------------------------------------ party

	int64 GetMoney() const { return Money; }
	/** `::rpgstat.money = v` as the event runner does it (moneyop "set" assigns without clamping). */
	void SetMoneyRaw(int64 Value) { Money = Value; }
	const FString& GetMapId() const { return MapId; }
	/** Party slots (setting.maxmembers long); null is an empty slot. */
	const TArray<TSharedPtr<FTravelerPlayer>>& GetMembers() const { return Members; }
	TArray<TSharedPtr<FTravelerPlayer>>& GetMutableMembers() { return Members; }
	/** Every player the game knows (playermap), by id. */
	TSharedPtr<FTravelerPlayer> GetPlayer(const FString& PlayerId) const { return Players.FindRef(PlayerId); }
	int32 GetPlayerCount() const { return Players.Num(); }

	// ------------------------------------------------------------------------------------------ inventory

	/** RPGState.itemlistOf: 'I' -> key items if item.itemtype == 1, else items; 'W' -> weapons; 'A' -> armours. */
	ETravelerItemList ItemListOf(const FString& ItemId) const;
	const FTravelerItemList& GetList(ETravelerItemList List) const;

	/** RPGState.countItems: owned count, plus what party members have equipped if bCountEquipped. */
	int64 CountItems(const FString& ItemId, bool bCountEquipped = true) const;

	/**
	 * RPGState.addItemID: add n of an item, weapon or armour, or a point id (N000 = money). Stackable items cap at their
	 * stacknum when merged into an existing stack. Returns the item added or merged into (null for points or n <= 0).
	 */
	TSharedPtr<FTravelerItem> AddItemId(const FString& ItemId, int64 N = 1, int64 LV = 0);

	/** RPGState.addItem: add an existing item object n times (non-stackable) or as one stack of n. */
	TSharedPtr<FTravelerItem> AddItem(TSharedRef<FTravelerItem> Item, int64 N = 1);

	/** RPGState.reduceItemID: remove n; false if costume, n <= 0 or not enough owned (equipped ones don't count). */
	bool ReduceItemId(const FString& ItemId, int64 N = 1);

	/** RPGState.reduceItem: remove n from this exact item object (default: all of it). */
	bool ReduceItem(const TSharedRef<FTravelerItem>& Item, int64 N = 10000);

	/** RPGState.swapItem: put NewItem where OldItem was (and OldItem where NewItem was, if it was in the list). */
	bool SwapItem(const TSharedPtr<FTravelerItem>& OldItem, const TSharedPtr<FTravelerItem>& NewItem);

	/** RPGState.resizeItemList: drop trailing empty slots, then size to (n + 5) / 3 * 3. */
	static void ResizeItemList(FTravelerItemList& List);

	// ------------------------------------------------------------------------------------------ event variables

	/**
	 * rpgstat.mvarmap[macroid]: a macro's own event variables (A-D), kept across calls and saved with the game.
	 * Created as {A=false, B=false, C=false, D=false} on first use (RPGEventRunner.inievar).
	 */
	FTravelerValue::FTable& GetMacroVars(const FString& MacroId);

	// ------------------------------------------------------------------------------------------ discovery

	const FTravelerDiscoverMap& GetDiscoverMap() const { return DiscoverMap; }
	/** RPGState.discover (save-slot map only; the shared map isn't ported yet). */
	void Discover(const FString& Id, int64 Num = 1) { DiscoverMap.Discover(Id, Num); }
	/** RPGState.countup. */
	void CountUp(const FString& Id, const FString& Field, int64 Num = 1) { DiscoverMap.CountUp(Id, Field, Num); }
	/** RPGState.discover1: discover once. */
	void Discover1(const FString& Id);
	/** RPGState.discoverPlayer: the player, their owned jobs and their equipment. */
	void DiscoverPlayer(const FString& PlayerId);

	// ------------------------------------------------------------------------------------------ conversions

	/** Squirrel `!!v`. */
	static FTravelerValue ToBool(const FTravelerValue& V);
	/** Squirrel `int(v)` for the kinds the variable system stores; false for kinds whose conversion isn't verified. */
	static bool ToInt(const FTravelerValue& V, FTravelerValue& Out);
	/** Squirrel `float(v)`, same limits as ToInt. */
	static bool ToFloat(const FTravelerValue& V, FTravelerValue& Out);

private:
	/** VarType in src/rpg/RPGConstants.sk. */
	enum EVarType : int32
	{
		VarNone = 0,
		VarBool = 1,
		VarInt = 2,
		VarFloat = 3,
		VarString = 4,
		VarScript = 5,
		VarAny = 6,
	};

	struct FVarDef
	{
		EVarType Type = VarAny;
		FTravelerValue Default;
	};

	static ETravelerVarResult ReadTyped(const FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, FTravelerValue& Out);
	static ETravelerVarResult WriteTyped(FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, const FTravelerValue& Value);

	FTravelerItemList* MutableList(ETravelerItemList List);
	/** `data["stacknum"]` of an item id, as a value (null if absent). */
	FTravelerValue StackNum(const FString& ItemId) const;
	/** RPGState.addPointID. */
	void AddPointId(const FString& PointId, int64 N);

	const FTravelerDatabase* Database = nullptr;
	FRandomStream Random;

	TMap<FString, FVarDef> GlobalDefs;		// gvar.json
	TMap<FString, FVarDef> SystemDefs;		// makesvar() system variables

	FTravelerValue::FTable GlobalVars;		// gvarmap
	FTravelerValue::FTable SystemVars;		// svarmap

	TMap<FString, TSharedPtr<FTravelerPlayer>> Players;	// playermap
	TArray<TSharedPtr<FTravelerPlayer>> Members;
	int64 Money = 0;
	FString MapId;

	FTravelerItemList Items;
	FTravelerItemList Weapons;
	FTravelerItemList Armors;
	FTravelerItemList KeyItems;
	FTravelerItemList Storage;

	FTravelerDiscoverMap DiscoverMap;
	/** mvarmap. Heap-allocated so a reference stays valid while other macros are added during a run. */
	TMap<FString, TSharedRef<FTravelerValue::FTable>> MacroVars;
};
