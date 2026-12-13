#pragma once

#include "CoreMinimal.h"
#include "Engine/DataAsset.h"
#include "Data/TravelerEmotion.h"
#include "TravelerDialogue.generated.h"

class UAnimMontage;
class ULevelSequence;
class USoundBase;
class UTravelerCharacterDefinition;
class UTravelerItemDefinition;
class UTravelerSession;
class UTravelerEncounterDefinition;

UENUM(BlueprintType)
enum class ETravelerCompare : uint8
{
	Equal,
	NotEqual,
	Less,
	LessOrEqual,
	Greater,
	GreaterOrEqual,
};

UENUM(BlueprintType)
enum class ETravelerConditionType : uint8
{
	/** Flag compared with Value. */
	Flag,
	/** The number of Item owned (equipped by party members included) compared with Value. */
	ItemCount,
	/** Money compared with Value. */
	Money,
	/** Character is in the party. */
	InParty,
	/** True Value percent of the time (rolled each time it's checked). A stand-in where a mini-game will decide. */
	Chance,
};

/** A test against the session. All of a list's conditions must hold. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerCondition
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition")
	ETravelerConditionType Type = ETravelerConditionType::Flag;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition", meta = (EditCondition = "Type == ETravelerConditionType::Flag", EditConditionHides))
	FName Flag;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition", meta = (EditCondition = "Type == ETravelerConditionType::ItemCount", EditConditionHides))
	TObjectPtr<UTravelerItemDefinition> Item = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition", meta = (EditCondition = "Type == ETravelerConditionType::InParty", EditConditionHides))
	TObjectPtr<UTravelerCharacterDefinition> Character = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition",
		meta = (EditCondition = "Type != ETravelerConditionType::InParty && Type != ETravelerConditionType::Chance", EditConditionHides))
	ETravelerCompare Compare = ETravelerCompare::NotEqual;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition", meta = (EditCondition = "Type != ETravelerConditionType::InParty", EditConditionHides))
	int32 Value = 0;

	/** Inverts the result. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Condition")
	bool bNot = false;

	bool Evaluate(const UTravelerSession& Session) const;

	/** Empty if the condition is well formed; otherwise what's wrong. */
	FString Validate() const;

	static bool AllPass(const TArray<FTravelerCondition>& Conditions, const UTravelerSession& Session);
};

UENUM(BlueprintType)
enum class ETravelerEffectType : uint8
{
	SetFlag,
	AddToFlag,
	GiveItem,
	/** Takes Value of Item; nothing is taken if there aren't enough. */
	TakeItem,
	/** Adds Value (negative takes). */
	AddMoney,
	JoinParty,
	LeaveParty,
	/** Sets the journal's current objective to Text (empty clears it). */
	SetObjective,
};

/** A change to the session made by a line or a choice. */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerEffect
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect")
	ETravelerEffectType Type = ETravelerEffectType::SetFlag;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect",
		meta = (EditCondition = "Type == ETravelerEffectType::SetFlag || Type == ETravelerEffectType::AddToFlag", EditConditionHides))
	FName Flag;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect",
		meta = (EditCondition = "Type == ETravelerEffectType::GiveItem || Type == ETravelerEffectType::TakeItem", EditConditionHides))
	TObjectPtr<UTravelerItemDefinition> Item = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect",
		meta = (EditCondition = "Type == ETravelerEffectType::JoinParty || Type == ETravelerEffectType::LeaveParty", EditConditionHides))
	TObjectPtr<UTravelerCharacterDefinition> Character = nullptr;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect",
		meta = (EditCondition = "Type != ETravelerEffectType::JoinParty && Type != ETravelerEffectType::LeaveParty", EditConditionHides))
	int32 Value = 1;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Effect", meta = (EditCondition = "Type == ETravelerEffectType::SetObjective", EditConditionHides))
	FText Text;

	/** Applies the effect. False if it couldn't be done (not enough items, party full...); the session is then unchanged. */
	bool Apply(UTravelerSession& Session) const;

	FString Validate() const;
};

UENUM(BlueprintType)
enum class ETravelerCueType : uint8
{
	/** Cut (Duration 0) or blend over Duration seconds to the camera actor tagged Target. */
	Camera,
	/** Play Montage on the actor tagged Actor. */
	Animation,
	/** Walk the actor tagged Actor to the actor or marker tagged Target. */
	MoveTo,
	/** Turn the actor tagged Actor to face the actor or marker tagged Target. */
	LookAt,
	/** Pause for Duration seconds. */
	Wait,
	/** Play Sound. */
	Sound,
	/** Play the cinematic Sequence (a Level Sequence); confirm skips it. Usually with bWait. */
	Sequence,
};

/**
 * Staging for a line: what the scene does as it plays, carried out by UTravelerStageSubsystem. Actors are found by
 * actor tag; "Player" means the player's character. Cues with bWait hold the line back until they finish; the rest
 * run alongside it.
 */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerStageCue
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue")
	ETravelerCueType Type = ETravelerCueType::Camera;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue",
		meta = (EditCondition = "Type == ETravelerCueType::Animation || Type == ETravelerCueType::MoveTo || Type == ETravelerCueType::LookAt", EditConditionHides))
	FName Actor;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue",
		meta = (EditCondition = "Type == ETravelerCueType::Camera || Type == ETravelerCueType::MoveTo || Type == ETravelerCueType::LookAt", EditConditionHides))
	FName Target;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue", meta = (EditCondition = "Type == ETravelerCueType::Animation", EditConditionHides))
	TSoftObjectPtr<UAnimMontage> Montage;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue", meta = (EditCondition = "Type == ETravelerCueType::Sound", EditConditionHides))
	TSoftObjectPtr<USoundBase> Sound;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue", meta = (EditCondition = "Type == ETravelerCueType::Sequence", EditConditionHides))
	TSoftObjectPtr<ULevelSequence> Sequence;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue", meta = (ClampMin = 0, EditCondition = "Type == ETravelerCueType::Camera || Type == ETravelerCueType::Wait", EditConditionHides))
	float Duration = 0.f;

	/** If true, the line waits for this cue to finish before it shows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Cue")
	bool bWait = false;

	FString Validate() const;
};

USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerDialogueLine
{
	GENERATED_BODY()

	/** Who speaks. None for narration. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	TObjectPtr<UTravelerCharacterDefinition> Speaker = nullptr;

	/** Shown instead of the speaker's name when set ("???" before an introduction, or a one-off speaker). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FText SpeakerName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	ETravelerEmotion Emotion = ETravelerEmotion::Neutral;

	/** The speaker's outfit for this line's portrait. None uses the dialogue's Outfit. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	FName Outfit;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line", meta = (MultiLine = true))
	FText Text;

	/** Shown as a title card: large, centred, over the scene, with no window. The first line of Text is the title. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	bool bTitleCard = false;

	/** The line is skipped unless all of these hold. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	TArray<FTravelerCondition> Conditions;

	/** Applied when the line shows. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	TArray<FTravelerEffect> Effects;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Line")
	TArray<FTravelerStageCue> Cues;
};

USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerDialogueChoice
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Choice")
	FText Text;

	/** The choice is offered only if all of these hold. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Choice")
	TArray<FTravelerCondition> Conditions;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Choice")
	TArray<FTravelerEffect> Effects;

	/** The node to go to. None ends the conversation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Choice")
	FName Next;
};

USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerDialogueBranch
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Branch")
	TArray<FTravelerCondition> Conditions;

	/** The node to go to. None ends the conversation. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Branch")
	FName Next;
};

/**
 * A step of a conversation. After its lines: the first branch whose conditions hold is taken; failing that, the
 * choices are offered if any are available; failing that, the conversation goes to Next (None ends it).
 */
USTRUCT(BlueprintType)
struct ROKUGANTRAVELER_API FTravelerDialogueNode
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	FName Id;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	TArray<FTravelerDialogueLine> Lines;

	/**
	 * A battle fought after the node's lines, before its branches. The conversation waits for it; the flag
	 * UTravelerDialogueRunner::BattleWonFlag then holds 1 if it was won and 0 if not, for the branches to test.
	 */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	TObjectPtr<UTravelerEncounterDefinition> Battle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	TArray<FTravelerDialogueBranch> Branches;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	TArray<FTravelerDialogueChoice> Choices;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Node")
	FName Next;
};

/** A conversation or staged scene. */
UCLASS(BlueprintType)
class ROKUGANTRAVELER_API UTravelerDialogue : public UPrimaryDataAsset
{
	GENERATED_BODY()

public:
	static const FPrimaryAssetType AssetType;

	/** Where the original has this scene (map and event), and what the rebuild changed. For review, never shown. */
	UPROPERTY(EditDefaultsOnly, Category = "Dialogue", meta = (MultiLine = true))
	FString Notes;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Dialogue")
	FName StartNode;

	/** The outfit speakers' portraits use in this scene (Travel, Court, Night, Bath...). None is everyday clothes. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Dialogue")
	FName Outfit;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Dialogue")
	TArray<FTravelerDialogueNode> Nodes;

	const FTravelerDialogueNode* FindNode(FName Id) const;

	/** Every problem with the asset: duplicate or missing node ids, links to missing nodes, empty lines, bad conditions. */
	TArray<FString> Validate() const;

	virtual FPrimaryAssetId GetPrimaryAssetId() const override;
#if WITH_EDITOR
	virtual EDataValidationResult IsDataValid(FDataValidationContext& Context) const override;
#endif
};
