#include "Events/TravelerEventRunner.h"

#include "Core/TravelerSquirrelOps.h"
#include "Data/TravelerDatabase.h"
#include "State/TravelerGameState.h"

DEFINE_LOG_CATEGORY_STATIC(LogTravelerEvents, Log, All);

namespace
{
	/** Commands the host carries out (presentation, movement, battles, sound, UI). */
	const TCHAR* const HostCommands[] = {
		TEXT("cmd_showmsg"), TEXT("cmd_showui"), TEXT("cmd_customui"), TEXT("cmd_inputui"), TEXT("cmd_focusui"),
		TEXT("cmd_lockui"), TEXT("cmd_showpic"), TEXT("cmd_mapasset"), TEXT("cmd_remasset"), TEXT("cmd_battle1"),
		TEXT("cmd_battle2"), TEXT("cmd_battleend"), TEXT("cmd_battlecmd"), TEXT("cmd_timescale"), TEXT("cmd_gotitle"),
		TEXT("cmd_anime"), TEXT("cmd_efx"), TEXT("cmd_opacity"), TEXT("cmd_facetoface"), TEXT("cmd_camwork"),
		TEXT("cmd_cammot"), TEXT("cmd_actiontool"), TEXT("cmd_light"), TEXT("cmd_screenfxon"), TEXT("cmd_screenfxoff"),
		TEXT("cmd_move"), TEXT("cmd_rotate"), TEXT("cmd_freeze"), TEXT("cmd_depop"), TEXT("cmd_bgm"), TEXT("cmd_snd"),
		TEXT("cmd_voice"), TEXT("cmd_stageset"), TEXT("cmd_getmain"),
	};

	/** Logic commands that are defined in EventCommands.sk but not ported yet: running one is an error. */
	const TCHAR* const NotPortedCommands[] = {
		TEXT("cmd_script"), TEXT("cmd_iterate"), TEXT("cmd_tableop"), TEXT("cmd_globalset"), TEXT("cmd_settingget"),
		TEXT("cmd_hpmp"), TEXT("cmd_expop"), TEXT("cmd_equipop"), TEXT("cmd_jobop"), TEXT("cmd_condop"),
		TEXT("cmd_charainfo"), TEXT("cmd_pagejump"),
	};

	/** Logic commands the interpreter runs itself. */
	const TCHAR* const LogicCommands[] = {
		TEXT("cmd_wait"), TEXT("cmd_ret"), TEXT("cmd_if"), TEXT("cmd_loop"), TEXT("cmd_macro"), TEXT("cmd_label"),
		TEXT("cmd_jump"), TEXT("cmd_comment"), TEXT("cmd_compute"), TEXT("cmd_arrayop"), TEXT("cmd_moneyop"),
		TEXT("cmd_itemop"), TEXT("cmd_memberop"), TEXT("cmd_choices"), TEXT("cmd_mapmove"),
	};

	/** Event requirement keys with their own checker (Requirements.sk); any other key is a variable comparison. */
	const TCHAR* const OwnRequirementKeys[] = {
		TEXT("ownitem"), TEXT("inparty"), TEXT("visitmap"), TEXT("script"), TEXT("selchr"), TEXT("atkchr"), TEXT("defchr"),
	};

	template <int32 N>
	bool IsIn(const FString& Name, const TCHAR* const (&List)[N])
	{
		for (const TCHAR* Item : List)
		{
			if (Name.Equals(Item, ESearchCase::CaseSensitive))
			{
				return true;
			}
		}
		return false;
	}

	/** cmd[key] as a string, or empty. */
	FString StringField(const FTravelerValue& Cmd, const TCHAR* Key)
	{
		const FTravelerValue* V = Cmd.Find(Key);
		return (V && V->IsString()) ? V->AsString() : FString();
	}

	/** `length(t)` > 0 for a table field (as `length(cmd["_var"])`). */
	bool HasEntries(const FTravelerValue* V)
	{
		return V && ((V->IsTable() && V->AsTable().Num() > 0) || (V->IsArray() && V->AsArray().Num() > 0));
	}

	/** A shallow copy of a table (Squirrel `clone` of a table). */
	FTravelerValue CloneTable(const FTravelerValue& T)
	{
		FTravelerValue Copy = FTravelerValue::MakeTable();
		for (const TPair<FString, FTravelerValue>& Pair : T.AsTable())
		{
			Copy.AsTable().Add(Pair.Key, Pair.Value);
		}
		return Copy;
	}

	FTravelerValue::FTable InitialWorkVars()
	{
		// RPGEventRunner.iniwvar
		FTravelerValue::FTable W;
		for (const TCHAR* Key : {TEXT("W"), TEXT("X"), TEXT("Y"), TEXT("Z")})
		{
			W.Add(Key, FTravelerValue::MakeBool(false));
		}
		return W;
	}

	const FString& VarResultName(ETravelerVarResult R)
	{
		static const FString Names[] = {TEXT("ok"), TEXT("undefined"), TEXT("not ported yet"), TEXT("a value this variable can't take")};
		return Names[static_cast<int32>(R)];
	}
}

FTravelerEventRunner::FTravelerEventRunner(const FTravelerDatabase& InDatabase, FTravelerGameState& InState, ITravelerEventHost& InHost)
	: Database(InDatabase), State(InState), Host(InHost)
{
}

bool FTravelerEventRunner::IsHostCommand(const FString& CmdName)
{
	return IsIn(CmdName, HostCommands);
}

bool FTravelerEventRunner::IsKnownCommand(const FString& CmdName)
{
	return IsIn(CmdName, HostCommands) || IsIn(CmdName, LogicCommands) || IsIn(CmdName, NotPortedCommands);
}

// ---------------------------------------------------------------------------------------------- running

void FTravelerEventRunner::Start(const FTravelerValue& CommandBlock, FTravelerValue::FTable& EventVars, const FString& InEventId, const FString& InMapId)
{
	Contexts.Reset();
	Error.Reset();
	Pending = EPending::None;
	WaitRemainingMs = 0.0;
	EventId = InEventId;
	MapId = InMapId;

	if (!CommandBlock.IsArray())
	{
		Fail(TEXT("the command block is not an array"));
		return;
	}
	FContext& Ctx = Contexts.AddDefaulted_GetRef();
	Ctx.WorkVars = InitialWorkVars();
	Ctx.EventVars = &EventVars;
	FFrame& Root = Ctx.Frames.AddDefaulted_GetRef();
	Root.Block = CommandBlock;
	Status = ETravelerRunStatus::Idle;
}

bool FTravelerEventRunner::Fail(const FString& Message)
{
	Status = ETravelerRunStatus::Error;
	Error = Message;
	UE_LOG(LogTravelerEvents, Error, TEXT("event %s (map %s): %s"), *EventId, *MapId, *Message);
	return false;
}

ETravelerRunStatus FTravelerEventRunner::Step()
{
	if (Status == ETravelerRunStatus::Error || Status == ETravelerRunStatus::Finished)
	{
		return Status;
	}
	if (Status == ETravelerRunStatus::Suspended)
	{
		return Status; // waiting for Resume()
	}
	if (Status == ETravelerRunStatus::Waiting && WaitRemainingMs > 0.0)
	{
		return Status; // waiting for Tick()
	}
	Status = ETravelerRunStatus::Idle;

	for (;;)
	{
		if (Contexts.Num() == 0)
		{
			Status = ETravelerRunStatus::Finished;
			return Status;
		}
		FContext& Ctx = Contexts.Last();
		if (Ctx.Frames.Num() == 0)
		{
			EndContext();
			if (Status == ETravelerRunStatus::Error)
			{
				return Status;
			}
			continue;
		}

		const int32 FrameIndex = Ctx.Frames.Num() - 1;
		// A loop that has slept after its pass re-checks its condition: `while( reqchk){ ...; sleep( 4); }`.
		if (Pending == EPending::LoopCheck)
		{
			Pending = EPending::None;
			bool bAgain = false;
			if (!CheckRequirements(Ctx.Frames[FrameIndex].Reqs, bAgain))
			{
				return Status;
			}
			if (bAgain)
			{
				Contexts.Last().Frames[FrameIndex].Next = 0;
			}
			else
			{
				Contexts.Last().Frames.Pop();
			}
			continue;
		}

		FFrame& Frame = Ctx.Frames[FrameIndex];
		const FTravelerValue::FArray& Commands = Frame.Block.AsArray();
		if (Frame.Next >= Commands.Num())
		{
			if (Frame.Kind == FFrame::EKind::Loop)
			{
				Pending = EPending::LoopCheck;
				WaitRemainingMs = 4.0; // sleep( 4)
				Status = ETravelerRunStatus::Waiting;
				return Status;
			}
			Ctx.Frames.Pop();
			continue;
		}

		const FTravelerValue Cmd = Commands[Frame.Next];
		Frame.Next += 1;

		if (!RunCommand(Cmd))
		{
			return Status; // Error
		}
		if (Status == ETravelerRunStatus::Waiting || Status == ETravelerRunStatus::Suspended)
		{
			return Status;
		}
	}
}

bool FTravelerEventRunner::Tick(double DeltaMs)
{
	if (Status != ETravelerRunStatus::Waiting)
	{
		return false;
	}
	WaitRemainingMs -= DeltaMs;
	if (WaitRemainingMs <= 0.0)
	{
		WaitRemainingMs = 0.0;
		return true;
	}
	return false;
}

void FTravelerEventRunner::Resume(const FTravelerValue& Result)
{
	if (Status != ETravelerRunStatus::Suspended)
	{
		return;
	}
	Status = ETravelerRunStatus::Idle;
	const EPending Was = Pending;
	Pending = EPending::None;
	if (Was == EPending::Choice)
	{
		// switch( showChoices(...)){ case 0: ...; case 1: ...; }  (case labels compare with ==)
		const FTravelerValue Choices = PendingChoices;
		PendingChoices = FTravelerValue();
		const FTravelerValue* Blocks = Choices.Find(TEXT("cmdblocks"));
		if (Blocks && Blocks->IsArray())
		{
			const FTravelerValue::FArray& B = Blocks->AsArray();
			for (int32 I = 0; I < B.Num(); ++I)
			{
				if (FTravelerSquirrelOps::Equals(Result, FTravelerValue::MakeInt(I)))
				{
					if (!B[I].IsArray())
					{
						Fail(FString::Printf(TEXT("cmd_choices branch %d is not a command block"), I));
						return;
					}
					FFrame& Branch = Contexts.Last().Frames.AddDefaulted_GetRef();
					Branch.Block = B[I];
					break;
				}
			}
		}
	}
}

void FTravelerEventRunner::EndContext()
{
	FContext Finished = Contexts.Pop();
	if (!Finished.RetVar.IsEmpty() && Contexts.Num() > 0)
	{
		// this[cmd.retvar] = wv.W  (the macro always returns its W)
		const FTravelerValue* W = Finished.WorkVars.Find(TEXT("W"));
		SetVar(Finished.RetVar, W ? *W : FTravelerValue());
	}
}

// ---------------------------------------------------------------------------------------------- variables

bool FTravelerEventRunner::GetVar(const FString& Key, FTravelerValue& Out)
{
	if (Contexts.Num() == 0)
	{
		return Fail(TEXT("variable read with no running event"));
	}
	FContext& Ctx = Contexts.Last();
	// wvar[key] ?? evar[key] ?? ::rpgvar[key]
	if (const FTravelerValue* W = Ctx.WorkVars.Find(Key); W && !W->IsNull())
	{
		Out = *W;
		return true;
	}
	if (Ctx.EventVars)
	{
		if (const FTravelerValue* E = Ctx.EventVars->Find(Key); E && !E->IsNull())
		{
			Out = *E;
			return true;
		}
	}
	const ETravelerVarResult R = State.GetVar(Key, Out);
	if (R == ETravelerVarResult::Ok)
	{
		return true;
	}
	return Fail(FString::Printf(TEXT("variable %s: %s"), *Key, *VarResultName(R)));
}

bool FTravelerEventRunner::SetVar(const FString& Key, const FTravelerValue& Value)
{
	if (Contexts.Num() == 0)
	{
		return Fail(TEXT("variable write with no running event"));
	}
	FContext& Ctx = Contexts.Last();
	if (FTravelerValue* W = Ctx.WorkVars.Find(Key))
	{
		*W = Value;
		return true;
	}
	if (Ctx.EventVars)
	{
		if (FTravelerValue* E = Ctx.EventVars->Find(Key))
		{
			*E = Value;
			return true;
		}
	}
	const ETravelerVarResult R = State.SetVar(Key, Value);
	if (R == ETravelerVarResult::Ok)
	{
		return true;
	}
	return Fail(FString::Printf(TEXT("set variable %s: %s"), *Key, *VarResultName(R)));
}

bool FTravelerEventRunner::EvalVar(const FTravelerValue& Var, FTravelerValue& Out)
{
	if (!Var.IsString())
	{
		Out = Var; // a constant
		return true;
	}
	const FString& S = Var.AsString();
	if (S.Len() > 0 && (S[0] == TEXT('.') || S[0] == TEXT('\'')))
	{
		Out = FTravelerValue::MakeString(S.Mid(1)); // a literal string
		return true;
	}
	if (S.Len() > 0 && (S[0] == TEXT('\t') || S[0] == TEXT('\r')))
	{
		return Fail(FString::Printf(TEXT("script values are not ported yet: %s"), *S.TrimStartAndEnd()));
	}
	return GetVar(S, Out); // a variable name
}

bool FTravelerEventRunner::CompareValues(const FTravelerValue& L0, const FString& Op, const FTravelerValue& R0, bool& bOut)
{
	// If either side is a bool, both compare as bools.
	FTravelerValue L = L0, R = R0;
	if (L.IsBool() || R.IsBool())
	{
		L = FTravelerValue::MakeBool(L.IsTruthy());
		R = FTravelerValue::MakeBool(R.IsTruthy());
	}
	if (Op == TEXT("=="))
	{
		bOut = FTravelerSquirrelOps::Equals(L, R);
		return true;
	}
	if (Op == TEXT("!="))
	{
		bOut = !FTravelerSquirrelOps::Equals(L, R);
		return true;
	}
	if (Op == TEXT(">=") || Op == TEXT(">") || Op == TEXT("<=") || Op == TEXT("<"))
	{
		int32 Order = 0;
		FString CmpError;
		if (!FTravelerSquirrelOps::Compare(L, R, Order, CmpError))
		{
			return Fail(CmpError);
		}
		bOut = Op == TEXT(">=") ? Order >= 0 : Op == TEXT(">") ? Order > 0 : Op == TEXT("<=") ? Order <= 0 : Order < 0;
		return true;
	}
	bOut = false; // an unknown operator is false
	return true;
}

bool FTravelerEventRunner::CheckRequirements(const FTravelerValue& Reqs, bool& bOut)
{
	switch (Reqs.GetKind())
	{
	case FTravelerValue::EKind::Array:
		for (const FTravelerValue& R : Reqs.AsArray())
		{
			bool bOne = false;
			if (!CheckRequirements(R, bOne))
			{
				return false;
			}
			if (!bOne)
			{
				bOut = false;
				return true;
			}
		}
		bOut = true;
		return true;
	case FTravelerValue::EKind::Table:
	{
		const FString Key = StringField(Reqs, TEXT("key"));
		if (IsIn(Key, OwnRequirementKeys))
		{
			if (Key == TEXT("ownitem"))
			{
				// ::rpgstat.countItems( ::getvar( req.rvar, self)) > 0
				FTravelerValue Id;
				const FTravelerValue* RVar = Reqs.Find(TEXT("rvar"));
				if (!EvalVar(RVar ? *RVar : FTravelerValue(), Id))
				{
					return false;
				}
				if (!Id.IsString())
				{
					return Fail(TEXT("ownitem: the item id is not a string"));
				}
				bOut = State.CountItems(Id.AsString(), true) > 0;
				return true;
			}
			if (Key == TEXT("inparty"))
			{
				// !!::rpgstat.members.find( @( v) v["dataid"] == pid)
				FTravelerValue Id;
				const FTravelerValue* RVar = Reqs.Find(TEXT("rvar"));
				if (!EvalVar(RVar ? *RVar : FTravelerValue(), Id))
				{
					return false;
				}
				bOut = false;
				for (const TSharedPtr<FTravelerPlayer>& M : State.GetMembers())
				{
					if (M && FTravelerSquirrelOps::Equals(FTravelerValue::MakeString(M->DataId), Id))
					{
						bOut = true;
						break;
					}
				}
				return true;
			}
			return Fail(FString::Printf(TEXT("requirement '%s' is not ported yet"), *Key));
		}
		// varcmp: valcmp( getvar( lvar), op, getvar( rvar))
		const FTravelerValue* LVar = Reqs.Find(TEXT("lvar"));
		const FTravelerValue* RVar = Reqs.Find(TEXT("rvar"));
		FTravelerValue L, R;
		if (!EvalVar(LVar ? *LVar : FTravelerValue(), L) || !EvalVar(RVar ? *RVar : FTravelerValue(), R))
		{
			return false;
		}
		return CompareValues(L, StringField(Reqs, TEXT("op")), R, bOut);
	}
	case FTravelerValue::EKind::Bool:
		bOut = Reqs.AsBool();
		return true;
	default:
		bOut = true; // anything else passes
		return true;
	}
}

// ---------------------------------------------------------------------------------------------- commands

bool FTravelerEventRunner::RunCommand(const FTravelerValue& Cmd)
{
	if (!Cmd.IsTable())
	{
		return Fail(TEXT("a command is not a table"));
	}
	if (const FTravelerValue* Disabled = Cmd.Find(TEXT("disable")); Disabled && Disabled->IsTruthy())
	{
		return true; // parseblock skips disabled commands
	}
	const FString Name = StringField(Cmd, TEXT("cmd"));

	// Commands with their own parsecode (compiled inline; no command-level reqs, no _var substitution).
	if (Name == TEXT("cmd_if"))
	{
		bool bThen = false;
		const FTravelerValue* Reqs = Cmd.Find(TEXT("reqs"));
		if (!CheckRequirements(Reqs ? *Reqs : FTravelerValue(), bThen))
		{
			return false;
		}
		const FTravelerValue* Blocks = Cmd.Find(TEXT("cmdblocks"));
		if (!Blocks || !Blocks->IsArray())
		{
			return Fail(TEXT("cmd_if without cmdblocks"));
		}
		const FTravelerValue::FArray& B = Blocks->AsArray();
		// then = cmdblocks[0]; else only when cmdblocks[1] exists
		const int32 Branch = bThen ? 0 : 1;
		if (B.IsValidIndex(Branch) && B[Branch].IsTruthy())
		{
			if (!B[Branch].IsArray())
			{
				return Fail(TEXT("cmd_if branch is not a command block"));
			}
			FFrame& F = Contexts.Last().Frames.AddDefaulted_GetRef();
			F.Block = B[Branch];
		}
		return true;
	}
	if (Name == TEXT("cmd_loop"))
	{
		const FTravelerValue* Reqs = Cmd.Find(TEXT("reqs"));
		const FTravelerValue ReqsValue = Reqs ? *Reqs : FTravelerValue();
		bool bEnter = false;
		if (!CheckRequirements(ReqsValue, bEnter))
		{
			return false;
		}
		if (bEnter)
		{
			const FTravelerValue* Blocks = Cmd.Find(TEXT("cmdblocks"));
			if (!Blocks || !Blocks->IsArray() || Blocks->AsArray().Num() == 0 || !Blocks->AsArray()[0].IsArray())
			{
				return Fail(TEXT("cmd_loop without a body"));
			}
			FFrame& F = Contexts.Last().Frames.AddDefaulted_GetRef();
			F.Block = Blocks->AsArray()[0];
			F.Kind = FFrame::EKind::Loop;
			F.Reqs = ReqsValue;
		}
		return true;
	}
	if (Name == TEXT("cmd_choices"))
	{
		TOptional<FTravelerValue> Chosen = Host.ShowChoices(*this, Cmd);
		PendingChoices = Cmd;
		Pending = EPending::Choice;
		Status = ETravelerRunStatus::Suspended;
		if (Chosen.IsSet())
		{
			Resume(Chosen.GetValue());
		}
		return Status != ETravelerRunStatus::Error;
	}
	if (Name == TEXT("cmd_ret"))
	{
		// return; : ends this block run (the event, or the macro back to its caller)
		Contexts.Last().Frames.Reset();
		return true;
	}
	if (Name == TEXT("cmd_label") || Name == TEXT("cmd_comment"))
	{
		return true;
	}
	if (Name == TEXT("cmd_jump"))
	{
		return Jump(StringField(Cmd, TEXT("label")));
	}
	if (Name == TEXT("cmd_compute"))
	{
		return CmdCompute(Cmd);
	}
	if (Name == TEXT("cmd_iterate"))
	{
		return Fail(TEXT("cmd_iterate is not ported yet"));
	}

	// Everything else: parsedefault -> `if( reqchk( cmd.reqs)) execCommand( cmd)`.
	if (const FTravelerValue* Reqs = Cmd.Find(TEXT("reqs")); Reqs && Reqs->IsTruthy())
	{
		bool bRun = false;
		if (!CheckRequirements(*Reqs, bRun))
		{
			return false;
		}
		if (!bRun)
		{
			return true;
		}
	}
	// execCommand: variable-linked parameters (_var) replace their fields in a copy of the command.
	FTravelerValue Exec = Cmd;
	if (const FTravelerValue* Vars = Cmd.Find(TEXT("_var")); HasEntries(Vars))
	{
		if (!Vars->IsTable())
		{
			return Fail(TEXT("_var is not a table"));
		}
		Exec = CloneTable(Cmd);
		for (const TPair<FString, FTravelerValue>& Pair : Vars->AsTable())
		{
			FTravelerValue Resolved;
			if (!EvalVar(Pair.Value, Resolved))
			{
				return false;
			}
			Exec.AsTable().Add(Pair.Key, Resolved);
		}
	}
	return ExecCommand(Name, Exec);
}

bool FTravelerEventRunner::ExecCommand(const FString& Name, const FTravelerValue& Cmd)
{
	if (IsIn(Name, HostCommands))
	{
		if (!Host.HandleCommand(*this, Name, Cmd))
		{
			Pending = EPending::Host;
			Status = ETravelerRunStatus::Suspended;
		}
		return true;
	}
	if (Name == TEXT("cmd_wait"))
	{
		// sleep( cmd.time)
		const FTravelerValue* Time = Cmd.Find(TEXT("time"));
		if (!Time || !Time->IsNumber())
		{
			return Fail(TEXT("cmd_wait: time is not a number"));
		}
		WaitRemainingMs = Time->AsNumber();
		Status = ETravelerRunStatus::Waiting;
		return true;
	}
	if (Name == TEXT("cmd_macro"))
	{
		return CmdMacro(Cmd);
	}
	if (Name == TEXT("cmd_arrayop"))
	{
		return CmdArrayOp(Cmd);
	}
	if (Name == TEXT("cmd_moneyop"))
	{
		return CmdMoneyOp(Cmd);
	}
	if (Name == TEXT("cmd_itemop"))
	{
		return CmdItemOp(Cmd);
	}
	if (Name == TEXT("cmd_memberop"))
	{
		return CmdMemberOp(Cmd);
	}
	if (Name == TEXT("cmd_mapmove"))
	{
		return CmdMapMove(Cmd);
	}
	if (IsIn(Name, NotPortedCommands))
	{
		return Fail(FString::Printf(TEXT("%s is not ported yet"), *Name));
	}
	return Fail(FString::Printf(TEXT("unknown command '%s'"), *Name));
}

bool FTravelerEventRunner::Jump(const FString& Label)
{
	// goto LABEL inside this block run. "_START_" is the top. A label in an enclosing block is reached by leaving
	// the inner blocks (loops included); jumping into a block that isn't open is not supported.
	TArray<FFrame>& Frames = Contexts.Last().Frames;
	if (Label == TEXT("_START_"))
	{
		Frames.SetNum(1);
		Frames[0].Next = 0;
		return true;
	}
	for (int32 F = Frames.Num() - 1; F >= 0; --F)
	{
		const FTravelerValue::FArray& Commands = Frames[F].Block.AsArray();
		for (int32 I = 0; I < Commands.Num(); ++I)
		{
			const FTravelerValue& C = Commands[I];
			if (C.IsTable() && StringField(C, TEXT("cmd")) == TEXT("cmd_label") && StringField(C, TEXT("label")) == Label)
			{
				Frames.SetNum(F + 1);
				Frames[F].Next = I + 1;
				return true;
			}
		}
	}
	return Fail(FString::Printf(TEXT("cmd_jump: label '%s' is not in an enclosing block"), *Label));
}

bool FTravelerEventRunner::CmdCompute(const FTravelerValue& Cmd)
{
	// LVAR OP ::getvar( RVAR, this);
	const FString LVar = StringField(Cmd, TEXT("lvar"));
	const FString Op = StringField(Cmd, TEXT("op"));
	const FTravelerValue* RVar = Cmd.Find(TEXT("rvar"));
	FTravelerValue Value;
	if (!EvalVar(RVar ? *RVar : FTravelerValue(), Value))
	{
		return false;
	}
	if (Op == TEXT("="))
	{
		return SetVar(LVar, Value);
	}
	FTravelerSquirrelOps::EArith Arith;
	if (Op == TEXT("+="))
	{
		Arith = FTravelerSquirrelOps::EArith::Add;
	}
	else if (Op == TEXT("-="))
	{
		Arith = FTravelerSquirrelOps::EArith::Sub;
	}
	else if (Op == TEXT("*="))
	{
		Arith = FTravelerSquirrelOps::EArith::Mul;
	}
	else if (Op == TEXT("/="))
	{
		Arith = FTravelerSquirrelOps::EArith::Div;
	}
	else if (Op == TEXT("%="))
	{
		Arith = FTravelerSquirrelOps::EArith::Mod;
	}
	else
	{
		return Fail(FString::Printf(TEXT("cmd_compute: unknown operator '%s'"), *Op));
	}
	FTravelerValue Current, Result;
	if (!GetVar(LVar, Current))
	{
		return false;
	}
	FString ArithError;
	if (!FTravelerSquirrelOps::Arith(Arith, Current, Value, Result, ArithError))
	{
		return Fail(FString::Printf(TEXT("cmd_compute %s %s: %s"), *LVar, *Op, *ArithError));
	}
	return SetVar(LVar, Result);
}

bool FTravelerEventRunner::CmdArrayOp(const FTravelerValue& Cmd)
{
	const FString Op = StringField(Cmd, TEXT("op"));
	const FString AVar = StringField(Cmd, TEXT("avar"));
	if (Op == TEXT("new"))
	{
		return SetVar(AVar, FTravelerValue::MakeArray()); // runner[avar] = []
	}
	if (Op == TEXT("add") || Op == TEXT("set"))
	{
		// chkarray: the variable's array, or a new one stored in it.
		FTravelerValue Arr;
		if (!GetVar(AVar, Arr))
		{
			return false;
		}
		if (!Arr.IsArray())
		{
			Arr = FTravelerValue::MakeArray();
			if (!SetVar(AVar, Arr))
			{
				return false;
			}
		}
		const FTravelerValue* RVar = Cmd.Find(TEXT("rvar"));
		FTravelerValue Value;
		if (!EvalVar(RVar ? *RVar : FTravelerValue(), Value))
		{
			return false;
		}
		if (Op == TEXT("add"))
		{
			Arr.AsArray().Add(Value); // .. appends
			return true;
		}
		const FTravelerValue* Idx = Cmd.Find(TEXT("idx"));
		if (!Idx || !Idx->IsInt() || !Arr.AsArray().IsValidIndex(static_cast<int32>(Idx->AsInt())))
		{
			return Fail(TEXT("cmd_arrayop set: index out of range"));
		}
		Arr.AsArray()[static_cast<int32>(Idx->AsInt())] = Value;
		return true;
	}
	if (Op == TEXT("len"))
	{
		FTravelerValue Arr;
		if (!GetVar(AVar, Arr))
		{
			return false;
		}
		if (!Arr.IsArray() && !Arr.IsTable() && !Arr.IsString())
		{
			return Fail(TEXT("cmd_arrayop len: not an array"));
		}
		const int64 Len = Arr.IsArray() ? Arr.AsArray().Num() : Arr.IsTable() ? Arr.AsTable().Num() : Arr.AsString().Len();
		return SetVar(StringField(Cmd, TEXT("tvar")), FTravelerValue::MakeInt(Len));
	}
	// "get" indexes the variable's *name* in the original (cmd.avar[cmd.idx]); "ins"/"rem" use array slot
	// operations whose dialect semantics aren't verified. None of the three appears in the game data.
	return Fail(FString::Printf(TEXT("cmd_arrayop '%s' is not ported yet"), *Op));
}

bool FTravelerEventRunner::CmdMacro(const FTravelerValue& Cmd)
{
	const FString MacroId = StringField(Cmd, TEXT("macroid"));
	const FString RetVar = StringField(Cmd, TEXT("retvar"));
	const FTravelerValue* Macro = Database.GetRecord(TEXT("macro"), MacroId);
	const FTravelerValue* Block = Macro ? Macro->Find(TEXT("cmdblock")) : nullptr;
	if (!Block || !Block->IsTruthy())
	{
		UE_LOG(LogTravelerEvents, Warning, TEXT("Macro not found : %s"), *MacroId);
		return RetVar.IsEmpty() ? true : SetVar(RetVar, FTravelerValue::MakeBool(false));
	}
	if (!Block->IsArray())
	{
		return Fail(FString::Printf(TEXT("macro %s: cmdblock is not an array"), *MacroId));
	}
	// runCommandBlock( macro.cmdblock, clone wvar) with evar = mvarmap[macroid]
	FContext Ctx;
	Ctx.WorkVars = Contexts.Last().WorkVars;
	Ctx.EventVars = &State.GetMacroVars(MacroId);
	Ctx.RetVar = RetVar;
	FFrame& Root = Ctx.Frames.AddDefaulted_GetRef();
	Root.Block = *Block;
	Contexts.Add(MoveTemp(Ctx));
	return true;
}

bool FTravelerEventRunner::SetError(int64 Code)
{
	return SetVar(TEXT("ERROR"), FTravelerValue::MakeInt(Code));
}

bool FTravelerEventRunner::CmdMoneyOp(const FTravelerValue& Cmd)
{
	if (!SetError(0))
	{
		return false;
	}
	const FTravelerValue* Amount = Cmd.Find(TEXT("amount"));
	const FTravelerValue* Op = Cmd.Find(TEXT("op"));
	if (!Amount || !Amount->IsInt() || !Op || !Op->IsInt())
	{
		return Fail(TEXT("cmd_moneyop: amount and op must be integers"));
	}
	const int64 Money = State.GetMoney();
	const int64 N = Amount->AsInt();
	switch (Op->AsInt())
	{
	case 0:
		if (Money + N > 99999999)
		{
			State.SetMoneyRaw(99999999);
			return SetError(45664);
		}
		State.SetMoneyRaw(Money + N);
		return true;
	case 1:
		if (Money < N)
		{
			State.SetMoneyRaw(0);
			return SetError(45667);
		}
		State.SetMoneyRaw(Money - N);
		return true;
	case 2:
		State.SetMoneyRaw(N);
		return true;
	default:
		return true; // no case: nothing happens
	}
}

bool FTravelerEventRunner::CmdItemOp(const FTravelerValue& Cmd)
{
	if (!SetError(0))
	{
		return false;
	}
	const FString ItemId = StringField(Cmd, TEXT("itemid"));
	const FTravelerValue* NumField = Cmd.Find(TEXT("num"));
	FTravelerValue NumValue;
	if (!NumField || !FTravelerGameState::ToInt(*NumField, NumValue))
	{
		return Fail(TEXT("cmd_itemop: num is not a number"));
	}
	const int64 Num = NumValue.AsInt();
	const FTravelerValue* OpField = Cmd.Find(TEXT("op"));
	const int64 Op = (OpField && OpField->IsInt()) ? OpField->AsInt() : -1;
	switch (Op)
	{
	case 1: // -
		if (!State.ReduceItemId(ItemId, Num))
		{
			return SetError(1234);
		}
		return true;
	case 2: // =
	{
		const int64 D = Num - State.CountItems(ItemId, true);
		if (D > 0)
		{
			State.AddItemId(ItemId, D);
			State.Discover(ItemId, D);
		}
		else if (D < 0)
		{
			State.ReduceItemId(ItemId, -D);
		}
		return true;
	}
	default: // +
	{
		const FTravelerValue* LV = Cmd.Find(TEXT("LV"));
		int64 Level = 0;
		if (LV && LV->IsTruthy())
		{
			if (!LV->IsInt())
			{
				return Fail(TEXT("cmd_itemop: LV is not an integer"));
			}
			Level = LV->AsInt();
		}
		State.AddItemId(ItemId, Num, Level);
		State.Discover(ItemId, Num);
		return true;
	}
	}
}

bool FTravelerEventRunner::CmdMemberOp(const FTravelerValue& Cmd)
{
	if (!SetError(0))
	{
		return false;
	}
	// p = cmd.playerid["player"] || ::rpgstat.playermap[cmd.playerid]
	const FTravelerValue* PlayerIdField = Cmd.Find(TEXT("playerid"));
	if (!PlayerIdField || !PlayerIdField->IsString())
	{
		return Fail(TEXT("cmd_memberop: playerid is not a player id"));
	}
	const TSharedPtr<FTravelerPlayer> P = State.GetPlayer(PlayerIdField->AsString());
	TArray<TSharedPtr<FTravelerPlayer>>& Members = State.GetMutableMembers();
	const int32 Idx = Members.IndexOfByKey(P); // indexOf(p); a null p finds the first empty slot, as in the original

	// slot = cmd.slot && int( cmd.slot)
	const FTravelerValue* SlotField = Cmd.Find(TEXT("slot"));
	if (!SlotField || SlotField->IsNull())
	{
		// leave
		if (Idx < 0)
		{
			return SetError(13124);
		}
		Members[Idx] = nullptr;
	}
	else
	{
		FTravelerValue SlotValue;
		if (!FTravelerGameState::ToInt(*SlotField, SlotValue))
		{
			return Fail(TEXT("cmd_memberop: slot is not a number"));
		}
		const int64 Slot = SlotValue.AsInt();
		if (Slot == -1)
		{
			// any free slot
			if (Idx >= 0)
			{
				return SetError(13125);
			}
			const int32 Free = Members.IndexOfByPredicate([](const TSharedPtr<FTravelerPlayer>& V) { return !V; });
			if (Free < 0)
			{
				if (!SetError(13126))
				{
					return false;
				}
			}
			else
			{
				Members[Free] = P;
				State.DiscoverPlayer(PlayerIdField->AsString());
			}
		}
		else if (Slot >= 0 && Slot < Members.Num())
		{
			if (Idx >= 0)
			{
				Members[Idx] = Members[static_cast<int32>(Slot)]; // already elsewhere: swap
			}
			Members[static_cast<int32>(Slot)] = P;
			State.DiscoverPlayer(PlayerIdField->AsString());
		}
		else if (!SetError(13127))
		{
			return false;
		}
	}
	Host.OnPartyChanged(*this); // ::rpgstage.changePlayer3D(...)
	return true;
}

bool FTravelerEventRunner::CmdMapMove(const FTravelerValue& Cmd)
{
	// RETPORTAL: back in front of this event; CURPORTAL: the destination.
	FTravelerValue MyPortal = FTravelerValue::MakeTable();
	MyPortal.AsTable().Add(TEXT("mapid"), FTravelerValue::MakeString(MapId));
	MyPortal.AsTable().Add(TEXT("evid"), FTravelerValue::MakeString(EventId));
	const FTravelerValue* Dest = Cmd.Find(TEXT("dest"));
	if (State.SetVar(TEXT("RETPORTAL"), MyPortal) != ETravelerVarResult::Ok || State.SetVar(TEXT("CURPORTAL"), Dest ? *Dest : FTravelerValue()) != ETravelerVarResult::Ok)
	{
		return Fail(TEXT("cmd_mapmove: can't record the portals"));
	}
	if (!Host.HandleCommand(*this, TEXT("cmd_mapmove"), Cmd))
	{
		Pending = EPending::Host;
		Status = ETravelerRunStatus::Suspended;
	}
	return true;
}
