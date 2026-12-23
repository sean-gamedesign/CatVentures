// Cat Feel (2026-12-22): the last layer on the cat's body, after the whole AnimBP has run.
//
// The walking clips were made for a slower cat, so their planted paws slid. This layer lengthens each leg's swing to the
// ground the cat really covers, holds a planted paw where it landed, and carries the tail. It is cosmetic: every machine
// works it out for itself from what it already knows, and with cat.Feel 0 it hands the AnimBP's pose straight through.

#pragma once

#include "CoreMinimal.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimInstanceProxy.h"
#include "CatAnimInstance.generated.h"

USTRUCT()
struct FCatAnimProxy : public FAnimInstanceProxy
{
	GENERATED_BODY()

	FCatAnimProxy() = default;
	explicit FCatAnimProxy(UAnimInstance* Instance) : FAnimInstanceProxy(Instance) {}

	virtual void PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds) override;
	virtual bool Evaluate(FPoseContext& Output) override;

private:
	struct FLeg
	{
		FCompactPoseBoneIndex Upper = FCompactPoseBoneIndex(INDEX_NONE);
		FCompactPoseBoneIndex Lower = FCompactPoseBoneIndex(INDEX_NONE);
		FCompactPoseBoneIndex Paw   = FCompactPoseBoneIndex(INDEX_NONE);
		FVector LastPaw = FVector::ZeroVector;   // component space, before this layer
		FVector Held    = FVector::ZeroVector;   // world, where the planted paw stays
		FVector Offset  = FVector::ZeroVector;   // world, how far it is being held from the clip
		float   LowestZ = 100.0f;
		bool    bPlanted = false;
		bool    bSeeded  = false;
	};

	void CacheBoneIndices(const FBoneContainer& Bones);

	FLeg Legs[4];
	TArray<FCompactPoseBoneIndex, TInlineAllocator<8>> Tail;
	FCompactPoseBoneIndex Root = FCompactPoseBoneIndex(INDEX_NONE);
	uint16 CachedSerial = 0;
	bool   bBonesCached = false;

	// Copied from the cat on the game thread.
	FTransform ToWorld = FTransform::Identity;
	FVector TravelDir = FVector(0.0f, 1.0f, 0.0f);   // component space
	float Dt = 0.0f;
	bool  bFreshUpdate = false;
	float LegAlpha = 0.0f;
	float TailAlpha = 0.0f;
	float FloorAlpha = 0.0f;
	FVector FloorNormal = FVector::UpVector;   // component space
	float Stride = 1.0f;
	float HoldMax = 0.0f;
	float TailRaise = 0.0f;
	float TailYaw = 0.0f;
	float Drop = 0.0f;
};

UCLASS()
class CATVENTURES_API UCatAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FCatAnimProxy(this); }
};
