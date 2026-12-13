#pragma once

#include "CoreMinimal.h"
#include "Core/TravelerValue.h"

class FTravelerDatabase;
class FTravelerGameState;
class FTravelerEventRunner;

/** Where an event is, after Step(). */
enum class ETravelerRunStatus : uint8
{
	/** Not started, or already finished. */
	Idle,
	/** Paused for a time (cmd_wait, a loop's per-iteration sleep(4)); Tick() counts it down. */
	Waiting,
	/** Paused until the host calls Resume() (a message on screen, a battle, a map move, choices). */
	Suspended,
	/** Ran to the end (or cmd_ret at the top level). */
	Finished,
	/** Stopped on an error; GetError() says why. Never continues silently. */
	Error,
};

/**
 * The game world around the interpreter. Commands that present or move things (messages, camera, battles, sound,
 * screen effects...) go to the host; the interpreter itself runs only the logic, as RPGEventRunner does.
 */
class ROKUGANTRAVELER_API ITravelerEventHost
{
public:
	virtual ~ITravelerEventHost() = default;

	/**
	 * A presentation or world command (see FTravelerEventRunner::IsHostCommand). Cmd is the command table after
	 * `_var` substitution. Return true if it's done; false to suspend the event until Runner.Resume().
	 */
	virtual bool HandleCommand(FTravelerEventRunner& Runner, const FString& CmdName, const FTravelerValue& Cmd) = 0;

	/**
	 * cmd_choices. Return the chosen index now, or an unset optional to suspend until Runner.Resume(index).
	 * An index without a branch (such as a cancel) runs no branch, like the original's switch.
	 */
	virtual TOptional<FTravelerValue> ShowChoices(FTravelerEventRunner& Runner, const FTravelerValue& Cmd) = 0;

	/** After a party change (memberop); the original swaps the walking character model here. */
	virtual void OnPartyChanged(FTravelerEventRunner& Runner) {}
};

/**
 * Port of RPGEventRunner + RPGEventCompiler (src/rpg/RPGEvent.sk) as an interpreter over the original command
 * tables. The original compiles a command block to a Squirrel coroutine; this walks the same blocks with an explicit
 * frame stack, so an event can pause at any command and resume later.
 *
 * Variables: W, X, Y, Z are work variables (per block run), A-D event variables (owned by the caller: the stage
 * event, or a macro's mvarmap entry); everything else goes to the game state (G..., MONEY, ...).
 */
class ROKUGANTRAVELER_API FTravelerEventRunner
{
public:
	FTravelerEventRunner(const FTravelerDatabase& InDatabase, FTravelerGameState& InState, ITravelerEventHost& InHost);

	/**
	 * Start running a command block (an array of command tables). EventVars is this event's A-D storage; it must
	 * outlive the run. EventId and MapId identify the event for portals (RETPORTAL).
	 */
	void Start(const FTravelerValue& CommandBlock, FTravelerValue::FTable& EventVars, const FString& EventId = FString(), const FString& MapId = FString());

	/** Run until the event pauses, finishes or fails. */
	ETravelerRunStatus Step();

	/** Advance a Waiting event by DeltaMs; returns true once the wait is over (call Step() again). */
	bool Tick(double DeltaMs);

	/** Continue a Suspended event; Result is the choice index for cmd_choices (ignored otherwise). */
	void Resume(const FTravelerValue& Result = FTravelerValue());

	ETravelerRunStatus GetStatus() const { return Status; }
	const FString& GetError() const { return Error; }
	double GetWaitRemainingMs() const { return WaitRemainingMs; }
	const FString& GetEventId() const { return EventId; }
	const FString& GetMapId() const { return MapId; }

	// ------------------------------------------------------------------------------------------ variables

	/** RPGEventRunner._get: work variable, else event variable, else game variable (a null value falls through). */
	bool GetVar(const FString& Key, FTravelerValue& Out);
	/** RPGEventRunner._set: the first scope that has the key. Returns false only on an error (see GetError). */
	bool SetVar(const FString& Key, const FTravelerValue& Value);
	/** ::getvar(v, runner): literal ('.' or '\'' prefix), script (tab or CR prefix), variable name, or constant. */
	bool EvalVar(const FTravelerValue& Var, FTravelerValue& Out);
	/** ::reqchk(reqs, runner). */
	bool CheckRequirements(const FTravelerValue& Reqs, bool& bOut);
	/** ::valcmp(l, op, r). */
	bool CompareValues(const FTravelerValue& L, const FString& Op, const FTravelerValue& R, bool& bOut);

	/** Commands whose effect belongs to the host (presentation, movement, battles, sound). */
	static bool IsHostCommand(const FString& CmdName);
	/** Every command the interpreter knows, ported or not (anything else in the data is an error). */
	static bool IsKnownCommand(const FString& CmdName);

private:
	struct FFrame
	{
		enum class EKind : uint8 { Block, Loop };
		FTravelerValue Block;	// array of command tables
		int32 Next = 0;
		EKind Kind = EKind::Block;
		FTravelerValue Reqs;	// Loop: the condition re-checked after each pass
	};

	/** One RPGEventCompiler function: a block run with its own work variables (the event body, or a macro). */
	struct FContext
	{
		FTravelerValue::FTable WorkVars;
		FTravelerValue::FTable* EventVars = nullptr;
		TArray<FFrame> Frames;
		/** Macro call: the caller's variable that receives this run's W (cmd_macro retvar); empty if none. */
		FString RetVar;
	};

	enum class EPending : uint8 { None, Host, Choice, LoopCheck };

	bool Fail(const FString& Message);
	bool RunCommand(const FTravelerValue& Cmd);
	bool ExecCommand(const FString& Name, const FTravelerValue& Cmd);
	void EndContext();
	bool Jump(const FString& Label);

	bool CmdCompute(const FTravelerValue& Cmd);
	bool CmdArrayOp(const FTravelerValue& Cmd);
	bool CmdTableOp(const FTravelerValue& Cmd);
	bool CmdMacro(const FTravelerValue& Cmd);
	bool CmdMoneyOp(const FTravelerValue& Cmd);
	bool CmdItemOp(const FTravelerValue& Cmd);
	bool CmdMemberOp(const FTravelerValue& Cmd);
	bool CmdMapMove(const FTravelerValue& Cmd);
	bool SetError(int64 Code);

	const FTravelerDatabase& Database;
	FTravelerGameState& State;
	ITravelerEventHost& Host;

	TArray<FContext> Contexts;
	ETravelerRunStatus Status = ETravelerRunStatus::Idle;
	EPending Pending = EPending::None;
	/** cmd_choices waiting for its index: the command, to pick the branch on Resume. */
	FTravelerValue PendingChoices;
	double WaitRemainingMs = 0.0;
	FString Error;
	FString EventId;
	FString MapId;
};
