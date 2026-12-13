#include "Dialogue/TravelerDialogue.h"

#include "Data/TravelerCharacterDefinition.h"
#include "Data/TravelerItemDefinition.h"
#include "Game/TravelerSession.h"

#if WITH_EDITOR
#include "Misc/DataValidation.h"
#endif

const FPrimaryAssetType UTravelerDialogue::AssetType(TEXT("TravelerDialogue"));

namespace
{
	bool CompareValues(int32 Left, ETravelerCompare Compare, int32 Right)
	{
		switch (Compare)
		{
		case ETravelerCompare::Equal:          return Left == Right;
		case ETravelerCompare::NotEqual:       return Left != Right;
		case ETravelerCompare::Less:           return Left < Right;
		case ETravelerCompare::LessOrEqual:    return Left <= Right;
		case ETravelerCompare::Greater:        return Left > Right;
		case ETravelerCompare::GreaterOrEqual: return Left >= Right;
		}
		return false;
	}
}

// ------------------------------------------------------------------------------------------------ conditions

bool FTravelerCondition::Evaluate(const UTravelerSession& Session) const
{
	bool bResult = false;
	switch (Type)
	{
	case ETravelerConditionType::Flag:
		bResult = CompareValues(Session.GetFlag(Flag), Compare, Value);
		break;
	case ETravelerConditionType::ItemCount:
		bResult = CompareValues(Session.CountItem(Item, true), Compare, Value);
		break;
	case ETravelerConditionType::Money:
		bResult = CompareValues(Session.GetMoney(), Compare, Value);
		break;
	case ETravelerConditionType::InParty:
		bResult = Session.IsInParty(Character);
		break;
	case ETravelerConditionType::Chance:
		bResult = FMath::RandRange(0, 99) < Value;
		break;
	}
	return bResult != bNot;
}

FString FTravelerCondition::Validate() const
{
	switch (Type)
	{
	case ETravelerConditionType::Flag:
		return Flag.IsNone() ? TEXT("flag condition without a flag") : FString();
	case ETravelerConditionType::ItemCount:
		return Item ? FString() : TEXT("item condition without an item");
	case ETravelerConditionType::InParty:
		return Character ? FString() : TEXT("party condition without a character");
	default:
		return FString();
	}
}

bool FTravelerCondition::AllPass(const TArray<FTravelerCondition>& Conditions, const UTravelerSession& Session)
{
	for (const FTravelerCondition& Condition : Conditions)
	{
		if (!Condition.Evaluate(Session))
		{
			return false;
		}
	}
	return true;
}

// ------------------------------------------------------------------------------------------------ effects

bool FTravelerEffect::Apply(UTravelerSession& Session) const
{
	switch (Type)
	{
	case ETravelerEffectType::SetFlag:
		Session.SetFlag(Flag, Value);
		return !Flag.IsNone();
	case ETravelerEffectType::AddToFlag:
		Session.AddToFlag(Flag, Value);
		return !Flag.IsNone();
	case ETravelerEffectType::GiveItem:
		// Like the original, what doesn't fit in the stack is lost; the gift itself still happened.
		Session.AddItem(Item, Value);
		return Item && Value > 0;
	case ETravelerEffectType::TakeItem:
		return Session.RemoveItem(Item, Value);
	case ETravelerEffectType::AddMoney:
		Session.AddMoney(Value);
		return true;
	case ETravelerEffectType::JoinParty:
	{
		const ETravelerJoinResult Result = Session.JoinParty(Character);
		return Result == ETravelerJoinResult::Joined || Result == ETravelerJoinResult::AlreadyInParty;
	}
	case ETravelerEffectType::LeaveParty:
		return Character && (!Session.IsInParty(Character) || Session.LeaveParty(Character));
	case ETravelerEffectType::SetObjective:
		Session.SetObjective(Text);
		return true;
	}
	return false;
}

FString FTravelerEffect::Validate() const
{
	switch (Type)
	{
	case ETravelerEffectType::SetFlag:
	case ETravelerEffectType::AddToFlag:
		return Flag.IsNone() ? TEXT("flag effect without a flag") : FString();
	case ETravelerEffectType::GiveItem:
	case ETravelerEffectType::TakeItem:
		if (!Item)
		{
			return TEXT("item effect without an item");
		}
		return Value > 0 ? FString() : TEXT("item effect with a count below 1");
	case ETravelerEffectType::JoinParty:
	case ETravelerEffectType::LeaveParty:
		return Character ? FString() : TEXT("party effect without a character");
	default:
		return FString();
	}
}

// ------------------------------------------------------------------------------------------------ cues

FString FTravelerStageCue::Validate() const
{
	switch (Type)
	{
	case ETravelerCueType::Camera:
		return Target.IsNone() ? TEXT("camera cue without a target") : FString();
	case ETravelerCueType::Sound:
		return Sound.IsNull() ? TEXT("sound cue without a sound") : FString();
	case ETravelerCueType::Animation:
		return Actor.IsNone() || Montage.IsNull() ? TEXT("animation cue without an actor or montage") : FString();
	case ETravelerCueType::MoveTo:
	case ETravelerCueType::LookAt:
		return Actor.IsNone() || Target.IsNone() ? TEXT("cue without an actor or target") : FString();
	case ETravelerCueType::Wait:
		return Duration > 0.f ? FString() : TEXT("wait cue without a duration");
	case ETravelerCueType::Sequence:
		return Sequence.IsNull() ? TEXT("sequence cue without a sequence") : FString();
	}
	return FString();
}

// ------------------------------------------------------------------------------------------------ dialogue

const FTravelerDialogueNode* UTravelerDialogue::FindNode(FName Id) const
{
	if (Id.IsNone())
	{
		return nullptr;
	}
	return Nodes.FindByPredicate([Id](const FTravelerDialogueNode& Node) { return Node.Id == Id; });
}

TArray<FString> UTravelerDialogue::Validate() const
{
	TArray<FString> Problems;
	TSet<FName> Ids;
	for (const FTravelerDialogueNode& Node : Nodes)
	{
		bool bDuplicate = false;
		Ids.Add(Node.Id, &bDuplicate);
		if (Node.Id.IsNone())
		{
			Problems.Add(TEXT("A node has no id"));
		}
		else if (bDuplicate)
		{
			Problems.Add(FString::Printf(TEXT("Node id %s is used twice"), *Node.Id.ToString()));
		}
	}
	if (StartNode.IsNone() || !Ids.Contains(StartNode))
	{
		Problems.Add(FString::Printf(TEXT("Start node %s doesn't exist"), *StartNode.ToString()));
	}

	for (const FTravelerDialogueNode& Node : Nodes)
	{
		const FString Where = FString::Printf(TEXT("Node %s"), *Node.Id.ToString());
		auto CheckLink = [&](FName Next, const FString& From)
		{
			if (!Next.IsNone() && !Ids.Contains(Next))
			{
				Problems.Add(FString::Printf(TEXT("%s goes to missing node %s"), *From, *Next.ToString()));
			}
		};
		auto CheckConditions = [&](const TArray<FTravelerCondition>& Conditions, const FString& From)
		{
			for (const FTravelerCondition& Condition : Conditions)
			{
				const FString Problem = Condition.Validate();
				if (!Problem.IsEmpty())
				{
					Problems.Add(FString::Printf(TEXT("%s: %s"), *From, *Problem));
				}
			}
		};
		auto CheckEffects = [&](const TArray<FTravelerEffect>& Effects, const FString& From)
		{
			for (const FTravelerEffect& Effect : Effects)
			{
				const FString Problem = Effect.Validate();
				if (!Problem.IsEmpty())
				{
					Problems.Add(FString::Printf(TEXT("%s: %s"), *From, *Problem));
				}
			}
		};

		if (Node.Lines.Num() == 0 && !Node.Battle && Node.Branches.Num() == 0 && Node.Choices.Num() == 0 && Node.Next.IsNone())
		{
			Problems.Add(FString::Printf(TEXT("%s is empty"), *Where));
		}
		for (int32 i = 0; i < Node.Lines.Num(); ++i)
		{
			const FTravelerDialogueLine& Line = Node.Lines[i];
			const FString LineWhere = FString::Printf(TEXT("%s line %d"), *Where, i + 1);
			if (Line.Text.IsEmptyOrWhitespace())
			{
				Problems.Add(FString::Printf(TEXT("%s has no text"), *LineWhere));
			}
			CheckConditions(Line.Conditions, LineWhere);
			CheckEffects(Line.Effects, LineWhere);
			for (const FTravelerStageCue& Cue : Line.Cues)
			{
				const FString Problem = Cue.Validate();
				if (!Problem.IsEmpty())
				{
					Problems.Add(FString::Printf(TEXT("%s: %s"), *LineWhere, *Problem));
				}
			}
		}
		for (int32 i = 0; i < Node.Branches.Num(); ++i)
		{
			const FString BranchWhere = FString::Printf(TEXT("%s branch %d"), *Where, i + 1);
			CheckConditions(Node.Branches[i].Conditions, BranchWhere);
			CheckLink(Node.Branches[i].Next, BranchWhere);
		}
		for (int32 i = 0; i < Node.Choices.Num(); ++i)
		{
			const FTravelerDialogueChoice& Choice = Node.Choices[i];
			const FString ChoiceWhere = FString::Printf(TEXT("%s choice %d"), *Where, i + 1);
			if (Choice.Text.IsEmptyOrWhitespace())
			{
				Problems.Add(FString::Printf(TEXT("%s has no text"), *ChoiceWhere));
			}
			CheckConditions(Choice.Conditions, ChoiceWhere);
			CheckEffects(Choice.Effects, ChoiceWhere);
			CheckLink(Choice.Next, ChoiceWhere);
		}
		CheckLink(Node.Next, Where);
	}
	return Problems;
}

FPrimaryAssetId UTravelerDialogue::GetPrimaryAssetId() const
{
	return FPrimaryAssetId(AssetType, GetFName());
}

#if WITH_EDITOR
EDataValidationResult UTravelerDialogue::IsDataValid(FDataValidationContext& Context) const
{
	EDataValidationResult Result = Super::IsDataValid(Context);
	for (const FString& Problem : Validate())
	{
		Context.AddError(FText::FromString(Problem));
		Result = EDataValidationResult::Invalid;
	}
	return Result;
}
#endif
