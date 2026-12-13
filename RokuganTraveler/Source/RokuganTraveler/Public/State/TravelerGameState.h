#pragma once

#include "CoreMinimal.h"
#include "Core/TravelerValue.h"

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

/**
 * The saved state of one play-through: a port of RPGStat (src/rpg/RPGObjects.sk) and of the variable accessors in
 * src/rpg/setting/VarAccessors.sk.
 *
 * Event-local variables (W, X, Y, Z work variables; A-D event variables) belong to the event interpreter, not here.
 */
class ROKUGANTRAVELER_API FTravelerGameState
{
public:
	/** Port of RPGStat.newGame(): empty variable tables, party and money from setting.json, the starting map. */
	void NewGame(const FTravelerDatabase& Database);

	/** Read a variable by its event name ("G817", "MONEY", "REMAPID", "NUM_I010", "NUM_E004", ...). */
	ETravelerVarResult GetVar(const FString& Key, FTravelerValue& OutValue) const;

	/** Write a variable, converting the value the way the original accessor does. */
	ETravelerVarResult SetVar(const FString& Key, const FTravelerValue& Value);

	int64 GetMoney() const { return Money; }
	const FString& GetMapId() const { return MapId; }
	/** Party slots (setting.maxmembers long); an empty FString is an empty slot (null in the original). */
	const TArray<FString>& GetMembers() const { return Members; }
	/** Every player id the game knows (player.json, excluding _meta), in file order. */
	const TArray<FString>& GetPlayerIds() const { return PlayerIds; }
	/** Players met so far (discoverPlayer in the original). */
	bool IsPlayerDiscovered(const FString& PlayerId) const { return DiscoveredPlayers.Contains(PlayerId); }

	/** How many of an enemy the party has defeated (discovermap[id].defeat; 0 if never). */
	int32 GetEnemyDefeats(const FString& EnemyId) const;
	void AddEnemyDefeat(const FString& EnemyId) { EnemyDefeats.FindOrAdd(EnemyId) += 1; }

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
		bool bReadOnly = false;
	};

	/** varaccsfunc(): read with `stored ?? default`, then convert by type. */
	static ETravelerVarResult ReadTyped(const FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, FTravelerValue& Out);
	/** varaccsfunc(): convert by type, then store. */
	static ETravelerVarResult WriteTyped(FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, const FTravelerValue& Value);

	const FTravelerDatabase* Database = nullptr;

	/** gvar.json definitions by id. */
	TMap<FString, FVarDef> GlobalDefs;
	/** The stored-variable system variables made with makesvar() in SystemVarAccessor. */
	TMap<FString, FVarDef> SystemDefs;

	FTravelerValue::FTable GlobalVars;	// rpgstat.gvarmap
	FTravelerValue::FTable SystemVars;	// rpgstat.svarmap

	TArray<FString> PlayerIds;
	TSet<FString> DiscoveredPlayers;
	TArray<FString> Members;
	int64 Money = 0;
	FString MapId;
	TMap<FString, int32> EnemyDefeats;
};
