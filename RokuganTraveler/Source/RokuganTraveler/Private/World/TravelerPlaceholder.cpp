#include "World/TravelerPlaceholder.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Character.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

UStaticMeshComponent* TravelerPlaceholder::CreateBody(ACharacter* Owner)
{
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	// The engine's basic shape material has a Color parameter, used to tint the body.
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Tintable(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));

	const float Radius = Owner->GetCapsuleComponent()->GetUnscaledCapsuleRadius();
	const float HalfHeight = Owner->GetCapsuleComponent()->GetUnscaledCapsuleHalfHeight();

	UStaticMeshComponent* Body = Owner->CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderBody"));
	Body->SetupAttachment(Owner->GetCapsuleComponent());
	Body->SetStaticMesh(Cylinder.Object);
	Body->SetMaterial(0, Tintable.Object);
	// The engine cylinder is 100 cm across and 100 cm tall, centred on its pivot.
	Body->SetRelativeScale3D(FVector(Radius * 2.f / 100.f, Radius * 2.f / 100.f, HalfHeight * 2.f / 100.f));
	Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Body->SetCanEverAffectNavigation(false);

	UStaticMeshComponent* Nose = Owner->CreateDefaultSubobject<UStaticMeshComponent>(TEXT("PlaceholderNose"));
	Nose->SetupAttachment(Body);
	Nose->SetStaticMesh(Cube.Object);
	Nose->SetMaterial(0, Tintable.Object);
	// In the body's scaled space: a small block at the front, near head height.
	Nose->SetRelativeLocation(FVector(55.f, 0.f, 30.f));
	Nose->SetRelativeScale3D(FVector(0.3f, 0.3f, 0.08f));
	Nose->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	return Body;
}

void TravelerPlaceholder::Refresh(ACharacter* Owner, UStaticMeshComponent* Body, const FLinearColor& Color)
{
	if (!Owner || !Body)
	{
		return;
	}
	const bool bHasModel = Owner->GetMesh() && Owner->GetMesh()->GetSkeletalMeshAsset();
	Body->SetVisibility(!bHasModel, true);
	if (!bHasModel)
	{
		if (UMaterialInstanceDynamic* Material = Body->CreateDynamicMaterialInstance(0))
		{
			Material->SetVectorParameterValue(TEXT("Color"), Color);
		}
		// The nose is a darker shade of the body, so the facing direction reads at a glance.
		for (USceneComponent* Child : Body->GetAttachChildren())
		{
			UStaticMeshComponent* Nose = Cast<UStaticMeshComponent>(Child);
			UMaterialInstanceDynamic* NoseMaterial = Nose ? Nose->CreateDynamicMaterialInstance(0) : nullptr;
			if (NoseMaterial)
			{
				NoseMaterial->SetVectorParameterValue(TEXT("Color"), Color * 0.35f);
			}
		}
	}
}
