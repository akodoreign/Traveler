// Phase 5 tests: the battle command menu and battle items and fleeing.

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Battle/TravelerBattle.h"
#include "Battle/TravelerBattleMenu.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerSession.h"

namespace TravelerBattleMenuTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	template <typename T>
	T* Make(TArray<UObject*>& Rooted)
	{
		T* Object = NewObject<T>();
		Object->AddToRoot();
		Rooted.Add(Object);
		return Object;
	}

	FTravelerCombatant Unit(const TCHAR* Name, bool bEnemy, int32 HP, int32 Attack, int32 Speed)
	{
		FTravelerCombatant C;
		C.Name = FText::FromString(Name);
		C.bEnemy = bEnemy;
		C.Stats.MaxHP = C.HP = HP;
		C.Stats.MaxMP = C.MP = 10;
		C.Stats.Attack = Attack;
		C.Stats.Speed = Speed;
		C.AttackType = ETravelerDamageType::Spear;
		if (bEnemy)
		{
			C.Shields = C.MaxShields = 3;
		}
		return C;
	}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerBattleMenuTest, "Traveler.Battle.Menu", Flags)
bool FTravelerBattleMenuTest::RunTest(const FString& Parameters)
{
	TArray<UObject*> Rooted;
	UTravelerSession* S = Make<UTravelerSession>(Rooted);
	UTravelerItemDefinition* Herb = Make<UTravelerItemDefinition>(Rooted);
	Herb->DisplayName = FText::FromString(TEXT("Herb"));
	Herb->RestoreHP = 30;
	S->AddItem(Herb, 2);
	UTravelerSkillDefinition* Thrust = Make<UTravelerSkillDefinition>(Rooted);
	Thrust->DisplayName = FText::FromString(TEXT("Thrust"));
	Thrust->MPCost = 4;
	Thrust->Power = 150;
	Thrust->DamageType = ETravelerDamageType::Spear;
	UTravelerSkillDefinition* Costly = Make<UTravelerSkillDefinition>(Rooted);
	Costly->DisplayName = FText::FromString(TEXT("Costly"));
	Costly->MPCost = 99;

	FTravelerCombatant Hero = Unit(TEXT("Hero"), false, 100, 20, 10);
	Hero.HP = 50;
	Hero.Skills = {Thrust, Costly};
	UTravelerBattle* B = Make<UTravelerBattle>(Rooted);
	B->SetSession(S);
	B->SetCanFlee(false);
	B->Start({Hero}, {Unit(TEXT("Goblin"), true, 9999, 1, 1), Unit(TEXT("Imp"), true, 9999, 1, 1)}, 4, false);
	UTravelerBattleMenu* M = Make<UTravelerBattleMenu>(Rooted);
	M->Bind(B, S);

	TestEqual(TEXT("commands"), M->GetOptions().Num(), 5);
	TestFalse(TEXT("flee greyed out in a story battle"), M->GetOptionsEnabled()[UTravelerBattleMenu::Flee]);
	M->MoveCursor(-1);
	TestEqual(TEXT("cursor wraps"), M->GetCursor(), 4);
	TestFalse(TEXT("can't pick a greyed-out flee"), M->Confirm());
	M->MoveCursor(1);

	// Boost is limited to the Void Points held (1 at the start).
	M->AdjustBoost(3);
	TestEqual(TEXT("boost capped at VP"), M->GetBoost(), 1);
	M->AdjustBoost(-5);
	TestEqual(TEXT("boost not below 0"), M->GetBoost(), 0);

	// Attack -> target list of living enemies -> back -> attack the second enemy.
	TestTrue(TEXT("attack"), M->Confirm());
	TestEqual(TEXT("target stage"), M->GetStage(), ETravelerBattleMenuStage::Target);
	TestEqual(TEXT("two enemies to pick"), M->GetOptions().Num(), 2);
	M->Back();
	TestEqual(TEXT("back to commands"), M->GetStage(), ETravelerBattleMenuStage::Command);
	M->Confirm();
	M->MoveCursor(1);
	TestTrue(TEXT("hit the imp"), M->Confirm());
	TestTrue(TEXT("the imp took damage"), B->GetCombatant(2).HP < 9999);
	TestEqual(TEXT("the goblin didn't"), B->GetCombatant(1).HP, 9999);
	TestEqual(TEXT("menu resets for the next turn"), M->GetStage(), ETravelerBattleMenuStage::Command);
	TestTrue(TEXT("the log describes it"), M->GetLog().Num() > 0 && M->GetLog()[0].ToString().Contains(TEXT("Hero hits Imp")));

	// Skills: the unaffordable one is greyed out; Thrust costs 4 MP.
	M->MoveCursor(1);
	M->Confirm();
	TestEqual(TEXT("skill list"), M->GetStage(), ETravelerBattleMenuStage::Skill);
	TestFalse(TEXT("99 MP skill greyed out"), M->GetOptionsEnabled()[1]);
	M->Confirm();
	M->Confirm();
	TestEqual(TEXT("MP spent"), B->GetCombatant(0).MP, 6);

	// Items: heal the hero with a herb from the session's inventory.
	M->MoveCursor(2);
	TestTrue(TEXT("items enabled while herbs remain"), M->GetOptionsEnabled()[UTravelerBattleMenu::Items]);
	M->Confirm();
	TestEqual(TEXT("one usable item listed"), M->GetOptions().Num(), 1);
	M->Confirm();
	TestEqual(TEXT("allies to pick"), M->GetOptions()[0].ToString(), FString(TEXT("Hero")));
	const int32 HPBefore = B->GetCombatant(0).HP;
	TestTrue(TEXT("use herb"), M->Confirm());
	TestEqual(TEXT("one herb left"), S->CountItem(Herb), 1);
	TestTrue(TEXT("healed (enemy blows are 1 each)"), B->GetCombatant(0).HP > HPBefore);

	// Defend.
	M->MoveCursor(3);
	TestTrue(TEXT("defend"), M->Confirm());
	TestTrue(TEXT("logged"), M->GetLog().Last().ToString().Len() > 0);
	TestTrue(TEXT("log keeps at most 6 lines"), M->GetLog().Num() <= UTravelerBattleMenu::LogLength);

	for (UObject* O : Rooted)
	{
		O->RemoveFromRoot();
	}
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerFleeTest, "Traveler.Battle.Flee", Flags)
bool FTravelerFleeTest::RunTest(const FString& Parameters)
{
	TArray<UObject*> Rooted;
	UTravelerBattle* B = Make<UTravelerBattle>(Rooted);
	B->Start({Unit(TEXT("Hero"), false, 100, 1, 10)}, {Unit(TEXT("Snail"), true, 100, 1, 1)}, 11, false);
	TestEqual(TEXT("50 + 2 x (10 - 1)"), B->GetFleeChance(), 68);
	B->SetCanFlee(false);
	TestFalse(TEXT("no fleeing when forbidden"), B->CommandFlee());
	B->SetCanFlee(true);
	// Repeat until it works: a failed try spends the turn, a success ends the battle.
	for (int32 i = 0; i < 50 && B->GetState() == ETravelerBattleState::AwaitingCommand; ++i)
	{
		B->CommandFlee();
	}
	TestEqual(TEXT("got away"), B->GetState(), ETravelerBattleState::Fled);

	UTravelerBattle* Slow = Make<UTravelerBattle>(Rooted);
	Slow->Start({Unit(TEXT("Hero"), false, 100, 1, 1)}, {Unit(TEXT("Hawk"), true, 100, 1, 90)}, 1, false);
	TestEqual(TEXT("at least 10%"), Slow->GetFleeChance(), 10);
	for (UObject* O : Rooted)
	{
		O->RemoveFromRoot();
	}
	return true;
}

} // namespace TravelerBattleMenuTests

#endif
