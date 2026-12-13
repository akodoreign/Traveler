#include "EngineUtils.h"
#include "World/TravelerInteractable.h"
#include "World/TravelerLevelSettings.h"

int32 TravelerInteraction::PickTarget(const FVector& Origin, const FVector& Forward, const TArray<FVector>& Candidates, float Range,
	float MinDot)
{
	const FVector Facing = FVector(Forward.X, Forward.Y, 0.f).GetSafeNormal();
	int32 Best = INDEX_NONE;
	float BestDistSq = FMath::Square(Range);
	for (int32 i = 0; i < Candidates.Num(); ++i)
	{
		const FVector Offset = FVector(Candidates[i].X - Origin.X, Candidates[i].Y - Origin.Y, 0.f);
		const float DistSq = Offset.SizeSquared();
		if (DistSq > BestDistSq)
		{
			continue;
		}
		// Something right at the player's feet counts as in front.
		const bool bInFront = DistSq < KINDA_SMALL_NUMBER || FVector::DotProduct(Offset.GetSafeNormal(), Facing) >= MinDot;
		if (bInFront)
		{
			Best = i;
			BestDistSq = DistSq;
		}
	}
	return Best;
}

float ATravelerLevelSettings::DistanceForViewHeight(float InViewHeight, float VerticalFov)
{
	const float HalfFov = FMath::DegreesToRadians(FMath::Clamp(VerticalFov, 1.f, 179.f) * 0.5f);
	return InViewHeight * 0.5f / FMath::Tan(HalfFov);
}

float ATravelerLevelSettings::HorizontalFov(float VerticalFov, float AspectRatio)
{
	const float HalfFov = FMath::DegreesToRadians(FMath::Clamp(VerticalFov, 1.f, 179.f) * 0.5f);
	return FMath::RadiansToDegrees(2.f * FMath::Atan(FMath::Tan(HalfFov) * AspectRatio));
}

const ATravelerLevelSettings* ATravelerLevelSettings::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<ATravelerLevelSettings> It(const_cast<UWorld*>(World)); It; ++It)
		{
			return *It;
		}
	}
	return nullptr;
}
