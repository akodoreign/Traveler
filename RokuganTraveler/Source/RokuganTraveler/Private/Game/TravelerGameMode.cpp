#include "Game/TravelerGameMode.h"

#include "EngineUtils.h"
#include "Game/TravelerGameSubsystem.h"
#include "GameFramework/PlayerStart.h"
#include "Kismet/GameplayStatics.h"
#include "Player/TravelerPlayerCharacter.h"
#include "Player/TravelerPlayerController.h"
#include "World/TravelerLevelSettings.h"

ATravelerGameMode::ATravelerGameMode()
{
	DefaultPawnClass = ATravelerPlayerCharacter::StaticClass();
	PlayerControllerClass = ATravelerPlayerController::StaticClass();
}

void ATravelerGameMode::InitGame(const FString& MapName, const FString& Options, FString& ErrorMessage)
{
	Super::InitGame(MapName, Options, ErrorMessage);
	RequestedSpawn = FName(*UGameplayStatics::ParseOption(Options, TEXT("Spawn")));

	UTravelerGameSubsystem* Game = GetGameInstance() ? GetGameInstance()->GetSubsystem<UTravelerGameSubsystem>() : nullptr;
	const ATravelerLevelSettings* Settings = ATravelerLevelSettings::Find(GetWorld());
	UTravelerNewGameDefinition* TestGame = Settings && Settings->NewGameForTesting ? Settings->NewGameForTesting.Get() : NewGameForTesting.Get();
	if (Game && TestGame && Game->GetSession()->GetPartySize() == 0)
	{
		TArray<FString> Errors;
		if (!Game->StartNewGame(TestGame, Errors))
		{
			for (const FString& Error : Errors)
			{
				UE_LOG(LogTemp, Error, TEXT("Test new game: %s"), *Error);
			}
		}
	}
}

int32 ATravelerGameMode::PickStart(const TArray<FName>& StartTags, FName Wanted)
{
	if (StartTags.Num() == 0)
	{
		return INDEX_NONE;
	}
	if (!Wanted.IsNone())
	{
		const int32 Tagged = StartTags.IndexOfByKey(Wanted);
		if (Tagged != INDEX_NONE)
		{
			return Tagged;
		}
	}
	const int32 Untagged = StartTags.IndexOfByKey(NAME_None);
	return Untagged != INDEX_NONE ? Untagged : 0;
}

AActor* ATravelerGameMode::ChoosePlayerStart_Implementation(AController* Player)
{
	TArray<APlayerStart*> Starts;
	TArray<FName> StartTags;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It)
	{
		Starts.Add(*It);
		StartTags.Add(It->PlayerStartTag);
	}
	const int32 Picked = PickStart(StartTags, RequestedSpawn);
	if (!RequestedSpawn.IsNone() && (Picked == INDEX_NONE || StartTags[Picked] != RequestedSpawn))
	{
		UE_LOG(LogTemp, Warning, TEXT("No player start tagged %s; using a default one"), *RequestedSpawn.ToString());
	}
	return Picked == INDEX_NONE ? Super::ChoosePlayerStart_Implementation(Player) : Starts[Picked];
}
