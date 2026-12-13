#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "TravelerBattleWidget.generated.h"

class UBorder;
class UTextBlock;
class UTravelerBattleSubsystem;
class UVerticalBox;

/**
 * The battle screen over the field: the log and turn order at the top, enemies (shields, known weaknesses, broken)
 * below it, the command menu bottom left, the party bottom right, and the result when it ends. It reads
 * UTravelerBattleSubsystem every frame; input goes to the battle menu through the player controller.
 */
UCLASS()
class ROKUGANTRAVELER_API UTravelerBattleWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetBattleSystem(UTravelerBattleSubsystem* InSystem) { System = InSystem; }

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void BuildTree();
	void Refresh();
	UTextBlock* AddText(UVerticalBox* Box, const FString& Text, const FLinearColor& Color, int32 Size = 20);

	UPROPERTY() TObjectPtr<UTravelerBattleSubsystem> System;
	UPROPERTY() TObjectPtr<UBorder> Root;
	UPROPERTY() TObjectPtr<UVerticalBox> LogBox;
	UPROPERTY() TObjectPtr<UTextBlock> TurnText;
	UPROPERTY() TObjectPtr<UVerticalBox> EnemyBox;
	UPROPERTY() TObjectPtr<UVerticalBox> MenuBox;
	UPROPERTY() TObjectPtr<UVerticalBox> PartyBox;
	UPROPERTY() TObjectPtr<UTextBlock> ResultText;
	/** What was last drawn, to redraw only on changes. */
	FString Shown;
};
