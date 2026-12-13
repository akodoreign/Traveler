#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "TravelerSceneTrigger.generated.h"

class UBoxComponent;
class UTravelerDialogue;

/**
 * Starts a story scene: when the level begins (bAutoStart) or when the player walks into its box. It plays once:
 * DoneFlag is set when the scene completes, and the trigger stays quiet while that flag is set or while
 * RequiredFlag isn't. A completed scene can move the story on to another level.
 */
UCLASS()
class ROKUGANTRAVELER_API ATravelerSceneTrigger : public AActor
{
	GENERATED_BODY()

public:
	ATravelerSceneTrigger();

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	TObjectPtr<UTravelerDialogue> Dialogue;

	/** Start as soon as the level is ready instead of on walking in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	bool bAutoStart = false;

	/** Start whenever the scene becomes ready (its required flag gets set, no conversation running). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	bool bStartWhenReady = false;

	/** Seconds after the level starts before an automatic scene begins (lets the fade-in finish). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene", meta = (ClampMin = 0, EditCondition = "bAutoStart"))
	float AutoStartDelay = 0.75f;

	/** Must be set for the scene to play. None means no requirement. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName RequiredFlag;

	/** Set when the scene completes; while it's set, the scene doesn't play again. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName DoneFlag;

	/** Where the story goes when the scene completes (empty stays here). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene", meta = (AllowedClasses = "/Script/Engine.World"))
	FSoftObjectPath NextLevel;

	/** The player start tag to arrive at in NextLevel. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Scene")
	FName NextSpawn;

	/** Whether the scene would play now. */
	UFUNCTION(BlueprintPure, Category = "Traveler|Scene")
	bool IsReady() const;

	/** Plays the scene if it's ready. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Scene")
	bool Play();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;
	virtual void Tick(float DeltaSeconds) override;

	UFUNCTION()
	void HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
		int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult);

	UFUNCTION()
	void HandleFinished(bool bCompleted);

	UPROPERTY(VisibleAnywhere, Category = "Scene")
	TObjectPtr<UBoxComponent> Area;

private:
	bool bPlaying = false;
	FTimerHandle AutoStartTimer;
};
