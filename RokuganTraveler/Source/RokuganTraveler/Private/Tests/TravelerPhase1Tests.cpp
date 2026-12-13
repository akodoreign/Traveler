// Phase 1 tests: the JSON reader, the game database and the game state / variable system.
// Run headless: UnrealEditor-Cmd RokuganTraveler.uproject -ExecCmds="Automation RunTests Traveler;Quit" -unattended -nullrhi

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/TravelerValue.h"
#include "Data/TravelerDatabase.h"
#include "Misc/Paths.h"
#include "State/TravelerGameState.h"

namespace TravelerTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	/** Load the synced database once per test run (map.json is 37 MB). */
	const FTravelerDatabase* SharedDatabase(FAutomationTestBase& Test)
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

	struct FKindCounts
	{
		int64 Counts[7] = {};

		void Add(const FTravelerValue& V)
		{
			Counts[static_cast<int32>(V.GetKind())] += 1;
			if (V.IsArray())
			{
				for (const FTravelerValue& Item : V.AsArray())
				{
					Add(Item);
				}
			}
			else if (V.IsTable())
			{
				for (const TPair<FString, FTravelerValue>& Pair : V.AsTable())
				{
					Add(Pair.Value);
				}
			}
		}
	};

	bool ParseOk(FAutomationTestBase& Test, const TCHAR* Json, FTravelerValue& Out)
	{
		FString Error;
		const bool bOk = FTravelerJson::Parse(Json, Out, Error);
		if (!bOk)
		{
			Test.AddError(FString::Printf(TEXT("parse of %s failed: %s"), Json, *Error));
		}
		return bOk;
	}

	void ExpectParseFails(FAutomationTestBase& Test, const TCHAR* Json)
	{
		FTravelerValue Out;
		FString Error;
		if (FTravelerJson::Parse(Json, Out, Error))
		{
			Test.AddError(FString::Printf(TEXT("expected %s to be rejected"), Json));
		}
	}
}

using namespace TravelerTests;

// ---------------------------------------------------------------------------------------------- JSON reader

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerJsonNumbersTest, "Traveler.Phase1.Json.IntegersAndFloatsStayDistinct", Flags)
bool FTravelerJsonNumbersTest::RunTest(const FString& Parameters)
{
	FTravelerValue V;
	if (ParseOk(*this, TEXT("[3, 3.0, -0, 1e2, 2E-1, 9223372036854775807, -9223372036854775808, 0.5]"), V))
	{
		const FTravelerValue::FArray& A = V.AsArray();
		TestTrue(TEXT("3 is an int"), A[0].IsInt() && A[0].AsInt() == 3);
		TestTrue(TEXT("3.0 is a float"), A[1].IsFloat() && A[1].AsFloat() == 3.0);
		TestTrue(TEXT("-0 is an int"), A[2].IsInt() && A[2].AsInt() == 0);
		TestTrue(TEXT("1e2 is a float (exponent)"), A[3].IsFloat() && A[3].AsFloat() == 100.0);
		TestTrue(TEXT("2E-1 is a float"), A[4].IsFloat() && FMath::IsNearlyEqual(A[4].AsFloat(), 0.2));
		TestTrue(TEXT("int64 max"), A[5].IsInt() && A[5].AsInt() == MAX_int64);
		TestTrue(TEXT("int64 min"), A[6].IsInt() && A[6].AsInt() == MIN_int64);
		TestTrue(TEXT("0.5"), A[7].IsFloat() && A[7].AsFloat() == 0.5);
	}
	ExpectParseFails(*this, TEXT("9223372036854775808"));
	ExpectParseFails(*this, TEXT("-9223372036854775809"));
	ExpectParseFails(*this, TEXT("01"));
	ExpectParseFails(*this, TEXT("1."));
	ExpectParseFails(*this, TEXT(".5"));
	ExpectParseFails(*this, TEXT("1e"));
	ExpectParseFails(*this, TEXT("NaN"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerJsonStructureTest, "Traveler.Phase1.Json.StringsTablesAndErrors", Flags)
bool FTravelerJsonStructureTest::RunTest(const FString& Parameters)
{
	FTravelerValue V;
	if (ParseOk(*this, TEXT("{\"b\": 1, \"a\": [true, false, null], \"b\": 2, \"s\": \"x\\\"y\\\\z\\n\\u00e9\\ud83d\\ude00\"}"), V))
	{
		TArray<FString> Keys;
		V.AsTable().GetKeys(Keys);
		TestEqual(TEXT("repeated key kept once"), Keys.Num(), 3);
		TestEqual(TEXT("repeated key keeps its first position"), Keys[0], FString(TEXT("b")));
		TestTrue(TEXT("repeated key takes the last value"), V.Find(TEXT("b"))->AsInt() == 2);
		const FTravelerValue::FArray& A = V.Find(TEXT("a"))->AsArray();
		TestTrue(TEXT("true/false/null"), A[0].AsBool() && !A[1].AsBool() && A[2].IsNull());
		const FString Expected = FString(TEXT("x\"y\\z\n")) + TCHAR(0x00E9) + TCHAR(0xD83D) + TCHAR(0xDE00);
		TestEqual(TEXT("escapes"), V.Find(TEXT("s"))->AsString(), Expected);
	}
	if (ParseOk(*this, TEXT(" { } "), V))
	{
		TestTrue(TEXT("empty object"), V.IsTable() && V.AsTable().Num() == 0);
	}
	ExpectParseFails(*this, TEXT("{\"a\": 1,}"));
	ExpectParseFails(*this, TEXT("[1, 2"));
	ExpectParseFails(*this, TEXT("{\"a\" 1}"));
	ExpectParseFails(*this, TEXT("\"tab\there\""));
	ExpectParseFails(*this, TEXT("\"\\x\""));
	ExpectParseFails(*this, TEXT("[] []"));
	ExpectParseFails(*this, TEXT("{'a': 1}"));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerTruthinessTest, "Traveler.Phase1.Value.SquirrelTruthiness", Flags)
bool FTravelerTruthinessTest::RunTest(const FString& Parameters)
{
	TestFalse(TEXT("null"), FTravelerValue().IsTruthy());
	TestFalse(TEXT("false"), FTravelerValue::MakeBool(false).IsTruthy());
	TestFalse(TEXT("0"), FTravelerValue::MakeInt(0).IsTruthy());
	TestFalse(TEXT("0.0"), FTravelerValue::MakeFloat(0.0).IsTruthy());
	TestTrue(TEXT("empty string is true in Squirrel"), FTravelerValue::MakeString(TEXT("")).IsTruthy());
	TestTrue(TEXT("empty array"), FTravelerValue::MakeArray().IsTruthy());
	TestTrue(TEXT("empty table"), FTravelerValue::MakeTable().IsTruthy());
	TestTrue(TEXT("-1"), FTravelerValue::MakeInt(-1).IsTruthy());
	TestTrue(TEXT("0.1"), FTravelerValue::MakeFloat(0.1).IsTruthy());

	const FTravelerValue Arr = FTravelerValue::MakeArray();
	const FTravelerValue Copy = Arr;
	Copy.AsArray().Add(FTravelerValue::MakeInt(1));
	TestEqual(TEXT("arrays are shared by reference"), Arr.AsArray().Num(), 1);
	TestTrue(TEXT("same array is identical"), Arr.IdenticalTo(Copy));
	TestFalse(TEXT("different arrays are not"), Arr.IdenticalTo(FTravelerValue::MakeArray()));
	TestFalse(TEXT("1 and 1.0 differ in kind"), FTravelerValue::MakeInt(1).IdenticalTo(FTravelerValue::MakeFloat(1.0)));
	return true;
}

// ---------------------------------------------------------------------------------------------- database

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDatabaseMatchesPythonTest, "Traveler.Phase1.Database.MatchesPythonParse", Flags)
bool FTravelerDatabaseMatchesPythonTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = SharedDatabase(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerValue Stamp;
	FString Error;
	if (!FTravelerJson::ParseFile(FPaths::Combine(FTravelerDatabase::DefaultDataDir(), TEXT("_sync.json")), Stamp, Error))
	{
		AddError(Error);
		return false;
	}
	const FTravelerValue* Stats = Stamp.Find(TEXT("stats"));
	if (!TestNotNull(TEXT("_sync.json has stats (re-run tools/sync_gamedata.py)"), Stats))
	{
		return false;
	}
	TestEqual(TEXT("every synced file was loaded"), Db->GetTableNames().Num(), Stats->AsTable().Num());

	static const TCHAR* const KindKeys[7] = {TEXT("null"), TEXT("bool"), TEXT("int"), TEXT("float"), TEXT("string"), TEXT("array"), TEXT("table")};
	for (const TPair<FString, FTravelerValue>& File : Stats->AsTable())
	{
		const FString Table = FPaths::GetBaseFilename(File.Key);
		const FTravelerValue* Whole = Db->GetTable(Table);
		if (!TestNotNull(*FString::Printf(TEXT("%s loaded"), *Table), Whole))
		{
			continue;
		}
		TestEqual(*FString::Printf(TEXT("%s record count"), *Table), static_cast<int64>(Db->GetRecordCount(Table)), File.Value.Find(TEXT("records"))->AsInt());

		FKindCounts Mine;
		Mine.Add(*Whole);
		const FTravelerValue* Kinds = File.Value.Find(TEXT("kinds"));
		for (int32 K = 0; K < 7; ++K)
		{
			TestEqual(*FString::Printf(TEXT("%s: %s values"), *Table, KindKeys[K]), Mine.Counts[K], Kinds->Find(KindKeys[K])->AsInt());
		}
	}

	// map.json: total events, counted the same way as the Python side.
	if (const FTravelerValue* Expected = Stats->Find(TEXT("map.json"))->Find(TEXT("events")))
	{
		int64 Events = 0;
		for (const FString& MapId : Db->GetRecordIds(TEXT("map")))
		{
			if (const FTravelerValue* Ev = Db->GetRecord(TEXT("map"), MapId)->Find(TEXT("event")))
			{
				Events += Ev->AsTable().Num();
			}
		}
		TestEqual(TEXT("map.json event count"), Events, Expected->AsInt());
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDatabaseLookupTest, "Traveler.Phase1.Database.Lookups", Flags)
bool FTravelerDatabaseLookupTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = SharedDatabase(*this);
	if (!Db)
	{
		return false;
	}
	TestNull(TEXT("_meta is not a record"), Db->GetRecord(TEXT("gvar"), TEXT("_meta")));
	TestFalse(TEXT("_meta is not listed"), Db->GetRecordIds(TEXT("gvar")).Contains(TEXT("_meta")));
	TestNotNull(TEXT("_meta is still in the raw table"), Db->GetTable(TEXT("gvar"))->Find(TEXT("_meta")));
	TestNull(TEXT("missing table"), Db->GetRecord(TEXT("nosuchtable"), TEXT("X")));
	TestEqual(TEXT("missing table count"), Db->GetRecordCount(TEXT("nosuchtable")), -1);
	TestTrue(TEXT("rt_spells is an array table"), Db->GetTable(TEXT("rt_spells"))->IsArray());
	return true;
}

// ---------------------------------------------------------------------------------------------- game state

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerNewGameTest, "Traveler.Phase1.State.NewGame", Flags)
bool FTravelerNewGameTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = SharedDatabase(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);

	const FTravelerValue* Setting = Db->GetTable(TEXT("setting"));
	const int64 MaxMembers = Setting->Find(TEXT("maxmembers"))->AsInt();
	const FTravelerValue::FArray& IniMembers = Setting->Find(TEXT("inimembers"))->AsArray();

	TestEqual(TEXT("party slots = maxmembers"), static_cast<int64>(State.GetMembers().Num()), MaxMembers);
	for (int32 I = 0; I < State.GetMembers().Num(); ++I)
	{
		const FString Expected = IniMembers.IsValidIndex(I) ? IniMembers[I].AsString() : FString();
		const TSharedPtr<FTravelerPlayer>& Member = State.GetMembers()[I];
		TestEqual(*FString::Printf(TEXT("slot %d"), I), Member ? Member->DataId : FString(), Expected);
		if (!Expected.IsEmpty())
		{
			TestEqual(TEXT("starting member is discovered once"), State.GetDiscoverMap().Get(Expected, TEXT("num")), static_cast<int64>(1));
			TestTrue(TEXT("member is the playermap object"), Member == State.GetPlayer(Expected));
		}
	}
	TestEqual(TEXT("money = inimoney"), State.GetMoney(), Setting->Find(TEXT("inimoney"))->AsInt());
	TestEqual(TEXT("map = inimap.mapid"), State.GetMapId(), Setting->Find(TEXT("inimap"))->Find(TEXT("mapid"))->AsString());
	TestEqual(TEXT("playermap has every player"), State.GetPlayerCount(), Db->GetRecordCount(TEXT("player")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerGlobalVarsTest, "Traveler.Phase1.State.GlobalVariables", Flags)
bool FTravelerGlobalVarsTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = SharedDatabase(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);

	// Every gvar reads back as its default, converted by its type.
	int32 Checked = 0;
	for (const FString& Id : Db->GetRecordIds(TEXT("gvar")))
	{
		const FTravelerValue* Def = Db->GetRecord(TEXT("gvar"), Id);
		const int64 Type = Def->Find(TEXT("type"))->AsInt();
		const FTravelerValue& Default = *Def->Find(TEXT("defval"));
		FTravelerValue Got;
		if (!TestEqual(*FString::Printf(TEXT("%s readable"), *Id), static_cast<int32>(State.GetVar(Id, Got)), static_cast<int32>(ETravelerVarResult::Ok)))
		{
			continue;
		}
		if (Type == 1)
		{
			TestTrue(*FString::Printf(TEXT("%s bool default"), *Id), Got.IsBool() && Got.AsBool() == Default.IsTruthy());
		}
		else if (Type == 2)
		{
			TestTrue(*FString::Printf(TEXT("%s int default"), *Id), Got.IsInt() && Got.AsInt() == Default.AsInt());
		}
		else
		{
			TestTrue(*FString::Printf(TEXT("%s any default"), *Id), Got.IdenticalTo(Default) || (Got.IsNull() && Default.IsNull()));
		}
		++Checked;
	}
	TestEqual(TEXT("all gvars checked"), Checked, Db->GetRecordCount(TEXT("gvar")));

	// Conversions on write, by declared type (G817 is bool, G2183 int, G1650 any in version 175's data).
	auto FindVarOfType = [Db](int64 Type)
	{
		for (const FString& Id : Db->GetRecordIds(TEXT("gvar")))
		{
			if (Db->GetRecord(TEXT("gvar"), Id)->Find(TEXT("type"))->AsInt() == Type)
			{
				return Id;
			}
		}
		return FString();
	};
	const FString BoolVar = FindVarOfType(1), IntVar = FindVarOfType(2), AnyVar = FindVarOfType(6);
	TestFalse(TEXT("data has a bool gvar"), BoolVar.IsEmpty());
	TestFalse(TEXT("data has an int gvar"), IntVar.IsEmpty());
	TestFalse(TEXT("data has an any gvar"), AnyVar.IsEmpty());

	FTravelerValue Got;
	State.SetVar(BoolVar, FTravelerValue::MakeInt(5));
	State.GetVar(BoolVar, Got);
	TestTrue(TEXT("bool var stores !!5 = true"), Got.IsBool() && Got.AsBool());
	State.SetVar(BoolVar, FTravelerValue::MakeString(TEXT("")));
	State.GetVar(BoolVar, Got);
	TestTrue(TEXT("bool var stores !!\"\" = true"), Got.IsBool() && Got.AsBool());
	State.SetVar(BoolVar, FTravelerValue());
	State.GetVar(BoolVar, Got);
	TestTrue(TEXT("bool var stores !!null = false"), Got.IsBool() && !Got.AsBool());

	State.SetVar(IntVar, FTravelerValue::MakeFloat(3.9));
	State.GetVar(IntVar, Got);
	TestTrue(TEXT("int(3.9) = 3"), Got.IsInt() && Got.AsInt() == 3);
	State.SetVar(IntVar, FTravelerValue::MakeFloat(-3.9));
	State.GetVar(IntVar, Got);
	TestTrue(TEXT("int(-3.9) = -3 (truncation)"), Got.IsInt() && Got.AsInt() == -3);
	State.SetVar(IntVar, FTravelerValue::MakeBool(true));
	State.GetVar(IntVar, Got);
	TestTrue(TEXT("int(true) = 1"), Got.IsInt() && Got.AsInt() == 1);
	TestEqual(TEXT("int var rejects an unverified conversion"), static_cast<int32>(State.SetVar(IntVar, FTravelerValue::MakeString(TEXT("7")))), static_cast<int32>(ETravelerVarResult::BadValue));

	const FTravelerValue Table = FTravelerValue::MakeTable();
	State.SetVar(AnyVar, Table);
	State.GetVar(AnyVar, Got);
	TestTrue(TEXT("any var stores the table itself"), Got.IdenticalTo(Table));

	TestEqual(TEXT("unknown G id is undefined"), static_cast<int32>(State.GetVar(TEXT("G99999"), Got)), static_cast<int32>(ETravelerVarResult::Undefined));
	TestEqual(TEXT("unknown G id write is undefined"), static_cast<int32>(State.SetVar(TEXT("G99999"), Got)), static_cast<int32>(ETravelerVarResult::Undefined));

	// A fresh game forgets everything.
	State.NewGame(*Db);
	State.GetVar(IntVar, Got);
	TestTrue(TEXT("new game resets variables"), Got.IsInt() && Got.AsInt() == Db->GetRecord(TEXT("gvar"), IntVar)->Find(TEXT("defval"))->AsInt());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSystemVarsTest, "Traveler.Phase1.State.SystemAndQueryVariables", Flags)
bool FTravelerSystemVarsTest::RunTest(const FString& Parameters)
{
	const FTravelerDatabase* Db = SharedDatabase(*this);
	if (!Db)
	{
		return false;
	}
	FTravelerGameState State;
	State.NewGame(*Db);
	const int64 StartMoney = State.GetMoney();
	FTravelerValue Got;

	TestEqual(TEXT("MONEY reads"), static_cast<int32>(State.GetVar(TEXT("MONEY"), Got)), static_cast<int32>(ETravelerVarResult::Ok));
	TestEqual(TEXT("MONEY value"), Got.AsInt(), StartMoney);
	State.SetVar(TEXT("MONEY"), FTravelerValue::MakeInt(0));
	TestEqual(TEXT("MONEY = 0 is ignored, as in the original"), State.GetMoney(), StartMoney);
	State.SetVar(TEXT("MONEY"), FTravelerValue::MakeInt(123456789));
	TestEqual(TEXT("MONEY clamps high"), State.GetMoney(), static_cast<int64>(99999999));
	State.SetVar(TEXT("MONEY"), FTravelerValue::MakeInt(-5));
	TestEqual(TEXT("MONEY clamps low"), State.GetMoney(), static_cast<int64>(0));
	State.SetVar(TEXT("MONEY"), FTravelerValue::MakeFloat(10.7));
	TestEqual(TEXT("MONEY truncates"), State.GetMoney(), static_cast<int64>(10));

	State.GetVar(TEXT("MAPID"), Got);
	TestEqual(TEXT("MAPID"), Got.AsString(), State.GetMapId());
	State.SetVar(TEXT("MAPID"), FTravelerValue::MakeString(TEXT("M999")));
	State.GetVar(TEXT("MAPID"), Got);
	TestEqual(TEXT("MAPID ignores writes"), Got.AsString(), State.GetMapId());

	State.GetVar(TEXT("REMAPID"), Got);
	TestTrue(TEXT("REMAPID defaults to int 1"), Got.IsInt() && Got.AsInt() == 1);
	State.GetVar(TEXT("DTIMER"), Got);
	TestTrue(TEXT("DTIMER defaults to -1"), Got.IsInt() && Got.AsInt() == -1);
	State.GetVar(TEXT("ENCOUNTER"), Got);
	TestTrue(TEXT("ENCOUNTER defaults to float 0.0"), Got.IsFloat() && Got.AsFloat() == 0.0);
	State.GetVar(TEXT("RESULT"), Got);
	TestTrue(TEXT("RESULT defaults to int 0"), Got.IsInt() && Got.AsInt() == 0);
	State.GetVar(TEXT("SHOWTIMER"), Got);
	TestTrue(TEXT("SHOWTIMER defaults to null"), Got.IsNull());
	State.SetVar(TEXT("ENCOUNTER"), FTravelerValue::MakeInt(2));
	State.GetVar(TEXT("ENCOUNTER"), Got);
	TestTrue(TEXT("ENCOUNTER stores float(2)"), Got.IsFloat() && Got.AsFloat() == 2.0);
	TestEqual(TEXT("CURPORTAL is writable"), static_cast<int32>(State.SetVar(TEXT("CURPORTAL"), FTravelerValue::MakeString(TEXT("x")))), static_cast<int32>(ETravelerVarResult::Ok));
	State.GetVar(TEXT("CURPORTAL"), Got);
	TestEqual(TEXT("CURPORTAL value"), Got.AsString(), FString(TEXT("x")));

	TestEqual(TEXT("AVELV not ported yet"), static_cast<int32>(State.GetVar(TEXT("AVELV"), Got)), static_cast<int32>(ETravelerVarResult::NotPorted));
	TestEqual(TEXT("buttons not ported yet"), static_cast<int32>(State.GetVar(TEXT("BTN_A"), Got)), static_cast<int32>(ETravelerVarResult::NotPorted));

	// Query variables.
	const FString EnemyId = Db->GetRecordIds(TEXT("enemy"))[0];
	const FString ItemId = Db->GetRecordIds(TEXT("item"))[0];
	TestEqual(TEXT("NUM_E reads"), static_cast<int32>(State.GetVar(TEXT("NUM_") + EnemyId, Got)), static_cast<int32>(ETravelerVarResult::Ok));
	TestTrue(TEXT("no defeats yet"), Got.IsInt() && Got.AsInt() == 0);
	State.CountUp(EnemyId, TEXT("defeat"));
	State.CountUp(EnemyId, TEXT("defeat"));
	State.GetVar(TEXT("NUM_") + EnemyId, Got);
	TestTrue(TEXT("two defeats"), Got.AsInt() == 2);
	TestEqual(TEXT("NUM_E unknown enemy"), static_cast<int32>(State.GetVar(TEXT("NUM_E99999"), Got)), static_cast<int32>(ETravelerVarResult::Undefined));
	TestEqual(TEXT("NUM_I reads"), static_cast<int32>(State.GetVar(TEXT("NUM_") + ItemId, Got)), static_cast<int32>(ETravelerVarResult::Ok));
	TestTrue(TEXT("NUM_I counts owned items"), Got.IsInt() && Got.AsInt() == State.CountItems(ItemId, true));
	TestEqual(TEXT("NUM_I unknown item"), static_cast<int32>(State.GetVar(TEXT("NUM_I99999"), Got)), static_cast<int32>(ETravelerVarResult::Undefined));
	TestEqual(TEXT("NUM_ write is accepted and ignored"), static_cast<int32>(State.SetVar(TEXT("NUM_") + EnemyId, FTravelerValue::MakeInt(50))), static_cast<int32>(ETravelerVarResult::Ok));
	State.GetVar(TEXT("NUM_") + EnemyId, Got);
	TestTrue(TEXT("NUM_ write changed nothing"), Got.AsInt() == 2);
	TestEqual(TEXT("unknown key"), static_cast<int32>(State.GetVar(TEXT("NOPE"), Got)), static_cast<int32>(ETravelerVarResult::Undefined));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
