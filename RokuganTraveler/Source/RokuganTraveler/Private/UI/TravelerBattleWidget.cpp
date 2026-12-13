#include "UI/TravelerBattleWidget.h"

#include "Battle/TravelerBattle.h"
#include "Battle/TravelerBattleMenu.h"
#include "Battle/TravelerBattleSubsystem.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

namespace
{
	const FLinearColor Panel(0.02f, 0.025f, 0.05f, 0.82f);
	const FLinearColor Plain(0.95f, 0.94f, 0.9f);
	const FLinearColor Dim(0.5f, 0.5f, 0.5f);
	const FLinearColor Gold(1.f, 0.84f, 0.42f);
	const FLinearColor Red(1.f, 0.42f, 0.35f);
	const FLinearColor Teal(0.45f, 0.85f, 0.9f);

	const TCHAR* TypeLetter(ETravelerDamageType Type)
	{
		switch (Type)
		{
		case ETravelerDamageType::Sword:  return TEXT("Sword");
		case ETravelerDamageType::Spear:  return TEXT("Spear");
		case ETravelerDamageType::Dagger: return TEXT("Dagger");
		case ETravelerDamageType::Club:   return TEXT("Club");
		case ETravelerDamageType::Bow:    return TEXT("Bow");
		case ETravelerDamageType::Staff:  return TEXT("Staff");
		case ETravelerDamageType::Fire:   return TEXT("Fire");
		case ETravelerDamageType::Water:  return TEXT("Water");
		case ETravelerDamageType::Air:    return TEXT("Air");
		case ETravelerDamageType::Earth:  return TEXT("Earth");
		case ETravelerDamageType::Void:   return TEXT("Void");
		default:                          return TEXT("?");
		}
	}

	UVerticalBox* PanelAt(UWidgetTree* Tree, UCanvasPanel* Canvas, const FAnchors& Anchors, const FVector2D& Alignment,
		const FMargin& Offsets, const TCHAR* Name)
	{
		UBorder* Border = Tree->ConstructWidget<UBorder>(UBorder::StaticClass(), FName(FString(Name) + TEXT("Panel")));
		Border->SetBrushColor(Panel);
		Border->SetPadding(FMargin(18.f, 12.f));
		UCanvasPanelSlot* Slot = Canvas->AddChildToCanvas(Border);
		Slot->SetAnchors(Anchors);
		Slot->SetAlignment(Alignment);
		Slot->SetOffsets(Offsets);
		Slot->SetAutoSize(true);
		UVerticalBox* Box = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass(), FName(Name));
		Border->SetContent(Box);
		return Box;
	}
}

void UTravelerBattleWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	BuildTree();
}

void UTravelerBattleWidget::BuildTree()
{
	if (WidgetTree->RootWidget)
	{
		return;
	}
	Root = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass(), TEXT("Root"));
	Root->SetBrushColor(FLinearColor(0.f, 0.f, 0.f, 0.f));
	Root->SetPadding(FMargin(0.f));
	WidgetTree->RootWidget = Root;
	UCanvasPanel* Canvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Canvas"));
	Root->SetContent(Canvas);

	LogBox = PanelAt(WidgetTree, Canvas, FAnchors(0.f, 0.f), FVector2D(0.f, 0.f), FMargin(40.f, 30.f, 0.f, 0.f), TEXT("Log"));
	UVerticalBox* TurnBox = PanelAt(WidgetTree, Canvas, FAnchors(1.f, 0.f), FVector2D(1.f, 0.f), FMargin(-40.f, 30.f, 0.f, 0.f), TEXT("Turns"));
	TurnText = AddText(TurnBox, TEXT(""), Plain, 18);
	EnemyBox = PanelAt(WidgetTree, Canvas, FAnchors(0.5f, 0.f), FVector2D(0.5f, 0.f), FMargin(0.f, 200.f, 0.f, 0.f), TEXT("Enemies"));
	MenuBox = PanelAt(WidgetTree, Canvas, FAnchors(0.f, 1.f), FVector2D(0.f, 1.f), FMargin(40.f, -40.f, 0.f, 0.f), TEXT("Menu"));
	PartyBox = PanelAt(WidgetTree, Canvas, FAnchors(1.f, 1.f), FVector2D(1.f, 1.f), FMargin(-40.f, -40.f, 0.f, 0.f), TEXT("Party"));
	UVerticalBox* ResultBox = PanelAt(WidgetTree, Canvas, FAnchors(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FMargin(0.f), TEXT("Result"));
	ResultText = AddText(ResultBox, TEXT(""), Gold, 30);
	ResultText->SetJustification(ETextJustify::Center);
}

UTextBlock* UTravelerBattleWidget::AddText(UVerticalBox* Box, const FString& Text, const FLinearColor& Color, int32 Size)
{
	UTextBlock* Line = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	FSlateFontInfo Font = Line->GetFont();
	Font.Size = Size;
	Line->SetFont(Font);
	Line->SetText(FText::FromString(Text));
	Line->SetColorAndOpacity(FSlateColor(Color));
	Box->AddChildToVerticalBox(Line)->SetPadding(FMargin(0.f, 1.f));
	return Line;
}

void UTravelerBattleWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Refresh();
}

void UTravelerBattleWidget::Refresh()
{
	const UTravelerBattle* Battle = System ? System->GetBattle() : nullptr;
	const UTravelerBattleMenu* Menu = System ? System->GetMenu() : nullptr;
	if (!Root || !Battle || !Menu)
	{
		if (Root)
		{
			Root->SetVisibility(ESlateVisibility::Collapsed);
		}
		return;
	}
	Root->SetVisibility(ESlateVisibility::SelfHitTestInvisible);
	const TArray<FTravelerCombatant>& All = Battle->GetCombatants();
	const int32 Actor = Battle->GetCurrentActor();

	FString Snapshot = FString::Printf(TEXT("%d|%d|%d|%d|%d|%d|%d|"), Battle->GetRound(), Actor, Menu->GetCursor(), Menu->GetBoost(),
		static_cast<int32>(Menu->GetStage()), System->IsShowingResult() ? 1 : 0, Menu->GetLog().Num());
	for (const FText& Line : Menu->GetLog())
	{
		Snapshot += Line.ToString();
	}
	for (const FTravelerCombatant& C : All)
	{
		Snapshot += FString::Printf(TEXT("%d,%d,%d,%d,%d,%d;"), C.HP, C.MP, C.VP, C.Shields, C.bBroken ? 1 : 0, C.RevealedWeaknesses.Num());
	}
	if (Snapshot == Shown)
	{
		return;
	}
	Shown = Snapshot;

	LogBox->ClearChildren();
	for (const FText& Line : Menu->GetLog())
	{
		AddText(LogBox, Line.ToString(), Plain, 18);
	}

	auto Names = [&All](const TArray<int32>& Order)
	{
		TArray<FString> Out;
		for (int32 i : Order)
		{
			Out.Add(All[i].Name.ToString());
		}
		return FString::Join(Out, TEXT("  >  "));
	};
	TurnText->SetText(FText::FromString(FString::Printf(TEXT("Round %d\nNow:  %s\nNext: %s"), Battle->GetRound(),
		*Names(Battle->GetTurnOrder()), *Names(Battle->GetNextRoundOrder()))));

	EnemyBox->ClearChildren();
	for (const FTravelerCombatant& C : All)
	{
		if (!C.bEnemy || !C.IsAlive())
		{
			continue;
		}
		TArray<FString> Weak;
		for (ETravelerDamageType Type : C.Weaknesses)
		{
			Weak.Add(C.RevealedWeaknesses.Contains(Type) ? TypeLetter(Type) : TEXT("?"));
		}
		const FString Guard = C.bBroken ? FString(TEXT("BROKEN")) : FString::Printf(TEXT("Guard %d"), C.Shields);
		AddText(EnemyBox, FString::Printf(TEXT("%s   %s   Weak: %s"), *C.Name.ToString(), *Guard, *FString::Join(Weak, TEXT(" "))),
			C.bBroken ? Gold : Red, 20);
	}

	MenuBox->ClearChildren();
	if (System->IsShowingResult())
	{
		ResultText->SetText(FText::FromString(System->WasWon()
			? FString::Printf(TEXT("Victory!\n+%d experience   +%d zeni\n\n(Confirm)"), Battle->GetExperienceWon(), Battle->GetMoneyWon())
			: FString(TEXT("The party has fallen.\n\n(Confirm)"))));
		ResultText->GetParent()->GetParent()->SetVisibility(ESlateVisibility::HitTestInvisible);
	}
	else
	{
		ResultText->GetParent()->GetParent()->SetVisibility(ESlateVisibility::Collapsed);
	}
	if (Actor != INDEX_NONE)
	{
		const FTravelerCombatant& Me = All[Actor];
		FString Pips;
		for (int32 i = 0; i < UTravelerBattle::MaxBoost; ++i)
		{
			Pips += i < Menu->GetBoost() ? TEXT("◆") : TEXT("◇");
		}
		AddText(MenuBox, FString::Printf(TEXT("%s    Boost %s"), *Me.Name.ToString(), *Pips), Gold, 22);
		const TArray<FText> Options = Menu->GetOptions();
		const TArray<bool> Enabled = Menu->GetOptionsEnabled();
		for (int32 i = 0; i < Options.Num(); ++i)
		{
			const bool bSelected = i == Menu->GetCursor();
			const bool bOn = Enabled.IsValidIndex(i) && Enabled[i];
			AddText(MenuBox, FString::Printf(TEXT("%s%s"), bSelected ? TEXT("▶ ") : TEXT("   "), *Options[i].ToString()),
				!bOn ? Dim : (bSelected ? Gold : Plain), 22);
		}
	}

	PartyBox->ClearChildren();
	for (int32 i = 0; i < All.Num(); ++i)
	{
		const FTravelerCombatant& C = All[i];
		if (C.bEnemy)
		{
			continue;
		}
		FString VP;
		for (int32 v = 0; v < UTravelerBattle::MaxVP; ++v)
		{
			VP += v < C.VP ? TEXT("●") : TEXT("○");
		}
		AddText(PartyBox, FString::Printf(TEXT("%s%s   HP %d/%d   MP %d/%d   %s"), i == Actor ? TEXT("▶ ") : TEXT("   "),
			*C.Name.ToString(), C.HP, C.Stats.MaxHP, C.MP, C.Stats.MaxMP, *VP),
			!C.IsAlive() ? Dim : (i == Actor ? Gold : Teal), 20);
	}
}
