#include "Dialogue/TravelerMessagePresenter.h"

#include "Data/TravelerCharacterDefinition.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Engine/Texture2D.h"

void UTravelerMessagePresenter::Bind(UTravelerDialogueRunner* InRunner)
{
	if (Runner)
	{
		Runner->OnLine.RemoveDynamic(this, &UTravelerMessagePresenter::HandleLine);
		Runner->OnChoices.RemoveDynamic(this, &UTravelerMessagePresenter::HandleChoices);
		Runner->OnFinished.RemoveDynamic(this, &UTravelerMessagePresenter::HandleFinished);
		Runner->OnBattle.RemoveDynamic(this, &UTravelerMessagePresenter::HandleBattle);
	}
	Runner = InRunner;
	bVisible = false;
	Choices.Reset();
	if (Runner)
	{
		Runner->OnLine.AddDynamic(this, &UTravelerMessagePresenter::HandleLine);
		Runner->OnChoices.AddDynamic(this, &UTravelerMessagePresenter::HandleChoices);
		Runner->OnFinished.AddDynamic(this, &UTravelerMessagePresenter::HandleFinished);
		Runner->OnBattle.AddDynamic(this, &UTravelerMessagePresenter::HandleBattle);
	}
}

void UTravelerMessagePresenter::Tick(float DeltaSeconds)
{
	if (!bVisible || bHeld || IsFullyShown())
	{
		return;
	}
	if (CharactersPerSecond <= 0.f)
	{
		VisibleCharacters = View.Text.Len();
		return;
	}
	Revealed += FMath::Max(0.f, DeltaSeconds) * CharactersPerSecond;
	VisibleCharacters = FMath::Min(View.Text.Len(), FMath::FloorToInt(Revealed));
}

void UTravelerMessagePresenter::Continue()
{
	if (!bVisible || bHeld || !Runner || Choices.Num() > 0)
	{
		return;
	}
	if (!IsFullyShown())
	{
		VisibleCharacters = View.Text.Len();
		return;
	}
	Runner->Advance();
}

void UTravelerMessagePresenter::MoveSelection(int32 Delta)
{
	const int32 Count = Choices.Num();
	if (Count > 0)
	{
		SelectedChoice = ((SelectedChoice + Delta) % Count + Count) % Count;
	}
}

bool UTravelerMessagePresenter::Confirm()
{
	if (bHeld || !Runner || !Choices.IsValidIndex(SelectedChoice))
	{
		return false;
	}
	const int32 Picked = SelectedChoice;
	Choices.Reset();
	return Runner->Choose(Picked);
}

FString UTravelerMessagePresenter::GetVisibleText() const
{
	return View.Text.Left(VisibleCharacters);
}

void UTravelerMessagePresenter::HandleLine(const FTravelerDialogueLine& Line)
{
	View = FTravelerMessageView();
	View.Text = Line.Text.ToString();
	View.Emotion = Line.Emotion;
	View.bTitleCard = Line.bTitleCard;
	View.bNarration = !Line.Speaker && Line.SpeakerName.IsEmpty();
	View.SpeakerName = !Line.SpeakerName.IsEmpty() ? Line.SpeakerName : (Line.Speaker ? Line.Speaker->DisplayName : FText());
	if (Line.Speaker)
	{
		const UTravelerDialogue* Dialogue = Runner ? Runner->GetDialogue() : nullptr;
		const FName Outfit = !Line.Outfit.IsNone() ? Line.Outfit : (Dialogue ? Dialogue->Outfit : NAME_None);
		View.Portrait = Line.Speaker->GetPortrait(Line.Emotion, Outfit);
	}
	Choices.Reset();
	Revealed = 0.f;
	VisibleCharacters = CharactersPerSecond > 0.f ? 0 : View.Text.Len();
	bVisible = true;
	OnChanged.Broadcast();
}

void UTravelerMessagePresenter::HandleChoices(const TArray<FText>& InChoices)
{
	Choices = InChoices;
	SelectedChoice = 0;
	VisibleCharacters = View.Text.Len();
	bVisible = true;
	OnChanged.Broadcast();
}

void UTravelerMessagePresenter::HandleBattle(UTravelerEncounterDefinition* Encounter)
{
	// The window steps aside for the battle; the next line brings it back.
	bVisible = false;
	Choices.Reset();
	OnChanged.Broadcast();
}

void UTravelerMessagePresenter::HandleFinished(bool bCompleted)
{
	bVisible = false;
	bHeld = false;
	Choices.Reset();
	View = FTravelerMessageView();
	VisibleCharacters = 0;
	OnChanged.Broadcast();
}
