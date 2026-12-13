// Phase 1 tests: players (status properties), inventory and the discover map.
// Expected behaviour is taken from RPGState / RPGPlayer / DiscoverMap in src/rpg/RPGObjects.sk.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Data/TravelerDatabase.h"
#include "State/TravelerGameState.h"

namespace TravelerInventoryTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	const FTravelerDatabase* Database(FAutomationTestBase& Test)
	{
		static TUniquePtr<FTravelerDatabase> Db;
		static TArray<FString> Errors;
		if (!Db)
		{
			Db = MakeUnique<FTravelerDatabase>();
			Db->LoadAll(FTravelerDatabase::DefaultDataDir(), Errors);
		}
		for (const FString& E : Errors)
		{
			Test.AddError(E);
		}
		return Errors.Num() == 0 ? Db.Get() : nullptr;
	}

	/** The first record id in Table whose field satisfies Pred (empty if none). */
	template <typename TPred>
	FString FindRecord(const FTravelerDatabase& Db, const TCHAR* Table, const TCHAR* Field, TPred Pred)
	{
		for (const FString& Id : Db.GetRecordIds(Table))
		{
			const FTravelerValue* V = Db.GetRecord(Table, Id)->Find(Field);
			if (Pred(V))
			{
				return Id;
			}
		}
		return FString();
	}

	int32 NonNull(const FTravelerItemList& List)
	{
		int32 N = 0;
		for (const TSharedPtr<FTravelerItem>& I : List)
		{
			N += I ? 1 : 0;
		}
		return N;
	}
}

using namespace TravelerInventoryTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDataIdTest, "Traveler.Phase1.Database.DataIdTypes", Flags)
bool FTravelerDataIdTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("I010"), FTravelerDatabase::GetDataType(TEXT("I010")), FString(TEXT("item")));
	TestEqual(TEXT("Pa12 (letter second)"), FTravelerDatabase::GetDataType(TEXT("Pa12")), FString(TEXT("player")));
	TestEqual(TEXT("N000"), FTravelerDatabase::GetDataType(TEXT("N000")), FString(TEXT("point")));
	TestEqual(TEXT("too long"), FTravelerDatabase::GetDataType(TEXT("I0100")), FString());
	TestEqual(TEXT("too short"), FTravelerDatabase::GetDataType(TEXT("I10")), FString());
	TestEqual(TEXT("upper-case second char"), FTravelerDatabase::GetDataType(TEXT("PA12")), FString());
	TestEqual(TEXT("letter third char"), FTravelerDatabase::GetDataType(TEXT("P1a2")), FString());
	TestEqual(TEXT("unknown type letter"), FTravelerDatabase::GetDataType(TEXT("G817")), FString());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPlayersTest, "Traveler.Phase1.State.PlayersFromData", Flags)
bool FTravelerPlayersTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = Database(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);
	const int32 EqSlots = Db->GetTable(TEXT("type"))->Find(TEXT("eqslot"))->AsArray().Num();
	const int32 JobSlots = Db->GetTable(TEXT("type"))->Find(TEXT("jobslot"))->AsArray().Num();

	for (const FString& Id : Db->GetRecordIds(TEXT("player")))
	{
		const TSharedPtr<FTravelerPlayer> P = State.GetPlayer(Id);
		if (!TestNotNull(*FString::Printf(TEXT("%s exists"), *Id), P.Get()))
		{
			continue;
		}
		const FTravelerValue* Data = Db->GetRecord(TEXT("player"), Id);
		TestEqual(*FString::Printf(TEXT("%s name"), *Id), P->Name, Data->Find(TEXT("name"))->AsString());
		TestEqual(*FString::Printf(TEXT("%s equip slots"), *Id), P->Equips.Num(), EqSlots);
		TestEqual(*FString::Printf(TEXT("%s job slots"), *Id), P->Jobs.Num(), JobSlots);

		const FTravelerValue::FArray& Equips = Data->Find(TEXT("equips"))->AsArray();
		for (int32 I = 0; I < EqSlots; ++I)
		{
			const FString Expected = (Equips.IsValidIndex(I) && Equips[I].IsString()) ? Equips[I].AsString() : FString();
			TestEqual(*FString::Printf(TEXT("%s equip %d"), *Id, I), P->Equips[I] ? P->Equips[I]->DataId : FString(), Expected);
			if (P->Equips[I])
			{
				TestTrue(TEXT("created equipment is level 1, seed 0, num 1"), P->Equips[I]->LV == 1 && P->Equips[I]->Seed == 0 && P->Equips[I]->Num == 1);
			}
		}
		const FTravelerValue::FArray& Jobs = Data->Find(TEXT("jobs"))->AsArray();
		int32 Owned = 0;
		for (int32 I = 0; I < JobSlots; ++I)
		{
			const FString Expected = (Jobs.IsValidIndex(I) && Jobs[I].IsString()) ? Jobs[I].AsString() : FString();
			TestEqual(*FString::Printf(TEXT("%s job %d"), *Id, I), P->Jobs[I] ? P->Jobs[I]->DataId : FString(), Expected);
			if (P->Jobs[I])
			{
				TestTrue(TEXT("ownjobs shares the job objects in order"), P->OwnJobs.IsValidIndex(Owned) && P->OwnJobs[Owned] == P->Jobs[I]);
				++Owned;
			}
		}
		TestEqual(*FString::Printf(TEXT("%s ownjobs count"), *Id), P->OwnJobs.Num(), Owned);
		TestEqual(*FString::Printf(TEXT("%s eqlockbits"), *Id), P->EqLockBits, Data->Find(TEXT("eqlockbits"))->AsInt());
		TestEqual(*FString::Printf(TEXT("%s formation"), *Id), P->Formation, Data->Find(TEXT("formation"))->AsInt());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDiscoverTest, "Traveler.Phase1.State.DiscoverMap", Flags)
bool FTravelerDiscoverTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = Database(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);

	// The starting members, their owned jobs and their equipment are each discovered exactly once.
	for (const TSharedPtr<FTravelerPlayer>& M : State.GetMembers())
	{
		if (!M)
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("%s discovered"), *M->DataId), State.GetDiscoverMap().Get(M->DataId, TEXT("num")), static_cast<int64>(1));
		for (const TSharedPtr<FTravelerJob>& J : M->OwnJobs)
		{
			TestEqual(*FString::Printf(TEXT("job %s discovered"), *J->DataId), State.GetDiscoverMap().Get(J->DataId, TEXT("num")), static_cast<int64>(1));
		}
		for (const TSharedPtr<FTravelerItem>& E : M->Equips)
		{
			if (E)
			{
				TestEqual(*FString::Printf(TEXT("equip %s discovered"), *E->DataId), State.GetDiscoverMap().Get(E->DataId, TEXT("num")), static_cast<int64>(1));
			}
		}
	}

	// discover: a new record starts at num 0, then adds.
	State.Discover(TEXT("E001"), 3);
	TestEqual(TEXT("discover new id"), State.GetDiscoverMap().Get(TEXT("E001"), TEXT("num")), static_cast<int64>(3));
	State.Discover(TEXT("E001"));
	TestEqual(TEXT("discover adds"), State.GetDiscoverMap().Get(TEXT("E001"), TEXT("num")), static_cast<int64>(4));
	// countup: an unknown id becomes discovered with num 1; the field starts at the amount.
	State.CountUp(TEXT("E002"), TEXT("defeat"), 2);
	TestEqual(TEXT("countup marks discovered"), State.GetDiscoverMap().Get(TEXT("E002"), TEXT("num")), static_cast<int64>(1));
	TestEqual(TEXT("countup field"), State.GetDiscoverMap().Get(TEXT("E002"), TEXT("defeat")), static_cast<int64>(2));
	State.CountUp(TEXT("E002"), TEXT("defeat"));
	TestEqual(TEXT("countup adds"), State.GetDiscoverMap().Get(TEXT("E002"), TEXT("defeat")), static_cast<int64>(3));
	// discover1: only the first time.
	State.Discover1(TEXT("E003"));
	State.Discover1(TEXT("E003"));
	TestEqual(TEXT("discover1 once"), State.GetDiscoverMap().Get(TEXT("E003"), TEXT("num")), static_cast<int64>(1));
	TestEqual(TEXT("missing record"), State.GetDiscoverMap().Get(TEXT("E999"), TEXT("num")), static_cast<int64>(0));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerResizeTest, "Traveler.Phase1.State.ResizeItemList", Flags)
bool FTravelerResizeTest::RunTest(const FString& Parameters)
{
	auto Make = [](std::initializer_list<bool> Slots)
	{
		FTravelerItemList L;
		for (bool bFull : Slots)
		{
			L.Add(bFull ? TSharedPtr<FTravelerItem>(MakeShared<FTravelerItem>()) : TSharedPtr<FTravelerItem>());
		}
		return L;
	};
	struct FCase
	{
		FTravelerItemList List;
		int32 Expected;
		const TCHAR* Name;
	};
	// (n + 5) / 3 * 3 after trailing empties are dropped.
	FCase Cases[] = {
		{Make({}), 3, TEXT("empty -> 3")},
		{Make({false, false, false}), 3, TEXT("three empty -> 3")},
		{Make({true}), 6, TEXT("1 -> 6")},
		{Make({true, false, false, false, false}), 6, TEXT("1 + trailing empties -> 6")},
		{Make({true, true, true}), 6, TEXT("3 -> 6")},
		{Make({true, true, true, true}), 9, TEXT("4 -> 9")},
		{Make({true, false, true}), 6, TEXT("gap kept -> 6")},
		{Make({true, true, true, true, true, true}), 9, TEXT("6 -> 9")},
		{Make({true, true, true, true, true, true, true}), 12, TEXT("7 -> 12")},
	};
	for (FCase& C : Cases)
	{
		FTravelerGameState::ResizeItemList(C.List);
		TestEqual(C.Name, C.List.Num(), C.Expected);
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerStackTest, "Traveler.Phase1.State.StackableItems", Flags)
bool FTravelerStackTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = Database(*this);
	if (!Db)
	{
		return false;
	}
	// A normal (itemtype != 1) item with stacknum > 1, not a costume.
	FString Id;
	for (const FString& Candidate : Db->GetRecordIds(TEXT("item")))
	{
		const FTravelerValue* R = Db->GetRecord(TEXT("item"), Candidate);
		const FTravelerValue* Stack = R->Find(TEXT("stacknum"));
		const FTravelerValue* Type = R->Find(TEXT("itemtype"));
		const FTravelerValue* Costume = R->Find(TEXT("rt_costume"));
		const bool bCostume = Costume && Costume->IsTruthy();
		if (Stack && Stack->IsInt() && Stack->AsInt() > 1 && !(Type && Type->IsNumber() && Type->AsNumber() == 1.0) && !bCostume)
		{
			Id = Candidate;
			break;
		}
	}
	if (!TestFalse(TEXT("data has a stackable item"), Id.IsEmpty()))
	{
		return false;
	}
	const int64 Cap = Db->GetRecord(TEXT("item"), Id)->Find(TEXT("stacknum"))->AsInt();

	FTravelerGameState State;
	State.NewGame(*Db, 1234);
	TestEqual(TEXT("goes to items"), static_cast<int32>(State.ItemListOf(Id)), static_cast<int32>(ETravelerItemList::Items));

	TSharedPtr<FTravelerItem> First = State.AddItemId(Id, 2);
	TestEqual(TEXT("count 2"), State.CountItems(Id), static_cast<int64>(2));
	TestEqual(TEXT("one stack"), NonNull(State.GetList(ETravelerItemList::Items)), 1);
	TestEqual(TEXT("list resized: 1 item -> 6 slots"), State.GetList(ETravelerItemList::Items).Num(), 6);
	TSharedPtr<FTravelerItem> Merged = State.AddItemId(Id, Cap);
	TestTrue(TEXT("merges into the existing stack"), Merged == First);
	TestEqual(TEXT("merge caps at stacknum"), State.CountItems(Id), Cap);
	TestEqual(TEXT("still one stack"), NonNull(State.GetList(ETravelerItemList::Items)), 1);

	TestTrue(TEXT("reduce 1"), State.ReduceItemId(Id, 1));
	TestEqual(TEXT("count after reduce"), State.CountItems(Id), Cap - 1);
	TestFalse(TEXT("can't reduce more than owned"), State.ReduceItemId(Id, Cap));
	TestFalse(TEXT("can't reduce 0"), State.ReduceItemId(Id, 0));
	TestTrue(TEXT("reduce the rest"), State.ReduceItemId(Id, Cap - 1));
	TestEqual(TEXT("empty stack removed"), NonNull(State.GetList(ETravelerItemList::Items)), 0);
	TestEqual(TEXT("reduce doesn't resize"), State.GetList(ETravelerItemList::Items).Num(), 6);

	// A new stack larger than stacknum is not capped (only merging caps).
	FTravelerGameState Fresh;
	Fresh.NewGame(*Db);
	Fresh.AddItemId(Id, Cap + 5);
	TestEqual(TEXT("a new stack keeps its full count"), Fresh.CountItems(Id), Cap + 5);
	TestNull(TEXT("n <= 0 adds nothing"), Fresh.AddItemId(Id, 0).Get());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerEquipmentTest, "Traveler.Phase1.State.WeaponsAndEquippedCounts", Flags)
bool FTravelerEquipmentTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = Database(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db, 99);

	// A weapon without stacknum: each copy is its own object.
	const FString Weapon = FindRecord(*Db, TEXT("weapon"), TEXT("stacknum"), [](const FTravelerValue* V) { return !V || !V->IsTruthy(); });
	if (!TestFalse(TEXT("data has a non-stacking weapon"), Weapon.IsEmpty()))
	{
		return false;
	}
	const int64 Before = State.CountItems(Weapon, false);
	State.AddItemId(Weapon, 3);
	TestEqual(TEXT("3 more weapons"), State.CountItems(Weapon, false), Before + 3);
	const FTravelerItemList& Weapons = State.GetList(ETravelerItemList::Weapons);
	TSet<FTravelerItem*> Distinct;
	for (const TSharedPtr<FTravelerItem>& W : Weapons)
	{
		if (W)
		{
			Distinct.Add(W.Get());
			TestTrue(TEXT("seed is non-negative"), W->Seed >= 0);
		}
	}
	TestEqual(TEXT("separate objects"), Distinct.Num(), NonNull(Weapons));
	TestTrue(TEXT("reduce 2"), State.ReduceItemId(Weapon, 2));
	TestEqual(TEXT("count after reduce"), State.CountItems(Weapon, false), Before + 1);

	// Equipped items count only when asked (countItems(id, counteq)).
	const TSharedPtr<FTravelerPlayer>& Lead = State.GetMembers()[0];
	if (TestNotNull(TEXT("a starting member"), Lead.Get()))
	{
		for (const TSharedPtr<FTravelerItem>& E : Lead->Equips)
		{
			if (E)
			{
				const int64 Bag = State.CountItems(E->DataId, false);
				TestEqual(*FString::Printf(TEXT("%s counted when equipped"), *E->DataId), State.CountItems(E->DataId, true), Bag + 1);
				TestFalse(TEXT("can't reduce an item that is only equipped"), Bag == 0 && State.ReduceItemId(E->DataId, 1));
			}
		}
	}

	// Swap: put a new weapon object where an owned one was.
	TSharedPtr<FTravelerItem> Owned;
	for (const TSharedPtr<FTravelerItem>& W : State.GetList(ETravelerItemList::Weapons))
	{
		if (W)
		{
			Owned = W;
			break;
		}
	}
	TSharedPtr<FTravelerItem> Replacement = MakeShared<FTravelerItem>();
	Replacement->DataId = Weapon;
	TestTrue(TEXT("swap"), State.SwapItem(Owned, Replacement));
	TestTrue(TEXT("old item gone"), !State.GetList(ETravelerItemList::Weapons).Contains(Owned));
	TestTrue(TEXT("new item in"), State.GetList(ETravelerItemList::Weapons).Contains(Replacement));
	TestTrue(TEXT("reduce an exact object"), State.ReduceItem(Replacement.ToSharedRef()));
	TestFalse(TEXT("reduce an object that isn't owned"), State.ReduceItem(MakeShared<FTravelerItem>()));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSpecialItemsTest, "Traveler.Phase1.State.KeyItemsPointsAndCostumes", Flags)
bool FTravelerSpecialItemsTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = Database(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);

	const FString KeyItem = FindRecord(*Db, TEXT("item"), TEXT("itemtype"), [](const FTravelerValue* V) { return V && V->IsNumber() && V->AsNumber() == 1.0; });
	if (TestFalse(TEXT("data has a key item"), KeyItem.IsEmpty()))
	{
		TestEqual(TEXT("key item list"), static_cast<int32>(State.ItemListOf(KeyItem)), static_cast<int32>(ETravelerItemList::KeyItems));
		State.AddItemId(KeyItem);
		TestEqual(TEXT("key item owned"), State.CountItems(KeyItem), static_cast<int64>(1));
		TestEqual(TEXT("not in the normal bag"), NonNull(State.GetList(ETravelerItemList::Items)), 0);
	}

	// Points: N000 is money (clamped); N001/N002 do nothing.
	const int64 Money = State.GetMoney();
	TestNull(TEXT("points return null"), State.AddItemId(TEXT("N000"), 250).Get());
	TestEqual(TEXT("N000 adds money"), State.GetMoney(), Money + 250);
	State.AddItemId(TEXT("N000"), 200000000);
	TestEqual(TEXT("N000 clamps"), State.GetMoney(), static_cast<int64>(99999999));
	State.AddItemId(TEXT("N001"), 50);
	TestEqual(TEXT("N001 doesn't touch money"), State.GetMoney(), static_cast<int64>(99999999));

	// Costumes (armour with rt_costume / rt_costume_head in version 175) can't be reduced even when owned.
	int32 CostumesChecked = 0;
	for (const TCHAR* Field : {TEXT("rt_costume"), TEXT("rt_costume_head")})
	{
		const FString Costume = FindRecord(*Db, TEXT("armor"), Field, [](const FTravelerValue* V) { return V && V->IsTruthy(); });
		if (Costume.IsEmpty())
		{
			continue;
		}
		const TSharedPtr<FTravelerItem> Added = State.AddItemId(Costume, 1);
		TestTrue(*FString::Printf(TEXT("%s owned"), *Costume), State.CountItems(Costume, false) >= 1);
		TestFalse(*FString::Printf(TEXT("%s (%s) can't be reduced by id"), *Costume, Field), State.ReduceItemId(Costume, 1));
		++CostumesChecked;
	}
	TestTrue(TEXT("the costume rule was exercised on real data"), CostumesChecked > 0);

	// setLV clamps to 1..(MAXLV || 1). No record in version 175 has MAXLV > 1, so every level request lands on 1.
	const FString Plain = FindRecord(*Db, TEXT("weapon"), TEXT("MAXLV"), [](const FTravelerValue* V) { return !V || !V->IsTruthy(); });
	if (TestFalse(TEXT("data has a weapon without MAXLV"), Plain.IsEmpty()))
	{
		TSharedPtr<FTravelerItem> W = State.AddItemId(Plain, 1, 5);
		TestEqual(TEXT("no MAXLV means LV 1"), W->LV, static_cast<int64>(1));
	}
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
