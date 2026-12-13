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

void FTravelerGameState::NewGame(const FTravelerDatabase& InDatabase, int32 RandomSeed)
{
	Database = &InDatabase;
	Random.Initialize(RandomSeed);

	GlobalVars.Reset();
	SystemVars.Reset();
	DiscoverMap.Reset();
	MacroVars.Reset();
	Members.Reset();
	Money = 0;
	MapId.Reset();

	// playermap: every player in player.json, set up from its data.
	Players.Reset();
	for (const FString& PlayerId : InDatabase.GetRecordIds(TEXT("player")))
	{
		Players.Add(PlayerId, FTravelerPlayer::Create(InDatabase, PlayerId));
	}

	// items = array(3) ... storage = array(3): three empty slots each.
	for (FTravelerItemList* List : {&Items, &Weapons, &Armors, &KeyItems, &Storage})
	{
		List->Reset();
		List->SetNum(3);
	}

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
			if (!Ini[I].IsString())
			{
				continue; // a null slot in inimembers
			}
			const FString& Id = Ini[I].AsString();
			// `members[i] = dataid && playermap[dataid]`: an id with no player record leaves the slot empty.
			Members[I] = Players.FindRef(Id);
			DiscoverPlayer(Id);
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
		const FString ItemId = Key.Mid(4);
		if (!Database->GetRecord(TEXT("item"), ItemId))
		{
			return ETravelerVarResult::Undefined;
		}
		OutValue = FTravelerValue::MakeInt(CountItems(ItemId, true)); // countItems(dataid, true): equipped ones too
		return ETravelerVarResult::Ok;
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
		OutValue = FTravelerValue::MakeInt(DiscoverMap.Get(EnemyId, TEXT("defeat"))); // `discovermap[id]["defeat"] || 0`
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
		// The query getfunc takes one parameter and the write call passes two. This engine ignores surplus arguments
		// (RPGState.discoverPlayer calls the one-parameter discover1 with two on every new game), so the write is a
		// no-op for a valid id. An invalid id has no accessor: undefined.
		const FString DataId = Key.Mid(4);
		const TCHAR* Table = Key[4] == TEXT('I') ? TEXT("item") : TEXT("enemy");
		if (Key.Len() == 5)
		{
			return ETravelerVarResult::NotPorted; // NUM_I / NUM_E index access
		}
		return (Database && Database->GetRecord(Table, DataId)) ? ETravelerVarResult::Ok : ETravelerVarResult::Undefined;
	}
	return ETravelerVarResult::Undefined;
}

// ---------------------------------------------------------------------------------------------- inventory

ETravelerItemList FTravelerGameState::ItemListOf(const FString& ItemId) const
{
	if (ItemId.IsEmpty())
	{
		return ETravelerItemList::None;
	}
	switch (ItemId[0])
	{
	case TEXT('I'):
	{
		// ::conf.item[itemid]["itemtype"]==1 ? keyitems : items
		const FTravelerValue* Data = Database ? Database->GetRecord(TEXT("item"), ItemId) : nullptr;
		const FTravelerValue* Type = Data ? Data->Find(TEXT("itemtype")) : nullptr;
		const bool bKey = Type && Type->IsNumber() && Type->AsNumber() == 1.0;
		return bKey ? ETravelerItemList::KeyItems : ETravelerItemList::Items;
	}
	case TEXT('W'):
		return ETravelerItemList::Weapons;
	case TEXT('A'):
		return ETravelerItemList::Armors;
	default:
		return ETravelerItemList::None;
	}
}

const FTravelerItemList& FTravelerGameState::GetList(ETravelerItemList List) const
{
	static const FTravelerItemList Empty;
	switch (List)
	{
	case ETravelerItemList::Items:
		return Items;
	case ETravelerItemList::KeyItems:
		return KeyItems;
	case ETravelerItemList::Weapons:
		return Weapons;
	case ETravelerItemList::Armors:
		return Armors;
	case ETravelerItemList::Storage:
		return Storage;
	default:
		return Empty;
	}
}

FTravelerItemList* FTravelerGameState::MutableList(ETravelerItemList List)
{
	return List == ETravelerItemList::None ? nullptr : const_cast<FTravelerItemList*>(&GetList(List));
}

namespace
{
	/** _countItems: the sum of num over the list's items with this id. */
	int64 CountIn(const FTravelerItemList& List, const FString& ItemId)
	{
		int64 N = 0;
		for (const TSharedPtr<FTravelerItem>& Item : List)
		{
			if (Item && Item->DataId == ItemId)
			{
				N += Item->Num;
			}
		}
		return N;
	}
}

int64 FTravelerGameState::CountItems(const FString& ItemId, bool bCountEquipped) const
{
	int64 N = CountIn(GetList(ItemListOf(ItemId)), ItemId);
	if (bCountEquipped)
	{
		for (const TSharedPtr<FTravelerPlayer>& Member : Members)
		{
			if (Member)
			{
				N += CountIn(Member->Equips, ItemId);
			}
		}
	}
	return N;
}

void FTravelerGameState::ResizeItemList(FTravelerItemList& List)
{
	// while( length( list) && !list.last()) list.pop(); list.resize( (length( list)+5)/3*3);
	while (List.Num() > 0 && !List.Last())
	{
		List.Pop(EAllowShrinking::No);
	}
	List.SetNum((List.Num() + 5) / 3 * 3);
}

FTravelerValue FTravelerGameState::StackNum(const FString& ItemId) const
{
	const FTravelerValue* Data = Database ? Database->GetData(ItemId) : nullptr;
	const FTravelerValue* V = Data ? Data->Find(TEXT("stacknum")) : nullptr;
	return V ? *V : FTravelerValue();
}

void FTravelerGameState::AddPointId(const FString& PointId, int64 N)
{
	if (PointId == TEXT("N000"))
	{
		Money = FMath::Clamp<int64>(Money + N, 0, MaxMoney); // money
	}
	// N001 (experience) and N002 (job experience) do nothing in the original.
}

TSharedPtr<FTravelerItem> FTravelerGameState::AddItemId(const FString& ItemId, int64 N, int64 LV)
{
	if (N <= 0)
	{
		return nullptr;
	}
	if (!ItemId.IsEmpty() && ItemId[0] == TEXT('N'))
	{
		AddPointId(ItemId, N);
		return nullptr;
	}
	TSharedRef<FTravelerItem> Item = MakeShared<FTravelerItem>();
	Item->DataId = ItemId;
	// item.seed = rnd.nexti(): any non-negative random integer (the original's generator isn't reproduced).
	Item->Seed = Random.RandHelper(MAX_int32);
	if (LV != 0)
	{
		Item->SetLV(*Database, LV);
	}
	return AddItem(Item, N);
}

TSharedPtr<FTravelerItem> FTravelerGameState::AddItem(TSharedRef<FTravelerItem> Item, int64 N)
{
	FTravelerItemList* List = MutableList(ItemListOf(Item->DataId));
	if (!List)
	{
		UE_LOG(LogTravelerState, Error, TEXT("addItem: %s has no item list (the original raises a script error)"), *Item->DataId);
		return nullptr;
	}
	// a_add: into the first empty slot, else appended.
	auto AddToList = [List](const TSharedRef<FTravelerItem>& Added)
	{
		const int32 Free = List->IndexOfByPredicate([](const TSharedPtr<FTravelerItem>& V) { return !V; });
		if (Free != INDEX_NONE)
		{
			(*List)[Free] = Added;
		}
		else
		{
			List->Add(Added);
		}
	};

	const FTravelerValue Stack = StackNum(Item->DataId);
	if (Stack.IsTruthy())
	{
		Item->Num = N;
		const TSharedPtr<FTravelerItem>* Existing = List->FindByPredicate([&Item](const TSharedPtr<FTravelerItem>& V) { return V && V->DataId == Item->DataId; });
		if (Existing)
		{
			// _item.num = Math.min( _item.num + item.num, item.data.stacknum); no resize on this path
			const int64 Cap = Stack.IsInt() ? Stack.AsInt() : static_cast<int64>(Stack.AsNumber());
			(*Existing)->Num = FMath::Min<int64>((*Existing)->Num + Item->Num, Cap);
			return *Existing;
		}
		AddToList(Item);
	}
	else
	{
		TSharedRef<FTravelerItem> Current = Item;
		for (int64 L = 0; L < N; ++L)
		{
			AddToList(Current);
			Current = Current->Clone();
		}
		ResizeItemList(*List);
		return Current; // the original returns the last clone, which was never added
	}
	ResizeItemList(*List);
	return Item;
}

bool FTravelerGameState::ReduceItemId(const FString& ItemId, int64 N)
{
	if (const FTravelerValue* Data = Database ? Database->GetData(ItemId) : nullptr)
	{
		const FTravelerValue* Costume = Data->Find(TEXT("rt_costume"));
		const FTravelerValue* CostumeHead = Data->Find(TEXT("rt_costume_head"));
		if ((Costume && Costume->IsTruthy()) || (CostumeHead && CostumeHead->IsTruthy()))
		{
			return false;
		}
	}
	if (N <= 0 || CountItems(ItemId, false) < N)
	{
		return false;
	}
	FTravelerItemList* List = MutableList(ItemListOf(ItemId));
	if (!List)
	{
		return false;
	}
	// (rpgdata[itemid]["stacknum"] ?? 1) > 1
	const FTravelerValue Stack = StackNum(ItemId);
	const double StackSize = Stack.IsNull() ? 1.0 : (Stack.IsNumber() ? Stack.AsNumber() : 0.0);
	if (StackSize > 1.0)
	{
		const int32 I = List->IndexOfByPredicate([&ItemId](const TSharedPtr<FTravelerItem>& V) { return V && V->DataId == ItemId; });
		if (I != INDEX_NONE)
		{
			(*List)[I]->Num -= N;
			if ((*List)[I]->Num <= 0)
			{
				(*List)[I] = nullptr;
			}
		}
	}
	else
	{
		for (TSharedPtr<FTravelerItem>& V : *List)
		{
			if (V && V->DataId == ItemId)
			{
				V = nullptr;
				if (--N <= 0)
				{
					break;
				}
			}
		}
	}
	return true; // no resize, as in the original
}

bool FTravelerGameState::ReduceItem(const TSharedRef<FTravelerItem>& Item, int64 N)
{
	if (const FTravelerValue* Data = Database ? Database->GetData(Item->DataId) : nullptr)
	{
		const FTravelerValue* Costume = Data->Find(TEXT("rt_costume"));
		const FTravelerValue* CostumeHead = Data->Find(TEXT("rt_costume_head"));
		if ((Costume && Costume->IsTruthy()) || (CostumeHead && CostumeHead->IsTruthy()))
		{
			return false;
		}
	}
	FTravelerItemList* List = MutableList(ItemListOf(Item->DataId));
	const int32 I = List ? List->IndexOfByKey(TSharedPtr<FTravelerItem>(Item)) : INDEX_NONE;
	if (I == INDEX_NONE)
	{
		return false;
	}
	(*List)[I]->Num -= N;
	if ((*List)[I]->Num <= 0)
	{
		(*List)[I] = nullptr;
	}
	return true;
}

bool FTravelerGameState::SwapItem(const TSharedPtr<FTravelerItem>& OldItem, const TSharedPtr<FTravelerItem>& NewItem)
{
	const TSharedPtr<FTravelerItem>& Any = OldItem ? OldItem : NewItem;
	FTravelerItemList* List = Any ? MutableList(ItemListOf(Any->DataId)) : nullptr;
	if (!List)
	{
		return false;
	}
	// list.indexOf(null) finds the first empty slot, so a null OldItem means "put NewItem in a free slot".
	const int32 I0 = List->IndexOfByKey(OldItem);
	const int32 I1 = NewItem ? List->IndexOfByKey(NewItem) : INDEX_NONE;
	if (I0 != INDEX_NONE)
	{
		(*List)[I0] = NewItem;
	}
	if (I1 != INDEX_NONE)
	{
		(*List)[I1] = OldItem;
	}
	ResizeItemList(*List);
	return true;
}

// ---------------------------------------------------------------------------------------------- event variables

FTravelerValue::FTable& FTravelerGameState::GetMacroVars(const FString& MacroId)
{
	if (const TSharedRef<FTravelerValue::FTable>* Existing = MacroVars.Find(MacroId))
	{
		return Existing->Get();
	}
	TSharedRef<FTravelerValue::FTable> Vars = MakeShared<FTravelerValue::FTable>();
	for (const TCHAR* Key : {TEXT("A"), TEXT("B"), TEXT("C"), TEXT("D")})
	{
		Vars->Add(Key, FTravelerValue::MakeBool(false));
	}
	MacroVars.Add(MacroId, Vars);
	return Vars.Get();
}

// ---------------------------------------------------------------------------------------------- discovery

void FTravelerGameState::Discover1(const FString& Id)
{
	if (DiscoverMap.Get(Id, TEXT("num")) != 0)
	{
		return; // already discovered
	}
	DiscoverMap.Discover(Id, 1);
}

void FTravelerGameState::DiscoverPlayer(const FString& PlayerId)
{
	Discover1(PlayerId);
	const TSharedPtr<FTravelerPlayer> P = Players.FindRef(PlayerId);
	if (!P)
	{
		return;
	}
	for (const TSharedPtr<FTravelerJob>& Job : P->OwnJobs)
	{
		if (Job)
		{
			Discover1(Job->DataId);
		}
	}
	for (const TSharedPtr<FTravelerItem>& Equip : P->Equips)
	{
		if (Equip)
		{
			Discover1(Equip->DataId);
		}
	}
}
