// Phase 5 tests: the battle rules (see UTravelerBattle's comment).

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Battle/TravelerBattle.h"
#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerSession.h"

namespace TravelerBattleTests
{
	constexpr EAutomationTestFlags Flags = EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter;

	FTravelerCombatant Fighter(const TCHAR* Name, int32 HP, int32 Attack, int32 Defense, int32 Speed,
		ETravelerDamageType Type = ETravelerDamageType::Spear)
	{
		FTravelerCombatant C;
		C.Name = FText::FromString(Name);
		C.Stats.MaxHP = C.HP = HP;
		C.Stats.Attack = Attack;
		C.Stats.Defense = Defense;
		C.Stats.Speed = Speed;
		C.AttackType = Type;
		return C;
	}

	FTravelerCombatant Foe(const TCHAR* Name, int32 HP, int32 Attack, int32 Defense, int32 Speed, int32 Shields,
		TSet<ETravelerDamageType> Weak)
	{
		FTravelerCombatant C = Fighter(Name, HP, Attack, Defense, Speed, ETravelerDamageType::Club);
		C.Shields = C.MaxShields = Shields;
		C.Weaknesses = Weak;
		return C;
	}

	int32 Count(const TArray<FTravelerBattleEvent>& Events, ETravelerBattleEventType Type)
	{
		return Events.FilterByPredicate([Type](const FTravelerBattleEvent& E) { return E.Type == Type; }).Num();
	}

	UTravelerBattle* NewBattle()
	{
		UTravelerBattle* B = NewObject<UTravelerBattle>();
		B->AddToRoot();
		return B;
	}
}

namespace TravelerBattleTests
{

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerDamageTest, "Traveler.Battle.Damage", Flags)
bool FTravelerDamageTest::RunTest(const FString& Parameters)
{
	UTravelerBattle* B = NewBattle();
	FTravelerCombatant Hero = Fighter(TEXT("Hero"), 100, 50, 10, 1);
	Hero.Stats.Spirit = 30;
	// The goblin is slower, so the hero acts first and the battle waits on her.
	B->Start({Hero}, {Foe(TEXT("Goblin"), 500, 10, 20, 0, 3, {ETravelerDamageType::Spear})}, 1, false);
	TestEqual(TEXT("hero acts first"), B->GetCurrentActor(), 0);

	TestEqual(TEXT("50 attack - 20/2 defense"), B->PreviewHit(0, 1, ETravelerDamageType::Sword, 100), 40);
	TestEqual(TEXT("weakness x1.25"), B->PreviewHit(0, 1, ETravelerDamageType::Spear, 100), 50);
	TestEqual(TEXT("power scales offense"), B->PreviewHit(0, 1, ETravelerDamageType::Sword, 200), 90);
	FTravelerCombatant Weakling = Fighter(TEXT("Weak"), 100, 1, 0, 1);
	UTravelerBattle* B2 = NewBattle();
	B2->Start({Weakling}, {Foe(TEXT("Wall"), 500, 1, 400, 0, 3, {})}, 1, false);
	TestEqual(TEXT("at least 1 damage"), B2->PreviewHit(0, 1, ETravelerDamageType::Sword, 100), 1);

	// Elements use Spirit against Resistance (the goblin has none).
	TestEqual(TEXT("elemental uses spirit"), B->PreviewHit(0, 1, ETravelerDamageType::Fire, 100), 30);

	// The real hit with no variance, no crit and no evasion matches the preview.
	B->TakeEvents();
	TestTrue(TEXT("attack"), B->CommandAttack(1));
	const TArray<FTravelerBattleEvent> Events = B->TakeEvents();
	const FTravelerBattleEvent* Damage = Events.FindByPredicate([](const FTravelerBattleEvent& E) { return E.Type == ETravelerBattleEventType::Damage && E.Source == 0; });
	if (TestNotNull(TEXT("damage event"), Damage))
	{
		TestEqual(TEXT("hit for 50 (spear on a spear weakness)"), Damage->Amount, 50);
		TestTrue(TEXT("flagged as a weakness"), Damage->bWeakness);
	}
	TestTrue(TEXT("weakness revealed"), B->GetCombatant(1).RevealedWeaknesses.Contains(ETravelerDamageType::Spear));
	TestEqual(TEXT("one shield gone"), B->GetCombatant(1).Shields, 2);
	B->RemoveFromRoot();
	B2->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerTurnOrderTest, "Traveler.Battle.TurnOrder", Flags)
bool FTravelerTurnOrderTest::RunTest(const FString& Parameters)
{
	UTravelerBattle* B = NewBattle();
	// Speeds: A 10, B 30, enemy 20 -> B, enemy, A. The enemy hits for 1 so nobody falls.
	B->Start({Fighter(TEXT("A"), 100, 5, 0, 10), Fighter(TEXT("B"), 100, 5, 0, 30)}, {Foe(TEXT("E"), 1000, 1, 0, 20, 5, {})}, 7, false);
	TestEqual(TEXT("fastest first"), B->GetCurrentActor(), 1);
	TestTrue(TEXT("this round: B, E, A"), B->GetTurnOrder() == TArray<int32>({1, 2, 0}));
	B->CommandAttack(2);
	TestEqual(TEXT("the enemy acted by itself; A is up"), B->GetCurrentActor(), 0);
	TestTrue(TEXT("A defends"), B->CommandDefend());
	TestEqual(TEXT("round 2"), B->GetRound(), 2);
	TestEqual(TEXT("the defender goes first next round"), B->GetCurrentActor(), 0);
	TestFalse(TEXT("defending ended when A's turn came"), B->GetCombatant(0).bDefending);
	B->CommandDefend();
	TestEqual(TEXT("next round's preview puts A first again"), B->GetNextRoundOrder()[0], 0);
	B->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerBreakTest, "Traveler.Battle.Break", Flags)
bool FTravelerBreakTest::RunTest(const FString& Parameters)
{
	UTravelerBattle* B = NewBattle();
	// Fast hero, slow goblin with 2 shields weak to spears.
	B->Start({Fighter(TEXT("Hero"), 500, 50, 0, 10)}, {Foe(TEXT("Goblin"), 5000, 5, 20, 5, 2, {ETravelerDamageType::Spear})}, 3, false);
	B->CommandAttack(1);                 // round 1: shield 2 -> 1; goblin acts
	TestEqual(TEXT("one shield left"), B->GetCombatant(1).Shields, 1);
	B->TakeEvents();
	B->CommandAttack(1);                 // round 2: shield 1 -> 0, break
	const TArray<FTravelerBattleEvent> Events = B->TakeEvents();
	TestEqual(TEXT("one break"), Count(Events, ETravelerBattleEventType::Break), 1);
	TestTrue(TEXT("broken"), B->GetCombatant(1).bBroken);
	TestEqual(TEXT("broken before acting in round 2: its turn is skipped, so the only turn is the hero's next"), Count(Events, ETravelerBattleEventType::Turn), 1);
	TestEqual(TEXT("round 3 started"), B->GetRound(), 3);
	TestEqual(TEXT("broken foes take x1.5: (50-10) x1.25 x1.5"), B->PreviewHit(0, 1, ETravelerDamageType::Spear, 100), 75);
	TestTrue(TEXT("and it doesn't act in round 3"), B->GetTurnOrder() == TArray<int32>({0}));
	B->CommandAttack(1);                 // round 3: still broken; round 4 begins and it recovers
	TestEqual(TEXT("round 4"), B->GetRound(), 4);
	TestFalse(TEXT("recovered"), B->GetCombatant(1).bBroken);
	TestEqual(TEXT("shields restored"), B->GetCombatant(1).Shields, 2);
	TestTrue(TEXT("it acts again"), B->GetTurnOrder() == TArray<int32>({0, 1}));
	B->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerVoidPointsTest, "Traveler.Battle.VoidPoints", Flags)
bool FTravelerVoidPointsTest::RunTest(const FString& Parameters)
{
	UTravelerBattle* B = NewBattle();
	B->Start({Fighter(TEXT("Hero"), 500, 20, 0, 10)}, {Foe(TEXT("Dummy"), 100000, 1, 0, 1, 9, {})}, 5, false);
	TestEqual(TEXT("start with 1"), B->GetCombatant(0).VP, 1);
	TestFalse(TEXT("can't boost past what's held"), B->CommandAttack(1, 2));
	B->CommandAttack(1);
	TestEqual(TEXT("round 2: +1"), B->GetCombatant(0).VP, 2);
	B->TakeEvents();
	TestTrue(TEXT("boost 2"), B->CommandAttack(1, 2));
	TestEqual(TEXT("boost 2 means three hits"), Count(B->TakeEvents().FilterByPredicate([](const FTravelerBattleEvent& E) { return E.Source == 0; }), ETravelerBattleEventType::Damage), 3);
	TestEqual(TEXT("no gain the round after boosting"), B->GetCombatant(0).VP, 0);
	for (int32 i = 0; i < 8; ++i)
	{
		B->CommandAttack(1);
	}
	TestEqual(TEXT("capped at 5"), B->GetCombatant(0).VP, UTravelerBattle::MaxVP);
	TestFalse(TEXT("boost is at most 3"), B->CommandAttack(1, 4));
	B->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerBattleEndTest, "Traveler.Battle.VictoryAndDefeat", Flags)
bool FTravelerBattleEndTest::RunTest(const FString& Parameters)
{
	UTravelerEnemyDefinition* GoblinDef = NewObject<UTravelerEnemyDefinition>();
	GoblinDef->AddToRoot();
	GoblinDef->Stats.MaxHP = 30;
	GoblinDef->Stats.Speed = 1;
	GoblinDef->Shields = 2;
	GoblinDef->Experience = 12;
	GoblinDef->Money = 7;
	GoblinDef->Weaknesses = {ETravelerDamageType::Spear};

	UTravelerBattle* B = NewBattle();
	B->Start({Fighter(TEXT("Hero"), 100, 50, 0, 10)}, {UTravelerBattle::MakeEnemy(GoblinDef), UTravelerBattle::MakeEnemy(GoblinDef)}, 9, false);
	TestEqual(TEXT("enemy from its definition"), B->GetCombatant(1).Shields, 2);
	TestFalse(TEXT("can't attack an ally"), B->CommandAttack(0));
	B->CommandAttack(1);
	TestEqual(TEXT("first goblin down"), B->GetCombatant(1).HP, 0);
	TestTrue(TEXT("the weakness found on one goblin is known for the other"),
		B->GetCombatant(2).RevealedWeaknesses.Contains(ETravelerDamageType::Spear));
	TestFalse(TEXT("can't attack the fallen"), B->CommandAttack(1));
	TestEqual(TEXT("still fighting"), B->GetState(), ETravelerBattleState::AwaitingCommand);
	B->CommandAttack(2);
	TestEqual(TEXT("won"), B->GetState(), ETravelerBattleState::Won);
	TestEqual(TEXT("experience"), B->GetExperienceWon(), 24);
	TestEqual(TEXT("money"), B->GetMoneyWon(), 14);
	TestFalse(TEXT("no commands after the end"), B->CommandDefend());

	UTravelerBattle* L = NewBattle();
	L->Start({Fighter(TEXT("Hero"), 5, 1, 0, 1)}, {Foe(TEXT("Oni"), 9999, 500, 0, 50, 9, {})}, 2, false);
	TestEqual(TEXT("a faster, deadly foe wins before the hero acts"), L->GetState(), ETravelerBattleState::Lost);
	B->RemoveFromRoot();
	L->RemoveFromRoot();
	GoblinDef->RemoveFromRoot();
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FTravelerPartyMemberTest, "Traveler.Battle.PartyMember", Flags)
bool FTravelerPartyMemberTest::RunTest(const FString& Parameters)
{
	UTravelerCharacterDefinition* Natsuko = NewObject<UTravelerCharacterDefinition>();
	UTravelerItemDefinition* Yari = NewObject<UTravelerItemDefinition>();
	UTravelerSkillDefinition* Thrust = NewObject<UTravelerSkillDefinition>();
	UTravelerSkillDefinition* Later = NewObject<UTravelerSkillDefinition>();
	UTravelerSession* S = NewObject<UTravelerSession>();
	for (UObject* O : TArray<UObject*>{Natsuko, Yari, Thrust, Later, S})
	{
		O->AddToRoot();
	}
	Natsuko->BaseStats.MaxHP = 100;
	Natsuko->BaseStats.Attack = 10;
	Natsuko->GrowthPerLevel.MaxHP = 20;
	Natsuko->GrowthPerLevel.Attack = 3;
	Natsuko->StartLevel = 3;
	FTravelerLearnedSkill Early;
	Early.Level = 1;
	Early.Skill = Thrust;
	FTravelerLearnedSkill Late;
	Late.Level = 10;
	Late.Skill = Later;
	Natsuko->Skills = {Early, Late};
	Yari->Category = ETravelerItemCategory::Equipment;
	Yari->EquipType = ETravelerEquipType::Yari;
	Yari->Bonus.Attack = 15;
	Natsuko->StartingEquipment.Add(ETravelerEquipSlot::Weapon, Yari);
	S->JoinParty(Natsuko);

	const FTravelerCombatant C = UTravelerBattle::MakePartyMember(*S, Natsuko);
	TestEqual(TEXT("HP at level 3: 100 + 2 x 20"), C.Stats.MaxHP, 140);
	TestEqual(TEXT("attack: 10 + 2 x 3 + yari 15"), C.Stats.Attack, 31);
	TestEqual(TEXT("full HP"), C.HP, 140);
	TestEqual(TEXT("a yari attacks with spear damage"), C.AttackType, ETravelerDamageType::Spear);
	TestEqual(TEXT("only skills learned by level 3"), C.Skills.Num(), 1);

	S->Unequip(Natsuko, ETravelerEquipSlot::Weapon);
	TestEqual(TEXT("bare hands fight like a staff"), UTravelerBattle::MakePartyMember(*S, Natsuko).AttackType, ETravelerDamageType::Staff);
	for (UObject* O : TArray<UObject*>{Natsuko, Yari, Thrust, Later, S})
	{
		O->RemoveFromRoot();
	}
	return true;
}

} // namespace TravelerBattleTests

#endif
