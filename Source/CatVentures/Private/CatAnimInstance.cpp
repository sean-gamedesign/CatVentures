#include "CatAnimInstance.h"

#include "CatBase.h"
#include "Algo/Find.h"
#include "Animation/BlendSpace.h"
#include "BonePose.h"
#include "Components/SkeletalMeshComponent.h"
#include "CatScaleGate.h"
#include "EngineUtils.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarCatLife(
	TEXT("cat.Life"), 2,
	TEXT("Cat Life: 2 = a relaxed tail, and ears, head and breath that answer what the cat passes. 1 = the tail only. 0 = the cat of 1187b74."),
	ECVF_Default);

static TAutoConsoleVariable<int32> CVarCatBody(
	TEXT("cat.Body"), 1,
	TEXT("1 = the body keeps to its line in a walk and a trot. 0 = it slides from side to side with every step, as in 2581f0b."),
	ECVF_Default);

void UCatAnimInstance::NativeInitializeAnimation()
{
	Super::NativeInitializeAnimation();
	NativeUpdateAnimation(0.0f);
}

void UCatAnimInstance::NativeUpdateAnimation(float DeltaSeconds)
{
	Super::NativeUpdateAnimation(DeltaSeconds);
	GaitSpace = CVarCatBody.GetValueOnGameThread() != 0 && SteadyGait ? SteadyGait : SwayingGait;
}

#if WITH_EDITOR
void UCatAnimInstance::RebuildBlendSpace(UBlendSpace* BlendSpace)
{
	if (BlendSpace)
	{
		BlendSpace->Modify();
		BlendSpace->ResampleData();
		BlendSpace->MarkPackageDirty();
	}
}
#endif

void FCatAnimProxy::PreUpdate(UAnimInstance* InAnimInstance, float DeltaSeconds)
{
	FAnimInstanceProxy::PreUpdate(InAnimInstance, DeltaSeconds);

	const ACatBase* Cat = InAnimInstance ? Cast<ACatBase>(InAnimInstance->GetOwningActor()) : nullptr;
	const USkeletalMeshComponent* Mesh = InAnimInstance ? InAnimInstance->GetSkelMeshComponent() : nullptr;
	if (!Cat || !Mesh)
	{
		LegAlpha = TailAlpha = FloorAlpha = HoldAlpha = 0.0f;
		return;
	}
	Dt = DeltaSeconds;
	bFreshUpdate = true;
	ToWorld   = Mesh->GetComponentTransform();
	MontageFade = FMath::FInterpConstantTo(MontageFade, InAnimInstance->IsAnyMontagePlaying() ? 0.0f : 1.0f, DeltaSeconds, 12.0f);
	LegAlpha  = MontageFade * Cat->FeelLegAlpha;
	TailAlpha = Cat->FeelTailAlpha;
	FloorAlpha = Cat->FeelFloorAlpha;
	HoldAlpha = MontageFade * FloorAlpha;
	FloorNormal = FVector::UpVector;
	FloorPoint = FVector::ZeroVector;
	if (const UCharacterMovementComponent* Move = Cat->GetCharacterMovement())
	{
		if (Move->CurrentFloor.IsWalkableFloor())
		{
			// From the floor itself, not the mesh: a stop and a landing lower the whole mesh, and the paws must stay on top.
			FloorNormal = ToWorld.InverseTransformVectorNoScale(Move->CurrentFloor.HitResult.ImpactNormal);
			FloorPoint = ToWorld.InverseTransformPosition(Move->CurrentFloor.HitResult.ImpactPoint);
			if (FloorNormal.Z < 0.6f)
			{
				FloorNormal = FVector::UpVector;   // the lip of a step, not a slope
			}
		}
	}
	Stride    = Cat->FeelStride;
	bNewGait  = Cat->bFeelNewGait;
	Braking   = FMath::FInterpConstantTo(Braking, bNewGait && Cat->bGoSkid ? 1.0f : 0.0f, DeltaSeconds, bNewGait && Cat->bGoSkid ? 20.0f : 6.0f);
	GaitRate  = FMath::Max(FMath::Abs(Cat->FeelGaitRate), 0.1f);
	HoldMax   = Cat->FeelPawHoldMax;
	StepTime  = Cat->FeelPawStepTime;
	StepLift  = Cat->FeelPawStepLift;
	const float NowSpeed = Cat->GetVelocity().Size2D();
	if (DeltaSeconds > KINDA_SMALL_NUMBER)
	{
		SpeedChange = FMath::FInterpTo(SpeedChange, (NowSpeed - GroundSpeed) / DeltaSeconds, DeltaSeconds, 20.0f);
		SteadyFor = FMath::Abs(SpeedChange) < 150.0f ? SteadyFor + DeltaSeconds : 0.0f;
	}
	StoodFor = NowSpeed < 12.0f && !Cat->bGoTurn && Cat->bIsOnGround ? StoodFor + DeltaSeconds : 0.0f;
	GroundSpeed = NowSpeed;
	TailRaise = Cat->FeelTailRaise;
	TailYaw   = Cat->FeelTailYaw;
	Brace     = Cat->FeelBrace * Cat->FeelBraceAmount;
	if (const UCatAnimInstance* CatInstance = Cast<UCatAnimInstance>(InAnimInstance))
	{
		UpdateLife(*Cat, *CatInstance, DeltaSeconds);
		UpdateExpression(*Cat, *CatInstance, DeltaSeconds);
	}

	FVector Travel = ToWorld.InverseTransformVectorNoScale(Cat->GetVelocity());
	Travel.Z = 0.0f;
	if (Travel.Normalize())
	{
		TravelDir = Travel;
	}
	CarrySign = Cat->FeelCarrySign;
	bCarry = Cat->bFeelCarryStride;
	SwingDir = bCarry && LegAlpha > 0.0f ? FMath::VInterpTo(SwingDir, TravelDir * CarrySign, DeltaSeconds, 12.0f) : TravelDir * CarrySign;
}

// The tail's own life. A straight walk gives it nothing to answer, so it carries a slow sway whose two periods never line up
// with each other or with the stride, and a tip resting to one side that settles to another when the cat starts, stops or
// comes out of a turn. Turns and changes of speed go in at the root and travel down it.
void FCatAnimProxy::UpdateLife(const ACatBase& Cat, const UCatAnimInstance& Instance, float DeltaSeconds)
{
	if (CVarCatLife.GetValueOnGameThread() == 0 || TailAlpha <= 0.0f)
	{
		// In the air, in a carry, on a wall: the tail is the clip's. It comes back from rest, but the clock and the tip's side
		// go on from where they were, or every landing would replay the same few seconds.
		LifeAlpha = 0.0f;
		for (int32 i = 0; i < TailJoints; ++i)
		{
			TailSide[i] = TailSideVel[i] = TailUp[i] = TailUpVel[i] = 0.0f;
		}
		return;
	}
	if (!bLifeSeeded)
	{
		LifeRandom.Initialize(Cat.GetUniqueID());
		LifeClock = LifeRandom.FRandRange(0.0f, 60.0f);
		bLifeSeeded = true;
	}
	LifeAlpha = FMath::FInterpConstantTo(LifeAlpha, 1.0f, DeltaSeconds, 2.5f);

	const float Going = FMath::GetMappedRangeValueClamped(FVector2D(15.0f, 80.0f), FVector2D(0.0f, 1.0f), GroundSpeed);
	const float Running = FMath::GetMappedRangeValueClamped(FVector2D(260.0f, 370.0f), FVector2D(0.0f, 1.0f), GroundSpeed);
	LifeClock += DeltaSeconds * FMath::Lerp(0.6f, 1.0f, Going);

	// Something to answer: it set off, it stopped, it came out of a turn. Otherwise now and then.
	const bool bMoving = GroundSpeed > (bLifeMoving ? 20.0f : 45.0f);
	const bool bTurning = FMath::Abs(Cat.FeelTurnRate) > (bLifeTurning ? 40.0f : 130.0f);
	LifeSincePose += DeltaSeconds;
	LifeNextPose -= DeltaSeconds;
	if ((bMoving != bLifeMoving || (bLifeTurning && !bTurning)) && LifeSincePose > 1.5f)
	{
		LifeNextPose = FMath::Min(LifeNextPose, 0.2f);
	}
	bLifeMoving = bMoving;
	bLifeTurning = bTurning;
	if (LifeNextPose <= 0.0f)
	{
		const float Was = TipCurlGoal == 0.0f ? (LifeRandom.FRand() < 0.5f ? -1.0f : 1.0f) : FMath::Sign(TipCurlGoal);
		TipCurlGoal = (LifeRandom.FRand() < 0.65f ? -Was : Was) * LifeRandom.FRandRange(0.55f, 1.0f);
		LifeNextPose = LifeRandom.FRandRange(4.0f, 9.0f);
		LifeSincePose = 0.0f;
	}

	const float Swell = 0.7f + 0.3f * FMath::Sin(UE_TWO_PI * 0.071f * LifeClock);
	const float Sway = Swell * (0.6f * FMath::Sin(UE_TWO_PI * 0.53f * LifeClock) + 0.4f * FMath::Sin(UE_TWO_PI * 0.31f * LifeClock + 1.3f));
	// In a turn the whole tail trails; a tip hooked the other way would undo it.
	const float Turning = FMath::Clamp(FMath::Abs(TailYaw) / 25.0f, 0.0f, 1.0f);
	TipCurlMax = Instance.LifeTipCurl * (1.0f - 0.5f * Running) * (1.0f - 0.7f * Turning);
	const float SideGoal = Instance.LifeSway * Sway * FMath::Lerp(0.45f, 1.0f, Going) * (1.0f - 0.45f * Running) - Instance.LifeTurnLean * TailYaw;
	const float UpGoal = Instance.LifeSpeedThrow * FMath::Clamp(-SpeedChange / 900.0f, -1.0f, 1.0f)
		+ 5.0f * FMath::Sin(UE_TWO_PI * 0.19f * LifeClock);

	// The same curve at any frame rate: fixed small steps.
	const float Whole = FMath::Min(DeltaSeconds, 0.1f);
	const int32 Steps = FMath::Max(1, FMath::CeilToInt(Whole * 120.0f));
	const float H = Whole / Steps;
	const float W = Instance.LifeTailSpring, W2 = W * W, Damp = 2.0f * 0.6f * W;
	for (int32 s = 0; s < Steps; ++s)
	{
		TipCurlVel += (4.8f * (TipCurlGoal - TipCurl) - 3.6f * TipCurlVel) * H;   // about a second and a half to settle over
		TipCurl += TipCurlVel * H;
		for (int32 i = 0; i < TailJoints; ++i)
		{
			TailSideVel[i] += (W2 * ((i ? TailSide[i - 1] : SideGoal) - TailSide[i]) - Damp * TailSideVel[i]) * H;
			TailSide[i] += TailSideVel[i] * H;
			TailUpVel[i] += (W2 * ((i ? TailUp[i - 1] : UpGoal) - TailUp[i]) - Damp * TailUpVel[i]) * H;
			TailUp[i] += TailUpVel[i] * H;
		}
	}
}

// Something the cat is passing, off to one side and in the open: another cat first, then the nearest loose thing it has not
// just looked at. Nothing there, nothing to look at: an empty floor keeps the head still. Listed, not overlapped: a loose thing
// that nobody has touched is asleep, and sleeping bodies drop out of overlap queries.
FVector FCatAnimProxy::WhereIs(const AActor& Thing)
{
	const ACatLooseProp* Prop = Cast<ACatLooseProp>(&Thing);
	return Prop ? Prop->GetBodyCentre() : Thing.GetActorLocation();
}

const AActor* FCatAnimProxy::FindSomethingToLookAt(const ACatBase& Cat, const FVector& Eyes, float Reach) const
{
	UWorld* World = Cat.GetWorld();
	if (!World)
	{
		return nullptr;
	}
	const FVector Ahead = Cat.GetActorForwardVector();
	const auto Fits = [&](const AActor& Thing, float& OutDistance)
	{
		const FVector To = WhereIs(Thing) - Eyes;
		OutDistance = To.Size();
		if (OutDistance < 30.0f || OutDistance > Reach || FMath::Abs(To.Z) > 80.0f || Algo::Find(SeenBefore, &Thing))
		{
			return false;
		}
		const float Angle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(To.GetSafeNormal2D(), Ahead), -1.0, 1.0)));
		return Angle > 14.0f && Angle < 65.0f;
	};
	TArray<TPair<float, const AActor*>, TInlineAllocator<16>> Near;
	float Distance = 0.0f;
	for (TActorIterator<ACatBase> It(World); It; ++It)
	{
		if (*It != &Cat && Fits(**It, Distance))
		{
			Near.Emplace(Distance - 1000.0f, *It);
		}
	}
	for (TActorIterator<ACatLooseProp> It(World); It; ++It)
	{
		if (Fits(**It, Distance))
		{
			Near.Emplace(Distance, *It);
		}
	}
	Near.Sort([](const TPair<float, const AActor*>& A, const TPair<float, const AActor*>& B) { return A.Key < B.Key; });
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CatLifeLook), false, &Cat);
	for (int32 i = 0; i < FMath::Min(Near.Num(), 4); ++i)
	{
		FHitResult Blocked;
		if (!World->LineTraceSingleByChannel(Blocked, Eyes, WhereIs(*Near[i].Value), ECC_Visibility, Params) || Blocked.GetActor() == Near[i].Value)
		{
			return Near[i].Value;
		}
	}
	return nullptr;
}

void FCatAnimProxy::UpdateExpression(const ACatBase& Cat, const UCatAnimInstance& Instance, float DeltaSeconds)
{
	// The camera's gaze, a carry, a climb, a jump and a montage all own the head: the tail's own weight is already nothing in
	// most of them, and this gives way to the rest. Only the owner has the camera's gaze.
	const float Gaze = Cat.IsLocallyControlled() ? FMath::Clamp(Cat.AlphaAimInterp * 2.0f, 0.0f, 1.0f) : 0.0f;
	const float Want = CVarCatLife.GetValueOnGameThread() >= 2 ? LifeAlpha * TailAlpha * MontageFade * (1.0f - Gaze) : 0.0f;
	ExpressAlpha = CVarCatLife.GetValueOnGameThread() >= 2 ? FMath::Min(FMath::FInterpConstantTo(ExpressAlpha, Want, DeltaSeconds, 3.0f), LifeAlpha * TailAlpha) : 0.0f;
	if (ExpressAlpha <= 0.0f)
	{
		LookAt = nullptr;
		HeadYaw = HeadYawVel = HeadPitch = HeadPitchVel = 0.0f;
		return;
	}

	const float Running = FMath::GetMappedRangeValueClamped(FVector2D(260.0f, 370.0f), FVector2D(0.0f, 1.0f), GroundSpeed);
	const bool bBusy = Running > 0.3f || FMath::Abs(Cat.FeelTurnRate) > 90.0f;   // it watches where it is going
	const FVector Eyes = Cat.GetActorLocation() + Cat.GetActorForwardVector() * 24.0f + FVector(0.0f, 0.0f, 8.0f);

	// ── What it has noticed ──
	float YawGoal = 0.0f, PitchGoal = 0.0f, Heard = 0.0f;
	NextLook -= DeltaSeconds;
	NextSearch -= DeltaSeconds;
	if (!LookAt.IsValid() && !bBusy && NextLook <= 0.0f && NextSearch <= 0.0f)
	{
		NextSearch = 0.35f;
		if (const AActor* Thing = FindSomethingToLookAt(Cat, Eyes, Instance.LifeNoticeReach))
		{
			LookAt = Thing;
			LookSince = 0.0f;
			LookFor = LifeRandom.FRandRange(0.7f, 1.6f);
			SeenBefore[SeenNext] = Thing;
			SeenNext = (SeenNext + 1) % UE_ARRAY_COUNT(SeenBefore);
		}
	}
	if (const AActor* Thing = LookAt.Get())
	{
		LookSince += DeltaSeconds;
		const FVector To = Cat.GetActorTransform().InverseTransformVectorNoScale(WhereIs(*Thing) - Eyes);
		const float Yaw = FMath::RadiansToDegrees(FMath::Atan2(To.Y, To.X));
		if (LookSince > LookFor || bBusy || FMath::Abs(Yaw) > 80.0f)
		{
			LookAt = nullptr;
			NextLook = LifeRandom.FRandRange(2.5f, 7.0f);
		}
		else
		{
			Heard = FMath::Sign(Yaw);
			if (LookSince > 0.14f)   // the ear is there first
			{
				YawGoal = Instance.LifeHeadTurn * FMath::Tanh(0.7f * Yaw / Instance.LifeHeadTurn);
				PitchGoal = FMath::Clamp(0.4f * FMath::RadiansToDegrees(FMath::Atan2(To.Z, To.Size2D())), -9.0f, 6.0f);
			}
		}
	}

	// ── Each ear for itself: mostly forward and quiet ──
	for (int32 i = 0; i < 2; ++i)
	{
		FEar& Ear = Ears[i];
		const float Mine = i == 0 ? -1.0f : 1.0f;
		Ear.NextMove -= DeltaSeconds;
		if (Ear.NextMove <= 0.0f)
		{
			const bool bListen = LifeRandom.FRand() < 0.4f;
			Ear.TurnGoal = bListen ? Instance.LifeEarTurn * LifeRandom.FRandRange(0.35f, 0.9f) : 0.0f;
			Ear.NextMove = bListen ? LifeRandom.FRandRange(0.5f, 1.4f) : LifeRandom.FRandRange(1.8f, 6.5f);
		}
		float Turn = Ear.TurnGoal * (1.0f - 0.8f * Running);
		if (Heard != 0.0f)
		{
			Turn = Heard == Mine ? Instance.LifeEarTurn : (LookSince > 0.35f ? -0.25f * Instance.LifeEarTurn : Turn);
		}
		// Laid back a little into a sprint; pricked as it brakes.
		const float Back = 20.0f * Running - 7.0f * FMath::Clamp(-SpeedChange / 900.0f, 0.0f, 1.0f);
		const float H = FMath::Min(DeltaSeconds, 0.05f) * 0.5f;
		for (int32 s = 0; s < 2; ++s)
		{
			Ear.TurnVel += (324.0f * (Turn - Ear.Turn) - 27.0f * Ear.TurnVel) * H;
			Ear.Turn += Ear.TurnVel * H;
			Ear.BackVel += (144.0f * (Back - Ear.Back) - 21.0f * Ear.BackVel) * H;
			Ear.Back += Ear.BackVel * H;
		}
	}

	// ── Head: later and softer than the ears, never past what it looks at ──
	const float H = FMath::Min(DeltaSeconds, 0.05f) * 0.5f;
	for (int32 s = 0; s < 2; ++s)
	{
		HeadYawVel += (81.0f * (YawGoal - HeadYaw) - 18.0f * HeadYawVel) * H;
		HeadYaw += HeadYawVel * H;
		HeadPitchVel += (81.0f * (PitchGoal - HeadPitch) - 18.0f * HeadPitchVel) * H;
		HeadPitch += HeadPitchVel * H;
	}

	// ── Breath: in the neck only, the chest would take the forepaws with it. Quicker and deeper after a run. ──
	Exertion = FMath::FInterpConstantTo(Exertion, Running, DeltaSeconds, Running > Exertion ? 0.25f : 0.12f);
	BreathPhase = FMath::Fmod(BreathPhase + DeltaSeconds * FMath::Lerp(0.4f, 1.5f, Exertion), 1.0f);
	Breath = FMath::Lerp(0.5f, 2.0f, Exertion) * (1.0f - Running) * FMath::Sin(UE_TWO_PI * BreathPhase);
}

void FCatAnimProxy::CacheBoneIndices(const FBoneContainer& Bones)
{
	static const FName Names[4][3] = {
		{ TEXT("UpperArm_L"), TEXT("Forearm_L"), TEXT("Hand_L") },
		{ TEXT("UpperArm_R"), TEXT("Forearm_R"), TEXT("Hand_R") },
		{ TEXT("Thigh_L"),    TEXT("Shin_L"),    TEXT("Foot_L") },
		{ TEXT("Thigh_R"),    TEXT("Shin_R"),    TEXT("Foot_R") } };
	static const FName TailNames[8] = { TEXT("tail"), TEXT("tail_1"), TEXT("tail_2"), TEXT("tail_3"),
		TEXT("tail_4"), TEXT("tail_5"), TEXT("tail_6"), TEXT("tail_7") };

	auto Find = [&Bones](FName Name)
	{
		const int32 Index = Bones.GetPoseBoneIndexForBoneName(Name);
		return Index == INDEX_NONE ? FCompactPoseBoneIndex(INDEX_NONE) : Bones.MakeCompactPoseIndex(FMeshPoseBoneIndex(Index));
	};
	for (int32 i = 0; i < 4; ++i)
	{
		Legs[i].Upper = Find(Names[i][0]);
		Legs[i].Lower = Find(Names[i][1]);
		Legs[i].Paw   = Find(Names[i][2]);
	}
	Root = Find(TEXT("Root"));
	Scapula[0] = Find(TEXT("Shoulder_L"));
	Scapula[1] = Find(TEXT("Shoulder_R"));
	Hips = Find(TEXT("Spine"));
	MidBack = Find(TEXT("Spine_2"));
	Neck = Find(TEXT("Neck"));
	HeadChain[0] = Neck;
	HeadChain[1] = Find(TEXT("Neck_1"));
	HeadChain[2] = Find(TEXT("Head"));
	Ears[0].Bone = Find(TEXT("ear_L"));
	Ears[1].Bone = Find(TEXT("ear_R"));
	Tail.Reset();
	for (const FName& Name : TailNames)
	{
		const FCompactPoseBoneIndex Index = Find(Name);
		if (Index.IsValid())
		{
			Tail.Add(Index);
		}
	}
	CachedSerial = Bones.GetSerialNumber();
	bBonesCached = true;
}

bool FCatAnimProxy::Evaluate(FPoseContext& Output)
{
	if (LegAlpha <= 0.001f && TailAlpha <= 0.001f && FloorAlpha <= 0.001f && !bNewGait)
	{
		for (FLeg& Leg : Legs)
		{
			Leg.bPlanted = Leg.bSeeded = Leg.bHasGoal = false;
			Leg.Carry = 0.0f;
			Leg.StepT = -1.0f;
			Leg.Clear = 0.0f;
			Leg.Offset = FVector::ZeroVector;
		}
		Drop = 0.0f;
		return false;   // the AnimBP exactly as it is
	}

	EvaluateAnimationNode(Output);

	const FBoneContainer& Bones = Output.Pose.GetBoneContainer();
	if (!bBonesCached || CachedSerial != Bones.GetSerialNumber())
	{
		CacheBoneIndices(Bones);
	}

	const float Step = bFreshUpdate ? FMath::Clamp(Dt, 0.0f, 0.1f) : 0.0f;
	bFreshUpdate = false;

	FCSPose<FCompactPose> Pose;
	Pose.InitPose(Output.Pose);

	// ── The new gaits' own body movement ──────────────────────────────
	// The skeleton throws authored translations away, so those clips carry the body's lift, sink and push, and the shoulder
	// blades' rise, as curves. They come through the blendspace, the states and the inertialization with the right weight.
	static const FName NameT(TEXT("GaitT")), NameVT(TEXT("GaitVT")), NameX(TEXT("GaitX")), NameY(TEXT("GaitY")), NameZ(TEXT("GaitZ"));
	static const FName NameScap[2] = { TEXT("ScapL"), TEXT("ScapR") };
	const float GaitT = Output.Curve.Get(NameT);
	if (GaitT > 0.002f && Root.IsValid())
	{
		FTransform T = Pose.GetComponentSpaceTransform(Root);
		T.AddToTranslation(FVector(Output.Curve.Get(NameX), Output.Curve.Get(NameY), Output.Curve.Get(NameZ)));
		Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Root, T) }, 1.0f);
		for (int32 i = 0; i < 2; ++i)
		{
			if (Scapula[i].IsValid())
			{
				FTransform S = Pose.GetComponentSpaceTransform(Scapula[i]);
				S.AddToTranslation(FVector(0.0f, 0.0f, Output.Curve.Get(NameScap[i])));
				Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Scapula[i], S) }, 1.0f);
			}
		}
		// Distance over time of whatever is blended here = the speed its planted paws walk at.
		const float Walks = Output.Curve.Get(NameVT) / GaitT * GaitRate;
		// A wall takes the speed away in one frame; the paws must not jump with it.
		const float Fits = FMath::Clamp(GroundSpeed / FMath::Max(Walks, 1.0f), 0.35f, 1.5f);
		GaitStride = GaitStride > 0.0f ? FMath::FInterpConstantTo(GaitStride, Fits, Step, 5.0f) : Fits;
		Stride = GaitStride;
	}
	else if (bNewGait && GaitStride > 0.0f && FMath::Abs(GaitStride - Stride) > 0.02f)
	{
		// The stride of the clip that follows is another one; taken over in a single frame it flicks a swinging paw.
		GaitStride = FMath::FInterpConstantTo(GaitStride, Stride, Step, 5.0f);
		Stride = GaitStride;
	}
	else
	{
		GaitStride = 0.0f;
	}

	// ── Legs ──────────────────────────────────────────────────────────
	bool bLegsOk = (LegAlpha > 0.001f || FloorAlpha > 0.001f) && Root.IsValid();
	for (const FLeg& Leg : Legs)
	{
		bLegsOk = bLegsOk && Leg.Upper.IsValid() && Leg.Lower.IsValid() && Leg.Paw.IsValid();
	}
	if (bLegsOk)
	{
		// How far a held paw is from where the clip has it, 1 = as far as it may be. Along the way the cat faces a leg swings, and
		// can wait for the body to come over it; held out to the side it only splays, or crosses under the belly.
		const FVector SideW = ToWorld.TransformVectorNoScale(FVector::XAxisVector).GetSafeNormal2D();
		// A cat on the move steps out of it within a moment, and there a paw let go too early only drags.
		const float SideHold = FMath::GetMappedRangeValueClamped(FVector2D(60.0f, 140.0f), FVector2D(2.5f, 1.5f), GroundSpeed);
		const auto Strain = [&](const FVector& Off, float Hold)
		{
			const float Side = FVector::DotProduct(Off, SideW);
			const float Ahead2 = FMath::Max(Off.SizeSquared2D() - Side * Side, 0.0f);
			return FMath::Sqrt(Ahead2 + (bNewGait ? FMath::Square(Side * SideHold) : Side * Side)) / FMath::Max(Hold, 0.01f);
		};
		FVector Goal[4];
		float NeedDrop = 0.0f;
		for (int32 i = 0; i < 4; ++i)
		{
			FLeg& Leg = Legs[i];
			const FVector Hip = Pose.GetComponentSpaceTransform(Leg.Upper).GetLocation();
			const FVector Paw = Pose.GetComponentSpaceTransform(Leg.Paw).GetLocation();

			// Longer strides: the paw's reach fore and aft of its own hip, along the way the cat is going.
			// In a carry the clip still swings them along the body, so that swing is turned to the way the cat is going.
			const FVector Swing = bCarry ? FVector(0.0f, 1.0f, 0.0f) : TravelDir;
			const float Reach = FVector::DotProduct(Paw - Hip, Swing);
			Goal[i] = Paw + (bCarry ? SwingDir * Stride - Swing : TravelDir * (Stride - 1.0f)) * (Reach * LegAlpha);

			// Planted: low, and swinging back under the cat.
			if (!Leg.bSeeded)
			{
				Leg.LastPaw = Paw;
				Leg.LowestZ = Paw.Z;
				Leg.bSeeded = true;
			}
			if (Step > KINDA_SMALL_NUMBER)
			{
				const float Back = -FVector::DotProduct(Paw - Leg.LastPaw, bCarry ? Swing * CarrySign : TravelDir) / Step;
				Leg.LastPaw = Paw;
				Leg.LowestZ = FMath::Min(Paw.Z, Leg.LowestZ + 4.0f * Step);
				// In the stride the clip says which paw is down. In a launch, a stop or a turn on the spot the clips let
				// loaded paws ride along with the body, so there any paw resting on the floor counts.
				const bool bSettled = LegAlpha > 0.5f && SteadyFor > 0.25f;
				// A sprint's stop lowers the whole cat, so there the hind paws are judged by the floor itself. They brake in turn: one
				// is planted and the body passes over it while the other steps ahead under the hips; what is left over is a short skid.
				// One found still on its way forward goes straight on into its braking step, unless the other is in the middle of its own.
				const float Brake = i >= 2 ? Braking : 0.0f;
				const float Hold = FMath::Lerp(HoldMax, 8.0f, Brake);
				const float Lead = FMath::Lerp(FMath::Min(GroundSpeed * 0.05f, HoldMax * 0.8f), FMath::Min(GroundSpeed * 0.085f, 16.0f), Brake);
				const float OverFloor = Paw.Z - FloorPoint.Z + (FloorNormal.X * (Paw.X - FloorPoint.X) + FloorNormal.Y * (Paw.Y - FloorPoint.Y)) / FloorNormal.Z;
				const FLeg& Partner = Legs[i ^ 1];
				const bool bOnward = Brake > 0.5f && !Leg.bPlanted && Leg.StepT < 0.0f && Back < -150.0f;
				const bool bFree = Partner.StepT < 0.0f || Partner.StepT > 0.5f;
				const bool bDown = Brake > 0.5f ? HoldAlpha > 0.3f && OverFloor < 4.5f && (!bOnward || bFree) : (bSettled || StepTime <= 0.0f)
					? LegAlpha > 0.5f && Back > 25.0f && Paw.Z < Leg.LowestZ + 2.8f
					: HoldAlpha > 0.3f && Back > -60.0f && Paw.Z < Leg.LowestZ + 2.0f;
				// ...and a paw swinging forward along the floor is picked up, not scuffed.
				const bool bScuff = !bSettled && StepTime > 0.0f && Back < -60.0f && Paw.Z < Leg.LowestZ + StepLift;
				// A small tap ends while a paw is still up: it is put down at once, it does not hang and sink.
				Leg.Clear = FMath::FInterpTo(Leg.Clear, bScuff ? 0.7f * StepLift : 0.0f, Step, !bScuff && bNewGait && GroundSpeed < 60.0f ? 60.0f : 25.0f);
				const FVector World = ToWorld.TransformPosition(Goal[i]);
				if (bDown && bOnward)
				{
					Leg.StepT = 0.0f;
					Leg.StepFrom = Leg.Offset;
					Leg.StepAhead = FVector::ZeroVector;
					Leg.bHome = false;
				}
				if (Leg.StepT >= 0.0f)
				{
					// A corrective step: up, over to a little ahead of where the clip has the paw, and down.
					Leg.StepT += Step / FMath::Max(Leg.bHome ? 0.15f : FMath::Lerp(StepTime, 0.12f, Brake), 0.02f);
					const float T = FMath::Clamp(Leg.StepT, 0.0f, 1.0f);
					FVector Ahead = bDown ? ToWorld.TransformVectorNoScale(TravelDir) * Lead : FVector::ZeroVector;
					if (bNewGait)
					{
						// While the cat still slides sideways to the way it faces, a lead along the slide would put the paw under its belly.
						Ahead -= SideW * (FVector::DotProduct(Ahead, SideW) * (1.0f - 1.0f / SideHold));
					}
					// A paw can be found down halfway through its step: what it is put ahead by must grow, not appear.
					Leg.StepAhead = bNewGait ? FMath::VInterpTo(Leg.StepAhead, Ahead, Step, 25.0f) : Ahead;
					Leg.Offset = FMath::Lerp(Leg.StepFrom, Leg.StepAhead, FMath::SmoothStep(0.0f, 1.0f, T));
					Leg.Held = World + Leg.Offset;
					if (Leg.StepT >= 1.0f)
					{
						Leg.StepT = -1.0f;
					}
				}
				else if (bDown)
				{
					if (!Leg.bPlanted)
					{
						Leg.Held = World + Leg.Offset;
					}
					FVector Off = Leg.Held - World;
					Off.Z = 0.0f;
					const float Far = Strain(Off, Hold);
					const float May = FMath::Max(1.0f, bNewGait ? FMath::Min(Strain(Leg.Offset, Hold), 2.0f) - 7.0f * Step : 0.0f);
					Leg.Offset = Far > May ? Off * (May / Far) : Off;
					Leg.Held = World + Leg.Offset;
					if (StepTime > 0.0f && Far > 1.0f && (Brake < 0.5f || FVector::DotProduct(Off, ToWorld.TransformVectorNoScale(TravelDir)) < 0.0f) && bFree)
					{
						Leg.StepT = 0.0f;
						Leg.StepFrom = Leg.Offset;
						Leg.StepAhead = FVector::ZeroVector;
						Leg.bHome = false;
					}
					else if (bNewGait && i >= 2 && StepTime > 0.0f && StoodFor > 0.05f && Strain(Leg.Offset, 5.5f) > 1.0f && bFree)
					{
						// Standing: a hind paw left out to the side is brought back under the hips as the last of the movement. One a little
						// ahead or behind stays, and so do the forepaws: all of them stepping home in turn reads as a shuffle.
						Leg.StepT = 0.0f;
						Leg.StepFrom = Leg.Offset;
						Leg.StepAhead = FVector::ZeroVector;
						Leg.bHome = true;
					}
				}
				else
				{
					Leg.Offset *= FMath::Exp(-14.0f * Step);
				}
				Leg.bPlanted = bDown;
			}
			Goal[i] += ToWorld.InverseTransformVectorNoScale(Leg.Offset) * HoldAlpha;
			if (bNewGait && i >= 2)
			{
				// A quick turn throws a hind paw out to the side, or across under the other: past a stance's width it gives way softly.
				const float Outward = i == 2 ? 1.0f : -1.0f;
				const float Side = Outward * (Goal[i].X - Hip.X);
				const float Eased = Side > SplayFrom ? SplayFrom + SplayMore * (1.0f - FMath::Exp(-(Side - SplayFrom) / SplayMore))
					: Side < -CrossFrom ? -CrossFrom - CrossMore * (1.0f - FMath::Exp((Side + CrossFrom) / CrossMore)) : Side;
				Goal[i].X += Outward * (Eased - Side) * HoldAlpha;
			}
			Goal[i].Z += HoldAlpha * FMath::Max(Leg.Clear, Leg.StepT > 0.0f ? StepLift * (Leg.bHome ? FMath::Clamp(Leg.StepFrom.Size2D() / 10.0f, 0.2f, 0.6f) : 1.0f) * FMath::Sin(PI * Leg.StepT) : 0.0f);

			// The chest dips into a launch and a stop; the paws under it must not go into the floor with it.
			const float Floor = FloorPoint.Z + 1.0f - (FloorNormal.X * (Goal[i].X - FloorPoint.X) + FloorNormal.Y * (Goal[i].Y - FloorPoint.Y)) / FloorNormal.Z;
			Goal[i].Z += FMath::Max(Floor - Goal[i].Z, 0.0f) * FloorAlpha;
			if (i >= 2 && Braking > 0.0f && Leg.StepT > 0.0f)
			{
				// The skid's crouch puts the clip's paw under the floor, which would swallow the braking step's lift.
				Goal[i].Z = FMath::Max(Goal[i].Z, Floor + 4.5f * Braking * HoldAlpha * FMath::Sin(PI * FMath::Min(Leg.StepT, 1.0f)));
			}

			// The new gaits put a paw down at different moments, so while the cat gathers or loses speed the blend, and a held
			// paw let go, can skim one along the floor. The faster a paw really crosses the floor, the higher it is carried.
			if (bNewGait && Step > KINDA_SMALL_NUMBER)
			{
				const FVector Now = ToWorld.TransformPosition(Goal[i]);
				const float Over = Leg.bHasGoal ? FVector::Dist2D(Now, Leg.LastGoal) / Step : 0.0f;
				Leg.LastGoal = Now;
				Leg.bHasGoal = true;
				const bool bChanging = LegAlpha > 0.5f && SteadyFor < 0.6f && Over < 1500.0f;
				// In a turn on the spot, a tap or a change of mind a paw drawn along after the body is carried too, but low.
				const bool bDrawn = LegAlpha <= 0.5f && HoldAlpha > 0.3f && Braking < 0.3f && Over < 1500.0f && !(Leg.bHome && Leg.StepT >= 0.0f);
				const float High = (bChanging ? 4.0f : bDrawn ? 3.0f : 0.0f) * FMath::Clamp((Over - 90.0f) / 220.0f, 0.0f, 1.0f);
				Leg.Carry = FMath::FInterpTo(Leg.Carry, FMath::Max(High - (Goal[i].Z - Floor), 0.0f), Step, 45.0f);
			}
			Goal[i].Z += bNewGait ? Leg.Carry * FMath::Max(LegAlpha, HoldAlpha) : 0.0f;

			if (Leg.bPlanted && !bCarry)   // in a carry the body, and the mouth on it, stay where they are
			{
				const FVector Knee = Pose.GetComponentSpaceTransform(Leg.Lower).GetLocation();
				const float Len  = 0.985f * ((Knee - Hip).Size() + (Paw - Knee).Size());
				const float Flat = FVector::Dist2D(Goal[i], Hip);
				const float High = FMath::Sqrt(FMath::Max(Len * Len - Flat * Flat, 0.0f));
				if (FVector::DistSquared2D(Goal[i], Paw) > 1.0f)
				{
					NeedDrop = FMath::Max(NeedDrop, (Hip.Z - Goal[i].Z) - High);
				}
			}
		}

		// A long stride sinks the body a little so the planted leg can reach.
		Drop = FMath::FInterpTo(Drop, FMath::Clamp(NeedDrop, 0.0f, 3.5f), Step, 12.0f);
		const float Gather = Brace * HoldAlpha;
		if (Drop > 0.01f || Gather > 0.01f)
		{
			FTransform T = Pose.GetComponentSpaceTransform(Root);
			T.AddToTranslation(FVector(0.0f, 0.0f, -(Drop * HoldAlpha + 2.5f * Gather)));
			Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Root, T) }, 1.0f);
		}
		if (Gather > 0.01f && Hips.IsValid() && MidBack.IsValid() && Neck.IsValid())
		{
			// Hips tucked under, the back rounded over them, the shoulders down, the head kept up. The paws were placed above
			// and stay where they are: the legs fold to it.
			const auto Tip = [&Pose, Gather](FCompactPoseBoneIndex Bone, float NoseUp)
			{
				FTransform T = Pose.GetComponentSpaceTransform(Bone);
				T.SetRotation((FQuat(FVector::XAxisVector, FMath::DegreesToRadians(NoseUp * Gather)) * T.GetRotation()).GetNormalized());
				Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Bone, T) }, 1.0f);
			};
			Tip(Hips, 10.0f);
			Tip(MidBack, -26.0f);
			Tip(Neck, 14.0f);
		}

		for (int32 i = 0; i < 4; ++i)
		{
			const FLeg& Leg = Legs[i];
			FTransform Upper = Pose.GetComponentSpaceTransform(Leg.Upper);
			FTransform Lower = Pose.GetComponentSpaceTransform(Leg.Lower);
			FTransform Paw   = Pose.GetComponentSpaceTransform(Leg.Paw);
			const FVector A = Upper.GetLocation(), B = Lower.GetLocation(), C = Paw.GetLocation();
			const float LenA = (B - A).Size(), LenB = (C - B).Size();
			FVector To = Goal[i] - A;
			const float Want = To.Size();
			if (LenA < 1.0f || LenB < 1.0f || Want < 1.0f || FVector::DistSquared(Goal[i], C) < 0.0004f)
			{
				continue;
			}
			// Everything below the knee moves as one piece, so a cat's hock keeps the bend the clip gave it.
			const float Dist = FMath::Clamp(Want, FMath::Abs(LenA - LenB) + 0.5f, 0.995f * (LenA + LenB));
			To /= Want;
			const float Along = (LenA * LenA + Dist * Dist - LenB * LenB) / (2.0f * Dist);
			const float Out   = FMath::Sqrt(FMath::Max(LenA * LenA - Along * Along, 0.0f));
			FVector Bend = (B - A) - To * FVector::DotProduct(B - A, To);
			if (bNewGait)
			{
				// A paw touching down is nearly in line with its hip and knee, and what little bend is left points anywhere. The clip's
				// own bend is kept, and whatever more is asked of it goes the way the joint folds: knees forward, elbows back.
				const FVector Was = (C - A).GetSafeNormal();
				Bend = FQuat::FindBetweenNormals(Was, To).RotateVector((B - A) - Was * FVector::DotProduct(B - A, Was));
				FVector Folds(0.0f, i >= 2 ? 1.0f : -1.0f, 0.0f);
				Folds = (Folds - To * FVector::DotProduct(Folds, To)).GetSafeNormal();
				Bend += Folds * FMath::Max(Out - Bend.Size(), 0.0f);
			}
			if (!Bend.Normalize())
			{
				continue;
			}
			const FVector NewB = A + To * Along + Bend * Out;
			const FVector NewC = A + To * Dist;

			Upper.SetRotation((FQuat::FindBetweenVectors(B - A, NewB - A) * Upper.GetRotation()).GetNormalized());
			Lower.SetRotation((FQuat::FindBetweenVectors(C - B, NewC - NewB) * Lower.GetRotation()).GetNormalized());
			Lower.SetLocation(NewB);
			Paw.SetLocation(NewC);   // and the paw keeps the clip's own angle to the ground
			Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Leg.Upper, Upper), FBoneTransform(Leg.Lower, Lower), FBoneTransform(Leg.Paw, Paw) }, 1.0f);
		}
	}

	// ── Head and ears ─────────────────────────────────────────────────
	if (ExpressAlpha > 0.0f && HeadChain[0].IsValid() && HeadChain[1].IsValid() && HeadChain[2].IsValid())
	{
		static const float HeadShare[3] = { 0.25f, 0.30f, 0.45f };
		for (int32 i = 0; i < 3; ++i)
		{
			FTransform T = Pose.GetComponentSpaceTransform(HeadChain[i]);
			const float Nod = HeadPitch * HeadShare[i] + (i == 0 ? Breath : i == 2 ? -0.7f * Breath : 0.0f);   // the eyes stay level
			const FQuat Turn(FVector::UpVector, FMath::DegreesToRadians(ExpressAlpha * HeadYaw * HeadShare[i]));
			const FQuat Up(FVector::XAxisVector, FMath::DegreesToRadians(ExpressAlpha * Nod));
			T.SetRotation((Turn * Up * T.GetRotation()).GetNormalized());
			Pose.LocalBlendCSBoneTransforms({ FBoneTransform(HeadChain[i], T) }, 1.0f);
		}
		for (int32 i = 0; i < 2; ++i)
		{
			if (Ears[i].Bone.IsValid())
			{
				FTransform T = Pose.GetComponentSpaceTransform(Ears[i].Bone);
				// The clips have a twitch of their own. This gives way as that turns the ear: the two together fold it off the head.
				const float Clip = FMath::RadiansToDegrees(Output.Pose[Ears[i].Bone].GetRotation().AngularDistance(Bones.GetRefPoseTransform(Ears[i].Bone).GetRotation()));
				const float Room = FMath::GetMappedRangeValueClamped(FVector2D(4.0f, 32.0f), FVector2D(1.0f, 0.0f), Clip);
				const FQuat Out(FVector::UpVector, FMath::DegreesToRadians(ExpressAlpha * Room * Ears[i].Turn * (i == 0 ? -1.0f : 1.0f)));
				const FQuat Back(FVector::XAxisVector, FMath::DegreesToRadians(ExpressAlpha * Ears[i].Back));
				T.SetRotation((Out * Back * T.GetRotation()).GetNormalized());
				Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Ears[i].Bone, T) }, 1.0f);
			}
		}
	}

	// ── Tail ──────────────────────────────────────────────────────────
	if (TailAlpha > 0.001f && Tail.Num() > 0)
	{
		// Carried from the base, straightening towards the tip; the sideways trail grows along it.
		static const float RaiseShare[8] = { 0.34f, 0.24f, 0.16f, 0.10f, 0.06f, 0.04f, 0.03f, 0.03f };
		static const float YawShare[8]   = { 0.06f, 0.08f, 0.10f, 0.12f, 0.14f, 0.16f, 0.17f, 0.17f };
		FVector TailDir = FVector(0.0f, -1.0f, 0.0f);
		for (int32 i = 0; i < Tail.Num(); ++i)
		{
			FTransform T = Pose.GetComponentSpaceTransform(Tail[i]);
			// The clips wave the tail from side to side as it hangs; carried high, that wave would hook it over one hip.
			if (i + 1 < Tail.Num())
			{
				const FVector Dir = Pose.GetComponentSpaceTransform(Tail[i + 1]).GetLocation() - T.GetLocation();
				const FVector Straight(Dir.X * (1.0f - 0.7f * TailAlpha * FMath::Clamp(TailRaise / 60.0f, 0.0f, 1.0f)), Dir.Y, Dir.Z);
				T.SetRotation((FQuat::FindBetweenVectors(Dir, Straight) * T.GetRotation()).GetNormalized());
			}
			const FQuat Lift(FVector::XAxisVector, FMath::DegreesToRadians(-TailRaise * RaiseShare[i] * TailAlpha));
			const FQuat Swing(FVector::UpVector, FMath::DegreesToRadians(TailYaw * YawShare[i] * TailAlpha));
			T.SetRotation((Swing * Lift * T.GetRotation()).GetNormalized());
			if (LifeAlpha > 0.0f)
			{
				// Sideways is square to the tail itself, not to the floor: about the upright axis a raised tail only twists.
				static const float SideShare[8] = { 0.14f, 0.15f, 0.15f, 0.14f, 0.12f, 0.11f, 0.10f, 0.09f };
				static const float CurlShare[8] = { -0.09f, -0.10f, -0.06f, 0.08f, 0.24f, 0.32f, 0.38f, 0.40f };   // the root leans a little the other way
				if (i + 1 < Tail.Num())
				{
					const FVector Was = Pose.GetComponentSpaceTransform(Tail[i + 1]).GetLocation() - Pose.GetComponentSpaceTransform(Tail[i]).GetLocation();
					TailDir = (T.GetRotation() * Pose.GetComponentSpaceTransform(Tail[i]).GetRotation().Inverse()).RotateVector(Was);
				}
				const FVector Axis = FVector::CrossProduct(TailDir, -FVector::XAxisVector).GetSafeNormal();   // the cat's right is -X here
				if (!Axis.IsZero())
				{
					const float Life = LifeAlpha * TailAlpha;
					const FQuat Side(Axis, FMath::DegreesToRadians(Life * (TailSide[i] * SideShare[i] + TipCurl * TipCurlMax * CurlShare[i])));
					const FQuat Up(FVector::XAxisVector, FMath::DegreesToRadians(-Life * TailUp[i] * SideShare[i]));
					T.SetRotation((Side * Up * T.GetRotation()).GetNormalized());
				}
			}
			Pose.LocalBlendCSBoneTransforms({ FBoneTransform(Tail[i], T) }, 1.0f);
		}
	}

	FCSPose<FCompactPose>::ConvertComponentPosesToLocalPoses(Pose, Output.Pose);
	return true;
}
