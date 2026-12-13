#pragma once

#include "CoreMinimal.h"
#include "GameFramework/SaveGame.h"
#include "Subsystems/GameInstanceSubsystem.h"
#include "Game/TravelerSession.h"
#include "TravelerGameSubsystem.generated.h"

class UTravelerDialogue;
class UTravelerDialogueRunner;
class UTravelerMessagePresenter;

/** A save file. Version rises whenever FTravelerSessionSave changes in a way old saves need converting for. */
UCLASS()
class ROKUGANTRAVELER_API UTravelerSaveGame : public USaveGame
{
	GENERATED_BODY()

public:
	static constexpr int32 CurrentVersion = 1;

	UPROPERTY(SaveGame)
	int32 Version = CurrentVersion;

	UPROPERTY(SaveGame)
	FDateTime SavedAt;

	UPROPERTY(SaveGame)
	FTravelerSessionSave Session;
};

/** Owns the running play-through and moves it to and from save slots. */
UCLASS()
class ROKUGANTRAVELER_API UTravelerGameSubsystem : public UGameInstanceSubsystem
{
	GENERATED_BODY()

public:
	virtual void Initialize(FSubsystemCollectionBase& Collection) override;

	/** The game subsystem of WorldContext's game instance, or null (no world, or not a game world). */
	static UTravelerGameSubsystem* Get(const UObject* WorldContext);

	UFUNCTION(BlueprintPure, Category = "Traveler")
	UTravelerSession* GetSession() const { return Session; }

	/** Starts a conversation unless one is already running. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Dialogue")
	bool StartConversation(UTravelerDialogue* Dialogue);

	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	bool IsInConversation() const;

	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	UTravelerDialogueRunner* GetDialogueRunner() const { return DialogueRunner; }

	UFUNCTION(BlueprintPure, Category = "Traveler|Dialogue")
	UTravelerMessagePresenter* GetMessagePresenter() const { return MessagePresenter; }

	UFUNCTION(BlueprintCallable, Category = "Traveler")
	bool StartNewGame(const UTravelerNewGameDefinition* Definition, TArray<FString>& OutErrors);

	UFUNCTION(BlueprintCallable, Category = "Traveler|Save")
	bool SaveToSlot(const FString& SlotName, TArray<FString>& OutErrors);

	/** Loads SlotName into the session. On failure the session is unchanged. */
	UFUNCTION(BlueprintCallable, Category = "Traveler|Save")
	bool LoadFromSlot(const FString& SlotName, TArray<FString>& OutErrors);

	UFUNCTION(BlueprintPure, Category = "Traveler|Save")
	static bool DoesSaveExist(const FString& SlotName);

	/** Builds a save of Session (no file is written). */
	static UTravelerSaveGame* MakeSave(const UTravelerSession& Session);

	/** Checks Save's version and applies it to Session. */
	static bool ApplySave(const UTravelerSaveGame* Save, UTravelerSession& Session, TArray<FString>& OutErrors);

private:
	UPROPERTY()
	TObjectPtr<UTravelerSession> Session;

	UPROPERTY()
	TObjectPtr<UTravelerDialogueRunner> DialogueRunner;

	UPROPERTY()
	TObjectPtr<UTravelerMessagePresenter> MessagePresenter;
};
