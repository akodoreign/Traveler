#pragma once

#include "CoreMinimal.h"
#include "GameFramework/PlayerController.h"
#include "TravelerPlayerController.generated.h"

class UInputAction;
class UInputMappingContext;
class UTravelerMessageWidget;
struct FInputActionValue;

/**
 * Field controls, matching the original's keys plus modern equivalents:
 * move: arrow keys, WASD, left stick, d-pad; confirm/talk/check: Z, Enter, E, gamepad bottom face button;
 * back/jump: X, Space, gamepad right face button. During a conversation, confirm continues or picks the selected
 * choice, up and down move the choice cursor, and walking is paused.
 */
UCLASS()
class ROKUGANTRAVELER_API ATravelerPlayerController : public APlayerController
{
	GENERATED_BODY()

public:
	ATravelerPlayerController();

	/** The input mapping, built in code so it needs no assets. Exposed for tests. */
	UInputMappingContext* GetFieldMapping() const { return FieldMapping; }

	// Debug console commands for scripted play-throughs and screenshots. They do nothing in shipping builds.

	/** Runs Command (with + for spaces) after Seconds: "TravelerAfter 3 TravelerShot+field". */
	UFUNCTION(Exec)
	void TravelerAfter(float Seconds, const FString& Command);

	/** Holds the move input (X right, Y forward) for Seconds. */
	UFUNCTION(Exec)
	void TravelerWalk(float X, float Y, float Seconds);

	/** Talks to the NPC with actor tag Tag from anywhere. */
	UFUNCTION(Exec)
	void TravelerTalkTo(FName Tag);

	/** Presses confirm once. */
	UFUNCTION(Exec)
	void TravelerConfirm();

	/** Moves the choice cursor by Delta. */
	UFUNCTION(Exec)
	void TravelerCursor(int32 Delta);

	/** Saves a screenshot, UI included, to Saved/Screenshots/Traveler/Name.png. */
	UFUNCTION(Exec)
	void TravelerShot(const FString& Name);

	/** Logs where the player is, what they'd interact with, and the conversation state. */
	UFUNCTION(Exec)
	void TravelerReport();

	virtual void PlayerTick(float DeltaTime) override;

protected:
	virtual void BeginPlay() override;
	virtual void SetupInputComponent() override;

private:
	void BuildInput();
	void OnMove(const FInputActionValue& Value);
	void OnConfirm(const FInputActionValue& Value);
	void OnBackPressed(const FInputActionValue& Value);
	void OnBackReleased(const FInputActionValue& Value);
	void OnCursorUp(const FInputActionValue& Value);
	void OnCursorDown(const FInputActionValue& Value);
	bool InConversation() const;

	UPROPERTY()
	TObjectPtr<UInputMappingContext> FieldMapping;

	UPROPERTY()
	TObjectPtr<UInputAction> MoveAction;

	UPROPERTY()
	TObjectPtr<UInputAction> ConfirmAction;

	UPROPERTY()
	TObjectPtr<UInputAction> BackAction;

	UPROPERTY()
	TObjectPtr<UInputAction> CursorUpAction;

	UPROPERTY()
	TObjectPtr<UInputAction> CursorDownAction;

	UPROPERTY()
	TObjectPtr<UTravelerMessageWidget> MessageWidget;

	FVector2D DebugMove = FVector2D::ZeroVector;
	float DebugMoveSeconds = 0.f;
};
