#include "World/TravelerExamine.h"

#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Game/TravelerGameSubsystem.h"
#include "UObject/ConstructorHelpers.h"

ATravelerExamine::ATravelerExamine()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;

	Area = CreateDefaultSubobject<USphereComponent>(TEXT("Area"));
	Area->SetSphereRadius(60.f);
	Area->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	RootComponent = Area;

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Sphere(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
	Marker = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Marker"));
	Marker->SetupAttachment(Area);
	Marker->SetStaticMesh(Sphere.Object);
	Marker->SetRelativeScale3D(FVector(0.15f));
	Marker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
}

bool ATravelerExamine::CanInteract_Implementation(APawn* User) const
{
	const UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	if (!Game || !Dialogue)
	{
		return false;
	}
	const UTravelerSession* Session = Game->GetSession();
	const bool bUsedUp = !HideWhenFlag.IsNone() && Session->IsFlagSet(HideWhenFlag);
	const bool bAllowed = RequiredFlag.IsNone() || Session->IsFlagSet(RequiredFlag);
	return !bUsedUp && bAllowed;
}

bool ATravelerExamine::Interact_Implementation(APawn* User)
{
	UTravelerGameSubsystem* Game = UTravelerGameSubsystem::Get(this);
	return Game && CanInteract_Implementation(User) && Game->StartConversation(Dialogue);
}

void ATravelerExamine::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Marker->SetVisibility(CanInteract_Implementation(nullptr));
}
