#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Character.h"
#include "World/TravelerInteractable.h"
#include "TravelerNPC.generated.h"

class UTravelerCharacterDefinition;
class UTravelerDialogue;
class UStaticMeshComponent;

/** Someone in the field who can be talked to, and who can be moved and animated by staged scenes. */
UCLASS()
class ROKUGANTRAVELER_API ATravelerNPC : public ACharacter, public ITravelerInteractable
{
	GENERATED_BODY()

public:
	ATravelerNPC();

	/** What they say when talked to. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NPC")
	TObjectPtr<UTravelerDialogue> Dialogue;

	/** The party character this is, if any. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NPC")
	TObjectPtr<UTravelerCharacterDefinition> Character;

	/** Hide this NPC while Character is in the party (the original hides party members' field NPCs the same way). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NPC")
	bool bHideWhileInParty = true;

	/** Turn to face whoever talks to them. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "NPC")
	bool bFaceSpeaker = true;

	virtual bool CanInteract_Implementation(APawn* User) const override;
	virtual bool Interact_Implementation(APawn* User) override;

	/** Shows or hides the NPC (and its collision) according to the party. */
	UFUNCTION()
	void RefreshPresence();

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Stand-in body until the character models are imported. */
	UPROPERTY(VisibleAnywhere, Category = "Placeholder")
	TObjectPtr<UStaticMeshComponent> PlaceholderBody;
};
