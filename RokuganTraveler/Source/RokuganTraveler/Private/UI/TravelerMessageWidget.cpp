#include "UI/TravelerMessageWidget.h"

#include "Algo/Compare.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/Image.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "Dialogue/TravelerMessagePresenter.h"
#include "Engine/Texture2D.h"
#include "Game/TravelerSession.h"
#include "Battle/TravelerBattleSubsystem.h"

namespace
{
	const FLinearColor WindowColor(0.02f, 0.025f, 0.05f, 0.86f);
	const FLinearColor NameColor(0.98f, 0.80f, 0.42f);
	const FLinearColor TextColor(0.96f, 0.95f, 0.92f);
	const FLinearColor ChoiceColor(0.80f, 0.80f, 0.80f);
	const FLinearColor SelectedColor(1.f, 0.86f, 0.45f);
	constexpr float PortraitSize = 256.f;
	constexpr float WindowHeight = 260.f;
}

void UTravelerMessageWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	BuildTree();
	Refresh();
}

void UTravelerMessageWidget::BuildTree()
{
	if (WidgetTree->RootWidget)
	{
		return;
	}
	UCanvasPanel* Root = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
	WidgetTree->RootWidget = Root;

	Window = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Window"));
	Window->SetBrushColor(WindowColor);
	Window->SetPadding(FMargin(24.f, 18.f));
	UCanvasPanelSlot* WindowSlot = Root->AddChildToCanvas(Window);
	// Bottom of the screen, full width less a margin.
	WindowSlot->SetAnchors(FAnchors(0.f, 1.f, 1.f, 1.f));
	WindowSlot->SetAlignment(FVector2D(0.f, 1.f));
	WindowSlot->SetOffsets(FMargin(48.f, -32.f, 48.f, WindowHeight));

	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>(UHorizontalBox::StaticClass(), TEXT("Row"));
	Window->SetContent(Row);

	PortraitBox = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass(), TEXT("PortraitBox"));
	PortraitBox->SetWidthOverride(PortraitSize);
	PortraitBox->SetHeightOverride(PortraitSize);
	Portrait = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass(), TEXT("Portrait"));
	PortraitBox->SetContent(Portrait);
	UHorizontalBoxSlot* PortraitSlot = Row->AddChildToHorizontalBox(PortraitBox);
	PortraitSlot->SetPadding(FMargin(0.f, -48.f, 24.f, 0.f));
	PortraitSlot->SetVerticalAlignment(VAlign_Bottom);

	UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("Column"));
	UHorizontalBoxSlot* ColumnSlot = Row->AddChildToHorizontalBox(Column);
	ColumnSlot->SetSize(FSlateChildSize(ESlateSizeRule::Fill));

	NameText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("Name"));
	FSlateFontInfo NameFont = NameText->GetFont();
	NameFont.Size = 26;
	NameText->SetFont(NameFont);
	NameText->SetColorAndOpacity(FSlateColor(NameColor));
	Column->AddChildToVerticalBox(NameText)->SetPadding(FMargin(0.f, 0.f, 0.f, 6.f));

	BodyText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("Body"));
	FSlateFontInfo BodyFont = BodyText->GetFont();
	BodyFont.Size = 24;
	BodyText->SetFont(BodyFont);
	BodyText->SetColorAndOpacity(FSlateColor(TextColor));
	BodyText->SetAutoWrapText(true);
	Column->AddChildToVerticalBox(BodyText);

	ChoiceList = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), TEXT("Choices"));
	Column->AddChildToVerticalBox(ChoiceList)->SetPadding(FMargin(16.f, 10.f, 0.f, 0.f));

	TitleText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("Title"));
	FSlateFontInfo TitleFont = TitleText->GetFont();
	TitleFont.Size = 34;
	TitleText->SetFont(TitleFont);
	TitleText->SetColorAndOpacity(FSlateColor(TextColor));
	TitleText->SetJustification(ETextJustify::Center);
	TitleText->SetShadowOffset(FVector2D(2.f, 2.f));
	TitleText->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f));
	ObjectiveText = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), TEXT("Objective"));
	FSlateFontInfo ObjectiveFont = ObjectiveText->GetFont();
	ObjectiveFont.Size = 18;
	ObjectiveText->SetFont(ObjectiveFont);
	ObjectiveText->SetColorAndOpacity(FSlateColor(TextColor));
	ObjectiveText->SetShadowOffset(FVector2D(1.f, 1.f));
	ObjectiveText->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.85f));
	UCanvasPanelSlot* ObjectiveSlot = Root->AddChildToCanvas(ObjectiveText);
	ObjectiveSlot->SetAnchors(FAnchors(0.f, 0.f));
	ObjectiveSlot->SetOffsets(FMargin(48.f, 36.f, 0.f, 0.f));
	ObjectiveSlot->SetAutoSize(true);

	UCanvasPanelSlot* TitleSlot = Root->AddChildToCanvas(TitleText);
	TitleSlot->SetAnchors(FAnchors(0.5f, 0.42f));
	TitleSlot->SetAlignment(FVector2D(0.5f, 0.5f));
	TitleSlot->SetAutoSize(true);
}

void UTravelerMessageWidget::SetPresenter(UTravelerMessagePresenter* InPresenter)
{
	Presenter = InPresenter;
	Refresh();
}

void UTravelerMessageWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	if (Presenter)
	{
		Presenter->Tick(InDeltaTime);
	}
	Refresh();
}

void UTravelerMessageWidget::Refresh()
{
	if (!Window)
	{
		return;
	}
	const bool bTalking = Presenter && Presenter->IsVisible();
	const FText Objective = Session ? Session->GetObjective() : FText();
	ObjectiveText->SetText(FText::Format(FText::FromString(TEXT("\u25C6 {0}")), Objective));
	const UTravelerBattleSubsystem* Battles = GetWorld() ? GetWorld()->GetSubsystem<UTravelerBattleSubsystem>() : nullptr;
	const bool bFighting = Battles && Battles->IsInBattle();
	ObjectiveText->SetVisibility(!bTalking && !bFighting && !Objective.IsEmpty() ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);
	if (!bTalking)
	{
		Window->SetVisibility(ESlateVisibility::Collapsed);
		TitleText->SetVisibility(ESlateVisibility::Collapsed);
		return;
	}
	const FTravelerMessageView View = Presenter->GetView();
	if (View.bTitleCard)
	{
		Window->SetVisibility(ESlateVisibility::Collapsed);
		TitleText->SetVisibility(ESlateVisibility::HitTestInvisible);
		TitleText->SetText(FText::FromString(Presenter->GetVisibleText()));
		return;
	}
	TitleText->SetVisibility(ESlateVisibility::Collapsed);
	Window->SetVisibility(ESlateVisibility::SelfHitTestInvisible);

	NameText->SetText(View.SpeakerName);
	NameText->SetVisibility(View.SpeakerName.IsEmpty() ? ESlateVisibility::Collapsed : ESlateVisibility::HitTestInvisible);
	BodyText->SetText(FText::FromString(Presenter->GetVisibleText()));

	UTexture2D* Texture = View.Portrait.IsNull() ? nullptr : View.Portrait.LoadSynchronous();
	if (Texture != ShownPortrait)
	{
		ShownPortrait = Texture;
		if (Texture)
		{
			Portrait->SetBrushFromTexture(Texture, false);
		}
	}
	PortraitBox->SetVisibility(Texture ? ESlateVisibility::HitTestInvisible : ESlateVisibility::Collapsed);

	const TArray<FText> Choices = Presenter->GetChoices();
	const int32 Selected = Presenter->GetSelectedChoice();
	const bool bSameChoices = Choices.Num() == ShownChoices.Num()
		&& Algo::Compare(Choices, ShownChoices, [](const FText& A, const FText& B) { return A.EqualTo(B); });
	if (bSameChoices && Selected == ShownSelection)
	{
		return;
	}
	ShownChoices = Choices;
	ShownSelection = Selected;
	ChoiceList->ClearChildren();
	for (int32 i = 0; i < Choices.Num(); ++i)
	{
		UTextBlock* Line = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		FSlateFontInfo Font = Line->GetFont();
		Font.Size = 24;
		Line->SetFont(Font);
		const bool bSelected = i == Selected;
		Line->SetText(FText::Format(FText::FromString(TEXT("{0}{1}")), FText::FromString(bSelected ? TEXT("▶ ") : TEXT("   ")), Choices[i]));
		Line->SetColorAndOpacity(FSlateColor(bSelected ? SelectedColor : ChoiceColor));
		ChoiceList->AddChildToVerticalBox(Line)->SetPadding(FMargin(0.f, 2.f));
	}
}
