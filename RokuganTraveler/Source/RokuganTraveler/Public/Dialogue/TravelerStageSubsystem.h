#pragma once

#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "Dialogue/TravelerDialogue.h"
#include "TravelerStageSubsystem.generated.h"

/**
 * Carries out the staging cues of each dialogue line in the running level: camera cuts and blends, walks, turns,
 * animations, sounds and pauses. While a line's waiting cues run, the message window holds the line back. When the
 * conversation ends, the camera returns to the player.
 */
UCLASS()
class ROKUGANTRAVELER_API UTravelerStageSubsystem : public UTickableWorldSubsystem
{
	GENERATED_BODY()

public:
	/** Actor tag that always means the player's character. */
	static const FName PlayerTag;

	/** Walkers closer than this to their mark, in cm (ignoring height), have arrived. */
	static constexpr float ArriveDistance = 40.f;

	virtual void OnWorldBeginPlay(UWorld& InWorld) override;
	virtual void Deinitialize() override;
	virtual void Tick(float DeltaTime) override;
	virtual TStatId GetStatId() const override;
	virtual bool DoesSupportWorldType(const EWorldType::Type WorldType) const override;

	/** Starts Cues. Returns true if any of them hold the line back. */
	bool Play(const TArray<FTravelerStageCue>& Cues);

	/** Whether cues that hold the line are still running. */
	bool IsHoldingLine() const;

	/** Every cue still running, waiting or not. */
	int32 GetRunningCueCount() const { return Tasks.Num(); }

	/** Whether a cinematic is playing. */
	bool IsPlayingSequence() const { return ActiveSequence != nullptr; }

	/** Skips the cinematic playing, if any (it jumps to its end). True if one was skipped. */
	bool SkipSequence();

	/** The actor a cue means by Tag: the player for "Player", otherwise the first actor with that tag. */
	AActor* FindStageActor(FName Tag) const;

private:
	UFUNCTION()
	void HandleLine(const FTravelerDialogueLine& Line);

	UFUNCTION()
	void HandleFinished(bool bCompleted);

	void ReleaseLine();

	struct FTask
	{
		ETravelerCueType Type = ETravelerCueType::Wait;
		TWeakObjectPtr<AActor> Actor;
		FVector Destination = FVector::ZeroVector;
		float TimeLeft = 0.f;
		bool bHoldsLine = false;
	};

	TArray<FTask> Tasks;
	bool bCameraMoved = false;

	UPROPERTY()
	TObjectPtr<class ULevelSequencePlayer> ActiveSequence;

	UFUNCTION()
	void HandleSequenceFinished();
};
