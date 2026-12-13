#include "Dialogue/TravelerStageSubsystem.h"

#include "Animation/AnimMontage.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Dialogue/TravelerMessagePresenter.h"
#include "Engine/GameInstance.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Game/TravelerGameSubsystem.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "LevelSequence.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Sound/SoundBase.h"

const FName UTravelerStageSubsystem::PlayerTag(TEXT("Player"));

namespace
{

	/** Seconds a walk may take before it's abandoned: twice the straight-line time, plus a second. */
	float WalkTimeLimit(const AActor& Actor, const FVector& Destination)
	{
		const ACharacter* Character = Cast<ACharacter>(&Actor);
		const float Speed = Character ? FMath::Max(50.f, Character->GetCharacterMovement()->MaxWalkSpeed) : 300.f;
		return FVector::Dist2D(Actor.GetActorLocation(), Destination) / Speed * 2.f + 1.f;
	}
}

bool UTravelerStageSubsystem::DoesSupportWorldType(const EWorldType::Type WorldType) const
{
	return WorldType == EWorldType::Game || WorldType == EWorldType::PIE;
}

TStatId UTravelerStageSubsystem::GetStatId() const
{
	RETURN_QUICK_DECLARE_CYCLE_STAT(UTravelerStageSubsystem, STATGROUP_Tickables);
}

void UTravelerStageSubsystem::OnWorldBeginPlay(UWorld& InWorld)
{
	Super::OnWorldBeginPlay(InWorld);
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(&InWorld))
	{
		Game->GetDialogueRunner()->OnLine.AddDynamic(this, &UTravelerStageSubsystem::HandleLine);
		Game->GetDialogueRunner()->OnFinished.AddDynamic(this, &UTravelerStageSubsystem::HandleFinished);
	}
}

void UTravelerStageSubsystem::Deinitialize()
{
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(GetWorld()))
	{
		Game->GetDialogueRunner()->OnLine.RemoveDynamic(this, &UTravelerStageSubsystem::HandleLine);
		Game->GetDialogueRunner()->OnFinished.RemoveDynamic(this, &UTravelerStageSubsystem::HandleFinished);
	}
	Super::Deinitialize();
}

AActor* UTravelerStageSubsystem::FindStageActor(FName Tag) const
{
	UWorld* World = GetWorld();
	if (!World || Tag.IsNone())
	{
		return nullptr;
	}
	if (Tag == PlayerTag)
	{
		return UGameplayStatics::GetPlayerPawn(World, 0);
	}
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			return *It;
		}
	}
	return nullptr;
}

bool UTravelerStageSubsystem::Play(const TArray<FTravelerStageCue>& Cues)
{
	UWorld* World = GetWorld();
	APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	bool bHolds = false;
	for (const FTravelerStageCue& Cue : Cues)
	{
		AActor* Actor = FindStageActor(Cue.Actor);
		AActor* Target = FindStageActor(Cue.Target);
		FTask Task;
		Task.Type = Cue.Type;
		Task.Actor = Actor;
		Task.bHoldsLine = Cue.bWait || Cue.Type == ETravelerCueType::Wait;
		bool bRuns = false;

		switch (Cue.Type)
		{
		case ETravelerCueType::Camera:
			if (Target && Controller)
			{
				Controller->SetViewTargetWithBlend(Target, Cue.Duration, VTBlend_Cubic);
				bCameraMoved = true;
				Task.TimeLeft = Cue.Duration;
				bRuns = Cue.Duration > 0.f;
			}
			break;
		case ETravelerCueType::Animation:
			if (ACharacter* Character = Cast<ACharacter>(Actor))
			{
				UAnimMontage* Montage = Cue.Montage.LoadSynchronous();
				Task.TimeLeft = Montage ? Character->PlayAnimMontage(Montage) : 0.f;
				bRuns = Task.TimeLeft > 0.f;
			}
			break;
		case ETravelerCueType::MoveTo:
			if (Actor && Target)
			{
				Task.Destination = Target->GetActorLocation();
				Task.TimeLeft = WalkTimeLimit(*Actor, Task.Destination);
				bRuns = true;
			}
			break;
		case ETravelerCueType::LookAt:
			if (Actor && Target)
			{
				const FVector ToTarget = Target->GetActorLocation() - Actor->GetActorLocation();
				Actor->SetActorRotation(FRotator(0.f, ToTarget.Rotation().Yaw, 0.f));
			}
			break;
		case ETravelerCueType::Wait:
			Task.TimeLeft = Cue.Duration;
			bRuns = Cue.Duration > 0.f;
			break;
		case ETravelerCueType::Sequence:
			if (ULevelSequence* Sequence = Cue.Sequence.LoadSynchronous())
			{
				ALevelSequenceActor* SequenceActor = nullptr;
				FMovieSceneSequencePlaybackSettings Settings;
				Settings.bDisableMovementInput = true;
				Settings.bDisableLookAtInput = true;
				Settings.bHideHud = false;
				// Hold the last frame until the line moves on (confirm skips to here, then continues).
				Settings.bPauseAtEnd = !Cue.bWait;
				ActiveSequence = ULevelSequencePlayer::CreateLevelSequencePlayer(World, Sequence, Settings, SequenceActor);
				if (ActiveSequence)
				{
					ActiveSequence->OnFinished.AddDynamic(this, &UTravelerStageSubsystem::HandleSequenceFinished);
					ActiveSequence->Play();
					// Runs until the sequence finishes or is skipped; the time limit is a safety net.
					Task.TimeLeft = ActiveSequence->GetDuration().AsSeconds() + 1.f;
					bRuns = true;
				}
			}
			break;
		case ETravelerCueType::Sound:
			if (USoundBase* Sound = Cue.Sound.LoadSynchronous())
			{
				UGameplayStatics::PlaySound2D(this, Sound);
				Task.TimeLeft = Sound->GetDuration();
				bRuns = Task.bHoldsLine && Task.TimeLeft > 0.f && Task.TimeLeft < INDEFINITELY_LOOPING_DURATION;
			}
			break;
		}

		const bool bMissingActor = (Cue.Type == ETravelerCueType::Animation || Cue.Type == ETravelerCueType::MoveTo
			|| Cue.Type == ETravelerCueType::LookAt) && !Actor;
		const bool bMissingTarget = (Cue.Type == ETravelerCueType::Camera || Cue.Type == ETravelerCueType::MoveTo
			|| Cue.Type == ETravelerCueType::LookAt) && !Target;
		if (bMissingActor || bMissingTarget)
		{
			UE_LOG(LogTemp, Warning, TEXT("Stage cue %s: no actor tagged %s"), *UEnum::GetValueAsString(Cue.Type),
				*(bMissingActor ? Cue.Actor : Cue.Target).ToString());
		}
		if (bRuns)
		{
			Tasks.Add(Task);
			bHolds |= Task.bHoldsLine;
		}
	}
	return bHolds;
}

bool UTravelerStageSubsystem::IsHoldingLine() const
{
	return Tasks.ContainsByPredicate([](const FTask& Task) { return Task.bHoldsLine; });
}

void UTravelerStageSubsystem::Tick(float DeltaTime)
{
	const bool bWasHolding = IsHoldingLine();
	for (int32 i = Tasks.Num() - 1; i >= 0; --i)
	{
		FTask& Task = Tasks[i];
		Task.TimeLeft -= DeltaTime;
		bool bDone = Task.TimeLeft <= 0.f;
		if (Task.Type == ETravelerCueType::MoveTo)
		{
			AActor* Actor = Task.Actor.Get();
			const FVector ToGo = Actor ? FVector(Task.Destination - Actor->GetActorLocation()) * FVector(1.f, 1.f, 0.f) : FVector::ZeroVector;
			if (!Actor || ToGo.Size() <= ArriveDistance)
			{
				bDone = true;
			}
			else if (bDone)
			{
				UE_LOG(LogTemp, Warning, TEXT("Stage walk: %s didn't reach its mark (%.0f cm short)"), *Actor->GetName(), ToGo.Size());
			}
			else if (ACharacter* Character = Cast<ACharacter>(Actor))
			{
				Character->AddMovementInput(ToGo.GetSafeNormal(), 1.f);
			}
			else
			{
				Actor->SetActorLocation(Actor->GetActorLocation() + ToGo.GetClampedToMaxSize(300.f * DeltaTime));
			}
		}
		if (bDone)
		{
			Tasks.RemoveAt(i);
		}
	}
	if (bWasHolding && !IsHoldingLine())
	{
		ReleaseLine();
	}
}

void UTravelerStageSubsystem::HandleSequenceFinished()
{
	ActiveSequence = nullptr;
	const bool bWasHolding = IsHoldingLine();
	Tasks.RemoveAll([](const FTask& Task) { return Task.Type == ETravelerCueType::Sequence; });
	if (bWasHolding && !IsHoldingLine())
	{
		ReleaseLine();
	}
}

bool UTravelerStageSubsystem::SkipSequence()
{
	if (!ActiveSequence)
	{
		return false;
	}
	ULevelSequencePlayer* Player = ActiveSequence;
	// Jumping to the end applies the sequence's final state; stopping fires OnFinished, which clears it.
	Player->GoToEndAndStop();
	if (ActiveSequence == Player)
	{
		HandleSequenceFinished();
	}
	return true;
}

void UTravelerStageSubsystem::ReleaseLine()
{
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(GetWorld()))
	{
		Game->GetMessagePresenter()->SetHeld(false);
	}
}

void UTravelerStageSubsystem::HandleLine(const FTravelerDialogueLine& Line)
{
	if (Play(Line.Cues))
	{
		if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(GetWorld()))
		{
			Game->GetMessagePresenter()->SetHeld(true);
		}
	}
}

void UTravelerStageSubsystem::HandleFinished(bool bCompleted)
{
	SkipSequence();
	Tasks.Reset();
	ReleaseLine();
	if (bCameraMoved)
	{
		bCameraMoved = false;
		APlayerController* Controller = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
		if (Controller && Controller->GetPawn())
		{
			Controller->SetViewTargetWithBlend(Controller->GetPawn(), 0.6f, VTBlend_Cubic);
		}
	}
}
