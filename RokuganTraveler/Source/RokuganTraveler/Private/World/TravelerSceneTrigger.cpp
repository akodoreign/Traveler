#include "World/TravelerSceneTrigger.h"

#include "Components/BoxComponent.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "Engine/GameInstance.h"
#include "Game/TravelerGameSubsystem.h"
#include "Kismet/GameplayStatics.h"
#include "TimerManager.h"
#include "World/TravelerDoor.h"

ATravelerSceneTrigger::ATravelerSceneTrigger()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	Area = CreateDefaultSubobject<UBoxComponent>(TEXT("Area"));
	Area->SetBoxExtent(FVector(150.f, 150.f, 120.f));
	Area->SetCollisionProfileName(TEXT("Trigger"));
	RootComponent = Area;
}

void ATravelerSceneTrigger::BeginPlay()
{
	Super::BeginPlay();
	Area->OnComponentBeginOverlap.AddDynamic(this, &ATravelerSceneTrigger::HandleOverlap);
	if (bAutoStart)
	{
		GetWorldTimerManager().SetTimer(AutoStartTimer, FTimerDelegate::CreateWeakLambda(this, [this]() { Play(); }),
			FMath::Max(AutoStartDelay, 0.01f), false);
	}
}

void ATravelerSceneTrigger::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bStartWhenReady && GetWorld()->GetTimeSeconds() > AutoStartDelay && IsReady())
	{
		Play();
	}
}

void ATravelerSceneTrigger::EndPlay(const EEndPlayReason::Type Reason)
{
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this))
	{
		Game->GetDialogueRunner()->OnFinished.RemoveDynamic(this, &ATravelerSceneTrigger::HandleFinished);
	}
	Super::EndPlay(Reason);
}

bool ATravelerSceneTrigger::IsReady() const
{
	const UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (!Game || !Dialogue || bPlaying || Game->IsInConversation())
	{
		return false;
	}
	const UTravelerSession* Session = Game->GetSession();
	const bool bDone = !DoneFlag.IsNone() && Session->IsFlagSet(DoneFlag);
	const bool bAllowed = RequiredFlag.IsNone() || Session->IsFlagSet(RequiredFlag);
	return !bDone && bAllowed;
}

bool ATravelerSceneTrigger::Play()
{
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (!IsReady() || !Game->StartConversation(Dialogue))
	{
		return false;
	}
	bPlaying = true;
	Game->GetDialogueRunner()->OnFinished.AddUniqueDynamic(this, &ATravelerSceneTrigger::HandleFinished);
	return true;
}

void ATravelerSceneTrigger::HandleOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	const APawn* Pawn = Cast<APawn>(OtherActor);
	if (!bAutoStart && Pawn && Pawn->IsPlayerControlled())
	{
		Play();
	}
}

void ATravelerSceneTrigger::HandleFinished(bool bCompleted)
{
	if (!bPlaying)
	{
		return;
	}
	bPlaying = false;
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (Game)
	{
		Game->GetDialogueRunner()->OnFinished.RemoveDynamic(this, &ATravelerSceneTrigger::HandleFinished);
	}
	if (!bCompleted || !Game)
	{
		return;
	}
	if (!DoneFlag.IsNone())
	{
		Game->GetSession()->SetFlag(DoneFlag);
	}
	if (!NextLevel.IsNull())
	{
		UGameplayStatics::OpenLevel(this, FName(*NextLevel.GetLongPackageName()), true, ATravelerDoor::SpawnOption(NextSpawn));
	}
}
