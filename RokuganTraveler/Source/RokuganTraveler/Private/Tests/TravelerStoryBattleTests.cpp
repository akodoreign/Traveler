// Phase 5 tests: battles started from dialogue, and experience.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Battle/TravelerBattleTypes.h"
#include "Data/TravelerCharacterDefinition.h"
#include "Dialogue/TravelerDialogue.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Dialogue/TravelerMessagePresenter.h"
#include "Game/TravelerSession.h"

namespace TravelerStoryBattleTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	template <typename T>
	T* Make(TArray<UObject*>& Rooted)
	{
		T* Object = NewObject<T>();
		Object->AddToRoot();
		Rooted.Add(Object);
		return Object;
	}

	FTravelerDialogueLine Line(const TCHAR* Text)
	{
		FTravelerDialogueLine L;
		L.Text = FText::FromString(Text);
		return L;
	}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDialogueBattleTest, "Traveler.Dialogue.Battle", Flags)
bool FTravelerDialogueBattleTest::RunTest(const FString& Parameters)
{
	TArray<UObject*> Rooted;
	UTravelerSession* S = Make<UTravelerSession>(Rooted);
	UTravelerEncounterDefinition* Raid = Make<UTravelerEncounterDefinition>(Rooted);
	UTravelerDialogue* D = Make<UTravelerDialogue>(Rooted);
	D->StartNode = TEXT("wall");
	{
		FTravelerDialogueNode& Wall = D->Nodes.AddDefaulted_GetRef();
		Wall.Id = TEXT("wall");
		Wall.Lines.Add(Line(TEXT("Hooks on the parapet!")));
		Wall.Battle = Raid;
		FTravelerDialogueBranch Won;
		FTravelerCondition WonIt;
		WonIt.Flag = UTravelerDialogueRunner::BattleWonFlag;
		Won.Conditions.Add(WonIt);
		Won.Next = TEXT("after");
		Wall.Branches.Add(Won);
		Wall.Next = TEXT("fallen");
		FTravelerDialogueNode& After = D->Nodes.AddDefaulted_GetRef();
		After.Id = TEXT("after");
		After.Lines.Add(Line(TEXT("The hat drifts down.")));
		FTravelerDialogueNode& Fallen = D->Nodes.AddDefaulted_GetRef();
		Fallen.Id = TEXT("fallen");
		Fallen.Lines.Add(Line(TEXT("The Wall holds without you.")));
	}
	TestEqual(TEXT("valid"), D->Validate().Num(), 0);

	UTravelerDialogueRunner* R = Make<UTravelerDialogueRunner>(Rooted);
	UTravelerMessagePresenter* P = Make<UTravelerMessagePresenter>(Rooted);
	P->CharactersPerSecond = 0.f;
	P->Bind(R);

	R->Start(D, S);
	TestNull(TEXT("no battle during the lines"), R->GetPendingBattle());
	TestFalse(TEXT("can't finish a battle that isn't happening"), R->FinishBattle(true));
	R->Advance();
	TestEqual(TEXT("the battle starts after the node's lines"), R->GetState(), ETravelerDialogueState::Battle);
	TestEqual(TEXT("the encounter"), R->GetPendingBattle(), Raid);
	TestFalse(TEXT("the message window steps aside"), P->IsVisible());
	TestFalse(TEXT("advance does nothing mid-battle"), R->Advance());
	TestTrue(TEXT("won"), R->FinishBattle(true));
	TestEqual(TEXT("the won branch"), R->GetCurrentLine().Text.ToString(), FString(TEXT("The hat drifts down.")));
	TestTrue(TEXT("window back"), P->IsVisible());
	TestEqual(TEXT("flag"), S->GetFlag(UTravelerDialogueRunner::BattleWonFlag), 1);
	R->Advance();
	TestEqual(TEXT("done"), R->GetState(), ETravelerDialogueState::Idle);

	R->Start(D, S);
	R->Advance();
	R->FinishBattle(false);
	TestEqual(TEXT("the lost branch"), R->GetCurrentLine().Text.ToString(), FString(TEXT("The Wall holds without you.")));
	TestEqual(TEXT("flag cleared"), S->GetFlag(UTravelerDialogueRunner::BattleWonFlag), 0);

	for (UObject* O : Rooted)
	{
		O->RemoveFromRoot();
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerExperienceTest, "Traveler.Core.Experience", Flags)
bool FTravelerExperienceTest::RunTest(const FString& Parameters)
{
	TestEqual(TEXT("level 1 needs nothing"), UTravelerSession::ExperienceForLevel(1), 0LL);
	TestEqual(TEXT("level 2"), UTravelerSession::ExperienceForLevel(2), 20LL);
	TestEqual(TEXT("level 3"), UTravelerSession::ExperienceForLevel(3), 60LL);
	TestEqual(TEXT("level 10"), UTravelerSession::ExperienceForLevel(10), 900LL);

	TArray<UObject*> Rooted;
	UTravelerSession* S = Make<UTravelerSession>(Rooted);
	UTravelerCharacterDefinition* A = Make<UTravelerCharacterDefinition>(Rooted);
	UTravelerCharacterDefinition* B = Make<UTravelerCharacterDefinition>(Rooted);
	UTravelerCharacterDefinition* Away = Make<UTravelerCharacterDefinition>(Rooted);
	B->MaxLevel = 2;
	S->JoinParty(A);
	S->JoinParty(B);
	S->FindOrAddCharacter(Away);

	TestEqual(TEXT("nobody levels on 19"), S->AwardExperience(19).Num(), 0);
	TestEqual(TEXT("both level on the 20th point"), S->AwardExperience(1).Num(), 2);
	S->AwardExperience(1000);
	FTravelerCharacterState State;
	S->GetCharacterState(A, State);
	TestEqual(TEXT("1020 experience is level 10 (900 <= 1020 < 1100)"), State.Level, 10);
	S->GetCharacterState(B, State);
	TestEqual(TEXT("capped at max level"), State.Level, 2);
	S->GetCharacterState(Away, State);
	TestEqual(TEXT("absent members get nothing"), State.Experience, 0LL);
	TestEqual(TEXT("nothing for 0"), S->AwardExperience(0).Num(), 0);

	for (UObject* O : Rooted)
	{
		O->RemoveFromRoot();
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerJournalTest, "Traveler.Core.JournalAndChance", Flags)
bool FTravelerJournalTest::RunTest(const FString& Parameters)
{
	TArray<UObject*> Rooted;
	UTravelerSession* S = Make<UTravelerSession>(Rooted);
	UTravelerCharacterDefinition* Hero = Make<UTravelerCharacterDefinition>(Rooted);
	S->JoinParty(Hero);

	TestTrue(TEXT("no objective at first"), S->GetObjective().IsEmpty());
	FTravelerEffect Objective;
	Objective.Type = ETravelerEffectType::SetObjective;
	Objective.Text = FText::FromString(TEXT("Follow the nezumi."));
	TestTrue(TEXT("set objective"), Objective.Apply(*S));
	TestEqual(TEXT("objective"), S->GetObjective().ToString(), FString(TEXT("Follow the nezumi.")));

	FTravelerSessionSave Save;
	S->WriteSave(Save);
	UTravelerSession* L = Make<UTravelerSession>(Rooted);
	TArray<FString> Errors;
	TestTrue(TEXT("loads"), L->ReadSave(Save, Errors));
	TestEqual(TEXT("the objective is saved"), L->GetObjective().ToString(), FString(TEXT("Follow the nezumi.")));
	S->Reset();
	TestTrue(TEXT("a reset clears it"), S->GetObjective().IsEmpty());

	FTravelerCondition Never;
	Never.Type = ETravelerConditionType::Chance;
	Never.Value = 0;
	FTravelerCondition Always = Never;
	Always.Value = 100;
	bool bNeverFired = false;
	bool bAlwaysFailed = false;
	for (int32 i = 0; i < 200; ++i)
	{
		bNeverFired |= Never.Evaluate(*S);
		bAlwaysFailed |= !Always.Evaluate(*S);
	}
	TestFalse(TEXT("0% never passes"), bNeverFired);
	TestFalse(TEXT("100% always passes"), bAlwaysFailed);

	for (UObject* O : Rooted)
	{
		O->RemoveFromRoot();
	}
	return true;
}

} // namespace TravelerStoryBattleTests

#endif
