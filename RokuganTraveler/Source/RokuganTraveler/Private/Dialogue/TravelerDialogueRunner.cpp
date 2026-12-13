#include "Dialogue/TravelerDialogueRunner.h"

#include "Game/TravelerSession.h"

const FName UTravelerDialogueRunner::BattleWonFlag(TEXT("Battle.Won"));

bool UTravelerDialogueRunner::Start(UTravelerDialogue* InDialogue, UTravelerSession* InSession)
{
	if (State != ETravelerDialogueState::Idle)
	{
		Finish(false, TEXT("Replaced by another conversation"));
	}
	Dialogue = InDialogue;
	Session = InSession;
	Error.Reset();
	SilentSteps = 0;
	if (!Dialogue || !Session)
	{
		Finish(false, TEXT("No dialogue or session"));
		return false;
	}
	if (!GoTo(Dialogue->StartNode))
	{
		return false;
	}
	Proceed();
	return State != ETravelerDialogueState::Idle;
}

bool UTravelerDialogueRunner::Advance()
{
	if (State != ETravelerDialogueState::Line)
	{
		return false;
	}
	Proceed();
	return true;
}

bool UTravelerDialogueRunner::FinishBattle(bool bWon)
{
	if (State != ETravelerDialogueState::Battle)
	{
		return false;
	}
	Session->SetFlag(BattleWonFlag, bWon ? 1 : 0);
	bBattleDone = true;
	SilentSteps = 0;
	State = ETravelerDialogueState::Line;
	Proceed();
	return true;
}

UTravelerEncounterDefinition* UTravelerDialogueRunner::GetPendingBattle() const
{
	return State == ETravelerDialogueState::Battle ? CurrentNode().Battle.Get() : nullptr;
}

bool UTravelerDialogueRunner::Choose(int32 Index)
{
	if (State != ETravelerDialogueState::Choice || !ShownChoices.IsValidIndex(Index))
	{
		return false;
	}
	const FTravelerDialogueChoice& Choice = CurrentNode().Choices[ShownChoices[Index]];
	for (const FTravelerEffect& Effect : Choice.Effects)
	{
		Effect.Apply(*Session);
	}
	ShownChoices.Reset();
	SilentSteps = 0;
	if (GoTo(Choice.Next))
	{
		Proceed();
	}
	return true;
}

void UTravelerDialogueRunner::Stop()
{
	if (State != ETravelerDialogueState::Idle)
	{
		Finish(false, TEXT("Stopped"));
	}
}

FTravelerDialogueLine UTravelerDialogueRunner::GetCurrentLine() const
{
	if (State == ETravelerDialogueState::Line)
	{
		return CurrentNode().Lines[LineIndex];
	}
	return FTravelerDialogueLine();
}

TArray<FText> UTravelerDialogueRunner::GetChoices() const
{
	TArray<FText> Texts;
	if (State == ETravelerDialogueState::Choice)
	{
		for (int32 Index : ShownChoices)
		{
			Texts.Add(CurrentNode().Choices[Index].Text);
		}
	}
	return Texts;
}

bool UTravelerDialogueRunner::GoTo(FName Id)
{
	if (Id.IsNone())
	{
		Finish(true);
		return false;
	}
	const int32 Index = Dialogue->Nodes.IndexOfByPredicate([Id](const FTravelerDialogueNode& Node) { return Node.Id == Id; });
	if (Index == INDEX_NONE)
	{
		Finish(false, FString::Printf(TEXT("%s: node %s doesn't exist"), *Dialogue->GetName(), *Id.ToString()));
		return false;
	}
	if (++SilentSteps > MaxSilentSteps)
	{
		Finish(false, FString::Printf(TEXT("%s: %d node changes with nothing to show (a loop at node %s)"), *Dialogue->GetName(),
			MaxSilentSteps, *Id.ToString()));
		return false;
	}
	NodeIndex = Index;
	LineIndex = INDEX_NONE;
	bBattleDone = false;
	State = ETravelerDialogueState::Line;
	return true;
}

void UTravelerDialogueRunner::Proceed()
{
	while (true)
	{
		const FTravelerDialogueNode& Node = CurrentNode();

		for (int32 i = LineIndex + 1; i < Node.Lines.Num(); ++i)
		{
			const FTravelerDialogueLine& Line = Node.Lines[i];
			if (!FTravelerCondition::AllPass(Line.Conditions, *Session))
			{
				continue;
			}
			LineIndex = i;
			SilentSteps = 0;
			for (const FTravelerEffect& Effect : Line.Effects)
			{
				Effect.Apply(*Session);
			}
			State = ETravelerDialogueState::Line;
			OnLine.Broadcast(Line);
			return;
		}
		LineIndex = Node.Lines.Num();

		if (Node.Battle && !bBattleDone)
		{
			SilentSteps = 0;
			State = ETravelerDialogueState::Battle;
			OnBattle.Broadcast(Node.Battle);
			return;
		}

		FName Next = Node.Next;
		bool bBranched = false;
		for (const FTravelerDialogueBranch& Branch : Node.Branches)
		{
			if (FTravelerCondition::AllPass(Branch.Conditions, *Session))
			{
				Next = Branch.Next;
				bBranched = true;
				break;
			}
		}
		if (!bBranched)
		{
			ShownChoices.Reset();
			for (int32 i = 0; i < Node.Choices.Num(); ++i)
			{
				if (FTravelerCondition::AllPass(Node.Choices[i].Conditions, *Session))
				{
					ShownChoices.Add(i);
				}
			}
			if (ShownChoices.Num() > 0)
			{
				SilentSteps = 0;
				State = ETravelerDialogueState::Choice;
				OnChoices.Broadcast(GetChoices());
				return;
			}
		}
		if (!GoTo(Next))
		{
			return;
		}
	}
}

void UTravelerDialogueRunner::Finish(bool bCompleted, const FString& Reason)
{
	State = ETravelerDialogueState::Idle;
	NodeIndex = INDEX_NONE;
	LineIndex = INDEX_NONE;
	ShownChoices.Reset();
	Error = Reason;
	OnFinished.Broadcast(bCompleted);
}
