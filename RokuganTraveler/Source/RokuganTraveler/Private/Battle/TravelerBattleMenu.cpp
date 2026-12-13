#include "Battle/TravelerBattleMenu.h"

#include "Battle/TravelerBattle.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerSession.h"

void UTravelerBattleMenu::Bind(UTravelerBattle* InBattle, UTravelerSession* InSession)
{
	Battle = InBattle;
	Session = InSession;
	Log.Reset();
	Reset();
	CollectEvents();
}

void UTravelerBattleMenu::Reset()
{
	Stage = ETravelerBattleMenuStage::Command;
	ReturnStage = ETravelerBattleMenuStage::Command;
	PendingSkill = nullptr;
	PendingItem = nullptr;
	Cursor = 0;
}

ETravelerBattleMenuStage UTravelerBattleMenu::GetStage() const
{
	return Battle && Battle->GetCurrentActor() != INDEX_NONE ? Stage : ETravelerBattleMenuStage::Idle;
}

TArray<int32> UTravelerBattleMenu::TargetCandidates() const
{
	TArray<int32> Out;
	if (!Battle)
	{
		return Out;
	}
	// Items and ally skills pick a party member; everything else picks an enemy.
	bool bAllies = PendingCommand == Items;
	if (PendingCommand == Skills && PendingSkill)
	{
		bAllies = PendingSkill->Target == ETravelerSkillTarget::OneAlly;
	}
	const TArray<FTravelerCombatant>& All = Battle->GetCombatants();
	for (int32 i = 0; i < All.Num(); ++i)
	{
		if (All[i].IsAlive() && All[i].bEnemy != bAllies)
		{
			Out.Add(i);
		}
	}
	return Out;
}

TArray<UTravelerItemDefinition*> UTravelerBattleMenu::UsableItems() const
{
	TArray<UTravelerItemDefinition*> Out;
	if (Session)
	{
		for (const FTravelerItemStack& Stack : Session->GetInventory())
		{
			if (Stack.Item && Stack.Item->IsUsableInBattle() && !Out.Contains(Stack.Item.Get()))
			{
				Out.Add(Stack.Item);
			}
		}
	}
	return Out;
}

TArray<FText> UTravelerBattleMenu::GetOptions() const
{
	TArray<FText> Out;
	const int32 Actor = Battle ? Battle->GetCurrentActor() : INDEX_NONE;
	if (Actor == INDEX_NONE)
	{
		return Out;
	}
	switch (Stage)
	{
	case ETravelerBattleMenuStage::Command:
		Out = {FText::FromString(TEXT("Attack")), FText::FromString(TEXT("Skills")), FText::FromString(TEXT("Items")),
			FText::FromString(TEXT("Defend")), FText::FromString(TEXT("Flee"))};
		break;
	case ETravelerBattleMenuStage::Skill:
		for (const TObjectPtr<UTravelerSkillDefinition>& Skill : Battle->GetCombatant(Actor).Skills)
		{
			Out.Add(FText::Format(FText::FromString(TEXT("{0}  ({1} MP)")), Skill->DisplayName, Skill->MPCost));
		}
		break;
	case ETravelerBattleMenuStage::Item:
		for (UTravelerItemDefinition* Item : UsableItems())
		{
			Out.Add(FText::Format(FText::FromString(TEXT("{0}  x{1}")), Item->DisplayName, Session->CountItem(Item, false)));
		}
		break;
	case ETravelerBattleMenuStage::Target:
		for (int32 i : TargetCandidates())
		{
			Out.Add(Battle->GetCombatant(i).Name);
		}
		break;
	default:
		break;
	}
	return Out;
}

TArray<bool> UTravelerBattleMenu::GetOptionsEnabled() const
{
	TArray<bool> Out;
	const int32 Actor = Battle ? Battle->GetCurrentActor() : INDEX_NONE;
	if (Actor == INDEX_NONE)
	{
		return Out;
	}
	const FTravelerCombatant& Me = Battle->GetCombatant(Actor);
	switch (Stage)
	{
	case ETravelerBattleMenuStage::Command:
		Out = {true, Me.Skills.Num() > 0, UsableItems().Num() > 0, true, Battle->CanFlee()};
		break;
	case ETravelerBattleMenuStage::Skill:
		for (const TObjectPtr<UTravelerSkillDefinition>& Skill : Me.Skills)
		{
			Out.Add(Skill->MPCost <= Me.MP);
		}
		break;
	default:
		Out.Init(true, GetOptions().Num());
		break;
	}
	return Out;
}

void UTravelerBattleMenu::MoveCursor(int32 Delta)
{
	const int32 Count = GetOptions().Num();
	if (Count > 0)
	{
		Cursor = ((Cursor + Delta) % Count + Count) % Count;
	}
}

void UTravelerBattleMenu::AdjustBoost(int32 Delta)
{
	const int32 Actor = Battle ? Battle->GetCurrentActor() : INDEX_NONE;
	if (Actor == INDEX_NONE)
	{
		return;
	}
	const int32 Most = FMath::Min(UTravelerBattle::MaxBoost, Battle->GetCombatant(Actor).VP);
	Boost = FMath::Clamp(Boost + Delta, 0, Most);
	BoostOwner = Actor;
}

bool UTravelerBattleMenu::Confirm()
{
	if (GetStage() == ETravelerBattleMenuStage::Idle)
	{
		return false;
	}
	const TArray<bool> Enabled = GetOptionsEnabled();
	if (!Enabled.IsValidIndex(Cursor) || !Enabled[Cursor])
	{
		return false;
	}
	const FTravelerCombatant& Me = Battle->GetCombatant(Battle->GetCurrentActor());
	switch (Stage)
	{
	case ETravelerBattleMenuStage::Command:
		PendingCommand = Cursor;
		switch (Cursor)
		{
		case Attack:
			Stage = ETravelerBattleMenuStage::Target;
			ReturnStage = ETravelerBattleMenuStage::Command;
			Cursor = 0;
			return true;
		case Skills:
			Stage = ETravelerBattleMenuStage::Skill;
			Cursor = 0;
			return true;
		case Items:
			Stage = ETravelerBattleMenuStage::Item;
			Cursor = 0;
			return true;
		default:
			return Execute(INDEX_NONE);
		}
	case ETravelerBattleMenuStage::Skill:
	{
		PendingSkill = Me.Skills[Cursor];
		const ETravelerSkillTarget Kind = PendingSkill->Target;
		if (Kind == ETravelerSkillTarget::OneEnemy || Kind == ETravelerSkillTarget::OneAlly)
		{
			Stage = ETravelerBattleMenuStage::Target;
			ReturnStage = ETravelerBattleMenuStage::Skill;
			Cursor = 0;
			return true;
		}
		return Execute(INDEX_NONE);
	}
	case ETravelerBattleMenuStage::Item:
		PendingItem = UsableItems()[Cursor];
		Stage = ETravelerBattleMenuStage::Target;
		ReturnStage = ETravelerBattleMenuStage::Item;
		Cursor = 0;
		return true;
	case ETravelerBattleMenuStage::Target:
		return Execute(TargetCandidates()[Cursor]);
	default:
		return false;
	}
}

void UTravelerBattleMenu::Back()
{
	if (Stage == ETravelerBattleMenuStage::Target)
	{
		Stage = ReturnStage;
	}
	else
	{
		Stage = ETravelerBattleMenuStage::Command;
	}
	Cursor = 0;
}

bool UTravelerBattleMenu::Execute(int32 Target)
{
	const int32 Actor = Battle->GetCurrentActor();
	const int32 UseBoost = BoostOwner == Actor ? Boost : 0;
	bool bDone = false;
	switch (PendingCommand)
	{
	case Attack: bDone = Battle->CommandAttack(Target, UseBoost); break;
	case Skills: bDone = Battle->CommandSkill(PendingSkill, Target, UseBoost); break;
	case Items:  bDone = Battle->CommandItem(PendingItem, Target); break;
	case Defend: bDone = Battle->CommandDefend(); break;
	case Flee:   bDone = Battle->CommandFlee(); break;
	default: break;
	}
	if (bDone)
	{
		Boost = 0;
		BoostOwner = INDEX_NONE;
		Reset();
		CollectEvents();
	}
	return bDone;
}

void UTravelerBattleMenu::CollectEvents()
{
	if (!Battle)
	{
		return;
	}
	for (const FTravelerBattleEvent& Event : Battle->TakeEvents())
	{
		const FText Line = Describe(Event);
		if (!Line.IsEmpty())
		{
			Log.Add(Line);
		}
	}
	if (Log.Num() > LogLength)
	{
		Log.RemoveAt(0, Log.Num() - LogLength);
	}
}

FText UTravelerBattleMenu::Describe(const FTravelerBattleEvent& E) const
{
	auto Name = [this](int32 i) { return Battle->GetCombatants().IsValidIndex(i) ? Battle->GetCombatant(i).Name : FText(); };
	switch (E.Type)
	{
	case ETravelerBattleEventType::Damage:
		return FText::Format(FText::FromString(TEXT("{0} hits {1} for {2}{3}{4}")), Name(E.Source), Name(E.Target), E.Amount,
			FText::FromString(E.bWeakness ? TEXT(" (weak!)") : TEXT("")), FText::FromString(E.bCritical ? TEXT(" (critical)") : TEXT("")));
	case ETravelerBattleEventType::Miss:
		return FText::Format(FText::FromString(TEXT("{0} misses {1}")), Name(E.Source), Name(E.Target));
	case ETravelerBattleEventType::Heal:
	case ETravelerBattleEventType::ItemUsed:
		return FText::Format(FText::FromString(TEXT("{0} restores {1} HP")), Name(E.Target), E.Amount);
	case ETravelerBattleEventType::Break:
		return FText::Format(FText::FromString(TEXT("{0}'s guard breaks!")), Name(E.Target));
	case ETravelerBattleEventType::Recover:
		return FText::Format(FText::FromString(TEXT("{0} recovers its guard")), Name(E.Target));
	case ETravelerBattleEventType::Defeated:
		return FText::Format(FText::FromString(TEXT("{0} falls")), Name(E.Target));
	case ETravelerBattleEventType::Defend:
		return FText::Format(FText::FromString(TEXT("{0} stands on guard")), Name(E.Source));
	case ETravelerBattleEventType::FleeFailed:
		return FText::FromString(TEXT("Couldn't get away!"));
	case ETravelerBattleEventType::Fled:
		return FText::FromString(TEXT("Got away."));
	case ETravelerBattleEventType::Won:
		return FText::FromString(TEXT("Victory!"));
	case ETravelerBattleEventType::Lost:
		return FText::FromString(TEXT("The party has fallen..."));
	default:
		return FText();
	}
}
