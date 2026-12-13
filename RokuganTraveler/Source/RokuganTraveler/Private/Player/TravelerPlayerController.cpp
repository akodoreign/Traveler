#include "Player/TravelerPlayerController.h"

#include "Dialogue/TravelerMessagePresenter.h"
#include "EnhancedInputComponent.h"
#include "Engine/GameInstance.h"
#include "EnhancedInputSubsystems.h"
#include "Game/TravelerGameSubsystem.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Player/TravelerPlayerCharacter.h"
#include "Dialogue/TravelerDialogueRunner.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "TimerManager.h"
#include "UI/TravelerMessageWidget.h"
#include "UI/TravelerBattleWidget.h"
#include "Dialogue/TravelerStageSubsystem.h"
#include "Battle/TravelerBattleMenu.h"
#include "Battle/TravelerBattleSubsystem.h"
#include "Battle/TravelerBattleTypes.h"
#include "World/TravelerNPC.h"
#include "World/TravelerSceneTrigger.h"
#include "EngineUtils.h"
#include "UnrealClient.h"

namespace
{
	/** Maps Key to a 2D move action: Swizzle turns X input into Y (forward), Negate flips the direction. */
	void MapMoveKey(UInputMappingContext* Context, UInputAction* Action, FKey Key, bool bSwizzle, bool bNegate)
	{
		FEnhancedActionKeyMapping& Mapping = Context->MapKey(Action, Key);
		UObject* Outer = Context;
		if (bSwizzle)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Outer));
		}
		if (bNegate)
		{
			Mapping.Modifiers.Add(NewObject<UInputModifierNegate>(Outer));
		}
	}

}

ATravelerPlayerController::ATravelerPlayerController()
{
	BuildInput();
}

void ATravelerPlayerController::BuildInput()
{
	FieldMapping = CreateDefaultSubobject<UInputMappingContext>(TEXT("FieldMapping"));
	MoveAction = CreateDefaultSubobject<UInputAction>(TEXT("Move"));
	MoveAction->ValueType = EInputActionValueType::Axis2D;
	ConfirmAction = CreateDefaultSubobject<UInputAction>(TEXT("Confirm"));
	BackAction = CreateDefaultSubobject<UInputAction>(TEXT("Back"));
	CursorUpAction = CreateDefaultSubobject<UInputAction>(TEXT("CursorUp"));
	CursorDownAction = CreateDefaultSubobject<UInputAction>(TEXT("CursorDown"));
	BoostUpAction = CreateDefaultSubobject<UInputAction>(TEXT("BoostUp"));
	BoostDownAction = CreateDefaultSubobject<UInputAction>(TEXT("BoostDown"));
}

void ATravelerPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (!IsLocalController())
	{
		return;
	}

	// Key mappings are added at runtime: modifier objects can't be default subobjects of a mapping's array.
	FieldMapping->UnmapAll();
	for (const FKey& Key : {EKeys::Right, EKeys::D, EKeys::Gamepad_DPad_Right})
	{
		MapMoveKey(FieldMapping, MoveAction, Key, false, false);
	}
	for (const FKey& Key : {EKeys::Left, EKeys::A, EKeys::Gamepad_DPad_Left})
	{
		MapMoveKey(FieldMapping, MoveAction, Key, false, true);
	}
	for (const FKey& Key : {EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up})
	{
		MapMoveKey(FieldMapping, MoveAction, Key, true, false);
	}
	for (const FKey& Key : {EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down})
	{
		MapMoveKey(FieldMapping, MoveAction, Key, true, true);
	}
	FieldMapping->MapKey(MoveAction, EKeys::Gamepad_Left2D);
	for (const FKey& Key : {EKeys::Z, EKeys::Enter, EKeys::E, EKeys::Gamepad_FaceButton_Bottom})
	{
		FieldMapping->MapKey(ConfirmAction, Key);
	}
	for (const FKey& Key : {EKeys::X, EKeys::SpaceBar, EKeys::Gamepad_FaceButton_Right})
	{
		FieldMapping->MapKey(BackAction, Key);
	}
	for (const FKey& Key : {EKeys::Up, EKeys::W, EKeys::Gamepad_DPad_Up, EKeys::Gamepad_LeftStick_Up})
	{
		FieldMapping->MapKey(CursorUpAction, Key);
	}
	for (const FKey& Key : {EKeys::Down, EKeys::S, EKeys::Gamepad_DPad_Down, EKeys::Gamepad_LeftStick_Down})
	{
		FieldMapping->MapKey(CursorDownAction, Key);
	}

	for (const FKey& Key : {EKeys::Right, EKeys::D, EKeys::Gamepad_DPad_Right, EKeys::Gamepad_RightShoulder})
	{
		FieldMapping->MapKey(BoostUpAction, Key);
	}
	for (const FKey& Key : {EKeys::Left, EKeys::A, EKeys::Gamepad_DPad_Left, EKeys::Gamepad_LeftShoulder})
	{
		FieldMapping->MapKey(BoostDownAction, Key);
	}

	if (UEnhancedInputLocalPlayerSubsystem* Input = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(GetLocalPlayer()))
	{
		Input->AddMappingContext(FieldMapping, 0);
	}

	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this))
	{
		MessageWidget = CreateWidget<UTravelerMessageWidget>(this, UTravelerMessageWidget::StaticClass());
		if (MessageWidget)
		{
			MessageWidget->SetPresenter(Game->GetMessagePresenter());
			MessageWidget->SetSession(Game->GetSession());
			MessageWidget->AddToViewport(10);
		}
		BattleWidget = CreateWidget<UTravelerBattleWidget>(this, UTravelerBattleWidget::StaticClass());
		if (BattleWidget)
		{
			BattleWidget->SetBattleSystem(BattleSystem());
			BattleWidget->AddToViewport(20);
		}
	}
}

void ATravelerPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(InputComponent);
	if (!Input)
	{
		UE_LOG(LogTemp, Error, TEXT("Traveler needs the Enhanced Input component (Project Settings > Input)"));
		return;
	}
	Input->BindAction(MoveAction, ETriggerEvent::Triggered, this, &ATravelerPlayerController::OnMove);
	Input->BindAction(ConfirmAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnConfirm);
	Input->BindAction(BackAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnBackPressed);
	Input->BindAction(BackAction, ETriggerEvent::Completed, this, &ATravelerPlayerController::OnBackReleased);
	Input->BindAction(CursorUpAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnCursorUp);
	Input->BindAction(CursorDownAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnCursorDown);
	Input->BindAction(BoostUpAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnBoostUp);
	Input->BindAction(BoostDownAction, ETriggerEvent::Started, this, &ATravelerPlayerController::OnBoostDown);
}

void ATravelerPlayerController::PlayerTick(float DeltaTime)
{
	Super::PlayerTick(DeltaTime);
	if (DebugMoveSeconds > 0.f)
	{
		DebugMoveSeconds -= DeltaTime;
		if (ATravelerPlayerCharacter* Traveler = Cast<ATravelerPlayerCharacter>(GetPawn()); Traveler && !InConversation())
		{
			Traveler->MoveInput(DebugMove);
		}
	}
}

void ATravelerPlayerController::TravelerAfter(float Seconds, const FString& Command)
{
#if !UE_BUILD_SHIPPING
	// The timer lives on the game instance so a script keeps running across level changes; it runs on whichever
	// player controller exists when it fires.
	const FString Line = Command.Replace(TEXT("+"), TEXT(" "));
	UGameInstance* GameInstance = GetGameInstance();
	if (!GameInstance)
	{
		return;
	}
	FTimerHandle Handle;
	GameInstance->GetTimerManager().SetTimer(Handle, FTimerDelegate::CreateWeakLambda(GameInstance, [GameInstance, Line]()
	{
		if (APlayerController* Controller = GameInstance->GetFirstLocalPlayerController())
		{
			Controller->ConsoleCommand(Line);
		}
	}), FMath::Max(Seconds, 0.01f), false);
#endif
}

void ATravelerPlayerController::TravelerWalk(float X, float Y, float Seconds)
{
#if !UE_BUILD_SHIPPING
	DebugMove = FVector2D(X, Y);
	DebugMoveSeconds = Seconds;
#endif
}

void ATravelerPlayerController::TravelerTalkTo(FName Tag)
{
#if !UE_BUILD_SHIPPING
	for (TActorIterator<ATravelerNPC> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			const bool bStarted = ITravelerInteractable::Execute_Interact(*It, GetPawn());
			UE_LOG(LogTemp, Display, TEXT("TravelerTalkTo %s: %s"), *Tag.ToString(), bStarted ? TEXT("started") : TEXT("refused"));
			return;
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("TravelerTalkTo: no NPC tagged %s"), *Tag.ToString());
#endif
}

void ATravelerPlayerController::TravelerScene(FName Tag)
{
#if !UE_BUILD_SHIPPING
	for (TActorIterator<ATravelerSceneTrigger> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(Tag))
		{
			UE_LOG(LogTemp, Display, TEXT("TravelerScene %s: %s"), *Tag.ToString(), It->Play() ? TEXT("playing") : TEXT("not ready"));
			return;
		}
	}
	UE_LOG(LogTemp, Warning, TEXT("TravelerScene: no scene tagged %s"), *Tag.ToString());
#endif
}

void ATravelerPlayerController::TravelerSetFlag(FName Flag, int32 Value)
{
#if !UE_BUILD_SHIPPING
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this))
	{
		Game->GetSession()->SetFlag(Flag, Value);
	}
#endif
}

void ATravelerPlayerController::TravelerConfirm()
{
#if !UE_BUILD_SHIPPING
	OnConfirm(FInputActionValue(true));
#endif
}

void ATravelerPlayerController::TravelerBattle(const FString& Path)
{
#if !UE_BUILD_SHIPPING
	UTravelerEncounterDefinition* Encounter = LoadObject<UTravelerEncounterDefinition>(nullptr, *Path);
	UTravelerBattleSubsystem* Battle = BattleSystem();
	const bool bStarted = Encounter && Battle && Battle->StartBattle(Encounter);
	UE_LOG(LogTemp, Display, TEXT("TravelerBattle %s: %s"), *Path, bStarted ? TEXT("started") : TEXT("refused"));
#endif
}

void ATravelerPlayerController::TravelerBoost(int32 Delta)
{
#if !UE_BUILD_SHIPPING
	Delta > 0 ? OnBoostUp(FInputActionValue(true)) : OnBoostDown(FInputActionValue(true));
#endif
}

void ATravelerPlayerController::TravelerBack()
{
#if !UE_BUILD_SHIPPING
	OnBackPressed(FInputActionValue(true));
#endif
}

void ATravelerPlayerController::TravelerCursor(int32 Delta)
{
#if !UE_BUILD_SHIPPING
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu())
	{
		Battle->GetMenu()->MoveCursor(Delta);
		return;
	}
	if (UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this); Game && Game->IsInConversation())
	{
		Game->GetMessagePresenter()->MoveSelection(Delta);
	}
#endif
}

void ATravelerPlayerController::TravelerShot(const FString& Name)
{
#if !UE_BUILD_SHIPPING
	const FString Dir = FPaths::ProjectSavedDir() / TEXT("Screenshots/Traveler");
	IFileManager::Get().MakeDirectory(*Dir, true);
	FScreenshotRequest::RequestScreenshot(Dir / (Name + TEXT(".png")), true, false);
	UE_LOG(LogTemp, Display, TEXT("TravelerShot: %s"), *(Dir / (Name + TEXT(".png"))));
#endif
}

void ATravelerPlayerController::TravelerReport()
{
#if !UE_BUILD_SHIPPING
	const APawn* Traveler = GetPawn();
	const ATravelerPlayerCharacter* Field = Cast<ATravelerPlayerCharacter>(Traveler);
	const AActor* Target = Field ? Field->FindInteractTarget() : nullptr;
	const UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	UE_LOG(LogTemp, Display, TEXT("TravelerReport: at %s facing %.0f; target %s; conversation %s; line \"%s\""),
		Traveler ? *Traveler->GetActorLocation().ToCompactString() : TEXT("(no pawn)"),
		Traveler ? Traveler->GetActorRotation().Yaw : 0.f,
		Target ? *Target->GetName() : TEXT("(none)"),
		Game && Game->IsInConversation() ? TEXT("on") : TEXT("off"),
		Game ? *Game->GetMessagePresenter()->GetVisibleText() : TEXT(""));
#endif
}

bool ATravelerPlayerController::InConversation() const
{
	const UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	const UTravelerBattleSubsystem* Battle = BattleSystem();
	return (Game && Game->IsInConversation()) || (Battle && Battle->IsInBattle());
}

UTravelerBattleSubsystem* ATravelerPlayerController::BattleSystem() const
{
	return GetWorld() ? GetWorld()->GetSubsystem<UTravelerBattleSubsystem>() : nullptr;
}

void ATravelerPlayerController::OnBoostUp(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu())
	{
		Battle->GetMenu()->AdjustBoost(1);
	}
}

void ATravelerPlayerController::OnBoostDown(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu())
	{
		Battle->GetMenu()->AdjustBoost(-1);
	}
}

void ATravelerPlayerController::OnMove(const FInputActionValue& Value)
{
	if (InConversation())
	{
		return;
	}
	if (ATravelerPlayerCharacter* Traveler = Cast<ATravelerPlayerCharacter>(GetPawn()))
	{
		Traveler->MoveInput(Value.Get<FVector2D>());
	}
}

void ATravelerPlayerController::OnConfirm(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->IsInBattle())
	{
		if (Battle->IsShowingResult())
		{
			Battle->Dismiss();
		}
		else if (Battle->GetMenu())
		{
			Battle->GetMenu()->Confirm();
			Battle->CheckFinished();
		}
		return;
	}
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (Game && Game->IsInConversation())
	{
		// Confirm skips a cinematic first.
		if (UTravelerStageSubsystem* Stage = GetWorld()->GetSubsystem<UTravelerStageSubsystem>(); Stage && Stage->SkipSequence())
		{
			return;
		}
		UTravelerMessagePresenter* Presenter = Game->GetMessagePresenter();
		if (Presenter->GetChoices().Num() > 0)
		{
			Presenter->Confirm();
		}
		else
		{
			Presenter->Continue();
		}
		return;
	}
	if (ATravelerPlayerCharacter* Traveler = Cast<ATravelerPlayerCharacter>(GetPawn()))
	{
		Traveler->TryInteract();
	}
}

void ATravelerPlayerController::OnBackPressed(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu() && !Battle->IsShowingResult())
	{
		Battle->GetMenu()->Back();
		return;
	}
	if (InConversation())
	{
		return;
	}
	if (ACharacter* Traveler = Cast<ACharacter>(GetPawn()))
	{
		Traveler->Jump();
	}
}

void ATravelerPlayerController::OnBackReleased(const FInputActionValue& Value)
{
	if (ACharacter* Traveler = Cast<ACharacter>(GetPawn()))
	{
		Traveler->StopJumping();
	}
}

void ATravelerPlayerController::OnCursorUp(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu())
	{
		Battle->GetMenu()->MoveCursor(-1);
		return;
	}
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (Game && Game->IsInConversation())
	{
		Game->GetMessagePresenter()->MoveSelection(-1);
	}
}

void ATravelerPlayerController::OnCursorDown(const FInputActionValue& Value)
{
	if (UTravelerBattleSubsystem* Battle = BattleSystem(); Battle && Battle->GetMenu())
	{
		Battle->GetMenu()->MoveCursor(1);
		return;
	}
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (Game && Game->IsInConversation())
	{
		Game->GetMessagePresenter()->MoveSelection(1);
	}
}
