#include "State/TravelerGameState.h"

#include "Data/TravelerDatabase.h"

DEFINE_LOG_CATEGORY_STATIC(LogTravelerState, Log, All);

namespace
{
	constexpr int64 MaxMoney = 99999999;

	/** SystemVarAccessor entries whose func ignores writes (src/rpg/setting/VarAccessors.sk). */
	const TCHAR* const ReadOnlyFuncVars[] = {
		TEXT("AVELV"), TEXT("MAXLV"), TEXT("MAPID"), TEXT("SYSTIME"), TEXT("RND99"), TEXT("INBATTLE"),
		TEXT("ESCAPABLE"), TEXT("UIFOCUS"), TEXT("ATKCHR"), TEXT("DEFCHR"), TEXT("MEMBERS"), TEXT("ENEMIES"),
		TEXT("EXITMAP"), TEXT("FPS"),
	};

	/** ButtonVarAccessor keys (live input; ported with the input layer). */
	const TCHAR* const ButtonVars[] = {
		TEXT("BTN_TAP"), TEXT("BTN_UP"), TEXT("BTN_DOWN"), TEXT("BTN_LEFT"), TEXT("BTN_RIGHT"),
		TEXT("BTN_A"), TEXT("BTN_B"), TEXT("BTN_X"), TEXT("BTN_Y"),
	};

	template <int32 N>
	bool IsOneOf(const FString& Key, const TCHAR* const (&List)[N])
	{
		for (const TCHAR* Item : List)
		{
			if (Key.Equals(Item, ESearchCase::CaseSensitive))
			{
				return true;
			}
		}
		return false;
	}

	/** The setting.json field, or a fatal-to-NewGame error. */
	const FTravelerValue* RequireSetting(const FTravelerDatabase& Db, const TCHAR* Field)
	{
		const FTravelerValue* Setting = Db.GetTable(TEXT("setting"));
		const FTravelerValue* V = Setting ? Setting->Find(Field) : nullptr;
		if (!V)
		{
			UE_LOG(LogTravelerState, Error, TEXT("setting.json has no '%s'"), Field);
		}
		return V;
	}
}

// ---------------------------------------------------------------------------------------------- conversions

FTravelerValue FTravelerGameState::ToBool(const FTravelerValue& V)
{
	return FTravelerValue::MakeBool(V.IsTruthy());
}

bool FTravelerGameState::ToInt(const FTravelerValue& V, FTravelerValue& Out)
{
	switch (V.GetKind())
	{
	case FTravelerValue::EKind::Int:
		Out = V;
		return true;
	case FTravelerValue::EKind::Float:
		// Squirrel converts with a C cast: truncation toward zero.
		Out = FTravelerValue::MakeInt(static_cast<int64>(V.AsFloat()));
		return true;
	case FTravelerValue::EKind::Bool:
		Out = FTravelerValue::MakeInt(V.AsBool() ? 1 : 0);
		return true;
	default:
		return false; // null / string / array / table: the original's int() behaviour here isn't verified
	}
}

bool FTravelerGameState::ToFloat(const FTravelerValue& V, FTravelerValue& Out)
{
	switch (V.GetKind())
	{
	case FTravelerValue::EKind::Int:
		Out = FTravelerValue::MakeFloat(static_cast<double>(V.AsInt()));
		return true;
	case FTravelerValue::EKind::Float:
		Out = V;
		return true;
	case FTravelerValue::EKind::Bool:
		Out = FTravelerValue::MakeFloat(V.AsBool() ? 1.0 : 0.0);
		return true;
	default:
		return false;
	}
}

ETravelerVarResult FTravelerGameState::ReadTyped(const FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, FTravelerValue& Out)
{
	// `fget(a, key) ?? defval`: a missing or null stored value falls back to the default.
	const FTravelerValue* Stored = Store.Find(Key);
	const FTravelerValue& Raw = (Stored && !Stored->IsNull()) ? *Stored : Def.Default;
	switch (Def.Type)
	{
	case VarBool:
		Out = ToBool(Raw);
		return ETravelerVarResult::Ok;
	case VarInt:
		return ToInt(Raw, Out) ? ETravelerVarResult::Ok : ETravelerVarResult::BadValue;
	case VarFloat:
		return ToFloat(Raw, Out) ? ETravelerVarResult::Ok : ETravelerVarResult::BadValue;
	case VarAny:
		Out = Raw;
		return ETravelerVarResult::Ok;
	default:
		return ETravelerVarResult::NotPorted; // VAR_STRING / VAR_SCRIPT: no variable in the game data uses them
	}
}

ETravelerVarResult FTravelerGameState::WriteTyped(FTravelerValue::FTable& Store, const FString& Key, const FVarDef& Def, const FTravelerValue& Value)
{
	FTravelerValue Converted;
	switch (Def.Type)
	{
	case VarBool:
		Converted = ToBool(Value);
		break;
	case VarInt:
		if (!ToInt(Value, Converted))
		{
			return ETravelerVarResult::BadValue;
		}
		break;
	case VarFloat:
		if (!ToFloat(Value, Converted))
		{
			return ETravelerVarResult::BadValue;
		}
		break;
	case VarAny:
		Converted = Value;
		break;
	default:
		return ETravelerVarResult::NotPorted;
	}
	Store.Add(Key, MoveTemp(Converted));
	return ETravelerVarResult::Ok;
}

// ---------------------------------------------------------------------------------------------- new game

void FTravelerGameState::NewGame(const FTravelerDatabase& InDatabase)
{
	Database = &InDatabase;

	GlobalVars.Reset();
	SystemVars.Reset();
	DiscoveredPlayers.Reset();
	EnemyDefeats.Reset();
	Members.Reset();
	PlayerIds = InDatabase.GetRecordIds(TEXT("player"));
	Money = 0;
	MapId.Reset();

	// gvar.json definitions (GlobalVarAccessor.makevar reads ::conf.gvar[key]).
	GlobalDefs.Reset();
	if (const FTravelerValue* GVars = InDatabase.GetTable(TEXT("gvar")))
	{
		for (const TPair<FString, FTravelerValue>& Pair : GVars->AsTable())
		{
			if (FTravelerDatabase::IsMetadataKey(Pair.Key))
			{
				continue;
			}
			FVarDef Def;
			const FTravelerValue* Type = Pair.Value.Find(TEXT("type"));
			const FTravelerValue* Default = Pair.Value.Find(TEXT("defval"));
			Def.Type = (Type && Type->IsInt()) ? static_cast<EVarType>(Type->AsInt()) : VarAny;
			Def.Default = Default ? *Default : FTravelerValue();
			GlobalDefs.Add(Pair.Key, MoveTemp(Def));
		}
	}

	// makesvar() entries of SystemVarAccessor, with their declared types and defaults.
	SystemDefs.Reset();
	auto AddSystem = [this](const TCHAR* Key, EVarType Type, FTravelerValue Default)
	{
		FVarDef Def;
		Def.Type = Type;
		Def.Default = MoveTemp(Default);
		SystemDefs.Add(Key, MoveTemp(Def));
	};
	AddSystem(TEXT("PTIME"), VarInt, FTravelerValue::MakeInt(0));
	AddSystem(TEXT("STEPCNT"), VarInt, FTravelerValue::MakeInt(0));
	AddSystem(TEXT("DTIMER"), VarInt, FTravelerValue::MakeInt(-1));
	AddSystem(TEXT("UTIMER"), VarInt, FTravelerValue::MakeInt(-1));
	AddSystem(TEXT("SHOWTIMER"), VarAny, FTravelerValue());
	AddSystem(TEXT("RESULT"), VarAny, FTravelerValue::MakeInt(0));
	AddSystem(TEXT("ERROR"), VarInt, FTravelerValue::MakeInt(0));
	AddSystem(TEXT("REMAPID"), VarInt, FTravelerValue::MakeInt(1));
	AddSystem(TEXT("ENCOUNTER"), VarFloat, FTravelerValue::MakeFloat(0.0));
	// Flagged readonly for the editor's variable list, but makesvar() gives them an ordinary writable accessor.
	AddSystem(TEXT("CURPORTAL"), VarAny, FTravelerValue());
	AddSystem(TEXT("RETPORTAL"), VarAny, FTravelerValue());

	// Party: members = array(maxmembers); members[i] = inimembers[i] for each i that fits.
	const FTravelerValue* MaxMembers = RequireSetting(InDatabase, TEXT("maxmembers"));
	const FTravelerValue* IniMembers = RequireSetting(InDatabase, TEXT("inimembers"));
	const FTravelerValue* IniMoney = RequireSetting(InDatabase, TEXT("inimoney"));
	const FTravelerValue* IniMap = RequireSetting(InDatabase, TEXT("inimap"));

	Members.SetNum(MaxMembers && MaxMembers->IsInt() ? static_cast<int32>(MaxMembers->AsInt()) : 0);
	if (IniMembers && IniMembers->IsArray())
	{
		const FTravelerValue::FArray& Ini = IniMembers->AsArray();
		for (int32 I = 0; I < Ini.Num(); ++I)
		{
			if (!Members.IsValidIndex(I))
			{
				continue; // `if( i in members)`
			}
			const FString Id = Ini[I].IsString() ? Ini[I].AsString() : FString();
			// `members[i] = dataid && playermap[dataid]`: an id with no player record leaves the slot empty.
			Members[I] = (!Id.IsEmpty() && PlayerIds.Contains(Id)) ? Id : FString();
			if (!Id.IsEmpty())
			{
				DiscoveredPlayers.Add(Id);
			}
		}
	}
	Money = (IniMoney && IniMoney->IsInt()) ? IniMoney->AsInt() : 0;
	if (IniMap)
	{
		if (const FTravelerValue* Id = IniMap->Find(TEXT("mapid")); Id && Id->IsString())
		{
			MapId = Id->AsString();
		}
	}
}

// ---------------------------------------------------------------------------------------------- variables

ETravelerVarResult FTravelerGameState::GetVar(const FString& Key, FTravelerValue& OutValue) const
{
	// GlobalVarAccessor
	if (Key == TEXT("G"))
	{
		return ETravelerVarResult::NotPorted; // G[i] index access
	}
	if (const FVarDef* Def = GlobalDefs.Find(Key))
	{
		return ReadTyped(GlobalVars, Key, *Def, OutValue);
	}

	// SystemVarAccessor
	if (Key == TEXT("MONEY"))
	{
		OutValue = FTravelerValue::MakeInt(Money);
		return ETravelerVarResult::Ok;
	}
	if (Key == TEXT("MAPID"))
	{
		OutValue = FTravelerValue::MakeString(MapId); // `::rpgstage["mapid"] || ""`
		return ETravelerVarResult::Ok;
	}
	if (const FVarDef* Def = SystemDefs.Find(Key))
	{
		return ReadTyped(SystemVars, Key, *Def, OutValue);
	}
	if (IsOneOf(Key, ReadOnlyFuncVars) || IsOneOf(Key, ButtonVars))
	{
		return ETravelerVarResult::NotPorted;
	}

	// QueryVarAccessor: NUM_I<item> (owned count), NUM_E<enemy> (defeat count). dataid = key.substring(4).
	if (Database && Key.StartsWith(TEXT("NUM_I"), ESearchCase::CaseSensitive))
	{
		if (Key == TEXT("NUM_I"))
		{
			return ETravelerVarResult::NotPorted; // index access
		}
		return Database->GetRecord(TEXT("item"), Key.Mid(4)) ? ETravelerVarResult::NotPorted : ETravelerVarResult::Undefined;
	}
	if (Database && Key.StartsWith(TEXT("NUM_E"), ESearchCase::CaseSensitive))
	{
		if (Key == TEXT("NUM_E"))
		{
			return ETravelerVarResult::NotPorted;
		}
		const FString EnemyId = Key.Mid(4);
		if (!Database->GetRecord(TEXT("enemy"), EnemyId))
		{
			return ETravelerVarResult::Undefined;
		}
		OutValue = FTravelerValue::MakeInt(GetEnemyDefeats(EnemyId)); // `v["defeat"] || 0`
		return ETravelerVarResult::Ok;
	}
	return ETravelerVarResult::Undefined;
}

ETravelerVarResult FTravelerGameState::SetVar(const FString& Key, const FTravelerValue& Value)
{
	if (Key == TEXT("G"))
	{
		return ETravelerVarResult::NotPorted;
	}
	if (const FVarDef* Def = GlobalDefs.Find(Key))
	{
		return WriteTyped(GlobalVars, Key, *Def, Value);
	}
	if (Key == TEXT("MONEY"))
	{
		// The original only writes when `val` is truthy, so setting MONEY to 0 leaves it unchanged. Kept as is.
		if (Value.IsTruthy())
		{
			FTravelerValue AsInt;
			if (!ToInt(Value, AsInt))
			{
				return ETravelerVarResult::BadValue;
			}
			Money = FMath::Clamp<int64>(AsInt.AsInt(), 0, MaxMoney);
		}
		return ETravelerVarResult::Ok;
	}
	if (const FVarDef* Def = SystemDefs.Find(Key))
	{
		return WriteTyped(SystemVars, Key, *Def, Value);
	}
	if (Key == TEXT("MAPID") || IsOneOf(Key, ReadOnlyFuncVars) || IsOneOf(Key, ButtonVars))
	{
		return ETravelerVarResult::Ok; // these accessors ignore the value they're given
	}
	if (Key.StartsWith(TEXT("NUM_I"), ESearchCase::CaseSensitive) || Key.StartsWith(TEXT("NUM_E"), ESearchCase::CaseSensitive))
	{
		// The query getfunc takes one parameter; the original's write call passes two and raises a script error.
		return ETravelerVarResult::BadValue;
	}
	return ETravelerVarResult::Undefined;
}

int32 FTravelerGameState::GetEnemyDefeats(const FString& EnemyId) const
{
	const int32* N = EnemyDefeats.Find(EnemyId);
	return N ? *N : 0;
}
