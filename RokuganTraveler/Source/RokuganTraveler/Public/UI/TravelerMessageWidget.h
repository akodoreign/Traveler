#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "TravelerMessageWidget.generated.h"

class UBorder;
class UImage;
class USizeBox;
class UTextBlock;
class UTexture2D;
class UTravelerMessagePresenter;
class UVerticalBox;

/**
 * The message window at the bottom of the screen: portrait on the left, speaker name above the text, choices below.
 * It only displays UTravelerMessagePresenter, which it also ticks.
 */
UCLASS()
class ROKUGANTRAVELER_API UTravelerMessageWidget : public UUserWidget
{
	GENERATED_BODY()

public:
	void SetPresenter(UTravelerMessagePresenter* InPresenter);

	/** The session whose journal objective shows in the corner of the field screen. */
	void SetSession(class UTravelerSession* InSession) { Session = InSession; }

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	void BuildTree();
	void Refresh();

	UPROPERTY()
	TObjectPtr<UTravelerMessagePresenter> Presenter;

	UPROPERTY()
	TObjectPtr<UBorder> Window;

	UPROPERTY()
	TObjectPtr<USizeBox> PortraitBox;

	UPROPERTY()
	TObjectPtr<UImage> Portrait;

	UPROPERTY()
	TObjectPtr<UTextBlock> NameText;

	UPROPERTY()
	TObjectPtr<UTextBlock> BodyText;

	UPROPERTY()
	TObjectPtr<UVerticalBox> ChoiceList;

	UPROPERTY()
	TObjectPtr<UTextBlock> TitleText;

	UPROPERTY()
	TObjectPtr<UTextBlock> ObjectiveText;

	UPROPERTY()
	TObjectPtr<class UTravelerSession> Session;

	/** The portrait texture being shown, kept loaded. */
	UPROPERTY()
	TObjectPtr<UTexture2D> ShownPortrait;

	TArray<FText> ShownChoices;
	int32 ShownSelection = INDEX_NONE;
};
