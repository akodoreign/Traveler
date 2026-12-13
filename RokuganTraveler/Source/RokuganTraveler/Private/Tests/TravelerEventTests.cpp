// Phase 2 tests: the event interpreter (port of RPGEventRunner / RPGEventCompiler, src/rpg/RPGEvent.sk).
// Behaviour checks use a small synthetic database so each expected value is worked out by hand from the original
// code; the data check walks the real game data.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Core/TravelerSquirrelOps.h"
#include "Data/TravelerDatabase.h"
#include "Events/TravelerEventRunner.h"
#include "State/TravelerGameState.h"

namespace TravelerEventTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	FTravelerValue Json(FAutomationTestBase& Test, const FString& Text)
	{
		FTravelerValue V;
		FString Error;
		if (!FTravelerJson::Parse(Text, V, Error))
		{
			Test.AddError(FString::Printf(TEXT("bad test JSON: %s"), *Error));
		}
		return V;
	}

	/** A minimal database: 2 players, 3 party slots, a few variables, items and macros. */
	void MakeDatabase(FAutomationTestBase& Test, FTravelerDatabase& Db)
	{
		Db.SetTable(TEXT("setting"), Json(Test, TEXT(R"({"maxmembers": 3, "inimembers": ["P001"], "inimoney": 100, "inimap": {"mapid": "M001", "pos": [0, 0, 0, 0]}})")));
		Db.SetTable(TEXT("type"), Json(Test, TEXT(R"({"eqslot": [{}, {}], "jobslot": [{}]})")));
		Db.SetTable(TEXT("player"), Json(Test, TEXT(R"({"_meta": {}, "P001": {"name": "One", "jobs": ["J000"], "equips": ["W001"], "eqlockbits": 0, "formation": 0},
			"P002": {"name": "Two", "jobs": ["J000"], "equips": [null], "eqlockbits": 0, "formation": 0}})")));
		Db.SetTable(TEXT("gvar"), Json(Test, TEXT(R"({"_meta": {"caps": 10}, "G001": {"type": 1, "defval": false, "name": "flag"},
			"G002": {"type": 2, "defval": 0, "name": "count"}, "G003": {"type": 6, "defval": null, "name": "any"}})")));
		Db.SetTable(TEXT("item"), Json(Test, TEXT(R"({"I001": {"name": "Herb", "stacknum": 99, "itemtype": 0}, "I002": {"name": "Key", "itemtype": 1}})")));
		Db.SetTable(TEXT("weapon"), Json(Test, TEXT(R"({"W001": {"name": "Sword"}})")));
		Db.SetTable(TEXT("enemy"), Json(Test, TEXT(R"({"E001": {"name": "Bandit"}})")));
		Db.SetTable(TEXT("macro"), Json(Test, TEXT(R"({
			"X001": {"name": "returns W+1, counts calls in A", "cmdblock": [
				{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": true},
				{"cmd": "cmd_compute", "lvar": "G002", "op": "+=", "rvar": 1},
				{"cmd": "cmd_compute", "lvar": "W", "op": "+=", "rvar": 1},
				{"cmd": "cmd_ret"},
				{"cmd": "cmd_compute", "lvar": "G002", "op": "=", "rvar": 999}]},
			"X002": {"name": "no block"}})")));
	}

	/** Records host commands; completes them at once unless told to suspend; answers choices from a queue. */
	struct FTestHost : public ITravelerEventHost
	{
		TArray<FString> Commands;
		TArray<FTravelerValue> Payloads;
		bool bSuspendHostCommands = false;
		TArray<TOptional<FTravelerValue>> ChoiceAnswers;
		int32 PartyChanges = 0;

		virtual bool HandleCommand(FTravelerEventRunner& Runner, const FString& CmdName, const FTravelerValue& Cmd) override
		{
			Commands.Add(CmdName);
			Payloads.Add(Cmd);
			return !bSuspendHostCommands;
		}
		virtual TOptional<FTravelerValue> ShowChoices(FTravelerEventRunner& Runner, const FTravelerValue& Cmd) override
		{
			Commands.Add(TEXT("cmd_choices"));
			return ChoiceAnswers.Num() > 0 ? ChoiceAnswers.Pop(EAllowShrinking::No) : TOptional<FTravelerValue>();
		}
		virtual void OnPartyChanged(FTravelerEventRunner& Runner) override { ++PartyChanges; }
	};

	struct FFixture
	{
		FTravelerDatabase Db;
		FTravelerGameState State;
		FTestHost Host;
		FTravelerValue::FTable EventVars;
		TUniquePtr<FTravelerEventRunner> Runner;

		FFixture(FAutomationTestBase& Test)
		{
			MakeDatabase(Test, Db);
			State.NewGame(Db, 7);
			for (const TCHAR* K : {TEXT("A"), TEXT("B"), TEXT("C"), TEXT("D")})
			{
				EventVars.Add(K, FTravelerValue::MakeBool(false));
			}
			Runner = MakeUnique<FTravelerEventRunner>(Db, State, Host);
		}

		/** Start a block and run it to the end, ticking waits; fails the test on a pause it can't finish. */
		ETravelerRunStatus Run(FAutomationTestBase& Test, const FString& BlockJson)
		{
			Runner->Start(Json(Test, BlockJson), EventVars, TEXT("#1#"), TEXT("M001"));
			for (int32 Guard = 0; Guard < 10000; ++Guard)
			{
				const ETravelerRunStatus S = Runner->Step();
				if (S == ETravelerRunStatus::Waiting)
				{
					Runner->Tick(1000.0);
					continue;
				}
				return S;
			}
			Test.AddError(TEXT("event did not finish"));
			return Runner->GetStatus();
		}

		FTravelerValue Var(const FString& Key)
		{
			FTravelerValue V;
			State.GetVar(Key, V);
			return V;
		}
	};

	bool IsInt(const FTravelerValue& V, int64 N) { return V.IsInt() && V.AsInt() == N; }
	bool IsBool(const FTravelerValue& V, bool B) { return V.IsBool() && V.AsBool() == B; }
}

using namespace TravelerEventTests;

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerSquirrelOpsTest, "Traveler.Phase2.SquirrelOps", Flags)
bool FTravelerSquirrelOpsTest::RunTest(const FString& Parameters)
{
	using Op = FTravelerSquirrelOps::EArith;
	FTravelerValue R;
	FString E;
	auto I = [](int64 N) { return FTravelerValue::MakeInt(N); };
	auto F = [](double N) { return FTravelerValue::MakeFloat(N); };
	auto S = [](const TCHAR* T) { return FTravelerValue::MakeString(T); };

	TestTrue(TEXT("7/2 = 3 (int)"), FTravelerSquirrelOps::Arith(Op::Div, I(7), I(2), R, E) && IsInt(R, 3));
	TestTrue(TEXT("-7/2 = -3 (toward zero)"), FTravelerSquirrelOps::Arith(Op::Div, I(-7), I(2), R, E) && IsInt(R, -3));
	TestTrue(TEXT("-7%2 = -1"), FTravelerSquirrelOps::Arith(Op::Mod, I(-7), I(2), R, E) && IsInt(R, -1));
	TestTrue(TEXT("7/2.0 = 3.5"), FTravelerSquirrelOps::Arith(Op::Div, I(7), F(2.0), R, E) && R.IsFloat() && R.AsFloat() == 3.5);
	TestFalse(TEXT("1/0 is an error"), FTravelerSquirrelOps::Arith(Op::Div, I(1), I(0), R, E));
	TestFalse(TEXT("1%0 is an error"), FTravelerSquirrelOps::Arith(Op::Mod, I(1), I(0), R, E));
	TestTrue(TEXT("1/0.0 is inf, no error"), FTravelerSquirrelOps::Arith(Op::Div, I(1), F(0.0), R, E) && R.IsFloat());
	TestTrue(TEXT("\"a\"+1"), FTravelerSquirrelOps::Arith(Op::Add, S(TEXT("a")), I(1), R, E) && R.AsString() == TEXT("a1"));
	TestTrue(TEXT("1+\"a\""), FTravelerSquirrelOps::Arith(Op::Add, I(1), S(TEXT("a")), R, E) && R.AsString() == TEXT("1a"));
	TestTrue(TEXT("\"x\"+0.5 uses %g"), FTravelerSquirrelOps::Arith(Op::Add, S(TEXT("x")), F(0.5), R, E) && R.AsString() == TEXT("x0.5"));
	TestTrue(TEXT("%g keeps 6 significant digits"), FTravelerSquirrelOps::Arith(Op::Add, S(TEXT("")), F(1.0 / 3.0), R, E) && R.AsString() == TEXT("0.333333"));
	TestTrue(TEXT("\"v\"+true"), FTravelerSquirrelOps::Arith(Op::Add, S(TEXT("v")), FTravelerValue::MakeBool(true), R, E) && R.AsString() == TEXT("vtrue"));
	TestFalse(TEXT("true+1 is an error"), FTravelerSquirrelOps::Arith(Op::Add, FTravelerValue::MakeBool(true), I(1), R, E));
	TestFalse(TEXT("\"a\"-1 is an error"), FTravelerSquirrelOps::Arith(Op::Sub, S(TEXT("a")), I(1), R, E));
	TestFalse(TEXT("null+1 is an error"), FTravelerSquirrelOps::Arith(Op::Add, FTravelerValue(), I(1), R, E));

	TestTrue(TEXT("1 == 1.0"), FTravelerSquirrelOps::Equals(I(1), F(1.0)));
	TestFalse(TEXT("1 != true"), FTravelerSquirrelOps::Equals(I(1), FTravelerValue::MakeBool(true)));
	TestFalse(TEXT("\"1\" != 1"), FTravelerSquirrelOps::Equals(S(TEXT("1")), I(1)));
	int32 Order = 0;
	TestTrue(TEXT("2 > 1.5"), FTravelerSquirrelOps::Compare(I(2), F(1.5), Order, E) && Order > 0);
	TestTrue(TEXT("\"a\" < \"b\""), FTravelerSquirrelOps::Compare(S(TEXT("a")), S(TEXT("b")), Order, E) && Order < 0);
	TestTrue(TEXT("null < 5"), FTravelerSquirrelOps::Compare(FTravelerValue(), I(5), Order, E) && Order < 0);
	TestFalse(TEXT("\"a\" < 1 is an error"), FTravelerSquirrelOps::Compare(S(TEXT("a")), I(1), Order, E));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerComputeTest, "Traveler.Phase2.Events.ComputeAndScopes", Flags)
bool FTravelerComputeTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	const ETravelerRunStatus S = F.Run(*this, TEXT(R"([
		{"cmd": "cmd_compute", "lvar": "G001", "op": "=", "rvar": 5},
		{"cmd": "cmd_compute", "lvar": "G002", "op": "=", "rvar": 10},
		{"cmd": "cmd_compute", "lvar": "G002", "op": "-=", "rvar": 3},
		{"cmd": "cmd_compute", "lvar": "G002", "op": "+=", "rvar": 0.9},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 4},
		{"cmd": "cmd_compute", "lvar": "A", "op": "+=", "rvar": 2},
		{"cmd": "cmd_compute", "lvar": "X", "op": "=", "rvar": "G002"},
		{"cmd": "cmd_compute", "lvar": "G003", "op": "=", "rvar": ".text"}
	])"));
	TestEqual(TEXT("finished"), static_cast<int32>(S), static_cast<int32>(ETravelerRunStatus::Finished));
	TestTrue(TEXT("bool var stores !!5"), IsBool(F.Var(TEXT("G001")), true));
	// 10 - 3 = 7; 7 + 0.9 = 7.9 (float) stored through int() -> 7
	TestTrue(TEXT("int var: (10-3)+0.9 stored as int 7"), IsInt(F.Var(TEXT("G002")), 7));
	TestTrue(TEXT("event var A = 6"), IsInt(F.EventVars[TEXT("A")], 6));
	TestTrue(TEXT("literal string"), F.Var(TEXT("G003")).IsString() && F.Var(TEXT("G003")).AsString() == TEXT("text"));

	// W starts false: `W += 1` is bool + int, an error in Squirrel.
	AddExpectedError(TEXT("arith op \\+ on between 'bool' and 'integer'"), EAutomationExpectedErrorFlags::Contains, 1);
	AddExpectedError(TEXT("variable G999: undefined"), EAutomationExpectedErrorFlags::Contains, 1);
	FFixture F2(*this);
	TestEqual(TEXT("bool += int fails"), static_cast<int32>(F2.Run(*this, TEXT(R"([{"cmd": "cmd_compute", "lvar": "W", "op": "+=", "rvar": 1}])"))), static_cast<int32>(ETravelerRunStatus::Error));
	// Reading a variable that doesn't exist stops the event.
	FFixture F3(*this);
	TestEqual(TEXT("undefined variable fails"), static_cast<int32>(F3.Run(*this, TEXT(R"([{"cmd": "cmd_compute", "lvar": "W", "op": "=", "rvar": "G999"}])"))), static_cast<int32>(ETravelerRunStatus::Error));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerFlowTest, "Traveler.Phase2.Events.IfLoopJumpRet", Flags)
bool FTravelerFlowTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	// if/else on an int var compared with a bool: both become bools, so 0 == true is false.
	F.Run(*this, TEXT(R"([
		{"cmd": "cmd_if", "reqs": [{"lvar": "G002", "op": "==", "rvar": true}], "cmdblocks": [
			[{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 1}],
			[{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 2}]]},
		{"cmd": "cmd_if", "reqs": [{"lvar": "G002", "op": ">=", "rvar": 0}, {"lvar": "G001", "op": "==", "rvar": false}], "cmdblocks": [
			[{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": 1}]]},
		{"cmd": "cmd_if", "reqs": [{"lvar": "G002", "op": ">", "rvar": 0}], "cmdblocks": [
			[{"cmd": "cmd_compute", "lvar": "C", "op": "=", "rvar": 1}]]}
	])"));
	TestTrue(TEXT("else branch"), IsInt(F.EventVars[TEXT("A")], 2));
	TestTrue(TEXT("all requirements hold"), IsInt(F.EventVars[TEXT("B")], 1));
	TestTrue(TEXT("no else: nothing"), IsBool(F.EventVars[TEXT("C")], false));

	// A loop runs while its condition holds and sleeps 4 ms after every pass.
	FFixture L(*this);
	L.Runner->Start(Json(*this, TEXT(R"([
		{"cmd": "cmd_compute", "lvar": "G002", "op": "=", "rvar": 0},
		{"cmd": "cmd_loop", "reqs": [{"lvar": "G002", "op": "<", "rvar": 3}], "cmdblocks": [
			[{"cmd": "cmd_compute", "lvar": "G002", "op": "+=", "rvar": 1}]]},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": "G002"}
	])")), L.EventVars);
	int32 Sleeps = 0;
	while (L.Runner->Step() == ETravelerRunStatus::Waiting)
	{
		TestEqual(TEXT("loop sleep is 4 ms"), L.Runner->GetWaitRemainingMs(), 4.0);
		++Sleeps;
		L.Runner->Tick(4.0);
	}
	TestEqual(TEXT("three passes, three sleeps"), Sleeps, 3);
	TestTrue(TEXT("loop ran to 3"), IsInt(L.EventVars[TEXT("A")], 3));

	// Jump out of nested blocks to a later top-level label; label "_START_" isn't needed here.
	FFixture J(*this);
	J.Run(*this, TEXT(R"([
		{"cmd": "cmd_if", "reqs": [], "cmdblocks": [[
			{"cmd": "cmd_if", "reqs": [], "cmdblocks": [[
				{"cmd": "cmd_jump", "label": "END"},
				{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 99}]]},
			{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 98}]]},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 97},
		{"cmd": "cmd_label", "label": "END"},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": 1}
	])"));
	TestTrue(TEXT("skipped everything before END"), IsBool(J.EventVars[TEXT("A")], false));
	TestTrue(TEXT("continued after END"), IsInt(J.EventVars[TEXT("B")], 1));

	// cmd_ret ends the event; disabled commands are skipped.
	FFixture R(*this);
	R.Run(*this, TEXT(R"([
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 1, "disable": true},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": 1},
		{"cmd": "cmd_ret"},
		{"cmd": "cmd_compute", "lvar": "C", "op": "=", "rvar": 1}
	])"));
	TestTrue(TEXT("disabled command skipped"), IsBool(R.EventVars[TEXT("A")], false));
	TestTrue(TEXT("before ret ran"), IsInt(R.EventVars[TEXT("B")], 1));
	TestTrue(TEXT("after ret didn't"), IsBool(R.EventVars[TEXT("C")], false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerMacroTest, "Traveler.Phase2.Events.Macros", Flags)
bool FTravelerMacroTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	F.Run(*this, TEXT(R"([
		{"cmd": "cmd_compute", "lvar": "W", "op": "=", "rvar": 10},
		{"cmd": "cmd_macro", "macroid": "X001", "retvar": "Y"},
		{"cmd": "cmd_macro", "macroid": "X001", "retvar": null},
		{"cmd": "cmd_macro", "macroid": "X002", "retvar": "Z"},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": "Y"},
		{"cmd": "cmd_compute", "lvar": "C", "op": "=", "rvar": "W"},
		{"cmd": "cmd_compute", "lvar": "D", "op": "=", "rvar": "Z"}
	])"));
	// The macro gets a copy of the caller's W (10), adds 1 and returns its W through retvar.
	TestTrue(TEXT("retvar gets the macro's W"), IsInt(F.EventVars[TEXT("B")], 11));
	TestTrue(TEXT("caller's W unchanged"), IsInt(F.EventVars[TEXT("C")], 10));
	TestTrue(TEXT("macro ran twice, ret skipped the rest"), IsInt(F.Var(TEXT("G002")), 2));
	TestTrue(TEXT("macro's A is its own (mvarmap)"), IsBool(F.EventVars[TEXT("A")], false) && IsBool(F.State.GetMacroVars(TEXT("X001"))[TEXT("A")], true));
	TestTrue(TEXT("missing macro block sets retvar false"), IsBool(F.EventVars[TEXT("D")], false));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerChoicesTest, "Traveler.Phase2.Events.ChoicesAndHost", Flags)
bool FTravelerChoicesTest::RunTest(const FString& Parameters)
{
	const FString Block = TEXT(R"([
		{"cmd": "cmd_showmsg", "text": "hello", "key": "message_talk"},
		{"cmd": "cmd_choices", "text0": "yes", "text1": "no", "cmdblocks": [
			[{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 1}],
			[{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": 2}]]},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": 1}
	])");

	// Host answers at once: choice 1.
	FFixture F(*this);
	F.Host.ChoiceAnswers.Add(FTravelerValue::MakeInt(1));
	F.Run(*this, Block);
	TestTrue(TEXT("second branch"), IsInt(F.EventVars[TEXT("A")], 2));
	TestEqual(TEXT("host saw the message then the choices"), F.Host.Commands, TArray<FString>{TEXT("cmd_showmsg"), TEXT("cmd_choices")});

	// Host suspends on the message and the choice; resume each.
	FFixture S(*this);
	S.Host.bSuspendHostCommands = true;
	S.Runner->Start(Json(*this, Block), S.EventVars);
	TestEqual(TEXT("paused on the message"), static_cast<int32>(S.Runner->Step()), static_cast<int32>(ETravelerRunStatus::Suspended));
	S.Runner->Resume();
	TestEqual(TEXT("paused on the choices"), static_cast<int32>(S.Runner->Step()), static_cast<int32>(ETravelerRunStatus::Suspended));
	S.Runner->Resume(FTravelerValue::MakeInt(0));
	TestEqual(TEXT("finished"), static_cast<int32>(S.Runner->Step()), static_cast<int32>(ETravelerRunStatus::Finished));
	TestTrue(TEXT("first branch"), IsInt(S.EventVars[TEXT("A")], 1));

	// A choice index with no branch (a cancel) runs no branch and carries on.
	FFixture C(*this);
	C.Host.ChoiceAnswers.Add(FTravelerValue::MakeInt(-1));
	C.Run(*this, Block);
	TestTrue(TEXT("no branch ran"), IsBool(C.EventVars[TEXT("A")], false));
	TestTrue(TEXT("event continued"), IsInt(C.EventVars[TEXT("B")], 1));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerExecPathTest, "Traveler.Phase2.Events.ReqsVarAndWait", Flags)
bool FTravelerExecPathTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	F.Runner->Start(Json(*this, TEXT(R"([
		{"cmd": "cmd_compute", "lvar": "G002", "op": "=", "rvar": 250},
		{"cmd": "cmd_wait", "time": 1000, "_var": {"time": "G002"}},
		{"cmd": "cmd_snd", "sndid": "SE001", "reqs": [{"lvar": "G001", "op": "==", "rvar": true}]},
		{"cmd": "cmd_snd", "sndid": "SE002", "reqs": [{"lvar": "G001", "op": "==", "rvar": false}]}
	])")), F.EventVars);
	TestEqual(TEXT("waiting"), static_cast<int32>(F.Runner->Step()), static_cast<int32>(ETravelerRunStatus::Waiting));
	TestEqual(TEXT("_var replaced the wait time"), F.Runner->GetWaitRemainingMs(), 250.0);
	TestFalse(TEXT("not over after 200 ms"), F.Runner->Tick(200.0));
	TestTrue(TEXT("over after 250 ms"), F.Runner->Tick(50.0));
	TestEqual(TEXT("finished"), static_cast<int32>(F.Runner->Step()), static_cast<int32>(ETravelerRunStatus::Finished));
	TestEqual(TEXT("only the command whose reqs hold ran"), F.Host.Commands.Num(), 1);
	if (F.Host.Payloads.Num() == 1)
	{
		TestEqual(TEXT("it was SE002"), F.Host.Payloads[0].Find(TEXT("sndid"))->AsString(), FString(TEXT("SE002")));
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPartyCommandsTest, "Traveler.Phase2.Events.MoneyItemsMembers", Flags)
bool FTravelerPartyCommandsTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	F.Run(*this, TEXT(R"([
		{"cmd": "cmd_moneyop", "op": 0, "amount": 50},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": "ERROR"},
		{"cmd": "cmd_moneyop", "op": 1, "amount": 500},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": "ERROR"},
		{"cmd": "cmd_moneyop", "op": 2, "amount": 99999999},
		{"cmd": "cmd_moneyop", "op": 0, "amount": 1},
		{"cmd": "cmd_compute", "lvar": "C", "op": "=", "rvar": "ERROR"}
	])"));
	TestTrue(TEXT("add: no error"), IsInt(F.EventVars[TEXT("A")], 0));
	TestTrue(TEXT("subtract too much: error 45667"), IsInt(F.EventVars[TEXT("B")], 45667));
	TestTrue(TEXT("over the cap: error 45664"), IsInt(F.EventVars[TEXT("C")], 45664));
	TestEqual(TEXT("money capped"), F.State.GetMoney(), static_cast<int64>(99999999));

	FFixture I(*this);
	I.Run(*this, TEXT(R"([
		{"cmd": "cmd_itemop", "itemid": "I001", "num": 5, "op": 0},
		{"cmd": "cmd_itemop", "itemid": "I001", "num": 2, "op": 2},
		{"cmd": "cmd_itemop", "itemid": "I001", "num": 9, "op": 1},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": "ERROR"},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": "NUM_I001"},
		{"cmd": "cmd_itemop", "itemid": "I002", "num": 1, "op": 0}
	])"));
	TestTrue(TEXT("reduce more than owned: error 1234"), IsInt(I.EventVars[TEXT("A")], 1234));
	TestTrue(TEXT("set to 2 left 2"), IsInt(I.EventVars[TEXT("B")], 2));
	TestEqual(TEXT("discovered 5 on add (set reduced, no discover)"), I.State.GetDiscoverMap().Get(TEXT("I001"), TEXT("num")), static_cast<int64>(5));
	TestEqual(TEXT("key item in key list"), I.State.CountItems(TEXT("I002")), static_cast<int64>(1));

	FFixture M(*this);
	M.Run(*this, TEXT(R"([
		{"cmd": "cmd_memberop", "playerid": "P002", "slot": -1},
		{"cmd": "cmd_memberop", "playerid": "P002", "slot": -1},
		{"cmd": "cmd_compute", "lvar": "A", "op": "=", "rvar": "ERROR"},
		{"cmd": "cmd_memberop", "playerid": "P002", "slot": 0},
		{"cmd": "cmd_memberop", "playerid": "P001", "slot": null},
		{"cmd": "cmd_memberop", "playerid": "P001", "slot": null},
		{"cmd": "cmd_compute", "lvar": "B", "op": "=", "rvar": "ERROR"},
		{"cmd": "cmd_memberop", "playerid": "P001", "slot": 7},
		{"cmd": "cmd_compute", "lvar": "C", "op": "=", "rvar": "ERROR"}
	])"));
	const TArray<TSharedPtr<FTravelerPlayer>>& Members = M.State.GetMembers();
	TestTrue(TEXT("join again: error 13125"), IsInt(M.EventVars[TEXT("A")], 13125));
	TestTrue(TEXT("leave twice: error 13124"), IsInt(M.EventVars[TEXT("B")], 13124));
	TestTrue(TEXT("bad slot: error 13127"), IsInt(M.EventVars[TEXT("C")], 13127));
	TestTrue(TEXT("P002 swapped into slot 0"), Members[0] && Members[0]->DataId == TEXT("P002"));
	TestTrue(TEXT("P001 left from slot 1"), !Members[1] && !Members[2]);
	TestEqual(TEXT("party change notices (early error returns skip it)"), M.Host.PartyChanges, 4);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerMapMoveTest, "Traveler.Phase2.Events.MapMovePortals", Flags)
bool FTravelerMapMoveTest::RunTest(const FString& Parameters)
{
	FFixture F(*this);
	F.Run(*this, TEXT(R"([{"cmd": "cmd_mapmove", "dest": {"mapid": "M002", "evid": 5}, "wipe": 1}])"));
	TestEqual(TEXT("host moved the map"), F.Host.Commands, TArray<FString>{TEXT("cmd_mapmove")});
	const FTravelerValue Ret = F.Var(TEXT("RETPORTAL"));
	TestTrue(TEXT("RETPORTAL is this event"), Ret.IsTable() && Ret.Find(TEXT("mapid"))->AsString() == TEXT("M001") && Ret.Find(TEXT("evid"))->AsString() == TEXT("#1#"));
	const FTravelerValue Cur = F.Var(TEXT("CURPORTAL"));
	TestTrue(TEXT("CURPORTAL is the destination"), Cur.IsTable() && Cur.Find(TEXT("mapid"))->AsString() == TEXT("M002"));

	AddExpectedError(TEXT("cmd_hpmp is not ported yet"), EAutomationExpectedErrorFlags::Contains, 1);
	AddExpectedError(TEXT("unknown command 'cmd_nonsense'"), EAutomationExpectedErrorFlags::Contains, 1);
	FFixture N(*this);
	TestEqual(TEXT("an unported command stops the event"), static_cast<int32>(N.Run(*this, TEXT(R"([{"cmd": "cmd_hpmp", "op": 0}])"))), static_cast<int32>(ETravelerRunStatus::Error));
	TestTrue(TEXT("and says so"), N.Runner->GetError().Contains(TEXT("not ported")));
	FFixture U(*this);
	TestEqual(TEXT("an unknown command stops the event"), static_cast<int32>(U.Run(*this, TEXT(R"([{"cmd": "cmd_nonsense"}])"))), static_cast<int32>(ETravelerRunStatus::Error));
	return true;
}

// ---------------------------------------------------------------------------------------------- the real data

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerEventDataTest, "Traveler.Phase2.Data.EveryCommandIsKnown", Flags)
bool FTravelerEventDataTest::RunTest(const FString& Parameters)
{
	FTravelerDatabase Db;
	TArray<FString> Errors;
	if (!Db.LoadAll(FTravelerDatabase::DefaultDataDir(), Errors))
	{
		for (const FString& E : Errors)
		{
			AddError(E);
		}
		return false;
	}
	TMap<FString, int32> Unknown, NotPorted;
	int32 Total = 0;
	TFunction<void(const FTravelerValue&)> Walk = [&](const FTravelerValue& V)
	{
		if (V.IsTable())
		{
			if (const FTravelerValue* C = V.Find(TEXT("cmd")); C && C->IsString() && C->AsString().StartsWith(TEXT("cmd_")))
			{
				++Total;
				const FString& Name = C->AsString();
				if (!FTravelerEventRunner::IsKnownCommand(Name))
				{
					Unknown.FindOrAdd(Name) += 1;
				}
				else if (!FTravelerEventRunner::IsHostCommand(Name))
				{
					static const TSet<FString> Ported = {TEXT("cmd_wait"), TEXT("cmd_ret"), TEXT("cmd_if"), TEXT("cmd_loop"), TEXT("cmd_macro"), TEXT("cmd_label"), TEXT("cmd_jump"), TEXT("cmd_comment"), TEXT("cmd_compute"), TEXT("cmd_arrayop"), TEXT("cmd_moneyop"), TEXT("cmd_itemop"), TEXT("cmd_memberop"), TEXT("cmd_choices"), TEXT("cmd_mapmove")};
					if (!Ported.Contains(Name))
					{
						NotPorted.FindOrAdd(Name) += 1;
					}
				}
			}
			for (const TPair<FString, FTravelerValue>& P : V.AsTable())
			{
				Walk(P.Value);
			}
		}
		else if (V.IsArray())
		{
			for (const FTravelerValue& Item : V.AsArray())
			{
				Walk(Item);
			}
		}
	};
	for (const FString& Table : Db.GetTableNames())
	{
		Walk(*Db.GetTable(Table));
	}
	TestTrue(TEXT("the data has commands"), Total > 20000);
	for (const TPair<FString, int32>& U : Unknown)
	{
		AddError(FString::Printf(TEXT("unknown command %s used %d times"), *U.Key, U.Value));
	}
	FString Remaining;
	for (const TPair<FString, int32>& N : NotPorted)
	{
		Remaining += FString::Printf(TEXT("%s x%d, "), *N.Key, N.Value);
	}
	AddInfo(FString::Printf(TEXT("%d commands in the data; logic not ported yet: %s"), Total, Remaining.IsEmpty() ? TEXT("none") : *Remaining));
	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
