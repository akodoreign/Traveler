#pragma once

#include "CoreMinimal.h"
#include "UObject/Object.h"
#include "Dialogue/TravelerDialogue.h"
#include "TravelerDialogueRunner.generated.h"

UENUM(BlueprintType)
enum class ETravelerDialogueState : uint8
{
	/** Not started, or finished. */
	Idle,
	/** A line is showing; call Advance when the player continues. */
	Line,
	/** Choices are showing; call Choose. */
	Choice,
};

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerDialogueLineShown, const FTravelerDialogueLine&, Line);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerDialogueChoicesShown, const TArray<FText>&, Choices);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(FTravelerDialogueFinished, bool, bCompleted);

/**
 * Plays a UTravelerDialogue against a session, with no visuals of its own. The message window, portraits, camera and
 * staging listen to its events.
 *
 * A line's effects apply when it shows; a choice's apply when it's chosen. Lines and choices whose conditions fail are
 * skipped. A broken link, or more than MaxSilentSteps node changes in a row without anything to show (a loop), ends
 * the conversation with an error instead of hanging.
 */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerDialogueRunner : public UObject
{
	GENERATED_BODY()

public:
	static constexpr int32 MaxSilentSteps = 1000;

	/** Starts Dialogue. False (and Idle) if either is missing or the dialogue ends before showing anything. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Dialogue")
	bool Start(UTravelerDialogue* Dialogue, UTravelerSession* Session);

	/** Continues past the current line. False unless a line is showing. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Dialogue")
	bool Advance();

	/** Picks one of the choices shown (index into GetChoices). False if no choices are showing or Index is out of range. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Dialogue")
	bool Choose(int32 Index);

	/** Ends the conversation early (no further effects). */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Dialogue")
	void Stop();

	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	ETravelerDialogueState GetState() const { return State; }

	/** The dialogue playing, or the last one played. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	UTravelerDialogue* GetDialogue() const { return Dialogue; }

	/** The line showing. Only meaningful in the Line state. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	FTravelerDialogueLine GetCurrentLine() const;

	/** The choices showing, in order. Empty unless in the Choice state. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	TArray<FText> GetChoices() const;

	/** Why the last conversation ended early; empty if it completed. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	FString GetError() const { return Error; }

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Dialogue")
	FTravelerDialogueLineShown OnLine;

	UPROPERTY(BlueprintAssignable, Category = "Traveler|Dialogue")
	FTravelerDialogueChoicesShown OnChoices;

	/** bCompleted is false when the conversation ended on an error or Stop. */
	UPROPERTY(BlueprintAssignable, Category = "Traveler|Dialogue")
	FTravelerDialogueFinished OnFinished;

private:
	/** Shows the next thing after the current position: a line, the choices, or the end. */
	void Proceed();
	/** Moves to node Id (None ends the conversation). False if the conversation ended. */
	bool GoTo(FName Id);
	void Finish(bool bCompleted, const FString& Reason = FString());
	const FTravelerDialogueNode& CurrentNode() const { return Dialogue->Nodes[NodeIndex]; }

	UPROPERTY()
	TObjectPtr<UTravelerDialogue> Dialogue;

	UPROPERTY()
	TObjectPtr<UTravelerSession> Session;

	ETravelerDialogueState State = ETravelerDialogueState::Idle;
	int32 NodeIndex = INDEX_NONE;
	int32 LineIndex = INDEX_NONE;
	int32 SilentSteps = 0;
	/** Indices into the node's Choices of the choices showing. */
	TArray<int32> ShownChoices;
	FString Error;
};
