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
		float Clear = 0.0f;                       // extra lift for a low forward swing
		float StepT = -1.0f;                       // 0..1 while the paw is taking a corrective step
		FVector StepFrom = FVector::ZeroVector;    // world, from the offset it had
		bool    bHome = false;                     // that step brings a standing cat's paw back under it
		FVector StepAhead = FVector::ZeroVector;   // world, how far ahead it is being put down
		FVector LastGoal = FVector::ZeroVector;    // world, where it was put last frame (new gaits)
		bool    bHasGoal = false;
		float   Carry = 0.0f;                      // cm it is held up while it crosses the floor
		bool    bPlanted = false;
		bool    bSeeded  = false;
	};

	void CacheBoneIndices(const FBoneContainer& Bones);

	FLeg Legs[4];
	TArray<FCompactPoseBoneIndex, TInlineAllocator<8>> Tail;
	FCompactPoseBoneIndex Root = FCompactPoseBoneIndex(INDEX_NONE);
	FCompactPoseBoneIndex Scapula[2] = { FCompactPoseBoneIndex(INDEX_NONE), FCompactPoseBoneIndex(INDEX_NONE) };
	FCompactPoseBoneIndex Hips = FCompactPoseBoneIndex(INDEX_NONE), MidBack = FCompactPoseBoneIndex(INDEX_NONE), Neck = FCompactPoseBoneIndex(INDEX_NONE);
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
	float MontageFade = 1.0f;
	float HoldAlpha = 0.0f;    // holding and stepping: off under a montage; keeping out of the floor is not
	float SpeedChange = 0.0f;  // cm/s per second, smoothed
	float StoodFor = 0.0f;     // seconds since it last moved or turned
	// cm from its own hip joint: where a hind paw starts to give way sideways, and how much further it can ever get.
	static constexpr float SplayFrom = 5.5f, SplayMore = 3.0f, CrossFrom = 2.5f, CrossMore = 2.0f;
	float SteadyFor = 0.0f;    // seconds since it last changed much: the launch clip is still blending out after it
	float StepTime = 0.0f, StepLift = 0.0f, GroundSpeed = 0.0f;
	FVector FloorNormal = FVector::UpVector;   // component space, and a point on that floor
	FVector FloorPoint = FVector::ZeroVector;
	float Stride = 1.0f;
	float GaitStride = 0.0f;   // the new gaits' stride, eased; 0 = not running
	bool  bCarry = false;      // holding something: facing it, whichever way the cat goes
	float CarrySign = 1.0f;    // -1 = the walk is playing backwards
	FVector SwingDir = FVector(0.0f, 1.0f, 0.0f);   // component space: where a carry turns the clip's forward swing to
	float HoldMax = 0.0f;
	float TailRaise = 0.0f;
	float TailYaw = 0.0f;
	float Brace = 0.0f;        // a hard reversal: how far the cat has gathered itself
	float Drop = 0.0f;
	bool  bNewGait = false;    // the new clips may be playing: their body curves must be applied even in the air
	float Braking = 0.0f;      // 1 = in a sprint's stop: the hind paws brake in turn
	float GaitRate = 1.0f;     // how fast the AnimBP plays the clips
};

UCLASS()
class CATVENTURES_API UCatAnimInstance : public UAnimInstance
{
	GENERATED_BODY()

public:
#if WITH_EDITOR
	/** Editor only (Tools/CatAnim/unreal/gait_import.py): work out a blendspace's lookup again after a script changed its samples. */
	UFUNCTION(BlueprintCallable, Category = "CatVentures|Animation")
	static void RebuildBlendSpace(class UBlendSpace* BlendSpace);
#endif

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override { return new FCatAnimProxy(this); }
};
