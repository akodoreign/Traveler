#include "Game/TravelerGameSubsystem.h"

#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr int32 UserIndex = 0;
}

void UTravelerGameSubsystem::Initialize(FSubsystemCollectionBase& Collection)
{
	Super::Initialize(Collection);
	Session = NewObject<UTravelerSession>(this);
}

bool UTravelerGameSubsystem::StartNewGame(const UTravelerNewGameDefinition* Definition, TArray<FString>& OutErrors)
{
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
	return ApplySave(Cast<UTravelerSaveGame>(UGameplayStatics::LoadGameFromSlot(SlotName, UserIndex)), *Session, OutErrors);
}

bool UTravelerGameSubsystem::DoesSaveExist(const FString& SlotName)
{
	return !SlotName.IsEmpty() && UGameplayStatics::DoesSaveGameExist(SlotName, UserIndex);
}
