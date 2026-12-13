#include "Battle/TravelerBattleSubsystem.h"

#include "Battle/TravelerBattle.h"
#include "Battle/TravelerBattleMenu.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "Game/TravelerGameSubsystem.h"

namespace
{
	UTravelerGameSubsystem* GameSubsystem(const UWorld* World)
	{
		const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
		return GameInstance ? GameInstance->GetSubsystem<UTravelerGameSubsystem>() : nullptr;
	}
}

bool UTravelerBattleSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

void UTravelerBattleSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (UTravelerGameSubsystem* Game = GameSubsystem(&InWorld))
	{
		Game->GetDialogueRunner()->OnBattle.AddDynamic(this, &UTravelerBattleSubsystem::HandleDialogueBattle);
	}
}

void UTravelerBattleSubsystem::Deinitialize()
{
	if (UTravelerGameSubsystem* Game = GameSubsystem(GetWorld()))
	{
		Game->GetDialogueRunner()->OnBattle.RemoveDynamic(this, &UTravelerBattleSubsystem::HandleDialogueBattle);
	}
	Super::Deinitialize();
}

void UTravelerBattleSubsystem::HandleDialogueBattle(UTravelerEncounterDefinition* Encounter)
{
	bFromDialogue = true;
	if (!StartBattle(Encounter))
	{
		// Nothing to fight with: count it as won so the story can't stall.
		bFromDialogue = false;
		if (UTravelerGameSubsystem* Game = GameSubsystem(GetWorld()))
		{
			UE_LOG(LogTemp, Warning, TEXT("A story battle couldn't start; continuing as if won"));
			Game->GetDialogueRunner()->FinishBattle(true);
		}
	}
}

bool UTravelerBattleSubsystem::StartBattle(UTravelerEncounterDefinition* Encounter)
{
	UTravelerGameSubsystem* Game = GameSubsystem(GetWorld());
	if (Battle || !Game || !Encounter || Encounter->Enemies.Num() == 0)
	{
		return false;
	}
	UTravelerSession* Session = Game->GetSession();
	TArray<FTravelerCombatant> Party;
	for (UTravelerCharacterDefinition* Member : Session->GetPartyMembers())
	{
		Party.Add(UTravelerBattle::MakePartyMember(*Session, Member));
	}
	TArray<FTravelerCombatant> Enemies;
	for (UTravelerEnemyDefinition* Enemy : Encounter->Enemies)
	{
		if (Enemy)
		{
			Enemies.Add(UTravelerBattle::MakeEnemy(Enemy));
		}
	}
	if (Party.Num() == 0 || Enemies.Num() == 0)
	{
		return false;
	}
	bEnded = false;
	bWon = false;
	Battle = NewObject<UTravelerBattle>(this);
	Battle->SetSession(Session);
	Battle->SetCanFlee(Encounter->bCanFlee);
	Battle->Start(Party, Enemies, NextSeed != 0 ? NextSeed : static_cast<int32>(FDateTime::Now().GetTicks() & 0x7fffffff));
	NextSeed = 0;
	Menu = NewObject<UTravelerBattleMenu>(this);
	Menu->Bind(Battle, Session);
	CheckFinished();
	return true;
}

void UTravelerBattleSubsystem::CheckFinished()
{
	if (!Battle || bEnded || Battle->GetState() == ETravelerBattleState::AwaitingCommand)
	{
		return;
	}
	bEnded = true;
	bWon = Battle->GetState() == ETravelerBattleState::Won;
	if (UTravelerGameSubsystem* Game = GameSubsystem(GetWorld()); Game && bWon)
	{
		Game->GetSession()->AddMoney(Battle->GetMoneyWon());
		Game->GetSession()->AwardExperience(Battle->GetExperienceWon());
	}
}

void UTravelerBattleSubsystem::Dismiss()
{
	if (!bEnded)
	{
		return;
	}
	const bool bResult = bWon;
	bEnded = false;
	Battle = nullptr;
	Menu = nullptr;
	OnBattleEnded.Broadcast(bResult);
	UTravelerGameSubsystem* Game = GameSubsystem(GetWorld());
	if (bFromDialogue && Game)
	{
		bFromDialogue = false;
		Game->GetDialogueRunner()->FinishBattle(bResult);
	}
}
