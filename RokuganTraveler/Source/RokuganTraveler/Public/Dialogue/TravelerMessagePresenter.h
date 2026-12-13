#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "Dialogue/TravelerDialogue.h"
#include "TravelerMessagePresenter.generated.h"

class UTexture2D;
class UTravelerDialogueRunner;

/** What the message window shows for the current line. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerMessageView
{
	GENERATED_BODY()

	/** Empty for narration. */
	UPROPERTY(BlueprintReadOnly, Category = "Message")
	FText SpeakerName;

	/** Null for narration or a speaker without portraits. */
	UPROPERTY(BlueprintReadOnly, Category = "Message")
	TSoftObjectPtr<UTexture2D> Portrait;

	UPROPERTY(BlueprintReadOnly, Category = "Message")
	ETravelerEmotion Emotion = ETravelerEmotion::Neutral;

	UPROPERTY(BlueprintReadOnly, Category = "Message")
	FString Text;

	UPROPERTY(BlueprintReadOnly, Category = "Message")
	bool bNarration = false;

	UPROPERTY(BlueprintReadOnly, Category = "Message")
	bool bTitleCard = false;
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FTravelerMessageChanged);

/**
 * The message window's logic, kept apart from its widget so it can be tested: who is speaking, which portrait, how
 * much of the text has been typed out, and which choice is selected. The widget reads it each frame and forwards
 * input to Continue, MoveSelection and Confirm.
 */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerMessagePresenter : public UObject
{
	GENERATED_BODY()

public:
	/** Characters typed out per second. 0 or less shows whole lines at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Message")
	float CharactersPerSecond = 60.f;

	/** Follows Runner from now on (replacing any earlier runner). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	void Bind(UTravelerDialogueRunner* Runner);

	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	void Tick(float DeltaSeconds);

	/**
	 * The player's "next" input. Shows the rest of a line still being typed; otherwise moves the conversation on.
	 * Does nothing while choices are showing.
	 */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	void Continue();

	/** Moves the choice cursor by Delta, wrapping around. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	void MoveSelection(int32 Delta);

	/** Picks the selected choice. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	bool Confirm();

	/** Whether the window should be on screen. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	bool IsVisible() const { return bVisible && !bHeld; }

	/**
	 * Holds the current line back (hidden, not typing, ignoring input) while staging plays before it, such as a
	 * camera move or a walk. Releasing shows it.
	 */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Message")
	void SetHeld(bool bInHeld) { bHeld = bInHeld; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	bool IsHeld() const { return bHeld; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	FTravelerMessageView GetView() const { return View; }

	/** The part of the text typed out so far. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	FString GetVisibleText() const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	bool IsFullyShown() const { return VisibleCharacters >= View.Text.Len(); }

	/** The choices on offer; empty when none are showing. The last line stays on screen above them. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	TArray<FText> GetChoices() const { return Choices; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Message")
	int32 GetSelectedChoice() const { return SelectedChoice; }

	/** Broadcast when a new line or set of choices shows, and when the window closes. */
	UPROPERTY(BlueprintAssignable, Category = "Traveler|Message")
	FTravelerMessageChanged OnChanged;

private:
	UFUNCTION()
	void HandleLine(const FTravelerDialogueLine& Line);

	UFUNCTION()
	void HandleChoices(const TArray<FText>& InChoices);

	UFUNCTION()
	void HandleFinished(bool bCompleted);

	UFUNCTION()
	void HandleBattle(UTravelerEncounterDefinition* Encounter);

	UPROPERTY()
	TObjectPtr<UTravelerDialogueRunner> Runner;

	FTravelerMessageView View;
	TArray<FText> Choices;
	int32 SelectedChoice = 0;
	float Revealed = 0.f;
	int32 VisibleCharacters = 0;
	bool bVisible = false;
	bool bHeld = false;
};
