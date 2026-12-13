// Phase 2 tests: portraits and the message window's logic.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Data/TravelerCharacterDefinition.h"
#include "Dialogue/TravelerDialogue.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Dialogue/TravelerMessagePresenter.h"
#include "Engine/Texture2D.h"
#include "Game/TravelerSession.h"

namespace TravelerMessageTests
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

	/** A portrait reference by path; the texture needn't exist for lookups. */
	TSoftObjectPtr<UTexture2D> Pic(const TCHAR* Name)
	{
		return TSoftObjectPtr<UTexture2D>(FSoftObjectPath(FString::Printf(TEXT("/Game/Portraits/%s.%s"), Name, Name)));
	}

	FString PicName(const TSoftObjectPtr<UTexture2D>& Portrait)
	{
		return Portrait.IsNull() ? FString(TEXT("(none)")) : Portrait.ToSoftObjectPath().GetAssetName();
	}

	FTravelerDialogueLine Line(const TCHAR* Text, UTravelerCharacterDefinition* Speaker, ETravelerEmotion Emotion = ETravelerEmotion::Neutral)
	{
		FTravelerDialogueLine L;
		L.Text = FText::FromString(Text);
		L.Speaker = Speaker;
		L.Emotion = Emotion;
		return L;
	}
}

namespace TravelerMessageTests
{

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPortraitTest, "Traveler.Dialogue.Portraits", Flags)
bool FTravelerPortraitTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerCharacterDefinition* Gendo = F.Make<UTravelerCharacterDefinition>(TEXT("Gendo"));
	TestEqual(TEXT("no portraits at all"), PicName(Gendo->GetPortrait(ETravelerEmotion::Happy, NAME_None)), FString(TEXT("(none)")));

	Gendo->Portraits.ByEmotion.Add(ETravelerEmotion::Neutral, Pic(TEXT("gendo_neutral")));
	Gendo->Portraits.ByEmotion.Add(ETravelerEmotion::Angry, Pic(TEXT("gendo_angry")));
	FTravelerPortraitSet Court;
	Court.ByEmotion.Add(ETravelerEmotion::Neutral, Pic(TEXT("gendo_court_neutral")));
	Court.ByEmotion.Add(ETravelerEmotion::Happy, Pic(TEXT("gendo_court_happy")));
	Gendo->OutfitPortraits.Add(TEXT("Court"), Court);
	FTravelerPortraitSet Bath;
	Bath.ByEmotion.Add(ETravelerEmotion::Sad, Pic(TEXT("gendo_bath_sad")));
	Gendo->OutfitPortraits.Add(TEXT("Bath"), Bath);

	TestEqual(TEXT("everyday emotion"), PicName(Gendo->GetPortrait(ETravelerEmotion::Angry, NAME_None)), FString(TEXT("gendo_angry")));
	TestEqual(TEXT("missing everyday emotion falls back to neutral"), PicName(Gendo->GetPortrait(ETravelerEmotion::Hurt, NAME_None)),
		FString(TEXT("gendo_neutral")));
	TestEqual(TEXT("outfit emotion"), PicName(Gendo->GetPortrait(ETravelerEmotion::Happy, TEXT("Court"))), FString(TEXT("gendo_court_happy")));
	TestEqual(TEXT("outfit falls back to its own neutral first"), PicName(Gendo->GetPortrait(ETravelerEmotion::Angry, TEXT("Court"))),
		FString(TEXT("gendo_court_neutral")));
	TestEqual(TEXT("an outfit without neutral falls back to everyday"), PicName(Gendo->GetPortrait(ETravelerEmotion::Angry, TEXT("Bath"))),
		FString(TEXT("gendo_angry")));
	TestEqual(TEXT("unknown outfit uses everyday"), PicName(Gendo->GetPortrait(ETravelerEmotion::Angry, TEXT("Night"))),
		FString(TEXT("gendo_angry")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerMessagePresenterTest, "Traveler.Dialogue.MessageWindow", Flags)
bool FTravelerMessagePresenterTest::RunTest(const FString& Parameters)
{
	FFixture F;
	UTravelerSession* S = F.Make<UTravelerSession>(TEXT("Session"));
	UTravelerCharacterDefinition* Natsuko = F.Make<UTravelerCharacterDefinition>(TEXT("Natsuko"));
	Natsuko->DisplayName = FText::FromString(TEXT("Hiruma Natsuko"));
	Natsuko->Portraits.ByEmotion.Add(ETravelerEmotion::Neutral, Pic(TEXT("natsuko_neutral")));
	FTravelerPortraitSet Travel;
	Travel.ByEmotion.Add(ETravelerEmotion::Determined, Pic(TEXT("natsuko_travel_determined")));
	Natsuko->OutfitPortraits.Add(TEXT("Travel"), Travel);
	FTravelerPortraitSet Night;
	Night.ByEmotion.Add(ETravelerEmotion::Worried, Pic(TEXT("natsuko_night_worried")));
	Natsuko->OutfitPortraits.Add(TEXT("Night"), Night);

	UTravelerDialogue* D = F.Make<UTravelerDialogue>(TEXT("Dialogue"));
	D->StartNode = TEXT("a");
	D->Outfit = TEXT("Travel");
	FTravelerDialogueNode& A = D->Nodes.AddDefaulted_GetRef();
	A.Id = TEXT("a");
	A.Lines.Add(Line(TEXT("The road runs north."), nullptr));
	A.Lines.Add(Line(TEXT("Then we go north."), Natsuko, ETravelerEmotion::Determined));
	FTravelerDialogueLine Stranger = Line(TEXT("Who goes there?"), nullptr, ETravelerEmotion::Angry);
	Stranger.SpeakerName = FText::FromString(TEXT("???"));
	A.Lines.Add(Stranger);
	FTravelerDialogueLine Whisper = Line(TEXT("Quietly."), Natsuko, ETravelerEmotion::Worried);
	Whisper.Outfit = TEXT("Night");
	A.Lines.Add(Whisper);
	for (const TCHAR* Text : {TEXT("Fight"), TEXT("Talk"), TEXT("Run")})
	{
		FTravelerDialogueChoice& C = A.Choices.AddDefaulted_GetRef();
		C.Text = FText::FromString(Text);
		FTravelerEffect Mark;
		Mark.Type = ETravelerEffectType::SetFlag;
		Mark.Flag = FName(Text);
		C.Effects.Add(Mark);
	}
	TestEqual(TEXT("valid"), D->Validate().Num(), 0);

	UTravelerDialogueRunner* R = F.Make<UTravelerDialogueRunner>(TEXT("Runner"));
	UTravelerMessagePresenter* P = F.Make<UTravelerMessagePresenter>(TEXT("Presenter"));
	P->CharactersPerSecond = 10.f;
	P->Bind(R);
	TestFalse(TEXT("hidden before a conversation"), P->IsVisible());

	R->Start(D, S);
	TestTrue(TEXT("shown"), P->IsVisible());
	TestTrue(TEXT("narration"), P->GetView().bNarration);
	TestTrue(TEXT("no name for narration"), P->GetView().SpeakerName.IsEmpty());
	TestEqual(TEXT("nothing typed yet"), P->GetVisibleText(), FString());
	P->Tick(0.55f);
	TestEqual(TEXT("5 characters after 0.55 s at 10/s"), P->GetVisibleText(), FString(TEXT("The r")));
	P->Continue();
	TestTrue(TEXT("first continue shows the whole line"), P->IsFullyShown());
	TestEqual(TEXT("still the first line"), P->GetView().Text, FString(TEXT("The road runs north.")));
	P->Continue();
	TestEqual(TEXT("second continue moves on"), P->GetView().Text, FString(TEXT("Then we go north.")));
	TestEqual(TEXT("speaker name"), P->GetView().SpeakerName.ToString(), FString(TEXT("Hiruma Natsuko")));
	TestFalse(TEXT("not narration"), P->GetView().bNarration);
	TestEqual(TEXT("scene outfit portrait"), PicName(P->GetView().Portrait), FString(TEXT("natsuko_travel_determined")));
	P->Tick(100.f);
	TestTrue(TEXT("a long tick finishes the line"), P->IsFullyShown());
	TestEqual(TEXT("and no further"), P->GetVisibleText(), FString(TEXT("Then we go north.")));
	P->Continue();
	TestEqual(TEXT("name override"), P->GetView().SpeakerName.ToString(), FString(TEXT("???")));
	TestFalse(TEXT("an unnamed speaker isn't narration"), P->GetView().bNarration);
	TestTrue(TEXT("no portrait without a character"), P->GetView().Portrait.IsNull());
	P->Continue();
	P->Continue();
	TestEqual(TEXT("line outfit overrides the scene"), PicName(P->GetView().Portrait), FString(TEXT("natsuko_night_worried")));
	P->Continue();
	TestEqual(TEXT("no choices while the last line is still typing"), P->GetChoices().Num(), 0);
	P->Continue();

	TestEqual(TEXT("choices"), P->GetChoices().Num(), 3);
	TestEqual(TEXT("the last line stays above the choices"), P->GetVisibleText(), FString(TEXT("Quietly.")));
	TestEqual(TEXT("first selected"), P->GetSelectedChoice(), 0);
	P->Continue();
	TestEqual(TEXT("continue doesn't pick a choice"), R->GetState(), ETravelerDialogueState::Choice);
	P->MoveSelection(-1);
	TestEqual(TEXT("wraps to the last"), P->GetSelectedChoice(), 2);
	P->MoveSelection(2);
	TestEqual(TEXT("wraps forward"), P->GetSelectedChoice(), 1);
	TestTrue(TEXT("confirm"), P->Confirm());
	TestTrue(TEXT("picked Talk"), S->IsFlagSet(TEXT("Talk")));
	TestFalse(TEXT("not Fight"), S->IsFlagSet(TEXT("Fight")));
	TestFalse(TEXT("closed at the end"), P->IsVisible());
	TestFalse(TEXT("confirm with nothing showing"), P->Confirm());

	// Instant text.
	P->CharactersPerSecond = 0.f;
	R->Start(D, S);
	TestTrue(TEXT("instant lines are whole at once"), P->IsFullyShown());
	P->Continue();
	TestEqual(TEXT("so one continue moves on"), P->GetView().Text, FString(TEXT("Then we go north.")));

	// Holding a line for staging hides it and ignores input until released.
	R->Stop();
	R->Start(D, S);
	P->SetHeld(true);
	TestFalse(TEXT("a held line isn't shown"), P->IsVisible());
	P->Continue();
	TestEqual(TEXT("continue does nothing while held"), P->GetView().Text, FString(TEXT("The road runs north.")));
	P->SetHeld(false);
	TestTrue(TEXT("released"), P->IsVisible());
	P->SetHeld(true);
	R->Stop();
	TestFalse(TEXT("the end of a conversation clears the hold"), P->IsHeld());

	// Rebinding stops following the old runner.
	UTravelerDialogueRunner* Other = F.Make<UTravelerDialogueRunner>(TEXT("Other"));
	P->Bind(Other);
	R->Stop();
	R->Start(D, S);
	TestFalse(TEXT("the old runner no longer drives the window"), P->IsVisible());
	return true;
}

} // namespace TravelerMessageTests

#endif
