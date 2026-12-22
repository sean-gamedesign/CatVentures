// CatScaleGate.cpp — see the header for the model.

#include "CatScaleGate.h"
#include "CatBase.h"
#include "CatPropSyncComponent.h"
#include "CatSoundHook.h"
#include "CatVenturesLog.h"
#include "Components/AudioComponent.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "GeometryCollection/GeometryCollectionObject.h"
#include "GeometryCollection/GeometryCollectionSimulationTypes.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "PhysicsEngine/BodySetup.h"

#if WITH_EDITOR
#include "GeometryCollection/GeometryCollection.h"
#include "GeometryCollection/GeometryCollectionAlgo.h"
#include "GeometryCollection/GeometryCollectionEngineConversion.h"
#include "Materials/MaterialInterface.h"
#endif

namespace
{
	const TCHAR* GateRoleTag(const AActor* Actor)
	{
		return Actor->HasAuthority() ? TEXT("SRV") : TEXT("CLI");
	}

	// cm/s. See the constructor of ACatLooseProp.
	constexpr float LooseDepenetrationSpeed = 12.0f;

	// A sound slot that may be empty (they all are until the sound pass).
}

// ══════════════════════════════════════════════════════════════════════════
// ACatLooseProp
// ══════════════════════════════════════════════════════════════════════════

ACatLooseProp::ACatLooseProp()
{
	PrimaryActorTick.bCanEverTick = true;

	// Replicated: the prop sync only tracks replicated actors (it addresses props by actor). Nothing
	// of its own ever changes, so it asks for almost no net updates. Always relevant, like the plug:
	// a prop must not stop being a follower.
	bReplicates     = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(1.0f);

	// Unbreakable in this pass: the charge-smash honours this tag on every machine
	// (ACatBase::Multicast_BumperHitGC), and UpdateBulldozerPush bump-pushes a tagged prop at any speed.
	Tags.Add(TEXT("HeavyProp"));

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	// Same Geometry Collection setup as the power plug (CatPowerCord.cpp), which mirrors
	// BP_Destructible_Base: object type Destructible, simulating, collision damage off.
	// bUpdateComponentTransformToRootBone stays off, like every prop: only the physics moves.
	// Two differences: the camera does not pull in for a small prop, and the body starts ASLEEP.
	Body = CreateDefaultSubobject<UGeometryCollectionComponent>(TEXT("Body"));
	Body->SetupAttachment(Root);
	Body->bEnableDamageFromCollision = false;
	Body->ObjectType = EObjectStateTypeEnum::Chaos_Object_Sleeping;
	Body->SetCollisionObjectType(ECC_Destructible);
	Body->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Body->SetCollisionResponseToAllChannels(ECR_Block);
	Body->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Body->SetCanEverAffectNavigation(false);

	// The room's dressing was authored as static scenery: 27 pairs of props stand a few centimetres
	// inside each other or inside the furniture's simple collision (a towel stack 6 cm into a trolley
	// tray, lids 2 cm into their neighbours). Unlimited, the solver throws such a body clear the instant
	// it wakes — a stack burst beside the cat in the first scripted run. With a limit, a body eases out
	// of what it STARTED inside at this speed; contacts made later are solved as usual.
	Body->BodyInstance.SetMaxDepenetrationVelocity(LooseDepenetrationSpeed);
}

FTransform ACatLooseProp::GetBodyPose() const
{
	return Body->GetRootCurrentTransform();
}

FVector ACatLooseProp::GetBodyCentre() const
{
	return GetBodyPose().TransformPositionNoScale(LocalCentre);
}

void ACatLooseProp::BeginPlay()
{
	Super::BeginPlay();

	// The body's middle in its physics root's space (the kit's pivot is at the base), taken from the
	// bounds while nothing has moved.
	LocalCentre = GetBodyPose().InverseTransformPositionNoScale(Body->Bounds.Origin);

	if (!Body->GetRestCollection())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Loose] %s '%s' has no body asset — run Tools/Pound/unreal/pound_loose.py"),
			GateRoleTag(this), *GetName());
	}

	// Only the server ticks, and only until a cat has woken the body.
	SetActorTickEnabled(HasAuthority());
}

void ACatLooseProp::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// Not while the prop sync puts it back after it was lost (Fix 1C): it is placed kinematic and made
	// dynamic only once the placement is proven.
	if (HasAuthority() && !bWoken && !UCatPropSyncComponent::IsRecovering(Body))
	{
		// Asleep until a cat comes near. A body that starts asleep has no contacts yet, so it would
		// hang in the air if what it rests on were pulled away; anything a cat can reach is awake
		// first. Player controllers, not an actor iterator: this runs for every prop in the room.
		const FVector Centre = GetBodyCentre();
		const float RadiusSq = FMath::Square(WakeRadius);
		for (FConstPlayerControllerIterator It = GetWorld()->GetPlayerControllerIterator(); It; ++It)
		{
			const APlayerController* PC = It->Get();
			const APawn* Pawn = PC ? PC->GetPawn() : nullptr;
			if (Pawn && FVector::DistSquared(Pawn->GetActorLocation(), Centre) <= RadiusSq)
			{
				UCatPropSyncComponent::SetDynamicState(Body, /*bKinematic=*/false);
				Body->WakeAllRigidBodies();
				bWoken = true;
				UE_LOG(LogCatVentures, Verbose, TEXT("[Loose] SRV '%s' woken by '%s'"), *GetName(), *Pawn->GetName());
				break;
			}
		}
	}

	if (bWoken || !HasAuthority())
	{
		SetActorTickEnabled(false);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ACatScalePlate
// ══════════════════════════════════════════════════════════════════════════

ACatScalePlate::ACatScalePlate()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;
	SetNetUpdateFrequency(30.0f);

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Base = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Base"));
	Base->SetupAttachment(Root);
	Base->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Base->SetCanEverAffectNavigation(false);

	Deck = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Deck"));
	Deck->SetupAttachment(Root);
	Deck->SetMobility(EComponentMobility::Movable);
	Deck->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Deck->SetCanEverAffectNavigation(false);
}

void ACatScalePlate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatScalePlate, Load);
}

float ACatScalePlate::DropForLoad(float InLoad) const
{
	const float Fraction = FMath::Clamp(InLoad / FMath::Max(FullLoad, 0.1f), 0.0f, 1.0f);
	return DeckTravel * FMath::Pow(Fraction, DeckResponse);
}

void ACatScalePlate::ApplyDeck()
{
	Deck->SetRelativeLocation(FVector(0.0f, 0.0f, DeckRestHeight - DeckDrop));
}

void ACatScalePlate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ApplyDeck();
}

void ACatScalePlate::BeginPlay()
{
	Super::BeginPlay();
	DeckDrop = DropForLoad(Load);   // a late joiner starts where the deck is
	HeardLoad = Load;
	ApplyDeck();
	UE_LOG(LogCatVentures, Log, TEXT("[Scale] %s '%s' ready — deck %.0f x %.0f, travel %.1f cm, bottoms out at %.1f cats"),
		GateRoleTag(this), *GetName(), DeckSize.X, DeckSize.Y, DeckTravel, FullLoad);
}

bool ACatScalePlate::IsOverDeck(const FVector& WorldPoint, float BelowCm) const
{
	const FVector Local = GetActorTransform().InverseTransformPosition(WorldPoint);
	return FMath::Abs(Local.X) <= DeckSize.X * 0.5f
		&& FMath::Abs(Local.Y) <= DeckSize.Y * 0.5f
		&& Local.Z >= DeckRestHeight - DeckTravel - BelowCm
		&& Local.Z <= DeckRestHeight + MeasureHeight;
}

float ACatScalePlate::ServerMeasure(int32& OutCats, int32& OutProps) const
{
	OutCats = 0;
	OutProps = 0;
	float Total = 0.0f;

	// A prop in a cat's mouth hangs on the grab spring: it weighs nothing here until it is put down.
	TArray<const UPrimitiveComponent*, TInlineAllocator<8>> Held;

	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		const ACatBase* Cat = *It;
		if (Cat->IsGrabbing() && Cat->GetGrabbedComponent())
		{
			Held.Add(Cat->GetGrabbedComponent());
		}

		// On the ground, with its feet over the deck: standing on it, or on something that is.
		const UCharacterMovementComponent* Move = Cat->GetCharacterMovement();
		const UCapsuleComponent* Capsule = Cat->GetCapsuleComponent();
		if (!Move || !Capsule || !Move->IsMovingOnGround()) continue;

		const FVector Feet = Cat->GetActorLocation() - FVector(0.0f, 0.0f, Capsule->GetScaledCapsuleHalfHeight());
		if (IsOverDeck(Feet, 4.0f))
		{
			Total += CatWeight;
			++OutCats;
		}
	}

	for (TActorIterator<ACatLooseProp> It(GetWorld()); It; ++It)
	{
		const ACatLooseProp* Prop = *It;
		if (Held.Contains(Prop->GetBody())) continue;
		if (IsOverDeck(Prop->GetBodyCentre(), 4.0f))
		{
			Total += Prop->Weight;
			++OutProps;
		}
	}

	return Total;
}

void ACatScalePlate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority())
	{
		int32 Cats = 0;
		int32 Props = 0;
		const float Measured = ServerMeasure(Cats, Props);
		if (!FMath::IsNearlyEqual(Measured, Load, 0.001f))
		{
			Load = Measured;
			if (!FMath::IsNearlyEqual(Load, LastLoggedLoad, 0.001f))
			{
				LastLoggedLoad = Load;
				UE_LOG(LogCatVentures, Log, TEXT("[Scale] SRV '%s' load %.2f cats — %d cat(s), %d prop(s) on the deck"),
					*GetName(), Load, Cats, Props);
			}
		}
	}

	// Weight coming on, weight going off: each machine hears it from the replicated load.
	if (!FMath::IsNearlyEqual(Load, HeardLoad, 0.02f))
	{
		const float Change = Load - HeardLoad;
		CatSound::Play(this, Change > 0.0f ? LoadSound : UnloadSound, Deck->GetComponentLocation(), Change > 0.0f ? TEXT("ScaleLoad") : TEXT("ScaleUnload"), 0.35f + FMath::Abs(Change));
		HeardLoad = Load;
	}

	// The deck moves on every machine from the replicated load, on a spring: it dips a little too far
	// under a new weight and settles. Small fixed steps, so a slow frame cannot blow the spring up.
	const float Target = DropForLoad(Load);
	if (!FMath::IsNearlyEqual(DeckDrop, Target, 0.005f) || !FMath::IsNearlyZero(DeckVelocity, 0.02f))
	{
		const float Omega = 2.0f * PI * DeckSpringFrequency;
		float Remaining = FMath::Min(DeltaTime, 0.1f);
		while (Remaining > 0.0f)
		{
			const float Step = FMath::Min(Remaining, 1.0f / 120.0f);
			DeckVelocity += (Omega * Omega * (Target - DeckDrop) - 2.0f * DeckSpringDamping * Omega * DeckVelocity) * Step;
			DeckDrop += DeckVelocity * Step;
			Remaining -= Step;
		}
		// The deck cannot rise out of its frame, nor go through the bottom of the well.
		const float Lowest = DeckTravel + 1.0f;
		if (DeckDrop < -0.6f || DeckDrop > Lowest)
		{
			DeckDrop = FMath::Clamp(DeckDrop, -0.6f, Lowest);
			DeckVelocity = 0.0f;
		}
		if (FMath::IsNearlyEqual(DeckDrop, Target, 0.01f) && FMath::IsNearlyZero(DeckVelocity, 0.05f))
		{
			DeckDrop = Target;
			DeckVelocity = 0.0f;
		}
		ApplyDeck();
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ACatSashGate
// ══════════════════════════════════════════════════════════════════════════

ACatSashGate::ACatSashGate()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;
	NetPriority     = 3.0f;   // a joiner gets the leaf's height and the catch among the first actors
	SetNetUpdateFrequency(30.0f);

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	// Both are bars you look through: the camera must not pull in for them.
	Frame = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Frame"));
	Frame->SetupAttachment(Root);
	Frame->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Frame->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Frame->SetCanEverAffectNavigation(false);

	Leaf = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Leaf"));
	Leaf->SetupAttachment(Root);
	Leaf->SetMobility(EComponentMobility::Movable);
	Leaf->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Leaf->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Leaf->SetCanEverAffectNavigation(false);

	Rod = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Rod"));
	Rod->SetupAttachment(Leaf);
	Rod->SetMobility(EComponentMobility::Movable);
	Rod->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Rod->SetCanEverAffectNavigation(false);
}

void ACatSashGate::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatSashGate, Height);
	DOREPLIFETIME(ACatSashGate, LatchTime);
}

namespace
{
	double GateServerNow(const AActor* Actor)
	{
		const UWorld* World = Actor->GetWorld();
		if (!World) return 0.0;
		const AGameStateBase* GS = World->GetGameState();
		return GS ? GS->GetServerWorldTimeSeconds() : World->GetTimeSeconds();
	}
}

void ACatSashGate::Latch()
{
	if (!HasAuthority() || IsLatched()) return;
	LatchTime = (float)GateServerNow(this);
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' CAUGHT: the ram drives the leaf to %.0f cm and it stays there (it was at %.0f)"),
		*GetName(), MaxLift, Height);
}

void ACatSashGate::Unlatch()
{
	if (!HasAuthority() || !IsLatched()) return;
	LatchTime   = -1.0f;
	HeldFor     = 0.0f;
	bCatchReady = false;
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' released: the leaf follows the scale again"), *GetName());
}

void ACatSashGate::OnRep_LatchTime()
{
	if (!IsLatched()) return;
	// A catch older than a couple of seconds is news to this machine (it joined afterwards):
	// show the leaf where it is, without the rise, the spring or the sounds.
	const double Age = GateServerNow(this) - LatchTime;
	if (Age > 2.0)
	{
		ShownHeight  = Height;
		RunDir       = 0;
		StillTime    = 0.0f;
		BounceAmp    = 0.0f;
		bWasCaught   = true;
		if (MoveLoop) MoveLoop->Stop();
		ApplyLeaf();
		UE_LOG(LogCatVentures, Log, TEXT("[Gate] CLI '%s' was caught %.0f s ago: shown at %.0f cm at once"), *GetName(), Age, ShownHeight);
	}
}

float ACatSashGate::BounceOffset() const
{
	// A stop rings the leaf: upward only, a few quick bounces that die away in about half a second.
	if (BounceAmp <= 0.0f) return 0.0f;
	const float Decay = FMath::Exp(-7.0f * BounceAge);
	return Decay < 0.02f ? 0.0f : BounceAmp * Decay * FMath::Abs(FMath::Sin(2.0f * PI * 3.4f * BounceAge));
}

float ACatSashGate::GetClearance() const
{
	return ShownHeight + BounceOffset();
}

ECatGateState ACatSashGate::GetGateState() const
{
	// Green is the catch, not a height: the staff's "it is held open, carry on". From where the leaf rests, not from
	// the spring on top of it, so a lamp never flickers while the leaf settles.
	if (IsLatched()) return ECatGateState::Caught;
	return ShownHeight < 0.5f ? ECatGateState::Shut : ECatGateState::Partial;
}

float ACatSashGate::LiftForLoad(float InLoad) const
{
	const float Share = FMath::Clamp(InLoad / FMath::Max(CatchLoad, 0.1f), 0.0f, 1.0f);
	return CatchHeight * FMath::Pow(Share, LiftCurve);
}

void ACatSashGate::ServerWatchCatch(float InLoad, float DeltaTime)
{
	const bool bEnough = InLoad >= CatchLoad - 0.001f;
	if (!bEnough) bCatchReady = true;

	// AT the catch, not only above it: a leaf coming down from fully open (a debug release), or resting on a cat,
	// is not being held up by the scale.
	const bool bAtCatch = FMath::IsNearlyEqual(Height, CatchHeight, 0.2f);
	if (!bEnough || !bAtCatch || !bCatchReady)
	{
		if (HeldFor > 0.0f)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' not caught: enough weight for only %.2f s"), *GetName(), HeldFor);
		}
		HeldFor = 0.0f;
		return;
	}
	// A stall is not holding: when a player drops out the host can hitch for a third of a second, and that one long
	// frame must not make up the time.
	HeldFor += FMath::Min(DeltaTime, 0.1f);
	if (HeldFor >= CatchHoldSeconds)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' held %.2f cats at the catch for %.2f s"), *GetName(), InLoad, HeldFor);
		HeldFor = 0.0f;
		Latch();
	}
}

void ACatSashGate::ApplyLeaf()
{
	const float Z = ShownHeight + BounceOffset();
	if (!FMath::IsNearlyEqual(Leaf->GetRelativeLocation().Z, Z, 0.002f))
	{
		Leaf->SetRelativeLocation(FVector(0.0f, 0.0f, Z));
	}
}

void ACatSashGate::TrackMotion(float PreviousShown, float DeltaTime)
{
	if (DeltaTime <= 0.0f) return;

	BounceAge += DeltaTime;
	const float Speed = (ShownHeight - PreviousShown) / DeltaTime;
	const int32 Dir = Speed > 2.0f ? 1 : (Speed < -2.0f ? -1 : 0);
	const FVector Where = Leaf->GetComponentLocation();

	if (Dir != 0)
	{
		if (RunDir == 0)   // a run begins
		{
			RunStart  = PreviousShown;
			BounceAmp = 0.0f;
			CatSound::Play(this, StartSound, Where, TEXT("GateStart"));
			if (MoveLoopSound && !MoveLoop && GetNetMode() != NM_DedicatedServer)
			{
				MoveLoop = UGameplayStatics::SpawnSoundAttached(MoveLoopSound, Leaf, NAME_None, FVector::ZeroVector,
					EAttachLocation::KeepRelativeOffset, /*bStopWhenAttachedToDestroyed=*/true, 1.0f, 1.0f, 0.0f,
					nullptr, nullptr, /*bAutoDestroy=*/false);
			}
			else if (MoveLoop)
			{
				MoveLoop->Play();
			}
		}
		RunDir    = Dir;
		StillTime = 0.0f;
	}
	else if (RunDir != 0)
	{
		// A client's leaf catches up in steps between net updates: only a real pause is a stop.
		StillTime += DeltaTime;
		if (StillTime >= 0.08f)
		{
			const float Size = FMath::Clamp(FMath::Abs(ShownHeight - RunStart) / 30.0f, 0.25f, 1.0f);
			const bool bShut = ShownHeight < 0.5f;
			BounceAmp = Size * (RunDir > 0 ? SettleBounce : (bShut ? ShutBounce : ShutBounce * 0.5f));
			BounceAge = 0.0f;
			CatSound::Play(this, bShut ? ShutSound : StopSound, Where, bShut ? TEXT("GateShut") : TEXT("GateStop"), Size);
			if (MoveLoop) MoveLoop->FadeOut(0.15f, 0.0f);
			RunDir = 0;
		}
	}

	const bool bCaught = IsLatched();
	if (bCaught && !bWasCaught)
	{
		CatSound::Play(this, CatchSound, Where, TEXT("CatchEngages"));
		CatSound::Play(this, PassableSound, Where, TEXT("GateFree"));
		CatSound::Loop(this, Leaf, RamLoopSound, RamLoop, true, TEXT("HydraulicRam"));
	}
	bWasCaught = bCaught;
	const bool bRam = bCaught && ShownHeight < MaxLift - 0.5f;
	if (bRamRuns && !bRam) CatSound::Loop(this, Leaf, RamLoopSound, RamLoop, false, TEXT("HydraulicRam"), 0.25f);
	bRamRuns = bRam;
}

void ACatSashGate::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	ShownHeight = 0.0f;
	ApplyLeaf();
}

void ACatSashGate::BeginPlay()
{
	Super::BeginPlay();

	// The sweep under the leaf uses the leaf's own collision box, as the kit authored it.
	if (const UStaticMesh* Mesh = Leaf->GetStaticMesh())
	{
		if (const UBodySetup* BodySetup = Mesh->GetBodySetup())
		{
			const FBox Box = BodySetup->AggGeom.CalcAABB(FTransform::Identity);
			if (Box.IsValid)
			{
				LeafBoxCentre = Box.GetCenter();
				LeafBoxExtent = Box.GetExtent();
			}
		}
	}

	ShownHeight  = Height;   // a late joiner starts where the leaf is
	bWasCaught   = IsLatched();
	if (!Rod->GetStaticMesh()) Rod->SetVisibility(false);
	ApplyLeaf();

	if (HasAuthority())
	{
		if (Plate)
		{
			AddTickPrerequisiteActor(Plate);   // this frame's load, not the last one's
			UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' lifted by '%s' — one cat %.1f cm, caught at %.0f cm by %.2f cats, travel %.0f cm, leaf box %.0f x %.0f"),
				*GetName(), *Plate->GetName(), LiftForLoad(1.0f), CatchHeight, CatchLoad, MaxLift, LeafBoxExtent.X * 2.0f, LeafBoxExtent.Y * 2.0f);
		}
		else
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' has no scale — it stays shut"), *GetName());
		}
	}
}

float ACatSashGate::ClampToWhatIsUnder(float FromHeight, float ToHeight, FString& OutRestingOn) const
{
	OutRestingOn.Reset();

	// A thin slab the size of the leaf's footprint, swept from its bottom edge down to where it wants
	// to be plus the gap it keeps. Cats and loose things only: the floor is not in these object types.
	constexpr float HalfZ = 1.0f;
	const FTransform Xf = GetActorTransform();
	const FVector Start = Xf.TransformPosition(FVector(LeafBoxCentre.X, LeafBoxCentre.Y, FromHeight + HalfZ));
	const FVector End   = Xf.TransformPosition(FVector(LeafBoxCentre.X, LeafBoxCentre.Y, ToHeight - RestGap + HalfZ));
	const FCollisionShape Slab = FCollisionShape::MakeBox(
		FVector(FMath::Max(LeafBoxExtent.X - 1.0f, 1.0f), FMath::Max(LeafBoxExtent.Y, 1.0f), HalfZ));

	FCollisionObjectQueryParams ObjParams;
	ObjParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjParams.AddObjectTypesToQuery(ECC_Destructible);
	ObjParams.AddObjectTypesToQuery(ECC_PhysicsBody);
	FCollisionQueryParams Params(FName(TEXT("CatSashGate")), /*bTraceComplex=*/false, this);

	FHitResult Hit;
	if (!GetWorld()->SweepSingleByObjectType(Hit, Start, End, Xf.GetRotation(), ObjParams, Slab, Params))
	{
		return ToHeight;
	}

	OutRestingOn = GetNameSafe(Hit.GetActor());
	if (Hit.bStartPenetrating)
	{
		return FromHeight;   // something is already against the bottom edge: hold
	}
	const float BottomAtHit = Xf.InverseTransformPosition(Hit.Location).Z - HalfZ;
	return FMath::Clamp(BottomAtHit + RestGap, ToHeight, FromHeight);
}

void ACatSashGate::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority())
	{
		const float OnScale = Plate ? Plate->GetLoad() : 0.0f;
		const float Target  = IsLatched() ? MaxLift : FMath::Min(LiftForLoad(OnScale), MaxLift);
		float NewHeight = Height;
		FString RestingOn;

		if (Target > Height)
		{
			NewHeight = FMath::Min(Target, Height + (IsLatched() ? DriveSpeed : RaiseSpeed) * DeltaTime);
		}
		else if (Target < Height)
		{
			NewHeight = FMath::Max(Target, Height - LowerSpeed * DeltaTime);
			NewHeight = ClampToWhatIsUnder(Height, NewHeight, RestingOn);
		}
		Height = NewHeight;
		if (Plate && !IsLatched()) ServerWatchCatch(OnScale, DeltaTime);

		// Log the moments that matter: it came to rest on something, or it settled somewhere new.
		if (RestingOn != LastRestingOn)
		{
			LastRestingOn = RestingOn;
			if (!RestingOn.IsEmpty())
			{
				UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' resting on '%s' at %.0f cm (wants %.0f)"),
					*GetName(), *RestingOn, Height, Target);
			}
		}
		if (FMath::IsNearlyEqual(Height, Target, 0.01f) && !FMath::IsNearlyEqual(Height, LastLoggedHeight, 0.5f))
		{
			LastLoggedHeight = Height;
			UE_LOG(LogCatVentures, Log, TEXT("[Gate] SRV '%s' at %.0f cm%s"), *GetName(), Height,
				IsFullyOpen() ? TEXT(" — fully open") : TEXT(""));
		}
	}

	// The leaf (collision included) moves on every machine. The server shows what it decided; a
	// client eases to the replicated height a little faster than the leaf can move, so it catches up.
	// Further off than it could have moved between two updates means this machine has only just heard (it joined
	// while the leaf was up): it is put there at once, or the joiner would watch it rise from the floor.
	if (!HasAuthority() && FMath::Abs(Height - ShownHeight) > 20.0f)
	{
		ShownHeight = Height;
		ApplyLeaf();
	}
	const float PreviousShown = ShownHeight;
	if (!FMath::IsNearlyEqual(ShownHeight, Height, 0.001f))
	{
		ShownHeight = HasAuthority()
			? Height
			: FMath::FInterpConstantTo(ShownHeight, Height, DeltaTime, FMath::Max(RaiseSpeed, LowerSpeed) * 1.5f);
	}
	TrackMotion(PreviousShown, DeltaTime);
	ApplyLeaf();
}

// ══════════════════════════════════════════════════════════════════════════
// ACatGateCounterweight
// ══════════════════════════════════════════════════════════════════════════

ACatGateCounterweight::ACatGateCounterweight()
{
	PrimaryActorTick.bCanEverTick = true;
	// A level actor that works everything out locally: it never replicates.

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Guard = CreateDefaultSubobject<UBoxComponent>(TEXT("Guard"));
	Guard->SetupAttachment(Root);
	Guard->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
	Guard->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	Guard->SetCanEverAffectNavigation(false);

	auto Pivot = [this](const TCHAR* Name)
	{
		USceneComponent* Part = CreateDefaultSubobject<USceneComponent>(Name);
		Part->SetupAttachment(Root);
		Part->SetMobility(EComponentMobility::Movable);
		return Part;
	};
	Weight     = Pivot(TEXT("Weight"));
	Stop       = Pivot(TEXT("Stop"));
	HeadSheave = Pivot(TEXT("HeadSheave"));
	GateSheave = Pivot(TEXT("GateSheave"));

	auto MakeRope = [this](const TCHAR* Name)
	{
		UStaticMeshComponent* Rope = CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Rope->SetupAttachment(Root);
		Rope->SetMobility(EComponentMobility::Movable);
		Rope->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Rope->SetCanEverAffectNavigation(false);
		return Rope;
	};
	RopeWeight   = MakeRope(TEXT("RopeWeight"));
	RopeGateDown = MakeRope(TEXT("RopeGateDown"));
	RopeGateUp   = MakeRope(TEXT("RopeGateUp"));
}

void ACatGateCounterweight::BeginPlay()
{
	Super::BeginPlay();

	GateSheaveHome = GateSheave->GetRelativeLocation().Z;
	if (!Gate)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Counterweight] '%s' has no gate: it hangs still"), *GetName());
		SetActorTickEnabled(false);
		return;
	}
	AddTickPrerequisiteActor(Gate);   // the gate has moved its leaf by the time this looks at it
	Apply();
}

void ACatGateCounterweight::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	Apply();
	Listen(DeltaTime);
}

void ACatGateCounterweight::Listen(float DeltaTime)
{
	const float Was = HeardZ < 0.0f ? WeightZ : HeardZ;
	HeardZ = WeightZ;
	const float Speed = DeltaTime > 0.0f ? FMath::Abs(WeightZ - Was) / DeltaTime : 0.0f;
	if (Was - WeightZ > 200.0f) return;                    // shown at once, not heard (a late joiner)
	QuietFor = Speed > 3.0f ? 0.0f : QuietFor + DeltaTime;
	const bool bRuns = QuietFor < 0.15f;
	if (bRuns != bPulleyRuns)
	{
		bPulleyRuns = bRuns;
		CatSound::Loop(this, HeadSheave, PulleyLoopSound, PulleyLoop, bRuns, TEXT("Pulley"), 0.12f);
	}
	const FVector At = Weight->GetComponentLocation();
	if (Was > StopTop + 0.3f && WeightZ <= StopTop + 0.3f && WeightZ > StopTop - 1.0f) CatSound::Play(this, WeightOnStopSound, At, TEXT("WeightOnStop"));
	if (Was > PadTop + 0.3f && WeightZ <= PadTop + 0.3f) CatSound::Play(this, WeightLandsSound, At, TEXT("WeightLands"));
}

void ACatGateCounterweight::Apply()
{
	const float Up    = Gate->GetClearance();      // with the leaf's spring, so the weight shivers with it
	const float Rests = Gate->GetShownHeight();
	const float Past  = Rests - Gate->CatchHeight;

	// Below the catch the stop is in the way. Above it (caught, or on the way back down after a debug reset) it has
	// swung aside. All of it follows from the height alone, so there is no state to get out of step.
	const bool bStopHolds = Past <= 0.05f;
	StopOpen = bStopHolds ? 0.0f : FMath::Clamp(Past / FMath::Max(StopReach, 0.1f), 0.0f, 1.0f);
	WeightZ  = StopTop + PulleyRatio * (Gate->CatchHeight - Up);
	WeightZ  = FMath::Max(WeightZ, bStopHolds ? StopTop : PadTop);

	FVector At = Weight->GetRelativeLocation();
	At.Z = WeightZ;
	Weight->SetRelativeLocation(At);
	Stop->SetRelativeRotation(FRotator(0.0f, 0.0f, StopSwing * StopOpen));   // a positive roll takes +Y down

	At = GateSheave->GetRelativeLocation();
	At.Z = GateSheaveHome + Up;
	GateSheave->SetRelativeLocation(At);

	const float Paid = FMath::RadiansToDegrees(PulleyRatio * Up);
	HeadSheave->SetRelativeRotation(FRotator(Paid / FMath::Max(HeadSheaveRadius, 1.0f), 0.0f, 0.0f));
	GateSheave->SetRelativeRotation(FRotator(0.5f * Paid / FMath::Max(GateSheaveRadius, 1.0f), 0.0f, 0.0f));

	Stretch(RopeWeight,   WeightZ + RopeEye, RopeTop);
	Stretch(RopeGateDown, GateSheaveHome + Up, RopeTop);
	Stretch(RopeGateUp,   GateSheaveHome + Up, RopeTop);
}

void ACatGateCounterweight::Stretch(UStaticMeshComponent* Rope, float FromZ, float ToZ) const
{
	FVector At = Rope->GetRelativeLocation();
	At.Z = 0.5f * (FromZ + ToZ);
	Rope->SetRelativeLocation(At);
	FVector Scale = Rope->GetRelativeScale3D();
	Scale.Z = FMath::Max(ToZ - FromZ, 1.0f) / 100.0f;
	Rope->SetRelativeScale3D(Scale);
}

// ══════════════════════════════════════════════════════════════════════════
// ACatGateIndicator
// ══════════════════════════════════════════════════════════════════════════

ACatGateIndicator::ACatGateIndicator()
{
	PrimaryActorTick.bCanEverTick = true;
	// A level actor that works everything out locally: it never replicates.

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Housing = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Housing"));
	Housing->SetupAttachment(Root);
	Housing->SetMobility(EComponentMobility::Movable);
	Housing->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Housing->SetCanEverAffectNavigation(false);

	// The lit lamp's spill on the wall and the floor: small, close, and without shadows — the
	// facility's frame rate is already spent on shadow-casting lamps (Docs/pound-environment.md §12).
	Spill = CreateDefaultSubobject<UPointLightComponent>(TEXT("Spill"));
	Spill->SetupAttachment(Root);
	Spill->SetMobility(EComponentMobility::Movable);
	Spill->SetRelativeLocation(FVector(0.0f, 24.0f, 28.0f));   // in front of the housing (a wall piece's front is +Y)
	Spill->SetIntensityUnits(ELightUnits::Candelas);
	Spill->SetIntensity(0.0f);
	Spill->SetAttenuationRadius(180.0f);
	Spill->SetSourceRadius(4.0f);
	Spill->SetCastShadows(false);
}

void ACatGateIndicator::BeginPlay()
{
	Super::BeginPlay();

	const FName Slots[3] = { RedSlot, AmberSlot, GreenSlot };
	for (int32 i = 0; i < 3; ++i)
	{
		const int32 Index = Housing->GetMaterialIndex(Slots[i]);
		Lens[i] = Index != INDEX_NONE ? Housing->CreateDynamicMaterialInstance(Index) : nullptr;
		if (!Lens[i])
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Indicator] '%s' has no lens slot '%s' on its housing mesh"),
				*GetName(), *Slots[i].ToString());
		}
	}
	if (!Gate)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Indicator] '%s' has no gate: it stays red"), *GetName());
	}
}

void ACatGateIndicator::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	const ECatGateState Now = Gate ? Gate->GetGateState() : ECatGateState::Shut;
	if (!bStarted)
	{
		// The first frame shows the state as it is, with no fade, flash or click.
		bStarted = true;
		State = Now;
		for (int32 i = 0; i < 3; ++i) Level[i] = (static_cast<int32>(Now) == i) ? 1.0f : 0.0f;
	}
	else if (Now != State)
	{
		if (Now == ECatGateState::Caught) FlashAge = 0.0f;
		State = Now;
		CatSound::Play(this, RelaySound, GetActorLocation(), TEXT("LampRelay"), 0.7f);
		UE_LOG(LogCatVentures, Log, TEXT("[Indicator] %s '%s' %s"), GateRoleTag(this), *GetName(),
			Now == ECatGateState::Shut ? TEXT("RED") : (Now == ECatGateState::Partial ? TEXT("AMBER") : TEXT("GREEN")));
	}
	FlashAge += DeltaTime;

	// Each lamp eases toward lit or dark; the green one comes on with a flash that falls away.
	const float FlashLeft = FMath::Max(0.0f, 1.0f - FlashAge / FMath::Max(FlashTime, 0.05f));
	const float Boost = 1.0f + (FlashBoost - 1.0f) * FlashLeft * FlashLeft;
	const FLinearColor Colours[3] = { RedLight, AmberLight, GreenLight };
	FLinearColor Mix(0.0f, 0.0f, 0.0f);
	float Strongest = 0.0f;
	for (int32 i = 0; i < 3; ++i)
	{
		const float Target = (bPowered && static_cast<int32>(State) == i) ? 1.0f : 0.0f;
		Level[i] = FMath::FInterpConstantTo(Level[i], Target, DeltaTime, 1.0f / FMath::Max(FadeTime, 0.01f));
		const float Lit = Level[i] * (i == 2 ? Boost : 1.0f);
		if (Lens[i])
		{
			Lens[i]->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(DarkGlow, LitGlow, FMath::Min(Lit, 1.0f)) * FMath::Max(Lit, 1.0f));
		}
		Mix += Colours[i] * Lit;
		Strongest = FMath::Max(Strongest, Lit);
	}
	if (Strongest > 0.001f)
	{
		Spill->SetLightColor(Mix * (1.0f / FMath::Max(Mix.GetMax(), 0.001f)));
	}
	Spill->SetIntensity(SpillIntensity * Strongest);
}

// ══════════════════════════════════════════════════════════════════════════
// UCatPoundEditorLibrary
// ══════════════════════════════════════════════════════════════════════════

#if WITH_EDITOR
bool UCatPoundEditorLibrary::BuildLooseCollection(UGeometryCollection* Collection, UStaticMesh* Mesh, float MassKg)
{
	if (!Collection || !Mesh)
	{
		return false;
	}

	Collection->Modify();
	Collection->Reset();

	// The engine factory's own steps (GeometryCollectionFactory.cpp, FactoryCreateNew), for one mesh
	// at identity so the collection keeps the kit mesh's base pivot.
	FGeometryCollectionEngineConversion::AppendStaticMesh(Mesh, static_cast<const UStaticMeshComponent*>(nullptr),
		FTransform::Identity, Collection, /*bReindexMaterials=*/false);
	Collection->InitializeMaterials(false);
	GeometryCollectionAlgo::PrepareForSimulation(Collection->GetGeometryCollection().Get());

	// The kit authors its collision as boxes (and leaves hollow things hollow): use it when there is
	// any. A mesh without (the bottles, the kennel bowl) gets the collection's own generated shape.
	const UBodySetup* BodySetup = Mesh->GetBodySetup();
	Collection->bImportCollisionFromSource  = BodySetup && BodySetup->AggGeom.GetElementCount() > 0;
	Collection->bDensityFromPhysicsMaterial = false;
	Collection->bMassAsDensity              = false;
	Collection->Mass                        = FMath::Max(MassKg, 0.1f);

#if WITH_EDITORONLY_DATA
	TArray<TObjectPtr<UMaterialInterface>> SourceMaterials;
	for (int32 Index = 0; Index < Mesh->GetStaticMaterials().Num(); ++Index)
	{
		SourceMaterials.Add(Mesh->GetMaterial(Index));
	}
	Collection->GeometrySource.Reset();
	Collection->GeometrySource.Emplace(FSoftObjectPath(Mesh), FTransform::Identity, SourceMaterials);
#endif

	Collection->InvalidateCollection();
	Collection->CreateSimulationData();
	Collection->RebuildRenderData();
	Collection->MarkPackageDirty();

	UE_LOG(LogCatVentures, Log, TEXT("[Loose] built '%s' from '%s' — %.1f kg, %s collision"),
		*Collection->GetName(), *Mesh->GetName(), Collection->Mass,
		Collection->bImportCollisionFromSource ? TEXT("the kit's own") : TEXT("generated"));
	return true;
}
#endif
