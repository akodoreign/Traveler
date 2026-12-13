// Phase 2 tests: dialogue conditions, effects, validation and the runner.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Dialogue/TravelerDialogue.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Game/TravelerSession.h"

namespace TravelerDialogueTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	struct FFixture
	{
		TArray<UObject*> Rooted;

		~FFixture()
		{
			for (UObject* Object : Rooted)
			{
				Object->RemoveFromRoot();
			}
		}

		template <typename T>
		T* Make(const TCHAR* Name)
		{
			T* Object = NewObject<T>(GetTransientPackage(), MakeUniqueObjectName(GetTransientPackage(), T::StaticClass(), FName(Name)));
			Object->AddToRoot();
			Rooted.Add(Object);
			return Object;
		}
	};

	FTravelerDialogueLine Line(const TCHAR* Text, UTravelerCharacterDefinition* Speaker = nullptr, ETravelerEmotion Emotion = ETravelerEmotion::Neutral)
	{
		FTravelerDialogueLine L;
		L.Text = FText::FromString(Text);
		L.Speaker = Speaker;
		L.Emotion = Emotion;
		return L;
	}

	FTravelerCondition FlagIs(FName Flag, ETravelerCompare Compare, int32 Value)
	{
		FTravelerCondition C;
		C.Type = ETravelerConditionType::Flag;
		C.Flag = Flag;
		C.Compare = Compare;
		C.Value = Value;
		return C;
	}

	FTravelerEffect SetFlag(FName Flag, int32 Value = 1)
	{
		FTravelerEffect E;
		E.Type = ETravelerEffectType::SetFlag;
		E.Flag = Flag;
		E.Value = Value;
		return E;
	}

	FTravelerDialogueChoice Choice(const TCHAR* Text, FName Next)
	{
		FTravelerDialogueChoice C;
		C.Text = FText::FromString(Text);
		C.Next = Next;
		return C;
	}

	FTravelerDialogueNode& AddNode(UTravelerDialogue* D, FName Id)
	{
		FTravelerDialogueNode& Node = D->Nodes.AddDefaulted_GetRef();
		Node.Id = Id;
		if (D->StartNode.IsNone())
		{
			D->StartNode = Id;
		}
		return Node;
	}
}

namespace TravelerDialogueTests
{

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerConditionTest, "Traveler.Dialogue.Conditions", Flags)
bool FTravelerConditionTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Make<UTravelerSession>(TEXT("Session"));
	UTravelerCharacterDefinition* Natsuko = F.Make<UTravelerCharacterDefinition>(TEXT("Natsuko"));
	UTravelerCharacterDefinition* Rensei = F.Make<UTravelerCharacterDefinition>(TEXT("Rensei"));
	UTravelerItemDefinition* Katana = F.Make<UTravelerItemDefinition>(TEXT("Katana"));
	Katana->Category = ETravelerItemCategory::Equipment;
	Katana->EquipType = ETravelerEquipType::Katana;
	Natsuko->StartingEquipment.Add(ETravelerEquipSlot::Weapon, Katana);
	S->JoinParty(Natsuko);
	S->SetFlag(TEXT("Chapter"), 3);
	S->AddMoney(50);

	FTravelerCondition Default;
	Default.Flag = TEXT("Chapter");
	TestTrue(TEXT("default condition: flag is set"), Default.Evaluate(*S));
	Default.Flag = TEXT("Unset");
	TestFalse(TEXT("default condition on an unset flag"), Default.Evaluate(*S));

	TestTrue(TEXT("=="), FlagIs(TEXT("Chapter"), ETravelerCompare::Equal, 3).Evaluate(*S));
	TestFalse(TEXT("!="), FlagIs(TEXT("Chapter"), ETravelerCompare::NotEqual, 3).Evaluate(*S));
	TestTrue(TEXT("<"), FlagIs(TEXT("Chapter"), ETravelerCompare::Less, 4).Evaluate(*S));
	TestFalse(TEXT("< equal"), FlagIs(TEXT("Chapter"), ETravelerCompare::Less, 3).Evaluate(*S));
	TestTrue(TEXT("<="), FlagIs(TEXT("Chapter"), ETravelerCompare::LessOrEqual, 3).Evaluate(*S));
	TestTrue(TEXT(">"), FlagIs(TEXT("Chapter"), ETravelerCompare::Greater, 2).Evaluate(*S));
	TestTrue(TEXT(">="), FlagIs(TEXT("Chapter"), ETravelerCompare::GreaterOrEqual, 3).Evaluate(*S));
	FTravelerCondition Not = FlagIs(TEXT("Chapter"), ETravelerCompare::Equal, 3);
	Not.bNot = true;
	TestFalse(TEXT("not"), Not.Evaluate(*S));

	FTravelerCondition Owns;
	Owns.Type = ETravelerConditionType::ItemCount;
	Owns.Item = Katana;
	Owns.Compare = ETravelerCompare::GreaterOrEqual;
	Owns.Value = 1;
	TestTrue(TEXT("item count includes what the party wears"), Owns.Evaluate(*S));

	FTravelerCondition Rich;
	Rich.Type = ETravelerConditionType::Money;
	Rich.Compare = ETravelerCompare::GreaterOrEqual;
	Rich.Value = 51;
	TestFalse(TEXT("money"), Rich.Evaluate(*S));

	FTravelerCondition InParty;
	InParty.Type = ETravelerConditionType::InParty;
	InParty.Character = Natsuko;
	TestTrue(TEXT("in party"), InParty.Evaluate(*S));
	InParty.Character = Rensei;
	TestFalse(TEXT("not in party"), InParty.Evaluate(*S));

	TestTrue(TEXT("an empty list passes"), FTravelerCondition::AllPass({}, *S));
	TestFalse(TEXT("all must pass"), FTravelerCondition::AllPass({Default, InParty}, *S));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerEffectTest, "Traveler.Dialogue.Effects", Flags)
bool FTravelerEffectTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Make<UTravelerSession>(TEXT("Session"));
	UTravelerCharacterDefinition* Natsuko = F.Make<UTravelerCharacterDefinition>(TEXT("Natsuko"));
	UTravelerCharacterDefinition* Rensei = F.Make<UTravelerCharacterDefinition>(TEXT("Rensei"));
	UTravelerItemDefinition* Rice = F.Make<UTravelerItemDefinition>(TEXT("Rice"));

	TestTrue(TEXT("set flag"), SetFlag(TEXT("Met"), 2).Apply(*S));
	TestEqual(TEXT("flag set"), S->GetFlag(TEXT("Met")), 2);
	FTravelerEffect Add;
	Add.Type = ETravelerEffectType::AddToFlag;
	Add.Flag = TEXT("Met");
	Add.Value = 5;
	Add.Apply(*S);
	TestEqual(TEXT("flag added"), S->GetFlag(TEXT("Met")), 7);

	FTravelerEffect Give;
	Give.Type = ETravelerEffectType::GiveItem;
	Give.Item = Rice;
	Give.Value = 3;
	TestTrue(TEXT("give"), Give.Apply(*S));
	FTravelerEffect Take = Give;
	Take.Type = ETravelerEffectType::TakeItem;
	Take.Value = 4;
	TestFalse(TEXT("can't take more than held"), Take.Apply(*S));
	TestEqual(TEXT("nothing taken"), S->CountItem(Rice), 3);
	Take.Value = 3;
	TestTrue(TEXT("take"), Take.Apply(*S));
	TestEqual(TEXT("taken"), S->CountItem(Rice), 0);

	FTravelerEffect Money;
	Money.Type = ETravelerEffectType::AddMoney;
	Money.Value = 30;
	Money.Apply(*S);
	TestEqual(TEXT("money"), S->GetMoney(), 30);

	FTravelerEffect Join;
	Join.Type = ETravelerEffectType::JoinParty;
	Join.Character = Natsuko;
	TestTrue(TEXT("join"), Join.Apply(*S));
	TestTrue(TEXT("joining again is fine"), Join.Apply(*S));
	FTravelerEffect Leave;
	Leave.Type = ETravelerEffectType::LeaveParty;
	Leave.Character = Natsuko;
	TestFalse(TEXT("the last member can't leave"), Leave.Apply(*S));
	Join.Character = Rensei;
	Join.Apply(*S);
	TestTrue(TEXT("leave"), Leave.Apply(*S));
	TestTrue(TEXT("leaving when already gone is fine"), Leave.Apply(*S));
	TestEqual(TEXT("Rensei leads"), S->GetLeader(), Rensei);

	FTravelerEffect Broken;
	Broken.Type = ETravelerEffectType::GiveItem;
	TestFalse(TEXT("an item effect without an item does nothing"), Broken.Apply(*S));
	TestFalse(TEXT("and is reported"), Broken.Validate().IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDialogueFlowTest, "Traveler.Dialogue.Flow", Flags)
bool FTravelerDialogueFlowTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Make<UTravelerSession>(TEXT("Session"));
	UTravelerCharacterDefinition* Natsuko = F.Make<UTravelerCharacterDefinition>(TEXT("Natsuko"));
	UTravelerCharacterDefinition* Rensei = F.Make<UTravelerCharacterDefinition>(TEXT("Rensei"));
	UTravelerItemDefinition* Rice = F.Make<UTravelerItemDefinition>(TEXT("Rice"));
	S->JoinParty(Natsuko);

	// greet: a line, a line only for repeat visits, then branch on whether Rensei was met before.
	// first: introduction, joins, then choices (one hidden without money).
	UTravelerDialogue* D = F.Make<UTravelerDialogue>(TEXT("Dialogue"));
	{
		FTravelerDialogueNode& Greet = AddNode(D, TEXT("greet"));
		Greet.Lines.Add(Line(TEXT("Hello, traveler."), Rensei, ETravelerEmotion::Happy));
		FTravelerDialogueLine Again = Line(TEXT("Back again?"), Rensei);
		Again.Conditions.Add(FlagIs(TEXT("MetRensei"), ETravelerCompare::NotEqual, 0));
		Greet.Lines.Add(Again);
		FTravelerDialogueBranch Met;
		Met.Conditions.Add(FlagIs(TEXT("MetRensei"), ETravelerCompare::NotEqual, 0));
		Met.Next = TEXT("bye");
		Greet.Branches.Add(Met);
		Greet.Next = TEXT("first");

		FTravelerDialogueNode& First = AddNode(D, TEXT("first"));
		FTravelerDialogueLine Intro = Line(TEXT("I am Kakita Rensei."), Rensei);
		Intro.Effects.Add(SetFlag(TEXT("MetRensei")));
		FTravelerEffect Join;
		Join.Type = ETravelerEffectType::JoinParty;
		Join.Character = Rensei;
		Intro.Effects.Add(Join);
		First.Lines.Add(Intro);
		FTravelerDialogueChoice Buy = Choice(TEXT("Buy rice (10 zeni)"), TEXT("bye"));
		FTravelerCondition CanPay;
		CanPay.Type = ETravelerConditionType::Money;
		CanPay.Compare = ETravelerCompare::GreaterOrEqual;
		CanPay.Value = 10;
		Buy.Conditions.Add(CanPay);
		FTravelerEffect Pay;
		Pay.Type = ETravelerEffectType::AddMoney;
		Pay.Value = -10;
		FTravelerEffect GetRice;
		GetRice.Type = ETravelerEffectType::GiveItem;
		GetRice.Item = Rice;
		Buy.Effects = {Pay, GetRice};
		First.Choices.Add(Buy);
		First.Choices.Add(Choice(TEXT("Walk on"), NAME_None));
		First.Choices.Add(Choice(TEXT("Ask about the road"), TEXT("road")));

		FTravelerDialogueNode& Road = AddNode(D, TEXT("road"));
		Road.Lines.Add(Line(TEXT("Bandits, to the north."), Rensei, ETravelerEmotion::Worried));
		Road.Next = TEXT("bye");

		FTravelerDialogueNode& Bye = AddNode(D, TEXT("bye"));
		Bye.Lines.Add(Line(TEXT("Safe travels."), Rensei));
	}
	TestEqual(TEXT("the sample dialogue is valid"), D->Validate().Num(), 0);

	UTravelerDialogueRunner* R = F.Make<UTravelerDialogueRunner>(TEXT("Runner"));
	TestFalse(TEXT("can't advance before starting"), R->Advance());

	// First visit, no money: the buy choice is hidden.
	TestTrue(TEXT("starts"), R->Start(D, S));
	TestEqual(TEXT("first line"), R->GetCurrentLine().Text.ToString(), FString(TEXT("Hello, traveler.")));
	TestEqual(TEXT("speaker"), R->GetCurrentLine().Speaker.Get(), Rensei);
	TestEqual(TEXT("emotion"), R->GetCurrentLine().Emotion, ETravelerEmotion::Happy);
	TestFalse(TEXT("can't choose during a line"), R->Choose(0));
	R->Advance();
	TestEqual(TEXT("repeat-visit line skipped, no branch, on to the introduction"), R->GetCurrentLine().Text.ToString(),
		FString(TEXT("I am Kakita Rensei.")));
	TestTrue(TEXT("the line's effects applied as it showed"), S->IsFlagSet(TEXT("MetRensei")));
	TestTrue(TEXT("Rensei joined"), S->IsInParty(Rensei));
	R->Advance();
	TestEqual(TEXT("choices"), R->GetState(), ETravelerDialogueState::Choice);
	TestEqual(TEXT("buy is hidden without money"), R->GetChoices().Num(), 2);
	TestEqual(TEXT("first shown choice"), R->GetChoices()[0].ToString(), FString(TEXT("Walk on")));
	TestFalse(TEXT("advance does nothing at a choice"), R->Advance());
	TestFalse(TEXT("out of range choice"), R->Choose(2));
	TestTrue(TEXT("ask about the road"), R->Choose(1));
	TestEqual(TEXT("road line"), R->GetCurrentLine().Text.ToString(), FString(TEXT("Bandits, to the north.")));
	R->Advance();
	TestEqual(TEXT("node Next"), R->GetCurrentLine().Text.ToString(), FString(TEXT("Safe travels.")));
	R->Advance();
	TestEqual(TEXT("finished"), R->GetState(), ETravelerDialogueState::Idle);
	TestTrue(TEXT("finished without error"), R->GetError().IsEmpty());

	// Second visit with money: repeat line shows, the branch skips the introduction.
	S->AddMoney(25);
	R->Start(D, S);
	R->Advance();
	TestEqual(TEXT("repeat-visit line"), R->GetCurrentLine().Text.ToString(), FString(TEXT("Back again?")));
	R->Advance();
	TestEqual(TEXT("branch to bye"), R->GetCurrentLine().Text.ToString(), FString(TEXT("Safe travels.")));
	R->Advance();

	// Third visit: clear the flag to reach the choices with money; buying applies the choice's effects.
	S->SetFlag(TEXT("MetRensei"), 0);
	R->Start(D, S);
	R->Advance();
	R->Advance();
	TestEqual(TEXT("buy now offered"), R->GetChoices().Num(), 3);
	R->Choose(0);
	TestEqual(TEXT("paid"), S->GetMoney(), 15);
	TestEqual(TEXT("got rice"), S->CountItem(Rice), 1);
	R->Advance();

	// Choosing "Walk on" ends at once.
	S->SetFlag(TEXT("MetRensei"), 0);
	R->Start(D, S);
	R->Advance();
	R->Advance();
	R->Choose(1);
	TestEqual(TEXT("a None choice ends the conversation"), R->GetState(), ETravelerDialogueState::Idle);
	TestTrue(TEXT("completed"), R->GetError().IsEmpty());

	// Stop mid-conversation.
	R->Start(D, S);
	R->Stop();
	TestEqual(TEXT("stopped"), R->GetState(), ETravelerDialogueState::Idle);
	TestFalse(TEXT("stop is reported"), R->GetError().IsEmpty());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDialogueErrorsTest, "Traveler.Dialogue.Errors", Flags)
bool FTravelerDialogueErrorsTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Make<UTravelerSession>(TEXT("Session"));
	UTravelerDialogueRunner* R = F.Make<UTravelerDialogueRunner>(TEXT("Runner"));

	TestFalse(TEXT("no dialogue"), R->Start(nullptr, S));
	TestFalse(TEXT("reported"), R->GetError().IsEmpty());

	UTravelerDialogue* Missing = F.Make<UTravelerDialogue>(TEXT("Missing"));
	AddNode(Missing, TEXT("a")).Next = TEXT("nowhere");
	TestFalse(TEXT("a broken link ends the conversation"), R->Start(Missing, S));
	TestTrue(TEXT("naming the node"), R->GetError().Contains(TEXT("nowhere")));

	UTravelerDialogue* Loop = F.Make<UTravelerDialogue>(TEXT("Loop"));
	AddNode(Loop, TEXT("a")).Next = TEXT("b");
	FTravelerDialogueNode& B = AddNode(Loop, TEXT("b"));
	FTravelerDialogueLine Hidden = Line(TEXT("never shown"));
	Hidden.Conditions.Add(FlagIs(TEXT("Never"), ETravelerCompare::NotEqual, 0));
	B.Lines.Add(Hidden);
	B.Next = TEXT("a");
	TestFalse(TEXT("a silent loop ends instead of hanging"), R->Start(Loop, S));
	TestTrue(TEXT("reported as a loop"), R->GetError().Contains(TEXT("loop")));

	UTravelerDialogue* Silent = F.Make<UTravelerDialogue>(TEXT("Silent"));
	AddNode(Silent, TEXT("a")).Lines.Add(Hidden);
	TestFalse(TEXT("a dialogue with nothing to show doesn't start"), R->Start(Silent, S));
	TestTrue(TEXT("but that isn't an error"), R->GetError().IsEmpty());

	// Validation catches every authoring mistake.
	UTravelerDialogue* Bad = F.Make<UTravelerDialogue>(TEXT("Bad"));
	Bad->StartNode = TEXT("start");
	AddNode(Bad, TEXT("dup")).Lines.Add(Line(TEXT("one")));
	AddNode(Bad, TEXT("dup")).Lines.Add(Line(TEXT("two")));       // duplicate id
	AddNode(Bad, NAME_None).Lines.Add(Line(TEXT("three")));       // no id
	AddNode(Bad, TEXT("empty"));                                  // empty node
	FTravelerDialogueNode& Messy = AddNode(Bad, TEXT("messy"));
	Messy.Lines.Add(Line(TEXT("  ")));                            // blank text
	FTravelerDialogueLine Odd = Line(TEXT("odd"));
	Odd.Conditions.Add(FTravelerCondition());                     // flag condition without a flag
	FTravelerEffect NoItem;
	NoItem.Type = ETravelerEffectType::TakeItem;
	Odd.Effects.Add(NoItem);                                      // item effect without an item
	FTravelerStageCue NoTarget;
	Odd.Cues.Add(NoTarget);                                       // camera cue without a target
	Messy.Lines.Add(Odd);
	Messy.Choices.Add(Choice(TEXT(""), TEXT("gone")));            // blank choice and a missing link
	Messy.Next = TEXT("also_gone");                               // missing link
	const TArray<FString> Problems = Bad->Validate();
	for (const FString& P : Problems)
	{
		AddInfo(P);
	}
	TestEqual(TEXT("missing start, dup id, no id, empty node, blank line, condition, effect, cue, blank choice, 2 links"),
		Problems.Num(), 11);
	return true;
}

} // namespace TravelerDialogueTests

#endif
