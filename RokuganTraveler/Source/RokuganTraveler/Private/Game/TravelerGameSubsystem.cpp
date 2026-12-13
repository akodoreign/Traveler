#include "Game/TravelerGameSubsystem.h"

#include "Dialogue/TravelerDialogueRunner.h"
#include "Dialogue/TravelerMessagePresenter.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr int32 UserIndex = 0;
}

UTravelerGameSubsystem* UTravelerGameSubsystem::Get(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const UGameInstance* GameInstance = World ? World->GetGameInstance() : nullptr;
	return GameInstance ? GameInstance->GetSubsystem<UTravelerGameSubsystem>() : nullptr;
}

void UTravelerGameSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Session = NewObject<UTravelerSession>(this);
	DialogueRunner = NewObject<UTravelerDialogueRunner>(this);
	MessagePresenter = NewObject<UTravelerMessagePresenter>(this);
	MessagePresenter->Bind(DialogueRunner);
}

bool UTravelerGameSubsystem::StartConversation(UTravelerDialogue* Dialogue)
{
	return !IsInConversation() && DialogueRunner->Start(Dialogue, Session);
}

bool UTravelerGameSubsystem::IsInConversation() const
{
	return DialogueRunner->GetState() != ETravelerDialogueState::Idle;
}

bool UTravelerGameSubsystem::StartNewGame(const UTravelerNewGameDefinition* Definition, TArray<FString>& OutErrors)
{
	DialogueRunner->Stop();
	return Session->StartNewGame(Definition, OutErrors);
}

UTravelerSaveGame* UTravelerGameSubsystem::MakeSave(const UTravelerSession& InSession)
{
	UTravelerSaveGame* Save = NewObject<UTravelerSaveGame>();
	Save->Version = UTravelerSaveGame::CurrentVersion;
	Save->SavedAt = FDateTime::UtcNow();
	InSession.WriteSave(Save->Session);
	return Save;
}

bool UTravelerGameSubsystem::ApplySave(const UTravelerSaveGame* Save, UTravelerSession& InSession, TArray<FString>& OutErrors)
{
	if (!Save)
	{
		OutErrors.Add(TEXT("Not a Rokugan Traveler save"));
		return false;
	}
	if (Save->Version != UTravelerSaveGame::CurrentVersion)
	{
		OutErrors.Add(FString::Printf(TEXT("Save version %d isn't supported (this build reads version %d)"), Save->Version,
			UTravelerSaveGame::CurrentVersion));
		return false;
	}
	return InSession.ReadSave(Save->Session, OutErrors);
}

bool UTravelerGameSubsystem::SaveToSlot(const FString& SlotName, TArray<FString>& OutErrors)
{
	if (SlotName.IsEmpty())
	{
		OutErrors.Add(TEXT("No save slot name"));
		return false;
	}
	if (!UGameplayStatics::SaveGameToSlot(MakeSave(*Session), SlotName, UserIndex))
	{
		OutErrors.Add(FString::Printf(TEXT("Writing save slot %s failed"), *SlotName));
		return false;
	}
	return true;
}

bool UTravelerGameSubsystem::LoadFromSlot(const FString& SlotName, TArray<FString>& OutErrors)
{
	if (!DoesSaveExist(SlotName))
	{
		OutErrors.Add(FString::Printf(TEXT("Save slot %s doesn't exist"), *SlotName));
		return false;
	}
	UTravelerSaveGame* Save = Cast<UTravelerSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName, UserIndex));
	if (!ApplySave(Save, *Session, OutErrors))
	{
		return false;
	}
	DialogueRunner->Stop();
	return true;
}

bool UTravelerGameSubsystem::DoesSaveExist(const FString& SlotName)
{
	return !SlotName.IsEmpty() && UGameplayStatics::DoesSaveGameExist(SlotName, UserIndex);
}
