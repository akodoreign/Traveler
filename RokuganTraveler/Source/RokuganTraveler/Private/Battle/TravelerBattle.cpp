#include "Battle/TravelerBattle.h"

#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerSession.h"

namespace
{
	constexpr float WeaknessMultiplier = 1.25f;
	constexpr float BrokenMultiplier = 1.5f;
	constexpr float CriticalMultiplier = 1.5f;
	constexpr float DefendMultiplier = 0.5f;
	constexpr float Variance = 0.05f;

	bool IsPhysical(ETravelerDamageType Type)
	{
		return Type < ETravelerDamageType::Fire;
	}
}

// ------------------------------------------------------------------------------------------------ stats

FTravelerStats& FTravelerStats::operator+=(const FTravelerStats& Other)
{
	MaxHP += Other.MaxHP;
	MaxMP += Other.MaxMP;
	Attack += Other.Attack;
	Defense += Other.Defense;
	Spirit += Other.Spirit;
	Resistance += Other.Resistance;
	Speed += Other.Speed;
	Evasion += Other.Evasion;
	Critical += Other.Critical;
	return *this;
}

FTravelerStats FTravelerStats::Scaled(float Factor) const
{
	FTravelerStats Out;
	Out.MaxHP = FMath::FloorToInt(MaxHP * Factor);
	Out.MaxMP = FMath::FloorToInt(MaxMP * Factor);
	Out.Attack = FMath::FloorToInt(Attack * Factor);
	Out.Defense = FMath::FloorToInt(Defense * Factor);
	Out.Spirit = FMath::FloorToInt(Spirit * Factor);
	Out.Resistance = FMath::FloorToInt(Resistance * Factor);
	Out.Speed = FMath::FloorToInt(Speed * Factor);
	Out.Evasion = FMath::FloorToInt(Evasion * Factor);
	Out.Critical = FMath::FloorToInt(Critical * Factor);
	return Out;
}

// ------------------------------------------------------------------------------------------------ setup

FTravelerCombatant UTravelerBattle::MakePartyMember(const UTravelerSession& Session, UTravelerCharacterDefinition* Character)
{
	FTravelerCombatant C;
	if (!Character)
	{
		return C;
	}
	const FTravelerCharacterState* State = Session.FindCharacter(Character);
	const int32 Level = State ? State->Level : Character->StartLevel;
	C.Name = Character->DisplayName;
	C.CharacterDefinition = Character;
	C.Stats = Character->StatsAtLevel(Level);
	C.AttackType = ETravelerDamageType::Staff;
	if (State)
	{
		for (int32 Slot = 0; Slot < State->Equipment.Num(); ++Slot)
		{
			if (const UTravelerItemDefinition* Item = State->Equipment[Slot])
			{
				C.Stats += Item->Bonus;
				if (Slot == static_cast<int32>(ETravelerEquipSlot::Weapon))
				{
					C.AttackType = TravelerDamageTypeFor(Item->EquipType);
				}
			}
		}
	}
	for (UTravelerSkillDefinition* Skill : Character->SkillsAtLevel(Level))
	{
		C.Skills.Add(Skill);
	}
	C.HP = FMath::Max(1, C.Stats.MaxHP);
	C.MP = FMath::Max(0, C.Stats.MaxMP);
	return C;
}

FTravelerCombatant UTravelerBattle::MakeEnemy(UTravelerEnemyDefinition* Enemy)
{
	FTravelerCombatant C;
	if (!Enemy)
	{
		return C;
	}
	C.Name = Enemy->DisplayName;
	C.bEnemy = true;
	C.EnemyDefinition = Enemy;
	C.Stats = Enemy->Stats;
	C.AttackType = Enemy->AttackType;
	C.Skills = Enemy->Skills;
	C.Shields = C.MaxShields = FMath::Max(1, Enemy->Shields);
	C.Weaknesses = Enemy->Weaknesses;
	C.HP = FMath::Max(1, C.Stats.MaxHP);
	C.MP = FMath::Max(0, C.Stats.MaxMP);
	return C;
}

void UTravelerBattle::Start(const TArray<FTravelerCombatant>& Party, const TArray<FTravelerCombatant>& Enemies, int32 Seed, bool bVariance)
{
	Combatants.Reset();
	Events.Reset();
	Queue.Reset();
	Random.Initialize(Seed);
	bUseVariance = bVariance;
	Round = 0;
	for (FTravelerCombatant C : Party)
	{
		C.bEnemy = false;
		C.VP = 1;
		Combatants.Add(C);
	}
	for (FTravelerCombatant C : Enemies)
	{
		C.bEnemy = true;
		Combatants.Add(C);
	}
	State = ETravelerBattleState::AwaitingCommand;
	if (!CheckEnd())
	{
		BeginRound();
		Advance();
	}
}

// ------------------------------------------------------------------------------------------------ flow

TArray<int32> UTravelerBattle::OrderFor(bool bNextRound) const
{
	TArray<int32> Order;
	for (int32 i = 0; i < Combatants.Num(); ++i)
	{
		if (Combatants[i].IsAlive())
		{
			Order.Add(i);
		}
	}
	Order.Sort([this](int32 A, int32 B)
	{
		const FTravelerCombatant& CA = Combatants[A];
		const FTravelerCombatant& CB = Combatants[B];
		if (CA.bDefending != CB.bDefending)
		{
			return CA.bDefending;
		}
		if (CA.Stats.Speed != CB.Stats.Speed)
		{
			return CA.Stats.Speed > CB.Stats.Speed;
		}
		if (CA.bEnemy != CB.bEnemy)
		{
			return !CA.bEnemy;
		}
		return A < B;
	});
	return Order;
}

void UTravelerBattle::BeginRound()
{
	++Round;
	for (int32 i = 0; i < Combatants.Num(); ++i)
	{
		FTravelerCombatant& C = Combatants[i];
		if (!C.IsAlive())
		{
			continue;
		}
		if (C.bEnemy && C.bBroken && C.RecoverRound <= Round)
		{
			C.bBroken = false;
			C.Shields = C.MaxShields;
			Emit(ETravelerBattleEventType::Recover, i, i, C.Shields);
		}
		if (!C.bEnemy && Round > 1)
		{
			if (!C.bBoostedThisRound)
			{
				C.VP = FMath::Min(MaxVP, C.VP + 1);
			}
			C.bBoostedThisRound = false;
		}
	}
	Queue = OrderFor(false);
	Emit(ETravelerBattleEventType::RoundStart, INDEX_NONE, INDEX_NONE, Round);
}

void UTravelerBattle::Advance()
{
	while (State == ETravelerBattleState::AwaitingCommand)
	{
		if (Queue.Num() == 0)
		{
			BeginRound();
			continue;
		}
		const int32 Index = Queue[0];
		FTravelerCombatant& C = Combatants[Index];
		if (!C.IsAlive() || (C.bEnemy && C.bBroken))
		{
			Queue.RemoveAt(0);
			continue;
		}
		// Defending lasts until the defender's next turn.
		C.bDefending = false;
		Emit(ETravelerBattleEventType::Turn, Index);
		if (!C.bEnemy)
		{
			return;
		}
		EnemyTurn(Index);
		if (Queue.Num() > 0 && Queue[0] == Index)
		{
			Queue.RemoveAt(0);
		}
		if (CheckEnd())
		{
			return;
		}
	}
}

void UTravelerBattle::EndTurn()
{
	if (Queue.Num() > 0)
	{
		Queue.RemoveAt(0);
	}
	if (!CheckEnd())
	{
		Advance();
	}
}

int32 UTravelerBattle::GetCurrentActor() const
{
	return State == ETravelerBattleState::AwaitingCommand && Queue.Num() > 0 ? Queue[0] : INDEX_NONE;
}

TArray<int32> UTravelerBattle::GetTurnOrder() const
{
	return Queue.FilterByPredicate([this](int32 i) { return Combatants[i].IsAlive() && !(Combatants[i].bEnemy && Combatants[i].bBroken); });
}

TArray<int32> UTravelerBattle::GetNextRoundOrder() const
{
	// Enemies still broken next round don't act in it.
	return OrderFor(true).FilterByPredicate([this](int32 i)
	{
		const FTravelerCombatant& C = Combatants[i];
		return !(C.bEnemy && C.bBroken && C.RecoverRound > Round + 1);
	});
}

bool UTravelerBattle::AnyAlive(bool bEnemies) const
{
	return Combatants.ContainsByPredicate([bEnemies](const FTravelerCombatant& C) { return C.bEnemy == bEnemies && C.IsAlive(); });
}

bool UTravelerBattle::CheckEnd()
{
	if (State != ETravelerBattleState::AwaitingCommand)
	{
		return true;
	}
	if (!AnyAlive(true))
	{
		State = ETravelerBattleState::Won;
		Emit(ETravelerBattleEventType::Won);
		return true;
	}
	if (!AnyAlive(false))
	{
		State = ETravelerBattleState::Lost;
		Emit(ETravelerBattleEventType::Lost);
		return true;
	}
	return false;
}

// ------------------------------------------------------------------------------------------------ commands

bool UTravelerBattle::SpendBoost(FTravelerCombatant& Actor, int32 Boost)
{
	if (Boost < 0 || Boost > MaxBoost || Boost > Actor.VP)
	{
		return false;
	}
	Actor.VP -= Boost;
	Actor.bBoostedThisRound |= Boost > 0;
	return true;
}

bool UTravelerBattle::CommandAttack(int32 Target, int32 Boost)
{
	const int32 Actor = GetCurrentActor();
	if (Actor == INDEX_NONE || !Combatants.IsValidIndex(Target) || !Combatants[Target].bEnemy || !Combatants[Target].IsAlive())
	{
		return false;
	}
	if (!SpendBoost(Combatants[Actor], Boost))
	{
		return false;
	}
	for (int32 i = 0; i <= Boost && Combatants[Target].IsAlive(); ++i)
	{
		Hit(Actor, Target, Combatants[Actor].AttackType, 100);
	}
	EndTurn();
	return true;
}

bool UTravelerBattle::CommandSkill(UTravelerSkillDefinition* Skill, int32 Target, int32 Boost)
{
	const int32 Actor = GetCurrentActor();
	if (Actor == INDEX_NONE || !Skill || !Combatants[Actor].Skills.Contains(Skill) || Combatants[Actor].MP < Skill->MPCost)
	{
		return false;
	}
	const TArray<int32> Targets = TargetsFor(Actor, Skill->Target, Target);
	if (Targets.Num() == 0 || Boost > Combatants[Actor].VP || Boost < 0 || Boost > MaxBoost)
	{
		return false;
	}
	SpendBoost(Combatants[Actor], Boost);
	Combatants[Actor].MP -= Skill->MPCost;
	const int32 Power = Skill->Power * (1 + Boost);
	for (int32 T : Targets)
	{
		for (int32 h = 0; h < Skill->Hits && Combatants[T].IsAlive(); ++h)
		{
			if (Skill->bHeals)
			{
				Heal(Actor, T, Power);
			}
			else
			{
				Hit(Actor, T, Skill->DamageType, Power);
			}
		}
	}
	EndTurn();
	return true;
}

bool UTravelerBattle::CommandDefend()
{
	const int32 Actor = GetCurrentActor();
	if (Actor == INDEX_NONE)
	{
		return false;
	}
	Combatants[Actor].bDefending = true;
	Emit(ETravelerBattleEventType::Defend, Actor, Actor);
	EndTurn();
	return true;
}

bool UTravelerBattle::CommandItem(UTravelerItemDefinition* Item, int32 Target)
{
	const int32 Actor = GetCurrentActor();
	if (Actor == INDEX_NONE || !Session || !Item || !Item->IsUsableInBattle() || !Combatants.IsValidIndex(Target)
		|| Combatants[Target].bEnemy || !Combatants[Target].IsAlive() || !Session->RemoveItem(Item, 1))
	{
		return false;
	}
	FTravelerCombatant& T = Combatants[Target];
	const int32 Healed = FMath::Min(T.Stats.MaxHP - T.HP, Item->RestoreHP);
	T.HP += Healed;
	T.MP = FMath::Min(T.Stats.MaxMP, T.MP + Item->RestoreMP);
	Emit(ETravelerBattleEventType::ItemUsed, Actor, Target, Healed);
	EndTurn();
	return true;
}

int32 UTravelerBattle::GetFleeChance() const
{
	int32 PartySpeed = 0;
	int32 EnemySpeed = 0;
	for (const FTravelerCombatant& C : Combatants)
	{
		if (C.IsAlive())
		{
			int32& Fastest = C.bEnemy ? EnemySpeed : PartySpeed;
			Fastest = FMath::Max(Fastest, C.Stats.Speed);
		}
	}
	return FMath::Clamp(50 + 2 * (PartySpeed - EnemySpeed), 10, 90);
}

bool UTravelerBattle::CommandFlee()
{
	const int32 Actor = GetCurrentActor();
	if (Actor == INDEX_NONE || !bCanFlee)
	{
		return false;
	}
	if (Random.RandHelper(100) < GetFleeChance())
	{
		State = ETravelerBattleState::Fled;
		Emit(ETravelerBattleEventType::Fled, Actor);
		return true;
	}
	Emit(ETravelerBattleEventType::FleeFailed, Actor);
	EndTurn();
	return true;
}

TArray<int32> UTravelerBattle::TargetsFor(int32 Source, ETravelerSkillTarget TargetKind, int32 Chosen) const
{
	const bool bSourceEnemy = Combatants[Source].bEnemy;
	auto Side = [this](bool bEnemies)
	{
		TArray<int32> Out;
		for (int32 i = 0; i < Combatants.Num(); ++i)
		{
			if (Combatants[i].bEnemy == bEnemies && Combatants[i].IsAlive())
			{
				Out.Add(i);
			}
		}
		return Out;
	};
	auto One = [this](int32 Index, bool bEnemies)
	{
		TArray<int32> Out;
		if (Combatants.IsValidIndex(Index) && Combatants[Index].bEnemy == bEnemies && Combatants[Index].IsAlive())
		{
			Out.Add(Index);
		}
		return Out;
	};
	switch (TargetKind)
	{
	case ETravelerSkillTarget::OneEnemy:   return One(Chosen, !bSourceEnemy);
	case ETravelerSkillTarget::AllEnemies: return Side(!bSourceEnemy);
	case ETravelerSkillTarget::OneAlly:    return One(Chosen, bSourceEnemy);
	case ETravelerSkillTarget::AllAllies:  return Side(bSourceEnemy);
	case ETravelerSkillTarget::Self:       return {Source};
	}
	return {};
}

// ------------------------------------------------------------------------------------------------ enemies

void UTravelerBattle::EnemyTurn(int32 Index)
{
	FTravelerCombatant& Self = Combatants[Index];
	TArray<int32> Foes;
	for (int32 i = 0; i < Combatants.Num(); ++i)
	{
		if (!Combatants[i].bEnemy && Combatants[i].IsAlive())
		{
			Foes.Add(i);
		}
	}
	if (Foes.Num() == 0)
	{
		return;
	}
	TArray<UTravelerSkillDefinition*> Affordable;
	for (UTravelerSkillDefinition* Skill : Self.Skills)
	{
		if (Skill && Skill->MPCost <= Self.MP)
		{
			Affordable.Add(Skill);
		}
	}
	if (Affordable.Num() > 0 && Random.FRand() < 0.5f)
	{
		UTravelerSkillDefinition* Skill = Affordable[Random.RandHelper(Affordable.Num())];
		int32 Chosen = Foes[Random.RandHelper(Foes.Num())];
		if (Skill->Target == ETravelerSkillTarget::OneAlly)
		{
			Chosen = Index;
		}
		Self.MP -= Skill->MPCost;
		for (int32 T : TargetsFor(Index, Skill->Target, Chosen))
		{
			for (int32 h = 0; h < Skill->Hits && Combatants[T].IsAlive(); ++h)
			{
				Skill->bHeals ? Heal(Index, T, Skill->Power) : Hit(Index, T, Skill->DamageType, Skill->Power);
			}
		}
		return;
	}
	Hit(Index, Foes[Random.RandHelper(Foes.Num())], Self.AttackType, 100);
}

// ------------------------------------------------------------------------------------------------ damage

int32 UTravelerBattle::PreviewHit(int32 Source, int32 Target, ETravelerDamageType Type, int32 Power) const
{
	const FTravelerCombatant& S = Combatants[Source];
	const FTravelerCombatant& T = Combatants[Target];
	const bool bPhysical = IsPhysical(Type);
	const float Offense = (bPhysical ? S.Stats.Attack : S.Stats.Spirit) * Power / 100.f;
	const float Guard = (bPhysical ? T.Stats.Defense : T.Stats.Resistance) * 0.5f;
	float Damage = FMath::Max(1.f, Offense - Guard);
	if (T.bEnemy && T.Weaknesses.Contains(Type))
	{
		Damage *= WeaknessMultiplier;
	}
	if (T.bBroken)
	{
		Damage *= BrokenMultiplier;
	}
	if (T.bDefending)
	{
		Damage *= DefendMultiplier;
	}
	return FMath::Max(1, FMath::FloorToInt(Damage));
}

void UTravelerBattle::Hit(int32 Source, int32 Target, ETravelerDamageType Type, int32 Power)
{
	FTravelerCombatant& T = Combatants[Target];
	const FTravelerCombatant& S = Combatants[Source];
	if (IsPhysical(Type) && Random.FRand() * 100.f < T.Stats.Evasion)
	{
		Emit(ETravelerBattleEventType::Miss, Source, Target);
		return;
	}
	float Damage = PreviewHit(Source, Target, Type, Power);
	const bool bCritical = Random.FRand() * 100.f < S.Stats.Critical;
	if (bCritical)
	{
		Damage *= CriticalMultiplier;
	}
	if (bUseVariance)
	{
		Damage *= 1.f + Random.FRandRange(-Variance, Variance);
	}
	const int32 Amount = FMath::Max(1, FMath::FloorToInt(Damage));
	const bool bWeak = T.bEnemy && T.Weaknesses.Contains(Type);
	T.HP = FMath::Max(0, T.HP - Amount);
	Emit(ETravelerBattleEventType::Damage, Source, Target, Amount, bWeak, bCritical);

	if (bWeak)
	{
		// A weakness found on one foe is known for every foe of its kind.
		for (FTravelerCombatant& Other : Combatants)
		{
			if (Other.bEnemy && (&Other == &T || (T.EnemyDefinition && Other.EnemyDefinition == T.EnemyDefinition)))
			{
				Other.RevealedWeaknesses.Add(Type);
			}
		}
		if (!T.bBroken && T.Shields > 0)
		{
			--T.Shields;
			Emit(ETravelerBattleEventType::ShieldHit, Source, Target, T.Shields);
			if (T.Shields == 0)
			{
				// Broken: no actions until it recovers at the start of the round after next.
				T.bBroken = true;
				T.RecoverRound = Round + 2;
				Emit(ETravelerBattleEventType::Break, Source, Target);
			}
		}
	}
	if (!T.IsAlive())
	{
		Emit(ETravelerBattleEventType::Defeated, Source, Target);
	}
}

void UTravelerBattle::Heal(int32 Source, int32 Target, int32 Power)
{
	FTravelerCombatant& T = Combatants[Target];
	float Amount = Combatants[Source].Stats.Spirit * Power / 100.f;
	if (bUseVariance)
	{
		Amount *= 1.f + Random.FRandRange(-Variance, Variance);
	}
	const int32 Healed = FMath::Min(T.Stats.MaxHP - T.HP, FMath::Max(1, FMath::FloorToInt(Amount)));
	T.HP += Healed;
	Emit(ETravelerBattleEventType::Heal, Source, Target, Healed);
}

// ------------------------------------------------------------------------------------------------ results

void UTravelerBattle::Emit(ETravelerBattleEventType Type, int32 Source, int32 Target, int32 Amount, bool bWeakness, bool bCritical)
{
	FTravelerBattleEvent& E = Events.AddDefaulted_GetRef();
	E.Type = Type;
	E.Source = Source;
	E.Target = Target;
	E.Amount = Amount;
	E.bWeakness = bWeakness;
	E.bCritical = bCritical;
}

TArray<FTravelerBattleEvent> UTravelerBattle::TakeEvents()
{
	TArray<FTravelerBattleEvent> Out = MoveTemp(Events);
	Events.Reset();
	return Out;
}

int32 UTravelerBattle::GetExperienceWon() const
{
	int32 Total = 0;
	for (const FTravelerCombatant& C : Combatants)
	{
		Total += C.bEnemy && !C.IsAlive() && C.EnemyDefinition ? C.EnemyDefinition->Experience : 0;
	}
	return Total;
}

int32 UTravelerBattle::GetMoneyWon() const
{
	int32 Total = 0;
	for (const FTravelerCombatant& C : Combatants)
	{
		Total += C.bEnemy && !C.IsAlive() && C.EnemyDefinition ? C.EnemyDefinition->Money : 0;
	}
	return Total;
}
