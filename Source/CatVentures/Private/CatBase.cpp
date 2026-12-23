// CatBase.cpp

#include "CatBase.h"
#include "CatMovementComponent.h"
#include "CatVenturesLog.h"
#include "CatImpactResponseComponent.h"
#include "CatGrabHighlightComponent.h"
#include "CatTraversalComponent.h"
#include "CatCenterpiece.h"
#include "CatGameMode.h"
#include "CatPropSyncComponent.h"
#include "CatPowerCord.h"
#include "GameFramework/PlayerState.h"
#include "PawPrintSubsystem.h"
#include "CatAnimationTypes.h"
#include "Net/UnrealNetwork.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/SpringArmComponent.h"
#include "Camera/CameraComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/PlayerController.h"
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "InteractableInterface.h"
#include "Kismet/KismetSystemLibrary.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "GeometryCollection/GeometryCollectionObject.h"
#include "GeometryCollection/GeometryCollection.h"
#include "PhysicsProxy/GeometryCollectionPhysicsProxy.h"
#include "TimerManager.h"
#include "Engine/OverlapResult.h"
#include "Components/BoxComponent.h"
#include "Components/SphereComponent.h"
#include "Components/CapsuleComponent.h"
#include "PhysicsEngine/PhysicsConstraintComponent.h"
#include "Kismet/GameplayStatics.h"
#include "DrawDebugHelpers.h"
#include "Engine/SkinnedAsset.h"
#include "ReferenceSkeleton.h"
#include "HAL/IConsoleManager.h"
#include "GameFramework/GameStateBase.h"

// M0 (2026-12-22), for Sean's comparison: see HandleSwatHit. Read on the server at every hit.
static TAutoConsoleVariable<int32> CVarCatSwatFromProp(
	TEXT("cat.Swat.FromProp"), 1,
	TEXT("Host: which way a swat pushes a loose object. 1 = away from the cat, level, from where the object is now. ")
	TEXT("0 = the old way: from where the map first placed it (RV-14)."),
	ECVF_Default);

// Fix 2 (2026-12-19), development comparison: 1 = the grab is decided by the cat's body (see
// GrabMouthOffset); 0 = the old grab aimed along the animated socket_mouth. Read on the SERVER when a
// grab starts; the choice travels in Multicast_Grab, so every machine builds the same kind of joint.
static TAutoConsoleVariable<int32> CVarCatGrabFromBody(
	TEXT("cat.Grab.FromBody"), 1,
	TEXT("1 = grab from the cat's body: the camera and head-look have no say (Fix 2). 0 = the old grab, aimed along the animated mouth socket."),
	ECVF_Default);

// Fix 2B (2026-12-19), development comparison: 1 = mouth contact — the held prop is drawn to the cat's teeth
// and the head goes to it; 0 = Fix 2's hold where bitten. Read on the SERVER when a grab starts (grabs from the
// body only); the choice travels in Multicast_Grab.
static TAutoConsoleVariable<int32> CVarCatGrabMouthContact(
	TEXT("cat.Grab.MouthContact"), 1,
	TEXT("1 = mouth contact: the held prop is drawn to the cat's teeth and the head turns to it (Fix 2B). 0 = Fix 2: held where it was bitten."),
	ECVF_Default);

namespace CatMouthReach
{
	// What the head-look clips (BS1_Cat_Aim) can do with the mouth, measured 2026-12-19 on the standing cat
	// (Saved/Pound/Fix2B, m_envelope): at each head pitch, where the jaw hinge (socket_mouth) is in the cat's frame
	// and the way the jaw points — head straight (x, z) and head turned a full 90 degrees (x, y). The mouth's front
	// is MouthTeethOffset along the jaw from there. The head bows and turns but never reaches forward.
	struct FRow { float Pitch, JawX, JawZ, AxisX, AxisZ, TurnJawX, TurnJawY, TurnAxisX, TurnAxisY; };
	constexpr FRow Rows[] = {
		{ -60.0f, 18.0f, -13.1f, -0.11f, -0.99f, 15.8f,  5.7f, -0.05f, -0.13f },
		{ -40.0f, 21.3f,  -7.7f,  0.25f, -0.97f, 18.2f,  8.3f,  0.06f,  0.22f },
		{ -20.0f, 23.4f,  -1.5f,  0.58f, -0.81f, 19.5f, 10.1f,  0.13f,  0.57f },
		{   0.0f, 23.9f,   5.1f,  0.83f, -0.56f, 19.5f, 10.6f,  0.13f,  0.83f },
		{  20.0f, 24.3f,   8.4f,  0.97f, -0.25f, 19.3f, 11.2f,  0.20f,  0.95f },
	};
	constexpr int32 NumRows = UE_ARRAY_COUNT(Rows);
}

// The clock a grab's pull is timed by: the server's world time, as every machine knows it.
static double GrabClock(const UWorld* World)
{
	const AGameStateBase* GS = World ? World->GetGameState() : nullptr;
	return GS ? GS->GetServerWorldTimeSeconds() : (World ? World->GetTimeSeconds() : 0.0);
}

ACatBase::ACatBase(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<UCatMovementComponent>(ACharacter::CharacterMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	// ── Camera rig ─────────────────────────────────────────────
	CameraBoom = CreateDefaultSubobject<USpringArmComponent>(TEXT("CameraBoom"));
	CameraBoom->SetupAttachment(RootComponent);
	CameraBoom->TargetArmLength = 400.0f;
	CameraBoom->bUsePawnControlRotation = true;

	FollowCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("FollowCamera"));
	FollowCamera->SetupAttachment(CameraBoom, USpringArmComponent::SocketName);
	FollowCamera->bUsePawnControlRotation = false;

	// ── Physics Bumper ────────────────────────────────────────────
	PhysicsBumper = CreateDefaultSubobject<UBoxComponent>(TEXT("PhysicsBumper"));
	PhysicsBumper->SetupAttachment(RootComponent);
	PhysicsBumper->SetRelativeLocation(FVector(60.0f, 0.0f, 10.0f));
	PhysicsBumper->SetBoxExtent(FVector(15.0f, 28.0f, 22.0f));
	PhysicsBumper->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	PhysicsBumper->SetCollisionResponseToAllChannels(ECR_Ignore);
	PhysicsBumper->SetCollisionResponseToChannel(ECC_PhysicsBody, ECR_Overlap);
	PhysicsBumper->SetCollisionResponseToChannel(ECC_Destructible, ECR_Overlap);
	PhysicsBumper->SetGenerateOverlapEvents(true);

	// ── Mouth Grab ────────────────────────────────────────────────
	// GrabConstraint is created dynamically in Server_Grab_Implementation — not a CDO subobject.

	GrabTargetLocation = CreateDefaultSubobject<USceneComponent>(TEXT("GrabTargetLocation"));

	Traversal = CreateDefaultSubobject<UCatTraversalComponent>(TEXT("Traversal"));
	ImpactResponse = CreateDefaultSubobject<UCatImpactResponseComponent>(TEXT("ImpactResponse"));
	GrabHighlight  = CreateDefaultSubobject<UCatGrabHighlightComponent>(TEXT("GrabHighlight"));
	GrabTargetLocation->SetupAttachment(GetMesh(), TEXT("socket_mouth"));
	// Push the hold point 80 cm forward in mouth-socket space so the held object sits
	// in front of the cat's capsule rather than pressing against it.
	GrabTargetLocation->SetRelativeLocation(FVector(80.0f, 0.0f, 0.0f));

	// Smoothed tow point for a remote client's carry, server-side (see GrabAnchor). Placed in
	// world space every tick, so absolute; a kinematic physics body so the constraint can bind
	// to it, colliding with nothing.
	GrabAnchor = CreateDefaultSubobject<USphereComponent>(TEXT("GrabAnchor"));
	GrabAnchor->SetupAttachment(RootComponent);
	GrabAnchor->SetUsingAbsoluteLocation(true);
	GrabAnchor->SetUsingAbsoluteRotation(true);
	GrabAnchor->InitSphereRadius(2.0f);
	GrabAnchor->SetCollisionEnabled(ECollisionEnabled::PhysicsOnly);
	GrabAnchor->SetCollisionResponseToAllChannels(ECR_Ignore);
	GrabAnchor->SetGenerateOverlapEvents(false);
	GrabAnchor->SetCanEverAffectNavigation(false);
	GrabAnchor->SetSimulatePhysics(false);

	// ── Rotation settings ────────────────────────────────────────
	bUseControllerRotationPitch = false;
	bUseControllerRotationYaw   = false;
	bUseControllerRotationRoll  = false;

	// ── Spring arm collision ──────────────────────────────────────
	CameraBoom->bDoCollisionTest = true;
	CameraBoom->ProbeSize = 12.0f;
	CameraBoom->ProbeChannel = ECC_Camera;
	CameraBoom->bEnableCameraLag = true;
	CameraBoom->CameraLagSpeed = 10.0f;
	CameraBoom->bEnableCameraRotationLag = true;
	CameraBoom->CameraRotationLagSpeed = 8.0f;

	// Free-roaming 3rd-person: orient to movement, platforming air control
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->bOrientRotationToMovement = true;

		// Movement Tuning — designer-exposed UPROPERTYs for momentum feel
		CMC->MaxWalkSpeed                = MovementMaxWalkSpeed;
		CMC->MaxAcceleration             = MovementAcceleration;
		CMC->BrakingDecelerationWalking  = MovementBrakingDeceleration;
		CMC->GroundFriction              = MovementGroundFriction;
		CMC->BrakingFriction             = MovementBrakingFriction;
		CMC->RotationRate                = FRotator(0.0f, MovementRotationRateYaw, 0.0f);

		CMC->GravityScale                = GravityScaleRising;
		CMC->JumpZVelocity               = JumpLaunchVelocity;
		CMC->AirControl                  = JumpAirControl;
		CMC->FallingLateralFriction      = MovementFallingLateralFriction;
	}

	JumpMaxHoldTime = JumpMaxHoldTimeTuning;
}

void ACatBase::BeginPlay()
{
	Super::BeginPlay();

	PhysicsBumper->OnComponentBeginOverlap.AddDynamic(this, &ACatBase::OnBumperOverlapBegin);

	// Register the default mapping context for the local player only.
	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(DefaultMappingContext, 0);
		}
	}

	// Apply camera tuning UPROPERTYs to the SpringArm
	CameraBoom->bEnableCameraLag         = bEnableCameraLag;
	CameraBoom->CameraLagSpeed           = CameraLagSpeed;
	CameraBoom->bEnableCameraRotationLag = bEnableCameraRotationLag;
	CameraBoom->CameraRotationLagSpeed   = CameraRotationLagSpeed;

	// Camera weight (M3): remember the authored socket offset + FOV — the dip spring
	// and the sprint FOV push offset from these.
	CamBaseSocketOffsetZ = CameraBoom->SocketOffset.Z;
	if (FollowCamera)
	{
		CameraBaseFOV = FollowCamera->FieldOfView;
	}

	// Mouse-wheel zoom starts from the authored boom length.
	CameraZoomTarget = CameraBoom->TargetArmLength;

	// Landing cushion: remember the mesh's authored relative Z — the spring offsets from it.
	if (const USkeletalMeshComponent* MeshComp = GetMesh())
	{
		MeshCushionBaseZ = MeshComp->GetRelativeLocation().Z;
		MeshBaseRelLocX  = MeshComp->GetRelativeLocation().X;  // wall-hug slides forward from this
		MeshBaseRelRot   = MeshComp->GetRelativeRotation();   // the −90° rig yaw; slope pitch composes onto it
	}

	// Apply movement + jump tuning UPROPERTYs to the CMC. The constructor bakes the
	// C++ defaults into the CMC subobject BEFORE Blueprint property serialization, so
	// per-instance overrides on PrimeCatBase only take effect if re-applied here.
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->MaxWalkSpeed               = MovementMaxWalkSpeed;
		CMC->MaxAcceleration            = MovementAcceleration;
		CMC->BrakingDecelerationWalking = MovementBrakingDeceleration;
		CMC->GroundFriction             = MovementGroundFriction;
		CMC->BrakingFriction            = MovementBrakingFriction;
		CMC->RotationRate               = FRotator(0.0f, MovementRotationRateYaw, 0.0f);

		CMC->JumpZVelocity  = JumpLaunchVelocity;
		CMC->AirControl     = JumpAirControl;
		CMC->GravityScale   = GravityScaleRising;
		CMC->FallingLateralFriction = MovementFallingLateralFriction;
	}
	GravityScaleInterp = GravityScaleRising;
	JumpMaxHoldTime = JumpMaxHoldTimeTuning;

	// PawPrint telemetry sink — null outside game/PIE worlds (subsystem opts out there).
	PawPrint = GetWorld() ? GetWorld()->GetSubsystem<UPawPrintSubsystem>() : nullptr;
}

void ACatBase::OnBumperOverlapBegin(UPrimitiveComponent* OverlappedComp, AActor* OtherActor,
    UPrimitiveComponent* OtherComp, int32 OtherBodyIndex, bool bFromSweep,
    const FHitResult& SweepResult)
{
	if (!OtherActor || !OtherComp) return;

	// Stage 1 — CMC floor check (primary, rotation-agnostic).
	// If the cat is grounded on this exact component, suppress the interaction.
	if (GetCharacterMovement()->CurrentFloor.HitResult.GetComponent() == OtherComp) return;

	// Stage 2 — Z-bounds fallback (airborne case).
	// When airborne, CurrentFloor is stale. Suppress if the object's AABB top
	// is at or below the cat's feet — it's directly underneath, not beside.
	const float FeetZ   = GetActorLocation().Z - GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const float ObjTopZ = OtherComp->Bounds.GetBox().Max.Z;
	if (ObjTopZ <= FeetZ + UnderFootTolerance) return;

	// Use the bumper's actual world position as the damage/impulse origin,
	// not the actor root — the root sits 60 cm behind the bumper face.
	const FVector BumperOrigin = PhysicsBumper->GetComponentLocation();

	// Path A — rigid body push impulse. Server-authoritative; physics replicates normally.
	if (HasAuthority() && OtherComp->IsSimulatingPhysics())
	{
		FVector Vel = GetVelocity();
		Vel.Z = 0.0f;
		const FVector ImpulseDir = Vel.SizeSquared() > 1.0f ? Vel.GetSafeNormal() : GetActorForwardVector();
		OtherComp->AddImpulse(ImpulseDir * BumperPushForce, NAME_None, /*bVelChange=*/false);
	}

	// Path B — GC fracture via RPC pattern.
	//
	// ApplyExternalStrain modifies the local Chaos physics solver — every peer must call
	// it independently for deterministic simultaneous fracture. Only the cat's owning
	// machine reports the hit (IsLocallyControlled gate), preventing the server copy of a
	// remote pawn from racing the client's Server RPC and double-triggering the multicast.
	// Path B — GC fracture on a CHARGE. NOTE (2026-09-13): this overlap-EVENT path does NOT
	// fire for our Geometry-Collection props — they don't emit begin-overlap events, so the
	// working charge-to-shatter lives in UpdateBulldozerPush, which finds props via an overlap
	// QUERY instead. This branch is kept for any GC that DOES emit events and shares
	// ChargeShatterSpeed with the bulldozer so the two stay in lockstep: only a charge shatters
	// on contact; a walk/trot leaves the prop intact (swat + impact paths untouched).
	if (Cast<UGeometryCollectionComponent>(OtherComp))
	{
		if (!IsLocallyControlled()) return;

		FVector ChargeVel = GetVelocity();
		ChargeVel.Z = 0.0f;
		if (ChargeVel.Size() < ChargeShatterSpeed) return;

		if (HasAuthority())
		{
			// Listen server host's own cat — authority, call multicast directly.
			Multicast_BumperHitGC(OtherActor, BumperOrigin);
		}
		else
		{
			// Client's own cat — send to server for validation, server then multicasts.
			Server_BumperHitGC(OtherActor, BumperOrigin);
		}
	}
}

void ACatBase::Server_BumperHitGC_Implementation(AActor* GCActor, FVector Origin)
{
	if (!GCActor) return;

	// THE SHRINE (PR-05, 2026-09-24): reach is measured to the stack's centre line, not the
	// actor origin — that sits on the ground at the base's centre, so a cat charging from a
	// ledge (z ≈ 330) read ~350 cm away and every client ledge charge was rejected while the
	// host (which skips this RPC) landed them. And the hit goes straight to the shrine:
	// the multicast only ever acted on authority, so routing through it was traffic for nothing.
	if (ACatCenterpiece* Shrine = Cast<ACatCenterpiece>(GCActor))
	{
		constexpr float ShrineReachCm = 300.0f;
		const float AxisDist = Shrine->DistanceToStackAxis(GetActorLocation());
		if (AxisDist > ShrineReachCm)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Finale] %s charge REJECTED — server sees the cat %.0f cm from the shrine's axis (max %.0f)"),
				*GetName(), AxisDist, ShrineReachCm);
			return;
		}
		Shrine->ReceiveHit(GetPlayerState(), ECatFinaleHitKind::Charge, Origin);
		return;
	}

	// Range check using the server's authoritative pawn position.
	// 300 cm = bumper reach (60) + shatter radius slack + prediction jitter buffer.
	// Logged when it rejects (2026-09-21): a client's intact prop that had drifted from the
	// server's copy (pre-replication drags) failed this silently and read as "can't destroy".
	// Measured to where the prop IS (2026-09-24): the actor never leaves the spot it was placed,
	// so a prop moved ~3 m had every client charge rejected as "drifted" — the host skips this.
	constexpr float MaxReachCm = 300.0f;
	const UGeometryCollectionComponent* TargetGCC = GCActor->FindComponentByClass<UGeometryCollectionComponent>();
	const FVector PropLoc = TargetGCC ? GetPropWorldLocation(TargetGCC) : GCActor->GetActorLocation();
	const float Dist = FVector::Dist(GetActorLocation(), PropLoc);
	if (Dist > MaxReachCm)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Chaos] %s charge on '%s' REJECTED — server sees it %.0f cm from the cat (max %.0f); the client's copy has drifted"),
			*GetName(), *GCActor->GetName(), Dist, MaxReachCm);
		return;
	}

	Multicast_BumperHitGC(GCActor, Origin);
}

void ACatBase::Multicast_BumperHitGC_Implementation(AActor* GCActor, FVector Origin)
{
	if (!GCActor) return;

	// FINALE CENTERPIECE (convergence loop, 2026-09-20): a charge into the shrine is a HIT,
	// not a shatter — the shrine decides what a hit means (locked thud / stage progress) and
	// only the server decides it. Intercepted BEFORE the Heavy gate so the HeavyProp tag can
	// stay on the shrine as belt-and-braces for every other path.
	if (ACatCenterpiece* Shrine = Cast<ACatCenterpiece>(GCActor))
	{
		if (HasAuthority()) Shrine->ReceiveHit(GetPlayerState(), ECatFinaleHitKind::Charge, Origin);
		return;
	}

	// Attribution: the charging cat is the last to touch this prop (server copy only).
	if (HasAuthority())
	{
		if (ACatGameMode* GM = GetWorld()->GetAuthGameMode<ACatGameMode>()) GM->NoteAttacker(GCActor, GetPlayerState());
	}

	// HEAVY LOCKOUT (Objective System §3). The bumper's contact shatter is
	// unconditional by design — no strain or threshold knobs on this path — so it
	// would otherwise pop the map's finale set piece on a walk-past. Gated HERE
	// rather than in Server_BumperHitGC because the listen-server host calls this
	// multicast directly and would bypass a server-only check; the tag is applied
	// identically on every machine, so the decision stays deterministic.
	static const FName HeavyPropTag(TEXT("HeavyProp"));
	if (GCActor->ActorHasTag(HeavyPropTag))
	{
		UE_LOG(LogCatVentures, Verbose, TEXT("[Heavy] Bumper contact on '%s' IGNORED — Heavy tier."),
			*GCActor->GetName());
		return;
	}

	UGeometryCollectionComponent* GCC = GCActor->FindComponentByClass<UGeometryCollectionComponent>();
	if (!GCC) return;

	ForceShatterGC(GCC, Origin);
}

// ── Shatter scatter burst (client-parity pass, 2026-09-13) ─────────────────────
// Why this exists: the bulldozer (UpdateBulldozerPush) only shoves chunks on the
// machine that DRIVES the cat, so a remote player watched props fracture in place —
// "cracked, not destroyed". ForceShatterGC is the multicast target on every machine,
// so a burst scheduled from here gives every machine the same "it blew apart" read
// at the moment of the break, whichever path broke it (charge / 4th swat / impact —
// each already passes a usable HitLocation: cat position / prop centre / contact point).
//
// Why it is DEFERRED one tick: an impulse applied in the same frame as the strain
// lands on the still-intact ROOT cluster (ApplyImpulseAt_External targets the closest
// top-level cluster parent; radial "fields" are the family that never moved chunks
// last session). The children inherit that as one uniform shove — the whole vase
// slides. Next tick the leaves ARE the top-level parents and the bulldozer's proven
// per-chunk path (GetComponentSpaceTransforms3f -> AddImpulseAtLocation) scatters
// them radially. Only FST_Rigid leaves are impulsed — internal cluster nodes would
// double-tap whichever leaf is nearest.
//
// Why the CENTRE OF MASS and not the transform (2026-09-13, second round): GC_Cylinder
// was fractured with every piece's PIVOT at the component origin — the geometry carries
// the offset, the transform does not — so GetComponentSpaceTransforms3f() reports all
// 20 leaves at ONE point on the tick after the break. The first burst missed every leaf
// on the range check, and when it didn't, all 20 impulses landed on the same point and
// ApplyImpulseAt_External (closest top-level parent to the point) fed them to ONE chunk.
// The proxy's game-thread particle per piece (GetParticleByIndex_External(i)->GetX())
// is the world COM — the very quantity the impulse code compares against — and it is
// populated from the rest geometry at creation and refreshed after the break.
//
// Knobs are constexpr on purpose: ForceShatterGC is static (there is no instance to
// hang a UPROPERTY on, and the BP shatter paths call it too) and a body-level edit
// is Live-Coding tunable in ~15 s. Promote to a settings knob if they stop moving.
namespace CatShatter
{
	constexpr float ScatterImpulse = 12000.0f;  // per-leaf momentum (mass-scaled, same model as BulldozerPushStrength)
	constexpr float ScatterRadius  = 400.0f;    // sanity bound only — the whole prop should burst (chunk COMs sit ~100-200 cm from a charging cat)
	constexpr float ScatterUpBias  = 0.25f;     // fraction of the impulse added straight up so pieces hop, not slide

	static const TCHAR* NetTag(const UWorld* World)
	{
		if (!World) return TEXT("???");
		switch (World->GetNetMode())
		{
		case NM_ListenServer:    return TEXT("SRV");
		case NM_DedicatedServer: return TEXT("DED");
		case NM_Client:          return TEXT("CLI");
		default:                 return TEXT("SA");
		}
	}

	/** World-space centre of mass of piece i (the proxy's game-thread particle), falling
	 *  back to the transform pivot if the proxy has no particle for it. */
	static FVector PieceWorldCOM(const UGeometryCollectionComponent* GCC, int32 i,
	                             const TArray<FTransform3f>& Xf, const FTransform& C2W)
	{
		if (const FGeometryCollectionPhysicsProxy* Proxy = GCC->GetPhysicsProxy())
		{
			if (const FGeometryCollectionPhysicsProxy::FParticle* P = Proxy->GetParticleByIndex_External(i))
			{
				return FVector(P->GetX());
			}
		}
		return Xf.IsValidIndex(i) ? C2W.TransformPosition(FVector(Xf[i].GetLocation())) : C2W.GetLocation();
	}

	static void ScatterDebris(UGeometryCollectionComponent* GCC, FVector Origin)
	{
		if (!GCC || !IsValid(GCC)) return;

		const UGeometryCollection* Rest = GCC->GetRestCollection();
		const TSharedPtr<FGeometryCollection, ESPMode::ThreadSafe> Coll = Rest ? Rest->GetGeometryCollection() : nullptr;
		const int32 NumSim = Coll.IsValid() ? Coll->SimulationType.Num() : 0;

		const TArray<FTransform3f>& ChunkXf = GCC->GetComponentSpaceTransforms3f();
		const FTransform CompToWorld = GCC->GetComponentTransform();
		const float RangeSq = ScatterRadius * ScatterRadius;

		int32 Hit = 0;
		for (int32 i = 0; i < ChunkXf.Num(); ++i)
		{
			if (i < NumSim && !Coll->IsRigid(i)) continue;   // leaves only
			const FVector ChunkW = PieceWorldCOM(GCC, i, ChunkXf, CompToWorld);   // COM, not pivot (see above)
			if (FVector::DistSquared(ChunkW, Origin) > RangeSq) continue;

			FVector Dir = ChunkW - Origin;   // radially away from the break point
			Dir.Z = 0.0f;
			if (!Dir.Normalize()) Dir = FVector::ForwardVector;
			Dir += FVector::UpVector * ScatterUpBias;
			GCC->AddImpulseAtLocation(Dir * ScatterImpulse, ChunkW);
			++Hit;
		}

		UE_LOG(LogCatVentures, Log, TEXT("[Chaos] %s scatter burst '%s': %d/%d leaves within %.0f cm of (%.0f,%.0f,%.0f), impulse %.0f"),
			NetTag(GCC->GetWorld()), *GetNameSafe(GCC->GetOwner()), Hit, ChunkXf.Num(), ScatterRadius,
			Origin.X, Origin.Y, Origin.Z, ScatterImpulse);
	}
}

FVector ACatBase::GetPropWorldLocation(const UPrimitiveComponent* Comp)
{
	if (!Comp) return FVector::ZeroVector;
	if (const UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(Comp))
	{
		// Intact: the root cluster IS the prop, and its world transform follows the physics.
		// Broken: the root no longer means anything; the bounds are built from the live
		// piece transforms, so their centre tracks the pile.
		return GCC->IsRootBroken() ? GCC->Bounds.Origin : GCC->GetRootCurrentTransform().GetLocation();
	}
	return Comp->GetComponentLocation();
}

void ACatBase::ForceShatterGC(UGeometryCollectionComponent* GCC, FVector HitLocation)
{
	if (!GCC) return;

	// Massive radius + strain guarantees every cluster bond in the GC shatters
	// regardless of the asset's Damage Threshold setting.
	constexpr float ShatterRadius = 500.0f;
	constexpr float ShatterStrain = 500000000.0f;

	// "First shatter of this prop on this machine": Layer 1 below flips Pawn to Overlap,
	// so reading it BEFORE the flip is an exact intact bit. Break paths can fire more than
	// once per prop (BB-17) — the burst must not.
	const bool bWasIntact = (GCC->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Overlap);

	// Prop sync (2026-09-24): on a client an intact prop is a KINEMATIC follower of the server's
	// copy — hand it back to local physics first, or its released pieces hang where they broke.
	// No-op on the server and for anything the sync doesn't follow (the shrine, debris).
	UCatPropSyncComponent::ReleaseFollower(GCC);

	GCC->ApplyKinematicField(ShatterRadius, HitLocation);
	GCC->ApplyExternalStrain(
		/*ItemIndex=*/         0,
		/*Location=*/          HitLocation,
		/*Radius=*/            ShatterRadius,
		/*PropagationDepth=*/  5,
		/*PropagationFactor=*/ 1.0f,
		/*Strain=*/            ShatterStrain
	);

	// ── Phase B (2026-09-12): once a prop becomes DEBRIS it must stop obstructing the
	// cat. The intact prop blocks every channel (you bump into it and smash it); the
	// loose chunks must not. This is a multicast target, so it runs on every machine —
	// consistent with each machine's own LOCAL fracture (GC chunks are simulated
	// locally, not replicated). Intact props are untouched (they only reach here on
	// shatter), so they keep blocking normally.
	//   Pawn       → Overlap : the capsule no longer sticks and depenetration-snaps on a
	//                          chunk (the "teleport"); the bumper's bulldozer push
	//                          (UpdateBulldozerPush) still scatters the debris aside.
	//   Visibility → Ignore  : ProbeWalls (wall-attach) and the foot-IK trace stop
	//                          reading a chunk as a wall face / a floor at a random height.
	//   Camera     → Ignore  : the camera boom stops colliding with flying debris.
	// WorldStatic/WorldDynamic/PhysicsBody stay Block so chunks still pile on the floor
	// and on each other.
	GCC->SetCollisionResponseToChannel(ECC_Pawn,       ECR_Overlap);
	GCC->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);
	GCC->SetCollisionResponseToChannel(ECC_Camera,     ECR_Ignore);

	// ── Scatter burst, next tick (see the CatShatter block above for why deferred) ──
	if (bWasIntact)
	{
		if (UWorld* World = GCC->GetWorld())
		{
			World->GetTimerManager().SetTimerForNextTick(
				FTimerDelegate::CreateWeakLambda(GCC, [GCC, HitLocation]()
				{
					CatShatter::ScatterDebris(GCC, HitLocation);
				}));
		}
	}
}

void ACatBase::UpdateBulldozerPush(float DeltaTime)
{
	UWorld* World = GetWorld();
	if (!World || DeltaTime <= 0.0f) return;

	// Only shove while actually moving — a standing cat does not bulldoze.
	FVector Vel = GetVelocity();
	Vel.Z = 0.0f;
	const float MoveSpeed = Vel.Size();
	if (MoveSpeed < BulldozerMinSpeed) return;
	const FVector MoveDir = Vel / MoveSpeed;

	// Role model (client-parity pass, 2026-09-13):
	//  - GC DEBRIS is pushed on EVERY role, including simulated proxies and the host's
	//    copy of a client cat. Chunks live in each machine's own solver, so the only
	//    way a remote viewer sees the plow is for THEIR copy of the cat to plow THEIR
	//    chunks — the proxy's replicated velocity drives it. (Before this, only the
	//    locally controlled cat pushed, so a remote player watched the row stay put:
	//    "cracked, not destroyed".)
	//  - CHARGE-SHATTER of an intact prop stays owner-only (bLocal): it fires the
	//    Server/Multicast RPCs, and the host's copy of a client cat would double-fire.
	//  - Replicated physics PROPS (non-GC) are pushed on authority only.
	const bool bLocal = IsLocallyControlled();
	const bool bAuth  = HasAuthority();
	ACatGameMode* GM  = bAuth ? World->GetAuthGameMode<ACatGameMode>() : nullptr;   // attribution registry

	const FVector Center = GetActorLocation();

	FCollisionObjectQueryParams ObjParams;
	ObjParams.AddObjectTypesToQuery(ECC_Destructible);
	ObjParams.AddObjectTypesToQuery(ECC_PhysicsBody);
	FCollisionQueryParams QParams(FName(TEXT("CatBulldozer")), /*bTraceComplex=*/ false, this);

	TArray<FOverlapResult> Overlaps;
	World->OverlapMultiByObjectType(Overlaps, Center, FQuat::Identity, ObjParams,
		FCollisionShape::MakeSphere(BulldozerRadius), QParams);
	if (Overlaps.Num() == 0) return;

	// Per-tick velocity-change imparted to debris. The GC field ADDS delta-v each tick,
	// so this is scaled to a 60 fps baseline (FrameScale, capped for a frame hitch) to
	// keep the accumulated scatter frame-rate independent — NOT by raw dt, which made the
	// old value microscopic (~4 cm/s/tick, the "no bulldozer" feel). A faster charge
	// scatters harder (SpeedFactor); the hard cap stops a physics explosion.
	const float SpeedFactor = FMath::Clamp(MoveSpeed / 300.0f, 0.5f, 1.75f);
	const float FrameScale  = FMath::Min(DeltaTime * 60.0f, 2.0f);
	const float Impulse = FMath::Min(BulldozerPushStrength * SpeedFactor * FrameScale, 1500.0f);

	UPrimitiveComponent* FloorComp = GetCharacterMovement()
		? GetCharacterMovement()->CurrentFloor.HitResult.GetComponent() : nullptr;

	TSet<UPrimitiveComponent*> Done;
	for (const FOverlapResult& O : Overlaps)
	{
		UPrimitiveComponent* Comp = O.GetComponent();
		if (!Comp || Comp == FloorComp || Comp == GrabbedComponent.Get()) continue;
		if (Done.Contains(Comp)) continue;

		// FINALE CENTERPIECE (2026-09-20): its sections are KINEMATIC — immovable until they
		// shatter — so they never pass the simulating check below and must not be bump-pushed
		// or bulldozed. A charge into an intact section is a hit (owner-only: it fires the RPC;
		// rate-limited: the shrine stays intact, so the overlap persists across ticks).
		if (ACatCenterpiece* Shrine = Cast<ACatCenterpiece>(Comp->GetOwner()))
		{
			Done.Add(Comp);
			const bool bSectionIntact = (Comp->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Overlap);
			if (bLocal && bSectionIntact && MoveSpeed >= ChargeShatterSpeed
				&& World->GetTimeSeconds() - LastShrineChargeTime >= 0.5)
			{
				LastShrineChargeTime = World->GetTimeSeconds();
				// Host: straight to the shrine (the server decides; nothing to multicast).
				// Client: the RPC, which range-checks against the stack axis (PR-05).
				if (HasAuthority()) Shrine->ReceiveHit(GetPlayerState(), ECatFinaleHitKind::Charge, GetActorLocation());
				else                Server_BumperHitGC(Shrine, GetActorLocation());
			}
			continue;
		}

		// Geometry Collections skip the simulating check (2026-09-24): on a client an intact prop
		// is a KINEMATIC follower of the server's copy (UCatPropSyncComponent) and reports
		// IsSimulatingPhysics() == false, which silently disabled every client charge — the cat
		// just ran into a solid prop. The only other kinematic GC is the shrine, handled above.
		UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(Comp);
		if (!GCC && !Comp->IsSimulatingPhysics()) continue;
		Done.Add(Comp);
		if (!GCC && !bAuth) continue;   // props: authority only; GC: every role (see above)

		if (GCC)
		{
			// Layer 1 flips a prop to Pawn=Overlap the instant it fractures, so Pawn=Block
			// still means INTACT. The two cases are handled completely differently:
			const bool bIntact = (GCC->GetCollisionResponseToChannel(ECC_Pawn) != ECR_Overlap);
			if (bIntact)
			{
				// CHARGE-TO-SMASH. Done here, from the overlap QUERY, because the
				// PhysicsBumper's overlap EVENTS never fire for these GC props (2026-09-13
				// diag: zero bumper overlaps even on a sprint — that path is dead for GCs).
				// A fast enough charge shatters the prop on contact; a walk/trot just bumps
				// it (below the threshold we neither shatter NOR push — shoving an intact
				// prop self-destructs it on collision strain, the "walking broke a bunch" bug).
				// An unbreakable prop (the HeavyProp tag: the power plug, the pound's loose props) is
				// never charged (2026-12-17): the multicast would refuse it anyway, and this branch
				// used to send that RELIABLE call every tick a sprinting cat touched one and then skip
				// the bump-push — so a sprint shoved nothing and flooded the channel. It falls through
				// to the bump-push instead, at any speed.
				static const FName HeavyPropTag(TEXT("HeavyProp"));
				const bool bUnbreakable = Comp->GetOwner() && Comp->GetOwner()->ActorHasTag(HeavyPropTag);
				if (bLocal && MoveSpeed >= ChargeShatterSpeed && !bUnbreakable)   // owner-only: fires RPCs
				{
					AActor* PropActor = Comp->GetOwner();
					if (HasAuthority()) Multicast_BumperHitGC(PropActor, GetActorLocation());
					else                Server_BumperHitGC(PropActor, GetActorLocation());
					continue;   // shattered (breaks next frame)
				}

				// BUMP-PUSH (see the knobs in the header): below charge speed an intact prop
				// is nudged, not smashed. Only when the cat is actually pressing into it —
				// the prop must be ahead of the cat (within 60° of the move direction) and
				// close enough for the capsule to be touching (prop radius + capsule + slack).
				// Intact GC = one rigid cluster, so one impulse moves the whole prop; applied
				// at the prop's centre at the cat's height so a top-heavy prop topples rather
				// than slides. Every role runs it, but since the prop sync (2026-09-24) only the
				// SERVER's push moves anything: a client's intact props are kinematic followers
				// (the impulse is a no-op on them) and the server's copy of each cat does the
				// nudging, which reaches clients through UCatPropSyncComponent.
				{
					// Where the prop IS, not where it was placed (the component never follows
					// the physics — see GetPropWorldLocation). The server does all the pushing
					// now, and measured to the spawn spot it nudged moved props wrong or never.
					const FVector PropLoc = GetPropWorldLocation(Comp);
					FVector ToProp = PropLoc - Center; ToProp.Z = 0.0f;
					const float Dist = ToProp.Size();
					const float PropRadius = Comp->Bounds.SphereRadius * 0.75f;   // sphere over-reads a cylinder
					const float Reach = PropRadius + 14.0f /*capsule r*/ + 25.0f;
					if (Dist > KINDA_SMALL_NUMBER && Dist <= Reach
						&& FVector::DotProduct(ToProp / Dist, MoveDir) >= 0.5f)
					{
						const float Mass = FMath::Max(Comp->GetMass(), 1.0f);
						const float BumpImpulse = FMath::Min(Mass, BumpPushRefMass) * BumpPushAccel * DeltaTime;
						const FVector At(PropLoc.X, PropLoc.Y, Center.Z);
						GCC->AddImpulseAtLocation(MoveDir * BumpImpulse, At);
						if (GM) GM->NoteAttacker(Comp->GetOwner(), GetPlayerState());   // the nudge that topples it off the counter
						UE_LOG(LogCatVentures, Verbose, TEXT("[Chaos] bump-push '%s' mass %.0f impulse %.0f (cat %.0f cm/s)"),
							*GetNameSafe(Comp->GetOwner()), Mass, BumpImpulse, MoveSpeed);
					}
				}
				continue;
			}

			// FRACTURED DEBRIS → bulldoze it aside. Hard-won path (2026-09-13): the uniform
			// LinearVelocity field (AddImpulse) never moved settled/declustered chunks even
			// after waking; AddImpulseAtLocation routes through the physics proxy directly
			// (ApplyImpulseAt_External) and DOES move a chunk — but only the one AT the point,
			// so 3 guessed samples missed most of the pile. GetCurrentTransforms() gives the
			// LIVE per-chunk positions, so we impulse EVERY chunk actually within range,
			// radially away from the cat plus a forward plow bias. Mass-scaled (proxy impulse
			// has no bVelChange), so BulldozerPushStrength is tuned for it.
			GCC->WakeAllRigidBodies();
			// COMPONENT-SPACE transforms (accumulated to the component root = the RENDERED
			// chunk positions), NOT GetCurrentTransforms() which returns raw hierarchical
			// locals — those gave wrong world positions, so most nearby chunks fell outside
			// the range check and the few "hits" were far chunks landed on by accident (the
			// 2026-09-13 "close clip, far impact" symptom).
			const TArray<FTransform3f>& ChunkXf = GCC->GetComponentSpaceTransforms3f();
			const FTransform CompToWorld = GCC->GetComponentTransform();
			const float RangeSq = BulldozerRadius * BulldozerRadius;
			const float ProxyMag = BulldozerPushStrength * SpeedFactor;
			for (const FTransform3f& X : ChunkXf)
			{
				const FVector ChunkW = CompToWorld.TransformPosition(FVector(X.GetLocation()));
				if (FVector::DistSquared(ChunkW, Center) > RangeSq) continue;
				FVector Dir = ChunkW - Center;   // radially AWAY from the cat — clears the path, not "forward-chase"
				Dir.Z = 0.0f;
				if (!Dir.Normalize()) Dir = MoveDir;
				GCC->AddImpulseAtLocation(Dir * ProxyMag, ChunkW);
			}
		}
		else
		{
			// Single rigid body: scatter away from the cat, biased along its heading.
			FVector Dir = Comp->GetComponentLocation() - Center;
			Dir.Z = 0.0f;
			Dir = Dir.GetSafeNormal() + MoveDir;
			Dir.Z = 0.0f;
			if (!Dir.Normalize()) Dir = MoveDir;
			Comp->AddImpulse(Dir * Impulse, NAME_None, /*bVelChange=*/ true);
		}
	}
}

void ACatBase::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	DeltaTimeCached = DeltaTime;

	// ── State: runs on ALL roles (server, autonomous, simulated) ──
	UpdateAnimationStates();

	// ── Jump gravity: authority + autonomous proxy only ────────────────
	UpdateJumpGravity();

	// ── Mouth Grab: ALL roles — the local-constraint cleanup is per-machine ───
	// The drift auto-release inside is still authority-gated. The gate used to live
	// here, which made the local cleanup unreachable on clients (BB-17): GC fracture
	// is simulated locally, so a client whose grabbed component goes invalid held a
	// dangling constraint and a stale bIsGrabbing until the server noticed.
	UpdateGrab(DeltaTime);

	// Turn-in-place is now driven by root-motion turn montages (see TryTurnInPlace),
	// not a procedural rotation commitment — the montage's root motion rotates the actor
	// with real footwork. (The old CommitTurn RInterpTo block was removed.)

	// ── Bulldozer: shove nearby debris out of the moving cat's path (Phase B) ──────
	// Physics op, not cosmetic — runs on server + local machines (role-gated inside so
	// replicated props push on authority and local GC chunks push on the owning machine).
	UpdateBulldozerPush(DeltaTime);

	// ── Cosmetic: skip on dedicated server (no visuals) ───────────
	if (GetNetMode() != NM_DedicatedServer)
	{
		UpdateFeelPose(DeltaTime);
		UpdateCosmeticInterpolation(DeltaTime);
		UpdateLandCushion(DeltaTime);   // before foot IK: the IK traces must see the dipped paws
		UpdateFootIK(DeltaTime);
	}

	// ── Post-mantle anim-hold failsafe ─────────────────────────────────
	// Landed() is the normal clear; this covers a completed mantle whose landing never
	// comes (slid off the lip) — after the window the SM falls back through Mantle →
	// Jump_Fall, which is the correct pose for that outcome anyway. Only ever armed on
	// the machines that drive the mantle (owner + server); proxies read the replicas.
	if (MantleAnimHoldTimer > 0.0f)
	{
		MantleAnimHoldTimer -= DeltaTime;
		if (MantleAnimHoldTimer <= 0.0f && bGoMantle)
		{
			// Freeze the scrub where it is (1.0) — the Mantle state's blend-out still
			// evaluates the clip, and a reset-to-0 snaps the pose back to the hang.
			SetMantleAnimState(false, MantleProgress);
		}
	}

	// ── Wall-kick anim window ──────────────────────────────────────────
	// Same shape as the mantle hold: armed where DoWallBounce runs (owner + server),
	// proxies read the replicated flag. The window covers only the clip's PUSH
	// segment. Expiry during a WALL TRANSFER hands off WITHIN the WallKick state —
	// push clip → the authored sailing pose (bWallKickArcPhase; round 13, the
	// crossing no longer borrows Jump_Fall's nose-down apex pose); everywhere else
	// it hands the SM to Jump_Apex/Jump_Fall as before. The yaw-ease below is
	// deliberately DECOUPLED from this window — it completes on its own schedule.
	if (WallKickAnimTimer > 0.0f)
	{
		WallKickAnimTimer -= DeltaTime;
		if (WallKickAnimTimer <= 0.0f)
		{
			if (Traversal && Traversal->IsWallTransferring())
			{
				bWallKickArcPhase = true;
			}
			else
			{
				bGoWallKick = false;
			}
		}
	}

	// Kick clip time (round 15) — the ABP's JumpDown EVALUATORS scrub this instead of
	// free-running: it FREEZES when the arc phase takes over, so the clip's dive-lean
	// and ~300°/s in-pose twist can never advance through the arc blend (that advance
	// was the "anim turns the body back while the whole body turns forward" read).
	// Derived locally on EVERY machine from the two replicated flags — no streaming;
	// holds its last value after the kick drops so the blend-out evaluates a stable
	// pose (the mantle scrub-freeze pattern).
	if (bGoWallKick && !bPrevGoWallKickForClipTime)
	{
		WallKickClipTime = 0.0f;
	}
	// Advances through the WHOLE kick now (round 20c), not just the push. Both clip
	// families read this one value and clamp themselves at their own ends:
	//   springs  ExplicitTime = this            (clamps at 1.2333 = frozen end pose)
	//   sail     ExplicitTime = this − 1.2333   (clamps at 0 until the handoff)
	// so the sail always begins on its own frame 0 — which is authored to BE the
	// spring's last frame (verified 0.000 cm), making the departure continuous by
	// construction. It used to be a LOOPING player free-running since state entry,
	// landing on whatever phase it happened to be in (measured 0.067 s into its
	// loop) with a 55 cm pose jump on the handoff frame.
	// The crossing HOLDS the launch pose (Sean's A/B verdict over 26 crossings): the
	// clip time freezes at the handoff, so sail time stays at 0 — and since the sail's
	// frame 0 IS the spring's final frame, the cat crosses in the pose it launched in.
	// The sail clip's later frames are unused for now; they are the settle variant, one
	// line away if a polish round wants it.
	const bool bHoldLaunchPose = bWallKickArcPhase;
	// Advances in CLIP seconds, so it runs at the transfer's play rate: the wall and
	// flight windows shrink by the same factor, which keeps the scrub and the capsule
	// on one timeline at any speed (and keeps the ABP's 1.2333 subtract literal — a
	// clip LENGTH, not a wall-clock duration — correct without edits).
	const float ClipRate = Traversal ? Traversal->GetWallClipPlayRate() : 1.0f;
	if (bGoWallKick && !bHoldLaunchPose)
	{
		WallKickClipTime = FMath::Min(WallKickClipTime + DeltaTime * ClipRate, 4.0f);
	}
	bPrevGoWallKickForClipTime = bGoWallKick;

	// ── Wall-kick yaw sweep ────────────────────────────────────────────
	// THE single rotation source for the kick turn (round 5), on a SmoothStep profile
	// (round 6 — constant rate read as robotic): the body accelerates into the turn
	// and settles onto the launch line. Direction is WallKickTurnDir, never shortest-
	// path (a chimney 180 sits exactly on the wrap boundary). Runs where DoWallBounce
	// armed it (owner + server); proxies get the rotation through the CMC. A
	// re-cling/mantle/landing interrupts via FinishWallKickYawHold and the next
	// system continues the turn from wherever the sweep got to.
	// DEFERRED TO DESCENT (round 7, source-frame informed): the reference cat barely
	// yaw-spins at all — it rises in its push pose, arcs over, and orients to the new
	// wall on the way DOWN (frames 11–13). The sweep arms at the kick but only
	// advances once the physics arc is falling; a re-cling that catches before Fall
	// ever arrives skips it entirely and the attach face-ease does the whole turn at
	// the grip (the approved round-4 body-whip).
	if (bWallKickHoldingYaw && JumpPhase == ECatJumpPhase::Fall)
	{
		WallKickSweepElapsed += DeltaTime;
		const float T = FMath::Clamp(WallKickSweepElapsed / WallKickSweepDuration, 0.0f, 1.0f);
		const float NewYaw = WallKickSweepStartYaw
			+ WallKickSweepAngle * FMath::SmoothStep(0.0f, 1.0f, T);
		SetActorRotation(FRotator(0.0f, NewYaw, 0.0f));
		if (T >= 1.0f)
		{
			FinishWallKickYawHold(/*bSnapToLaunchYaw=*/false);
		}
	}

	// ── PawPrint telemetry — the locally controlled cat's channel set ──
	// Every pose-driving scalar the diagnostic sessions kept hand-sampling.
	if (PawPrint && IsLocallyControlled() && GetNetMode() != NM_DedicatedServer)
	{
		static const FName ChSpeed(TEXT("Speed")),           ChSpeedType(TEXT("SpeedType")),
		                   ChJumpPhase(TEXT("JumpPhase")),   ChLean(TEXT("LeanAmount")),
		                   ChAccelLean(TEXT("AccelLean")),   ChCushionZ(TEXT("CushionZ")),
		                   ChCamDipZ(TEXT("CamDipZ")),       ChTurnRate(TEXT("TurnRateAnim")),
		                   ChStopping(TEXT("bStopping")),    ChCoiling(TEXT("bCoiling")),
		                   ChBursting(TEXT("bBursting")),    ChPivoting(TEXT("bPivoting")),
		                   ChSprinting(TEXT("bSprinting")), ChTurnInPlace(TEXT("bTurnInPlace")),
		                   ChTurnDropZ(TEXT("TurnDropZ")),  ChSkidProgress(TEXT("SkidProgress")),
		                   ChStartProgress(TEXT("StartProgress"));
		PawPrint->SampleChannel(ChSpeed,     Speed);
		PawPrint->SampleChannel(ChSpeedType, static_cast<float>(SpeedType));
		PawPrint->SampleChannel(ChJumpPhase, static_cast<float>(JumpPhase));
		PawPrint->SampleChannel(ChLean,      LeanAmount);
		PawPrint->SampleChannel(ChAccelLean, AccelLeanAmount);
		PawPrint->SampleChannel(ChCushionZ,  MeshCushionOffset);
		PawPrint->SampleChannel(ChCamDipZ,   CamDipOffset);
		PawPrint->SampleChannel(ChTurnRate,  TurnRateAnim);
		PawPrint->SampleChannel(ChStopping,  bIsStopping ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChCoiling,   bIsStartCoiling ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChBursting,  bIsStartBursting ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChPivoting,  bIsPivoting ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChSprinting, bIsSprinting ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChTurnInPlace, bIsTurningInPlace ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChTurnDropZ, TurnStanceDropZ);
		PawPrint->SampleChannel(ChSkidProgress, bGoSkid ? SkidProgress : 0.0f);
		PawPrint->SampleChannel(ChStartProgress, bGoStartStep ? StartProgress : 0.0f);

		// Grab contact (Fix 2B), cm, sampled only while holding something taken from the body. The bitten point
		// is on THIS machine's copy of the prop. Three different mouths, kept apart:
		//   Grab_AnimMouthToBite   — the ANIMATED mouth: the jaw socket's teeth (MouthTeethOffset along the jaw)
		//   Grab_GameMouthToBite   — the fixed gameplay mouth the grab was chosen from (GrabMouthOffset)
		//   Grab_JointStretch      — the joint's CALCULATED hold point (GrabHoldTarget) to the bite
		//   Grab_AnimMouthToTarget — how far the animated teeth are from that calculated point
		//   Grab_Pull              — the hold's way from the bite to the teeth, 0..1
		// Which prop: the Grab START / RELEASE log lines name it (label, actor name, size).
		if (bIsGrabbing && bGrabFromBody && GrabbedComponent.IsValid())
		{
			static const FName ChGrabAnim(TEXT("Grab_AnimMouthToBite")), ChGrabGame(TEXT("Grab_GameMouthToBite")),
			                   ChGrabStretch(TEXT("Grab_JointStretch")),  ChGrabAnimTarget(TEXT("Grab_AnimMouthToTarget")),
			                   ChGrabPull(TEXT("Grab_Pull"));
			const FTransform Body   = GetActorTransform();
			const FVector    Bite   = GrabBodyFrame(GrabbedComponent.Get(), GrabbedBone).TransformPosition(GrabPropBite);
			const FTransform Jaw    = GetMesh()->GetSocketTransform(TEXT("socket_mouth"));
			const FVector    Teeth  = Jaw.GetLocation() + Jaw.GetUnitAxis(EAxis::X) * MouthTeethOffset;
			const FVector    Target = Body.TransformPosition(GrabHoldTarget);
			PawPrint->SampleChannel(ChGrabAnim,       FVector::Dist(Teeth, Bite));
			PawPrint->SampleChannel(ChGrabGame,       FVector::Dist(Body.TransformPosition(GrabMouthOffset), Bite));
			PawPrint->SampleChannel(ChGrabStretch,    FVector::Dist(Target, Bite));
			PawPrint->SampleChannel(ChGrabAnimTarget, FVector::Dist(Teeth, Target));
			PawPrint->SampleChannel(ChGrabPull,       GrabPullAlpha);
		}
		static const FName ChMantleProgress(TEXT("MantleProgress"));
		PawPrint->SampleChannel(ChMantleProgress, bGoMantle ? MantleProgress : 0.0f);
		static const FName ChWallHug(TEXT("WallHugSlide")), ChAnimJumpPhase(TEXT("AnimJumpPhase"));
		PawPrint->SampleChannel(ChWallHug, WallHugForward);
		PawPrint->SampleChannel(ChAnimJumpPhase, static_cast<float>(AnimJumpPhase));
		// Kick pose slot: 0 none / 1 push clip / 2 arc (sailing) pose — verifies the
		// round-13 in-state handoff actually fires at WallTransferPushTime.
		static const FName ChKickPhase(TEXT("WallKickPhase"));
		PawPrint->SampleChannel(ChKickPhase, !bGoWallKick ? 0.0f : (bWallKickArcPhase ? 2.0f : 1.0f));
		// Rendered trajectory pitch through a transfer (round 14 #3) — verifies the
		// clamp ride early, the level-out, and the pre-catch ease to 0.

		// The anim SM's ACTIVE STATE, as an index — the instrument the wall-kick saga
		// lacked: every "it looked crazy" round guessed at which state was rendering.
		// Index into the state list below; -1 = unknown/none. (Round 9, 2026-08-01.)
		static const FName ChLocoState(TEXT("LocomotionState"));
		if (USkeletalMeshComponent* MeshComp = GetMesh())
		{
			if (UAnimInstance* AnimInst = MeshComp->GetAnimInstance())
			{
				// Looked up every time: a kept index goes stale when the AnimBP is recompiled, and reading it crashes.
				const int32 LocoMachineIdx = AnimInst->GetStateMachineIndex(FName(TEXT("Locomotion_v2")));
				if (LocoMachineIdx != INDEX_NONE)
				{
					static const FName StateNames[] = {
						FName(TEXT("A_Cat_Idle_Base")), FName(TEXT("Move")), FName(TEXT("Turn")),
						FName(TEXT("Skid")), FName(TEXT("Start")), FName(TEXT("Jump_Launch")),
						FName(TEXT("Jump_Apex")), FName(TEXT("Jump_Fall")), FName(TEXT("Jump_Land")),
						FName(TEXT("Mantle")), FName(TEXT("WallHang")), FName(TEXT("WallKick")) };
					const FName Current = AnimInst->GetCurrentStateName(LocoMachineIdx);
					float StateIdx = -1.0f;
					for (int32 i = 0; i < UE_ARRAY_COUNT(StateNames); ++i)
					{
						if (StateNames[i] == Current) { StateIdx = static_cast<float>(i); break; }
					}
					PawPrint->SampleChannel(ChLocoState, StateIdx);
				}
			}
		}

		// Live paw-contact gap while mantling: min distance from any paw to the nearest
		// surface (short down + forward traces per paw). This is the number Sean's eye
		// measures when he says "paws aren't connected" — the offline contact sweep can
		// only check the canonical composition, not a specific in-game mantle (2026-07-31).
		if (bGoMantle)
		{
			static const FName ChMantlePawGap(TEXT("MantlePawGapMin"));
			static const FName PawBones[4] = { FName(TEXT("Hand_L")), FName(TEXT("Hand_R")),
			                                   FName(TEXT("Foot_L")), FName(TEXT("Foot_R")) };
			float MinGap = 50.0f;
			if (const USkeletalMeshComponent* MeshComp = GetMesh())
			{
				FCollisionQueryParams GapParams(FName(TEXT("CatMantlePawGap")), false, this);
				const FVector Fwd = GetActorForwardVector();
				for (const FName& Bone : PawBones)
				{
					const FVector P = MeshComp->GetBoneLocation(Bone);
					FHitResult GapHit;
					if (GetWorld()->LineTraceSingleByChannel(GapHit, P, P - FVector(0, 0, 25.0f), ECC_Visibility, GapParams))
					{
						MinGap = FMath::Min(MinGap, GapHit.Distance);
					}
					if (GetWorld()->LineTraceSingleByChannel(GapHit, P, P + Fwd * 25.0f, ECC_Visibility, GapParams))
					{
						MinGap = FMath::Min(MinGap, GapHit.Distance);
					}
				}
			}
			PawPrint->SampleChannel(ChMantlePawGap, MinGap);
		}
	}

	// ── Camera weight (M3) + pitch clamping (local player only) ────────
	if (IsLocallyControlled())
	{
		UpdateCameraWeight(DeltaTime);

		// Mouse-wheel zoom: ease the boom toward the wheel's target length.
		if (CameraBoom && CameraZoomTarget > 0.0f)
		{
			CameraBoom->TargetArmLength = FMath::FInterpTo(
				CameraBoom->TargetArmLength, CameraZoomTarget, DeltaTime, CameraZoomInterpSpeed);
		}

		if (APlayerController* PC = Cast<APlayerController>(Controller))
		{
			FRotator ControlRot = PC->GetControlRotation();
			ControlRot.Pitch = FMath::ClampAngle(ControlRot.Pitch, -PitchClampDown, PitchClampUp);
			PC->SetControlRotation(ControlRot);
		}
	}
}

void ACatBase::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	if (UEnhancedInputComponent* EnhancedInput = Cast<UEnhancedInputComponent>(PlayerInputComponent))
	{
		// Movement (tank-style) — fires every frame while the key is held
		EnhancedInput->BindAction(MoveAction,   ETriggerEvent::Triggered, this, &ACatBase::Move);

		// Look (mouse/stick) — fires every frame while input is non-zero
		EnhancedInput->BindAction(LookAction,   ETriggerEvent::Triggered, this, &ACatBase::Look);

		// Jump — Started records the buffer + jumps; Completed for variable-height release
		EnhancedInput->BindAction(JumpAction,   ETriggerEvent::Started,   this, &ACatBase::OnJumpInputPressed);
		EnhancedInput->BindAction(JumpAction,   ETriggerEvent::Completed, this, &ACatBase::OnJumpInputReleased);

		// Meow
		EnhancedInput->BindAction(MeowAction,   ETriggerEvent::Started,   this, &ACatBase::Server_Meow);

		// Swat
		EnhancedInput->BindAction(SwatAction,   ETriggerEvent::Started,   this, &ACatBase::TriggerSwat);

		// Interact
		EnhancedInput->BindAction(InteractAction, ETriggerEvent::Started, this, &ACatBase::TriggerInteract);

		// Mouth Grab — Started = bite, Completed = release
		EnhancedInput->BindAction(GrabAction, ETriggerEvent::Started,   this, &ACatBase::TriggerGrab);
		EnhancedInput->BindAction(GrabAction, ETriggerEvent::Completed, this, &ACatBase::TriggerRelease);

		EnhancedInput->BindAction(SprintAction, ETriggerEvent::Started,   this, &ACatBase::OnSprintPressed);
		EnhancedInput->BindAction(SprintAction, ETriggerEvent::Completed, this, &ACatBase::OnSprintReleased);

		// Camera zoom (mouse wheel). Optional asset: a Blueprint that leaves it empty simply has no zoom.
		if (ZoomAction)
		{
			EnhancedInput->BindAction(ZoomAction, ETriggerEvent::Triggered, this, &ACatBase::Zoom);
		}
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Input Handlers ──────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::Move(const FInputActionValue& Value)
{
	const FVector2D MoveInput = Value.Get<FVector2D>();

	if (Controller)
	{
		// Camera-relative directions (yaw only — no pitch influence)
		const FRotator YawRotation(0.0f, Controller->GetControlRotation().Yaw, 0.0f);
		const FVector ForwardDirection = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::X);
		const FVector RightDirection   = FRotationMatrix(YawRotation).GetUnitAxis(EAxis::Y);

		// Cache the world-space steering direction for the moving pivot. Input events
		// fire before Tick, so UpdateMovingPivot always sees this frame's steer.
		const FVector WorldInput = ForwardDirection * MoveInput.Y + RightDirection * MoveInput.X;
		const bool bFreshPress = PivotInputStaleTime >= 0.15f;
		if (WorldInput.SizeSquared() > KINDA_SMALL_NUMBER)
		{
			PivotLiveInputDir   = WorldInput.GetSafeNormal();
			PivotInputStaleTime = 0.0f;
		}

		// A stagger owns locomotion outright: input is suppressed for the control-loss
		// window (impact plan §3 tier 2 — the launch IS the movement; steering returns
		// through the M4 ramp on exit). FIRST in the suppression chain, because impact
		// outranks pivot/coil/traversal (plan §7 precedence). The steering cache above
		// stays live, same contract as every other suppression here.
		if (ImpactResponse && ImpactResponse->IsStaggerSuppressing())
		{
			return;
		}

		// During a pivot the plant owns locomotion: input keeps steering the pivot
		// target (cache above) but must not feed the CMC — zero acceleration is what
		// lets friction brake the cat and keeps orient-to-movement inert under the
		// pivot's SetActorRotation.
		if (bIsPivoting)
		{
			return;
		}

		// During the start coil the body loads before it launches — same suppression
		// contract as the pivot: the direction cache above keeps steering live.
		if (bIsStartCoiling)
		{
			return;
		}

		// During a traversal takeover the component owns the capsule; CMC input
		// would fight the curve (Flying mode + AddMovementInput = drift). The wall
		// attach zeroes horizontal velocity every frame anyway, but suppressing here
		// stops air control fighting it — and the direction cache above stays live,
		// which is what TryDetectMantle reads as its heading while the cat clings
		// (horizontal velocity is zero there, so input is the only heading source —
		// this is what lets a cling turn into a mantle when a lip enters band).
		if (Traversal && (Traversal->IsMantling() || Traversal->IsWallAttached()
			|| Traversal->IsWallTransferring()))
		{
			return;
		}

		// Turn, then go (free orbit, 2026-11-28): a standing cat pushed in a direction it
		// faces well away from turns on the spot first. Same suppression contract as the
		// pivot and the coil: the direction cache above stays live (it is the turn's
		// target) and nothing reaches the CMC, so orient-to-movement has nothing to
		// swing and the cat never slides one way while facing the other. LAST in the
		// chain: every takeover above outranks it, and it can only engage when none of
		// them returned first.
		if (WorldInput.SizeSquared() > KINDA_SMALL_NUMBER && ShouldTurnBeforeMoving())
		{
			return;
		}

		// Input envelopes — both ease CMC acceleration in by scaling input magnitude.
		// Post-plant re-acceleration ramp: right after a weighty stop's plant, a fresh
		// press scales 0→1 over the remaining window instead of instantly cancelling
		// the halt. M4 fresh-input ramp: a plain start from idle eases in over
		// StartInputRampTime so a keyboard tap doesn't twitch. Overlap takes the
		// stricter (smaller) scale.
		float InputScale = 1.0f;
		if (StopReaccelTimer > 0.0f && StopReaccelDuration > KINDA_SMALL_NUMBER)
		{
			InputScale = RampScale(StopReaccelTimer, StopReaccelDuration);
		}
		// Cat Feel (2026-12-22): the ramp starts WITH the press. Armed a tick later it let one full frame through, then shut the
		// input off and opened it again: a stutter in every start, and a tap whose length hung on the frame rate.
		// Only for a start on foot: in the air, in a jump's coil or with something in the mouth a press gets all of its input at
		// once, and a ramp begun on the ground does not follow the cat there. (A stagger's own hand-back ramp is left alone.)
		if (CatFeel::IsOn())
		{
			const bool bOnFoot = IsFreeOnFoot();
			if (bOnFoot && bFreshPress)
			{
				InputRampTimer = StartRamp();
				bRampIsStart = true;
			}
			else if (!bOnFoot && bRampIsStart)
			{
				InputRampTimer = 0.0f;
				bRampIsStart = false;
			}
		}
		if (InputRampTimer > 0.0f && StartInputRampTime > KINDA_SMALL_NUMBER)
		{
			InputScale = FMath::Min(InputScale, RampScale(InputRampTimer, FMath::Max(StartRamp(), KINDA_SMALL_NUMBER)));
		}

		// Wall-bounce rebound window: reaching a wall REQUIRES holding input into it, and
		// that same held input then accelerates the cat straight back at the wall it just
		// kicked off — measured at ~-70 cm/s over the first 0.2 s, against a rebound that
		// is itself decaying. Cancel only the INTO-THE-WALL component for the window, so
		// steering along the wall or away from it still works (a blanket input lock would
		// fix the rebound by removing the air control Sean is asking for more of).
		FVector AppliedInput = WorldInput * InputScale;
		// Rolling pivot exit: run out along the FACING, not the camera line. The raw input
		// still steers (cached above → the rollout's turn target); only the CMC feed is
		// redirected, so orient-to-movement has nothing to fight and the cat never
		// moonwalks sideways while the body catches up (the released-plant symptom).
		if (bPivotRollout)
		{
			FVector Fwd = GetActorForwardVector();
			Fwd.Z = 0.0f;
			if (Fwd.Normalize())
			{
				AppliedInput = Fwd * (WorldInput.Size() * InputScale);
			}
		}
		if (Traversal && Traversal->IsRebounding())
		{
			const FVector Away = Traversal->GetReboundDirection();
			const float IntoWall = FVector::DotProduct(AppliedInput, -Away);
			if (IntoWall > 0.0f)
			{
				AppliedInput += Away * IntoWall;
			}
		}
		// Single accumulate — APawn::AddMovementInput sums Direction*Scale into
		// ControlInputVector, so this is identical to the two per-axis calls it replaces.
		AddMovementInput(AppliedInput, 1.0f);
	}
}

void ACatBase::Look(const FInputActionValue& Value)
{
	const FVector2D LookInput = Value.Get<FVector2D>();

	if (Controller)
	{
		AddControllerYawInput(LookInput.X * LookSensitivity);
		AddControllerPitchInput(LookInput.Y * LookSensitivity);
	}
}

void ACatBase::Zoom(const FInputActionValue& Value)
{
	// Wheel up (+1 per notch) pulls the camera in. Only the TARGET moves here; the tick
	// eases the boom toward it, so a spin of the wheel reads as one smooth dolly.
	const float Axis = Value.Get<float>();
	if (!CameraBoom || FMath::IsNearlyZero(Axis))
	{
		return;
	}
	if (CameraZoomTarget <= 0.0f)
	{
		CameraZoomTarget = CameraBoom->TargetArmLength;
	}
	CameraZoomTarget = FMath::Clamp(CameraZoomTarget - Axis * CameraZoomStep,
		FMath::Min(CameraZoomMin, CameraZoomMax), FMath::Max(CameraZoomMin, CameraZoomMax));
}

// ══════════════════════════════════════════════════════════════════════════
// ── Networked Meow ──────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::Server_Meow_Implementation()
{
	NetMulticast_Meow();
}

void ACatBase::NetMulticast_Meow_Implementation()
{
	OnMeow.Broadcast();
}

// ══════════════════════════════════════════════════════════════════════════
// ── The Swat ────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::TriggerSwat()
{
	if (bIsSwatting) return;

	// Local prediction: play montage immediately
	PlaySwatMontageAndBindEnd();

	// Tell the server
	Server_Swat();
}

void ACatBase::Server_Swat_Implementation()
{
	// Deliberately NO bIsSwatting guard here: the server's montage ends slightly
	// later than the client's (RPC latency), so a guard would eat legitimate
	// rapid re-swats at the montage boundary. Worst case without it is a montage
	// restart — cosmetic, and the trace window is bounded by the montage anyway.

	// Multicast to all *other* machines (the instigator already predicted)
	Multicast_Swat();
}

void ACatBase::Multicast_Swat_Implementation()
{
	// Skip on the instigator — they already started the montage locally
	if (IsLocallyControlled()) return;

	PlaySwatMontageAndBindEnd();
}

void ACatBase::Multicast_ImpactReaction_Implementation(ECatImpactTier Tier, ECatImpactDirection Direction,
                                                       FVector_NetQuantize LaunchVelocity)
{
	// No local-controller skip: the reaction plays on the VICTIM, who predicted
	// nothing — every machine (victim's owner included) renders it from here.
	if (ImpactResponse)
	{
		ImpactResponse->HandleImpactReactionMulticast(Tier, Direction, LaunchVelocity);
	}
}

void ACatBase::PlaySwatMontageAndBindEnd()
{
	if (!SwatMontage) return;

	bIsSwatting = true;

	if (UAnimInstance* AnimInst = GetMesh()->GetAnimInstance())
	{
		AnimInst->Montage_Play(SwatMontage);

		FOnMontageEnded EndDelegate;
		EndDelegate.BindUObject(this, &ACatBase::OnSwatMontageEnded);
		AnimInst->Montage_SetEndDelegate(EndDelegate, SwatMontage);
	}
}

void ACatBase::OnSwatMontageEnded(UAnimMontage* Montage, bool bInterrupted)
{
	bIsSwatting = false;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Moving Pivot (M2 part 2, weighty-movement pass) ───────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// A hard sustained steer at speed (input direction far off the velocity direction —
// the saturated-lean edge case from the M2 part 1 pass) plants the cat and turns it
// with the BS1_Cat_Turn footwork instead of letting the orient-to-movement arc swing
// the body through. While planted: Move() input is suppressed (friction + boosted
// braking kill the speed), the body rotates toward the live input direction at a
// capped rate (orient-to-movement is inert at zero acceleration, so SetActorRotation
// is uncontested — same mechanism as turn-in-place), and the landing-cushion spring
// takes a plant kick. Footwork + yaw ride the existing turn RPC infrastructure via
// the shared block in UpdateTurnInPlace; the camera stop-settle fires by itself as
// the speed collapses through the stopped threshold.

void ACatBase::UpdateMovingPivot()
{
	const float DeltaTime = DeltaTimeCached;
	PivotInputStaleTime += DeltaTime;
	PivotCooldownTimer   = FMath::Max(PivotCooldownTimer - DeltaTime, 0.0f);
	PivotTurnRateTarget  = 0.0f;

	const bool bInputFresh = PivotInputStaleTime < 0.15f;

	// ── Rolling exit ───────────────────────────────────────────────────
	// Runs BEFORE the arm branch: that branch returns early whenever the cat is not
	// eligible to arm (and a rollout is never eligible), which is exactly how the first
	// build stranded this flag — tank controls until PIE restart (2026-09-13).
	// Not a pivot any more (bIsPivoting is false: normal braking, the burst and stop
	// systems see an ordinary running cat, SpeedType is the gait) — but the body still
	// turns toward the live input while Move() feeds the CMC along the facing, so the
	// run curves onto the input line instead of the cat sliding sideways under a
	// 200°/s orient-to-movement swing.
	if (bPivotRollout)
	{
		if (!bInputFresh || bIsGrabbing
			|| MovementStage != ECatMovementStage::OnGround
			|| JumpPhase != ECatJumpPhase::None)
		{
			bPivotRollout = false;
			UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot rollout ABORT — Speed %.0f"), *GetName(), Speed);
			return;
		}

		const float DesiredYaw   = PivotLiveInputDir.Rotation().Yaw;
		const float CurrentYaw   = GetActorRotation().Yaw;
		const float RemainingDeg = FMath::Abs(FRotator::NormalizeAxis(DesiredYaw - CurrentYaw));
		if (RemainingDeg <= PivotExitAngle)
		{
			bPivotRollout = false;   // aligned: orient-to-movement carries on from here with nothing to correct
			UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot rollout END — Speed %.0f"), *GetName(), Speed);
			return;
		}

		const float NewYaw = FMath::FixedTurn(CurrentYaw, DesiredYaw, PivotRolloutTurnRate * DeltaTime);
		SetActorRotation(FRotator(0.0f, NewYaw, 0.0f));
		return;
	}

	if (!bIsPivoting)
	{
		// ── Arm/detect ────────────────────────────────────────────────
		FVector Vel = GetVelocity();
		Vel.Z = 0.0f;
		FVector InputAccel = GetCharacterMovement()
			? GetCharacterMovement()->GetCurrentAcceleration() : FVector::ZeroVector;
		InputAccel.Z = 0.0f;

		float SteerAngle = 0.0f;
		if (Vel.SizeSquared() >= 100.0f && InputAccel.SizeSquared() >= 1.0f)
		{
			const float Dot = FVector::DotProduct(Vel.GetSafeNormal(), InputAccel.GetSafeNormal());
			SteerAngle = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.0f, 1.0f)));
		}

		// Sweep accumulator: how far the input DIRECTION has rotated while the sustain
		// window runs. A camera sweep keeps rotating the input (that's what holds the
		// steer angle up against the velocity chase); a direction tap flips once and
		// then holds constant. This is the sweep-tier discriminator.
		const float InputYaw = (InputAccel.SizeSquared() >= 1.0f)
			? InputAccel.Rotation().Yaw : PivotPrevInputYaw;
		const float InputYawDelta = FMath::Abs(FRotator::NormalizeAxis(InputYaw - PivotPrevInputYaw));
		PivotPrevInputYaw = InputYaw;
		if (PivotSustainTimer > 0.0f)
		{
			PivotSweepAccumDeg += InputYawDelta;
		}

		// Speed gates: full PivotMinSpeed only to START the sustain window — the hard
		// steer itself brakes the cat, so re-checking it every frame voided the trigger
		// right as the angle peaked (2026-07-18 diag round). Once armed, only a
		// near-stop cancels.
		// Relative to PivotMinSpeed (2026-11-29 speed + jump test; was the constant 100 cm/s,
		// = 240 x 100/240 at the 2026-07 values). The sustain window bleeds speed to ~40% of
		// the gait speed, so at a 240 trot the fixed 100 floor cancelled about half of the
		// trot reversals (one fired at 103, one bled to 97 and fell through to turn-then-go).
		const float PivotKeepArmedMinSpeed = PivotMinSpeed * (100.0f / 240.0f);   // cm/s
		const float RequiredSpeed = (PivotSustainTimer > 0.0f) ? PivotKeepArmedMinSpeed : PivotMinSpeed;

		// Cat Feel (2026-12-22): travel can now be steered round, so nothing needs the cat to plant, stand and turn first.
		const bool bEligible = bEnableMovingPivot && !CatFeel::IsOn()
			&& PivotCooldownTimer <= 0.0f
			&& !bPivotRollout
			&& !bIsGrabbing
			&& MovementStage == ECatMovementStage::OnGround
			&& JumpPhase == ECatJumpPhase::None
			&& Speed >= RequiredSpeed
			&& bInputFresh;
		if (!bEligible || SteerAngle < PivotAngleThreshold)
		{
			PivotSustainTimer   = 0.0f;
			PivotSweepAccumDeg  = 0.0f;
			return;
		}

		// Sustain filter: a corrective flick crosses the threshold for a frame or two;
		// a deliberate hard steer holds it.
		PivotSustainTimer += DeltaTime;
		if (PivotSustainTimer < PivotSustainTime)
		{
			return;
		}

		// Two-tier fire: a hard reversal (flip tier) is unambiguous; the lower sweep
		// tier also demands the input DIRECTION rotated during the window, so ordinary
		// direction taps — which cross the same angle band with a constant input —
		// keep waiting here until their angle decays and the window resets.
		if (SteerAngle < PivotFlipAngle && PivotSweepAccumDeg < PivotSweepMinDeg)
		{
			return;
		}

		EnterPivot();
	}

	// ── Run the plant-and-turn ────────────────────────────────────────
	if (bIsPivoting)
	{
		// Abort: anything that invalidates a grounded plant, or input released.
		if (!bEnableMovingPivot || bIsGrabbing || !bInputFresh
			|| MovementStage != ECatMovementStage::OnGround
			|| JumpPhase != ECatJumpPhase::None)
		{
			ExitPivot();
			return;
		}

		// Gameplay exit into a run (shared by the angle-reached exit and the sweep-stall
		// release below). Pivot → sprint burst hand-off (2026-09-13): the M5 pivot clips
		// END on the gathered coil on the assumption that "the launch read comes free from
		// the start-burst accel-lean rail" — but the weighty-start trigger is EDGE-only
		// (fresh-input edge / sprint-press edge), rejects while bIsPivoting, and wants
		// Speed <= StartCoilMaxSpeed at the edge, so with both keys already held at exit
		// no burst ever fired: every pivot crawled out of 0 at plain accel (and a sprint
		// pressed during the plant was eaten). The abort paths (release / airborne / grab)
		// fail these checks by construction. The pivot's ending pose IS the coil, so go
		// straight to the burst (physics only, no start-step clip); EnterStartBurst does
		// the predicted + server-mirrored accel boost and EndStartBurst's cooldown.
		auto FinishPivotIntoRun = [this, bInputFresh](const TCHAR* Why)
		{
			ExitPivot();
			if (bEnableWeightyStarts && bIsSprinting && bInputFresh && !bIsGrabbing
				&& !bIsStartCoiling && !bIsStartBursting
				&& MovementStage == ECatMovementStage::OnGround
				&& JumpPhase == ECatJumpPhase::None)
			{
				InputRampTimer    = 0.0f;               // the burst is its own envelope (M4 rule)
				StartCoilLocation = GetActorLocation(); // for the per-launch spec log line
				EnterStartBurst();
				UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot -> Start burst hand-off (%s) — Speed %.0f"), *GetName(), Why, Speed);
			}
		};

		const float DesiredYaw = PivotLiveInputDir.Rotation().Yaw;
		const float CurrentYaw = GetActorRotation().Yaw;

		// ── Sweep-stall release → ROLLING EXIT (see the Pivot knobs in the header). A
		// mouse flick is over before the sustain filter finishes, so a camera-driven pivot
		// typically enters with the camera already still and would otherwise plant to 0
		// and hold 120–150° of turn at 120°/s (measured 2026-09-13: every release fired at
		// ~15% of the clip). The stall timer borrows PivotSustainTimer, idle during a pivot
		// (EnterPivot and ExitPivot both zero it).
		{
			constexpr float ForwardDominantCos = 0.5f;    // within 60° of camera-forward = a W-family hold

			const float InputYawDelta = FMath::Abs(FRotator::NormalizeAxis(DesiredYaw - PivotPrevInputYaw));
			PivotPrevInputYaw = DesiredYaw;
			const bool bInputStill = (DeltaTime > KINDA_SMALL_NUMBER) && (InputYawDelta / DeltaTime) < PivotSweepStallRate;
			PivotSustainTimer = bInputStill ? PivotSustainTimer + DeltaTime : 0.0f;

			bool bForwardDominant = false;
			if (Controller)
			{
				const FVector CamFwd = FRotationMatrix(FRotator(0.0f, Controller->GetControlRotation().Yaw, 0.0f)).GetUnitAxis(EAxis::X);
				bForwardDominant = FVector::DotProduct(PivotLiveInputDir, CamFwd) >= ForwardDominantCos;
			}

			if (bForwardDominant && PivotSustainTimer >= PivotSweepStallTime)
			{
				// 2026-11-29 (feel audit, hard 180): a release at a STANDSTILL with a big angle
				// left hands to the on-the-spot turn instead of the rollout. The rollout runs
				// the cat out along its nose — fine while it still carries speed, but from 0
				// with ~140 deg to go it launched the cat nearly backwards before it had turned
				// (8 of 8 releases in the 2026-11-29 round: Speed 0, 123-151 deg left). The turn
				// reuses the turn-then-go: Move() keeps holding the input back, UpdateTurnInPlace
				// (later this tick) turns the body with the BS1_Cat_Turn footwork, and its
				// hand-over re-arms the start edge — so a held Shift bursts as the cat sets off
				// facing the right way, not while it still faces away.
				const float RemainingSigned = FRotator::NormalizeAxis(DesiredYaw - CurrentYaw);
				if (bEnableTurnThenGo && !bTurnInPlaceFollowsCamera && !bIsGrabbing
					&& Speed <= TurnThenGoMaxSpeed
					&& FMath::Abs(RemainingSigned) >= TurnThenGoAngle
					&& MovementStage == ECatMovementStage::OnGround
					&& JumpPhase == ECatJumpPhase::None)
				{
					UE_LOG(LogCatVentures, Log,
						TEXT("[TurnGo] %s ENGAGE (pivot release) | input %.0f deg off the facing, pivot progress %.2f, Speed %.0f"),
						*GetName(), RemainingSigned, PivotProgress, Speed);
					ExitPivot(/*bSnapProgress=*/false);   // freeze the clip; the Turn state blends over to the footwork
					bIsTurnThenGo        = true;
					TurnThenGoElapsed    = 0.0f;
					TurnThenGoStartAngle = RemainingSigned;
					return;
				}

				UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot RELEASE -> rollout — remaining %.0f deg, progress %.2f, Speed %.0f"),
					*GetName(), FMath::Abs(FRotator::NormalizeAxis(DesiredYaw - CurrentYaw)), PivotProgress, Speed);
				ExitPivot(/*bSnapProgress=*/false);   // freeze the clip where it is — blend out from the real pose
				bPivotRollout = true;
				FinishPivotIntoRun(TEXT("release"));  // sprint burst hand-off if Shift is held (accelerates along the facing via Move)
				return;
			}
		}

		if (FMath::Abs(FRotator::NormalizeAxis(DesiredYaw - CurrentYaw)) <= PivotExitAngle)
		{
			FinishPivotIntoRun(TEXT("angle"));
			return;
		}

		// Same capped-rate shortest-path rotation as turn-in-place; the input direction
		// is live, so a still-sweeping camera keeps the pivot chasing it.
		const float NewYaw       = FMath::FixedTurn(CurrentYaw, DesiredYaw, PivotTurnSpeedDegPerSec * DeltaTime);
		const float AppliedDelta = FRotator::NormalizeAxis(NewYaw - CurrentYaw);
		SetActorRotation(FRotator(0.0f, NewYaw, 0.0f));

		// Feeds TurnRateAnim, which during a pivot now drives only the BS1 fallback's
		// residual weight through the ~0.1 s crossfade — the L/R side comes from the
		// latched bPivotLeft (BB-08). The old PivotFootworkCap scale was deleted with it
		// (BB-09): it shaped a magnitude nothing read.
		const float AppliedRate = (DeltaTime > KINDA_SMALL_NUMBER) ? AppliedDelta / DeltaTime : 0.0f;
		PivotTurnRateTarget = FMath::Clamp(AppliedRate / PivotTurnSpeedDegPerSec, -1.0f, 1.0f);

		// Clip scrub: accumulated APPLIED rotation over a drift-growing denominator.
		// The remaining-vs-live-target form stalled during camera sweeps (2026-07-22
		// PawPrint round: the target drifts as fast as the body chases it → progress
		// froze at ~0.2 holding a mid-swing paw in the air, then played the back 80%
		// at ~3× when the camera stopped). The numerator grows at the real turn rate,
		// so the scrub cannot stall; a drifting target grows the denominator instead,
		// pacing the footwork over the whole sweep. Exit lands at exactly 1: when
		// RemainingDeg == PivotExitAngle the denominator equals the numerator.
		// Monotonic clamp kept — a target drifting faster than the turn rate briefly
		// grows the denominator faster than the numerator.
		PivotAccumDeg += FMath::Abs(AppliedDelta);
		const float RemainingDeg = FMath::Abs(FRotator::NormalizeAxis(DesiredYaw - NewYaw));
		const float ReachableDeg = FMath::Max3(PivotInitialAngleDeg - PivotExitAngle,
		                                       PivotAccumDeg + RemainingDeg - PivotExitAngle, 1.0f);
		PivotProgress = FMath::Max(PivotProgress,
			FMath::Clamp(PivotAccumDeg / ReachableDeg, 0.0f, 1.0f));
		if (!HasAuthority() && FMath::Abs(PivotProgress - LastSentPivotProgress) >= 0.05f)
		{
			LastSentPivotProgress = PivotProgress;
			Server_SetPivotProgress(PivotProgress);
		}

		SpeedType = ECatMoveType::Turn;   // footwork state; also gates turn-in-place + lean off
	}

}

void ACatBase::EnterPivot()
{
	bIsPivoting        = true;
	bGoPivot           = true;
	bPivotRollout      = false;
	PivotSustainTimer  = 0.0f;
	PivotSweepAccumDeg = 0.0f;

	// Latch the scrub denominator; floor at 1° so a threshold-grazing entry can't divide by ~0.
	const float SignedEntryAngle = FRotator::NormalizeAxis(
		PivotLiveInputDir.Rotation().Yaw - GetActorRotation().Yaw);
	PivotInitialAngleDeg = FMath::Max(FMath::Abs(SignedEntryAngle), 1.0f);
	PivotAngleDeg         = PivotInitialAngleDeg;
	// Latch the SIDE too (BB-08). Taken from the same signed entry angle the magnitude
	// comes from, so side and clip variant can never disagree about the same pivot.
	bPivotLeft            = SignedEntryAngle < 0.0f;
	PivotAccumDeg         = 0.0f;
	PivotProgress         = 0.0f;
	LastSentPivotProgress = 0.0f;
	if (!HasAuthority())
	{
		Server_SetPivotProgress(0.0f);
	}

	// Predicted braking boost; the server mirrors it so move replay agrees.
	ApplyPivotBraking(true);
	if (!HasAuthority())
	{
		Server_SetPivotBraking(true, PivotAngleDeg, bPivotLeft);
	}

	// Plant dip: additive kick into the landing-cushion spring (composes with a
	// same-moment landing kick instead of clobbering it), scaled by entry speed
	// over the trot→sprint band so a sprint plant hits harder than a trot plant.
	if (bEnableLandCushion)
	{
		const float PlantScale = FMath::GetMappedRangeValueClamped(
			FVector2D(PivotMinSpeed, SprintMaxWalkSpeed), FVector2D(0.5f, 1.0f), Speed);
		MeshCushionVelocity -= PivotPlantDip * PlantScale * LandCushionFrequency * UE_EULERS_NUMBER;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot ENTER — Speed %.0f"), *GetName(), Speed);
}

void ACatBase::ExitPivot(bool bSnapProgress)
{
	if (!bIsPivoting)
	{
		return;
	}

	bIsPivoting        = false;
	bGoPivot           = false;
	PivotCooldownTimer = PivotCooldown;
	PivotSustainTimer  = 0.0f;   // borrowed as the sweep-stall timer while pivoting

	// Snap the scrub to the end pose for the blend-out (angle-reached exit). The rolling
	// exit passes false and leaves the scrub where it is — a snap from ~15% to the coil
	// frame was the visible pop on release.
	if (bSnapProgress)
	{
		PivotProgress = 1.0f;
		if (!HasAuthority())
		{
			Server_SetPivotProgress(1.0f);
		}
	}

	ApplyPivotBraking(false);
	if (!HasAuthority())
	{
		Server_SetPivotBraking(false, 0.0f, false);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Pivot EXIT — Speed %.0f"), *GetName(), Speed);
}

void ACatBase::ApplyPivotBraking(bool bApply)
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->BrakingDecelerationWalking = bApply ? PivotBrakingDeceleration : MovementBrakingDeceleration;
	}
}

void ACatBase::Server_SetPivotBraking_Implementation(bool bApply, float EntryAngleDeg, bool bLeft)
{
	ApplyPivotBraking(bApply);
	bGoPivot = bApply;   // server copy → replicates on to simulated proxies (COND_SkipOwner)
	if (bApply)
	{
		PivotAngleDeg = EntryAngleDeg;   // proxies select the same 90°/180° clip variant
		bPivotLeft    = bLeft;           // …and the same side (BB-08)
		// Reset rides THIS reliable edge, not the Unreliable progress stream, which
		// can be dropped or arrive out of order — a proxy would then render the
		// previous pivot's end-of-clip pose for the first frames. Same shape the
		// mantle already uses (SetMantleAnimState sets flag and progress together).
		PivotProgress = 0.0f;
	}
}

void ACatBase::Server_SetPivotProgress_Implementation(float NewProgress)
{
	PivotProgress = NewProgress;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Weighty Stop (M2 part 2b, weighty-movement pass) ──────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// Releasing input at speed swaps the CMC's braking model for the duration of the
// stop. Default braking is friction-dominated (GroundFriction 5 × factor 2 → a
// ~60 ms exponential decay constant): a sprint halts in ~52 cm and a trot in
// ~29 cm — quick, light, and barely gait-differentiated, because exponential
// decay compresses entry-speed differences. A CONSTANT deceleration instead makes
// stop distance v²/2a, so the sprint run-out naturally carries ~3× the trot's
// from one knob. The cat keeps striding down through the gait blendspace as
// speed bleeds (a natural run-out stop — no skid clip exists yet; that's the M5
// batch), the accel-lean spring braces the body, and at the plant the
// landing-cushion spring takes a kick while the camera stop-settle fires on its
// own. Local owner drives everything; only the braking swap touches the server.

void ACatBase::UpdateWeightyStop()
{
	const float DeltaTime = DeltaTimeCached;
	StopReaccelTimer = FMath::Max(StopReaccelTimer - DeltaTime, 0.0f);

	const bool bGrounded = MovementStage == ECatMovementStage::OnGround
		&& JumpPhase == ECatJumpPhase::None;

	if (!bIsStopping)
	{
		// Entry: the had-input → released edge while grounded at gait speed. The pivot
		// gate matters because its input suppression zeroes acceleration, which would
		// otherwise read as a release right as the pivot plants.
		const bool bReleasedAtSpeed = bEnableWeightyStops
			&& !bIsPivoting
			&& !bIsGrabbing
			&& bGrounded
			&& bHadMovementInputLastFrame
			&& !bHasMovementInput
			&& Speed >= StopMinSpeed;
		if (bReleasedAtSpeed)
		{
			EnterStop();
		}
	}
	else
	{
		StopElapsed += DeltaTime;

		// Skid-clip scrub: fraction of the reachable speed collapse (linear in time under
		// the constant-decel run-out). Monotonic — downhill wiggle must not run it backward.
		if (bGoSkid && StopEntrySpeed > KINDA_SMALL_NUMBER)
		{
			const float Raw = (1.0f - Speed / StopEntrySpeed) / SkidReachableFrac;
			SkidProgress = FMath::Max(SkidProgress, FMath::Clamp(Raw, 0.0f, 1.0f));
			if (!HasAuthority() && FMath::Abs(SkidProgress - LastSentSkidProgress) >= 0.05f)
			{
				LastSentSkidProgress = SkidProgress;
				Server_SetSkidProgress(SkidProgress);
			}
		}

		// Failsafe: a steep-downhill run-out can outlast any sensible stop.
		constexpr float StopMaxDuration = 1.2f;

		if (!bEnableWeightyStops || bIsPivoting || bIsGrabbing || !bGrounded
			|| bHasMovementInput || StopElapsed > StopMaxDuration)
		{
			ExitStop(false);   // interrupted — no plant, no ramp
		}
		else if (Speed <= StopPlantSpeed)
		{
			ExitStop(true);    // run-out complete — plant
		}
	}

	bHadMovementInputLastFrame = bHasMovementInput;
}

void ACatBase::EnterStop()
{
	bIsStopping       = true;
	StopEntrySpeed    = Speed;
	StopStartLocation = GetActorLocation();
	StopElapsed       = 0.0f;

	// Sprint-band stops drive the Skid state; trot-band stops keep the plain gait run-out.
	bGoSkid = StopEntrySpeed >= SkidMinEntrySpeed;
	SkidProgress         = 0.0f;
	LastSentSkidProgress = 0.0f;
	SkidReachableFrac    = FMath::Max(1.0f - StopPlantSpeed / FMath::Max(StopEntrySpeed, 1.0f), 0.1f);
	if (bGoSkid && !HasAuthority())
	{
		Server_SetSkidProgress(0.0f);
	}

	// Predicted braking swap; the server mirrors it so move replay coasts the same.
	ApplyStopBraking(true);
	if (!HasAuthority())
	{
		Server_SetStopBraking(true, bGoSkid);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Stop ENTER — Speed %.0f%s"), *GetName(), StopEntrySpeed,
		bGoSkid ? TEXT(" (skid)") : TEXT(""));
}

void ACatBase::ExitStop(bool bPlanted)
{
	if (!bIsStopping)
	{
		return;
	}
	bIsStopping = false;

	// Plant = clip completed, snap the scrub for the settle; abort = freeze where it was
	// so the blend-out leaves from the pose the skid actually reached.
	if (bGoSkid && bPlanted)
	{
		SkidProgress = 1.0f;
		if (!HasAuthority())
		{
			Server_SetSkidProgress(1.0f);
		}
	}
	bGoSkid = false;

	ApplyStopBraking(false);
	if (!HasAuthority())
	{
		Server_SetStopBraking(false, false);
	}

	if (bPlanted)
	{
		// Entry-speed scale over the stop→sprint band — a sprint plant hits harder
		// and guards re-acceleration longer than a bare-minimum trot plant.
		const float PlantScale = FMath::GetMappedRangeValueClamped(
			FVector2D(StopMinSpeed, SprintMaxWalkSpeed), FVector2D(0.4f, 1.0f), StopEntrySpeed);

		// Plant dip: additive kick into the landing-cushion spring (pivot pattern —
		// composes with a same-moment landing kick instead of clobbering it).
		if (bEnableLandCushion && StopPlantDip > 0.0f)
		{
			MeshCushionVelocity -= StopPlantDip * PlantScale * LandCushionFrequency * UE_EULERS_NUMBER;
		}

		StopReaccelDuration = FeelDelay(StopReaccelDelay) * PlantScale;
		StopReaccelTimer    = StopReaccelDuration;
	}

	// Per-stop spec line: entry speed + run-out distance/duration. These numbers are
	// the M5 skid-clip authoring spec — read them out of the log after a PIE session.
	const float RunOutDist = FVector::Dist2D(GetActorLocation(), StopStartLocation);
	UE_LOG(LogCatVentures, Log, TEXT("[%s] Stop %s — entry %.0f cm/s, run-out %.0f cm in %.2f s"),
		*GetName(), bPlanted ? TEXT("PLANT") : TEXT("ABORT"), StopEntrySpeed, RunOutDist, StopElapsed);
}

void ACatBase::ApplyStopBraking(bool bApply)
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->bUseSeparateBrakingFriction = bApply;
		CMC->BrakingFriction             = bApply ? StopBrakingFriction : MovementBrakingFriction;
		// The restore re-asserts whichever braking should be live: the pivot boost if a
		// pivot owns the CMC (defensive — the stop exits on the input frame, a pivot
		// arms ≥ PivotSustainTime later, so overlap shouldn't occur), else gait braking.
		CMC->BrakingDecelerationWalking  = bApply ? StopBrakingDeceleration
		                                 : (bIsPivoting ? PivotBrakingDeceleration : MovementBrakingDeceleration);
	}
}

void ACatBase::Server_SetStopBraking_Implementation(bool bApply, bool bSkid)
{
	ApplyStopBraking(bApply);
	bGoSkid = bApply && bSkid;   // server copy → replicates on to simulated proxies (COND_SkipOwner)
	if (bGoSkid)
	{
		SkidProgress = 0.0f;   // reset on the reliable edge — see Server_SetPivotBraking
	}
}

void ACatBase::Server_SetSkidProgress_Implementation(float NewProgress)
{
	SkidProgress = NewProgress;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Weighty Start (M2 part 2c, weighty-movement pass) ─────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// The launch-step into a sprint. A fresh sprint start from near-standstill
// coils for StartCoilTime (Move() suppresses input — the standstill-jump
// anticipation doctrine; trot starts stay instant for platforming), then
// bursts: MaxAcceleration × StartBurstAccelMultiplier until the speed punches
// through StartBurstEndSpeed, after which normal acceleration earns the sprint
// top end. Pose comes free: the coil kicks a modest cushion load dip, and the
// burst rails the accel-lean spring forward (the lunge) exactly like the stop
// rides its release overshoot. Triggers are EDGE-based — a fresh-input edge
// while sprinting, or a sprint-engage edge while input is fresh — never level:
// sprinting into a wall collapses Speed under the coil gate with input held,
// and a level trigger would coil against the wall.

void ACatBase::UpdateWeightyStart()
{
	const float DeltaTime = DeltaTimeCached;
	StartCooldownTimer = FMath::Max(StartCooldownTimer - DeltaTime, 0.0f);
	InputRampTimer     = FMath::Max(InputRampTimer - DeltaTime, 0.0f);

	const bool bInputFresh = PivotInputStaleTime < 0.15f;
	const bool bGrounded   = MovementStage == ECatMovementStage::OnGround
		&& JumpPhase == ECatJumpPhase::None;

	// Trigger edges, evaluated every frame so the last-frame trackers stay current.
	// A turn-then-go that just handed over counts as a fresh press: the key has been down
	// for the whole turn, but THIS is the moment the cat starts moving.
	const bool bFreshInputEdge  = (bInputFresh && !bInputWasFreshLastFrame)
		|| (bTurnThenGoReleaseEdge && bInputFresh);
	bTurnThenGoReleaseEdge = false;
	const bool bSprintOnEdge    = bIsSprinting && !bWasSprintingLastFrame;
	bInputWasFreshLastFrame = bInputFresh;
	bWasSprintingLastFrame  = bIsSprinting;

	// Cat Feel (2026-12-22): the coil and its rearing launch belong to a cat at rest. One that has only just reversed
	// was running a moment ago: rearing up there read as a pop. It goes straight into its stride.
	FeelSinceRunning = (Speed > 150.0f) ? 0.0f : FeelSinceRunning + DeltaTime;
	const bool bFeelStillMoving = CatFeel::IsOn() && FeelSinceRunning < FeelNoCoilAfterRun;

	if (!bIsStartCoiling && !bIsStartBursting)
	{
		const bool bEligible = bEnableWeightyStarts
			&& StartCooldownTimer <= 0.0f
			&& !bIsPivoting && !bIsStopping && !bIsGrabbing
			&& !bFeelStillMoving
			&& !bIsTurnThenGo                   // the on-the-spot turn comes first; its hand-over re-arms this edge
			&& bGrounded
			&& Speed <= StartCoilMaxSpeed
			&& JumpAnticipationTimer <= 0.0f;   // a jump coil owns the moment

		if (bEligible
			&& ((bFreshInputEdge && bIsSprinting) || (bSprintOnEdge && bInputFresh)))
		{
			// M4 ramp would fight the burst envelope — clear it on the coil path.
			InputRampTimer = 0.0f;
			EnterStartCoil();
		}
		else if (bFreshInputEdge && StartInputRampTime > 0.0f && !CatFeel::IsOn())   // Cat Feel arms it with the press, in Move()
		{
			// M4 input shaping: plain fresh start from idle — ease the input in.
			InputRampTimer = StartInputRampTime;
		}
		return;
	}

	// ── Coil hold ─────────────────────────────────────────────────────
	if (bIsStartCoiling)
	{
		// Abort: released, airborne, grabbed, or a pivot somehow took over. A jump
		// press also lands here (JumpAnticipationTimer arms) — the jump coil wins.
		if (!bInputFresh || !bGrounded || bIsGrabbing || bIsPivoting
			|| JumpAnticipationTimer > 0.0f)
		{
			bIsStartCoiling    = false;
			StartCooldownTimer = 0.4f;
			SetStartStepActive(false, /*bSnapProgress=*/false);   // freeze — blend out from the actual pose
			UE_LOG(LogCatVentures, Log, TEXT("[%s] Start coil ABORT"), *GetName());
			return;
		}

		// Clip scrub, coil phase: timer fraction over the clip's authored coil portion.
		StartProgress = FMath::Max(StartProgress,
			StartClipCoilFrac * (1.0f - StartCoilTimer / FMath::Max(FeelDelay(StartCoilTime), KINDA_SMALL_NUMBER)));
		StreamStartProgress();

		StartCoilTimer -= DeltaTime;
		if (StartCoilTimer <= 0.0f)
		{
			bIsStartCoiling = false;
			EnterStartBurst();
		}
		return;
	}

	// ── Burst ─────────────────────────────────────────────────────────
	if (bIsStartBursting)
	{
		StartBurstElapsed += DeltaTime;
		constexpr float BurstMaxDuration = 0.6f;   // failsafe (uphill, bumped, etc.)

		// Clip scrub, burst phase: the launch pose tracks the physical acceleration.
		StartProgress = FMath::Max(StartProgress, StartClipCoilFrac + (1.0f - StartClipCoilFrac)
			* FMath::Clamp(Speed / FMath::Max(StartBurstEndSpeed, 1.0f), 0.0f, 1.0f));
		StreamStartProgress();

		if (!bInputFresh || !bGrounded || bIsGrabbing || bIsPivoting
			|| Speed >= StartBurstEndSpeed || StartBurstElapsed > BurstMaxDuration)
		{
			EndStartBurst();
		}
	}
}

void ACatBase::SetStartStepActive(bool bActive, bool bSnapProgress)
{
	bGoStartStep = bActive;
	if (bSnapProgress)
	{
		StartProgress = 1.0f;
		if (!HasAuthority())
		{
			Server_SetStartProgress(1.0f);
		}
	}
	if (!HasAuthority())
	{
		Server_SetStartStep(bActive);
	}
}

void ACatBase::StreamStartProgress()
{
	if (!HasAuthority() && FMath::Abs(StartProgress - LastSentStartProgress) >= 0.05f)
	{
		LastSentStartProgress = StartProgress;
		Server_SetStartProgress(StartProgress);
	}
}

void ACatBase::EnterStartCoil()
{
	StartCoilLocation = GetActorLocation();

	// Clip scrub arm (the skid pattern) — before the burst-only early-out so the clip
	// plays either way (burst-only starts scrub from the clip's burst portion).
	StartProgress          = 0.0f;
	LastSentStartProgress  = 0.0f;
	SetStartStepActive(true, /*bSnapProgress=*/false);

	// StartCoilTime 0 = burst-only mode: skip the hold entirely.
	if (StartCoilTime <= 0.0f)
	{
		EnterStartBurst();
		return;
	}

	bIsStartCoiling = true;
	StartCoilTimer  = FeelDelay(StartCoilTime);

	// The authored §B2 crouch replaces the springy coil dip — both at once would
	// double-dip the load.
	if (bEnableLandCushion && StartCoilDip > 0.0f && StartCrouchScale <= 0.0f)
	{
		MeshCushionVelocity -= StartCoilDip * LandCushionFrequency * UE_EULERS_NUMBER;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Start coil ENTER — Speed %.0f"), *GetName(), Speed);
}

void ACatBase::EnterStartBurst()
{
	bIsStartBursting  = true;
	StartBurstElapsed = 0.0f;

	// Predicted acceleration boost; the server mirrors it so move replay agrees.
	ApplyStartBurstAccel(true);
	if (!HasAuthority())
	{
		Server_SetStartBurstAccel(true);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Start burst ENTER"), *GetName());
}

void ACatBase::EndStartBurst()
{
	if (!bIsStartBursting)
	{
		return;
	}
	bIsStartBursting   = false;
	StartCooldownTimer = 0.4f;

	// Reached the burst end speed = launch complete → snap the scrub for the blend-out;
	// any abort freezes it instead (blend out from the pose the launch actually reached).
	SetStartStepActive(false, /*bSnapProgress=*/Speed >= StartBurstEndSpeed);

	ApplyStartBurstAccel(false);
	if (!HasAuthority())
	{
		Server_SetStartBurstAccel(false);
	}

	// Per-start spec line: coil→burst-end distance/duration — the M5 start-clip
	// authoring spec, read out of the log after a PIE session.
	const float LaunchDist = FVector::Dist2D(GetActorLocation(), StartCoilLocation);
	UE_LOG(LogCatVentures, Log, TEXT("[%s] Start burst END — Speed %.0f, launch %.0f cm in %.2f s"),
		*GetName(), Speed, LaunchDist, StartBurstElapsed);
}

void ACatBase::Server_SetStartStep_Implementation(bool bActive)
{
	bGoStartStep = bActive;   // server copy → replicates on to simulated proxies (COND_SkipOwner)
	if (bActive)
	{
		// EnterStartCoil never even attempted this reset: it zeroes StartProgress
		// locally, and StreamStartProgress won't fire until the delta reaches 0.05
		// (~25 ms into a 0.12 s coil), so proxies held the previous launch's end
		// pose for a fifth of the coil. See Server_SetPivotBraking.
		StartProgress = 0.0f;
	}
}

void ACatBase::Server_StartMantle_Implementation(FVector_NetQuantize InStart, FVector_NetQuantize InTarget,
	float OwnerYaw)
{
	// StartMantle lerps the server's authoritative capsule between these two points
	// with SetActorLocation. Unvalidated, that is a client-driven teleport anywhere
	// on the map — and this RPC is the template four more verbs are built on.
	if (Traversal && Traversal->ValidateMantleRequest(InStart, InTarget))
	{
		Traversal->StartMantle(InStart, InTarget, OwnerYaw);
	}
}

void ACatBase::Server_WallBounce_Implementation(FVector_NetQuantizeNormal WallNormal, bool bKickRight)
{
	if (Traversal)
	{
		Traversal->DoWallBounce(WallNormal, bKickRight);
	}
}

void ACatBase::Server_WallTransfer_Implementation(FVector_NetQuantize InStart, FVector_NetQuantize InTarget,
	FVector_NetQuantizeNormal InTargetNormal, bool bKickRight, float OwnerYaw)
{
	// Same unvalidated-teleport hole as the mantle. Wall transfer shipped 2026-08-02,
	// after the review that filed the mantle one — the pattern multiplying is exactly
	// what that finding predicted, so both are validated through the same helper.
	if (Traversal && Traversal->ValidateWallTransferRequest(InStart, InTarget))
	{
		Traversal->StartWallTransfer(InStart, InTarget, InTargetNormal, bKickRight, OwnerYaw);
	}
}

void ACatBase::Server_SetWallAttach_Implementation(bool bActive, FVector_NetQuantizeNormal WallNormal,
                                                   float RiseSpeed, float RiseTime,
                                                   float RunSpeed, float RunTime, float RunSign)
{
	if (!Traversal)
	{
		return;
	}
	if (bActive)
	{
		Traversal->StartWallAttach(WallNormal, RiseSpeed, RiseTime, RunSpeed, RunTime, RunSign);
	}
	else
	{
		Traversal->EndWallAttach(EWallAttachEnd::Remote);
	}
}

void ACatBase::SetWallAttachAnimState(bool bActive)
{
	bGoWallAttach = bActive;
}

void ACatBase::FinishWallKickYawHold(bool bSnapToLaunchYaw)
{
	if (!bWallKickHoldingYaw)
	{
		return;
	}
	bWallKickHoldingYaw = false;
	if (bSnapToLaunchYaw)
	{
		SetActorRotation(FRotator(0.0f, WallKickFaceYaw, 0.0f));
		// The hug slide is an actor-frame mesh offset — the frame just rotated, so any
		// residual would flip to the far side. By this point it has decayed to a few uu
		// at most (the kick released it ≥0.2 s ago); zeroing the remainder is invisible.
		WallHugForward = 0.0f;
	}
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		// Grab-drag owns orient-to-movement while a grab is held — don't fight it.
		if (!bIsGrabbing)
		{
			CMC->bOrientRotationToMovement = true;
		}
	}
}

void ACatBase::SetMantleAnimState(bool bActive, float Progress)
{
	bGoMantle      = bActive;
	MantleProgress = Progress;
}

void ACatBase::BeginMantleAnimHold()
{
	bGoMantle           = true;
	MantleProgress      = 1.0f;
	MantleAnimHoldTimer = 0.5f;
}

void ACatBase::Server_SetStartProgress_Implementation(float NewProgress)
{
	StartProgress = NewProgress;
}

void ACatBase::ApplyStartBurstAccel(bool bApply)
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->MaxAcceleration = bApply
			? MovementAcceleration * StartBurstAccelMultiplier
			: MovementAcceleration;
	}
}

void ACatBase::Server_SetStartBurstAccel_Implementation(bool bApply)
{
	ApplyStartBurstAccel(bApply);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Turn-In-Place (root-motion montages) ──────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// Procedural turn-in-place (Fab-kit model): when the camera turns away from a
// stationary cat, rotate the BODY toward the camera at a capped rate and drive the
// in-place BS1_Cat_Turn footwork via TurnRateAnim. Rotation is by shortest signed
// angle — so there is no ±180 wrap and no multi-second catch-up; the cat tracks the
// camera continuously. Owner-only; proxies get bGoTurn + TurnRateAnim (replicated)
// plus the replicated body rotation, and enter the Turn state via the else-branch
// of UpdateAnimationStates.
//
// 2026-11-28 (feel audit): the paragraph above is now the OPT-IN mode
// (bTurnInPlaceFollowsCamera). The default is FREE ORBIT: the camera circles a standing
// cat without turning it, and this same machinery (rotation, footwork, RPCs) runs only
// for a TURN-THEN-GO — a standing start pushed well away from the facing turns on the
// spot toward the INPUT direction, with Move() holding the input back until it is round.

void ACatBase::UpdateTurnInPlace()
{
	if (!IsLocallyControlled()) return;

	const float DeltaTime  = DeltaTimeCached;
	const float CurrentYaw = GetActorRotation().Yaw;

	// FREE ORBIT (default since 2026-11-28) or the June follow-the-camera mode — see the
	// "Turn In Place" knobs in the header. In free orbit the camera circles a standing
	// cat without turning it; the body turns only for a turn-then-go, toward the INPUT.
	const bool bFollowCamera = bTurnInPlaceFollowsCamera;

	// ── Turn-then-go: release bookkeeping ──────────────────────────────
	// Move() ENGAGES the flag (ShouldTurnBeforeMoving); every RELEASE happens here,
	// because this runs each tick whether or not an input event fired — Move() is not
	// called at all once the keys are up, and returns early under a stagger / pivot /
	// coil / traversal takeover.
	const bool  bInputFresh  = PivotInputStaleTime < 0.15f;
	const float InputYaw     = PivotLiveInputDir.Rotation().Yaw;
	const float DeltaToInput = FRotator::NormalizeAxis(InputYaw - CurrentYaw);

	// Cat Feel (2026-12-22): a tap from standing means "face that way", whatever the angle and the frame rate. A tap
	// that got as far as a step before the key came up finishes its turn on the spot.
	// Only a press made on the ground by a cat free to act is such a tap: one swallowed by a stagger, a climb or a jump is
	// spent, and must not turn the cat once it has recovered or landed.
	if (!IsFreeOnFoot())
	{
		FeelHeldTime = 10.0f;   // a key still down stays spent until it comes up
		FeelTapLeft = 0.0f;
	}
	else if (CatFeel::IsOn() && PivotInputStaleTime < 1.5f * DeltaTime)
	{
		FeelHeldTime += DeltaTime;
		FeelTapLeft = 0.0f;
	}
	else
	{
		if (FeelHeldTime > 0.0f && FeelHeldTime < 0.25f)
		{
			FeelTapLeft = 0.35f;
		}
		FeelHeldTime = 0.0f;
		FeelTapLeft = FMath::Max(FeelTapLeft - DeltaTime, 0.0f);
	}
	if (FeelTapLeft > 0.0f && CatFeel::IsOn() && !bIsTurnThenGo && !bFollowCamera && bEnableTurnThenGo
		&& SpeedType == ECatMoveType::Idle && Speed < TurnThenGoMaxSpeed && FMath::Abs(DeltaToInput) > 3.0f
		&& MovementStage == ECatMovementStage::OnGround && JumpPhase == ECatJumpPhase::None && JumpAnticipationTimer <= 0.0f
		&& !bIsGrabbing && !bIsPivoting && !bIsStartCoiling
		&& !(ImpactResponse && ImpactResponse->IsStaggerSuppressing())
		&& !(Traversal && (Traversal->IsMantling() || Traversal->IsWallAttached() || Traversal->IsWallTransferring())))
	{
		FeelTapLeft = 0.0f;
		bIsTurnThenGo = true;
		TurnThenGoElapsed = 0.0f;
		TurnThenGoStartAngle = DeltaToInput;
	}

	if (bIsTurnThenGo)
	{
		TurnThenGoElapsed += DeltaTime;
		// Failsafe: never hold the input hostage (a moving platform or a slope slide can
		// keep the body from ever turning). Longest honest turn at this speed, plus a second.
		const float MaxDuration = 180.0f / FMath::Max(TurnGoRate(), 1.0f) + 1.0f;

		const TCHAR* Reason = nullptr;
		bool bHandOver = false;   // true = the cat goes on to move (re-arms the start edge)
		if (bFollowCamera || !bEnableTurnThenGo)
		{
			Reason = TEXT("switched off");
		}
		else if (!bInputFresh && (!CatFeel::IsOn() || FMath::Abs(DeltaToInput) <= 1.0f))
		{
			// Cat Feel (2026-12-22): a tap means "face that way". The cat finishes the turn it was asked for.
			Reason = TEXT("input released");
		}
		else if (FMath::Abs(DeltaToInput) <= TurnGoExit()
			&& (CatFeel::IsOn() ? PivotInputStaleTime < 1.5f * DeltaTime : bInputFresh))
		{
			Reason = TEXT("aligned");
			bHandOver = true;
		}
		else if (MovementStage != ECatMovementStage::OnGround
			|| JumpPhase != ECatJumpPhase::None || JumpAnticipationTimer > 0.0f)
		{
			Reason = TEXT("jump / left the ground");
		}
		else if (Speed > TurnThenGoMaxSpeed * 2.0f)
		{
			Reason = TEXT("pushed");
		}
		else if (bIsGrabbing || bIsPivoting || bIsStartCoiling)
		{
			Reason = TEXT("superseded");
		}
		else if (ImpactResponse && ImpactResponse->IsStaggerSuppressing())
		{
			Reason = TEXT("stagger");
		}
		else if (Traversal && (Traversal->IsMantling() || Traversal->IsWallAttached() || Traversal->IsWallTransferring()))
		{
			Reason = TEXT("traversal");
		}
		else if (TurnThenGoElapsed > MaxDuration)
		{
			Reason = TEXT("failsafe");
			bHandOver = true;
		}

		if (Reason)
		{
			bIsTurnThenGo          = false;
			bTurnThenGoReleaseEdge = bHandOver && bInputFresh;
			if (bTurnThenGoReleaseEdge && CatFeel::IsOn())
			{
				InputRampTimer = StartRamp();   // the walk starts now, so its ramp does
				bRampIsStart = true;
			}
			// Footwork read-out: what the paws were stepping for against what the body turned at.
			const float FootRate = FMath::Clamp(
				TurnGoRate() / FMath::Max(TurnFootworkAuthoredDegPerSec, 1.0f),
				0.25f, FMath::Max(TurnFootworkMaxPlayRate, 0.25f));
			UE_LOG(LogCatVentures, Log,
				TEXT("[TurnGo] %s RELEASE (%s) | started %.0f deg off, %.0f deg left, %.2f s | footwork x%.2f steps for %.0f of %.0f deg/s"),
				*GetName(), Reason, TurnThenGoStartAngle, DeltaToInput, TurnThenGoElapsed,
				FootRate, FootRate * TurnFootworkAuthoredDegPerSec, TurnGoRate());
		}
	}

	const float DesiredYaw    = bFollowCamera ? GetControlRotation().Yaw : InputYaw;
	const float DeltaToTarget = FRotator::NormalizeAxis(DesiredYaw - CurrentYaw);

	// Require the cat to have nearly stopped before engaging. Coming straight out of
	// movement there is a window where SpeedType==Idle but the body is still sliding;
	// if we forced SpeedType=Turn during it, the Locomotion SM (which has no direct
	// Move->Turn edge) would stay stuck in Move and rotate with no footwork. Gating on
	// near-zero speed lets Move->Idle finish first, so the following Idle->Turn shows
	// the BS1_Cat_Turn footwork — and it reads naturally as "settle, then turn".
	// (Free orbit uses the turn-then-go's own standing-start speed: the press that engaged
	// it was judged against that number in Move(), so the body must be allowed to turn at it.)
	const float TurnEngageMaxSpeed = bFollowCamera ? 10.0f : TurnThenGoMaxSpeed;   // cm/s
	const bool bCanTurn = (SpeedType == ECatMoveType::Idle)
		&& (MovementStage == ECatMovementStage::OnGround)
		&& (Speed < TurnEngageMaxSpeed)
		&& !bIsPivoting;   // pivot owns the body + footwork (its SpeedType=Turn also gates this)

	// Hysteresis: a deliberate offset (TurnInPlaceThreshold) engages the turn; it stays
	// engaged until the body is nearly aligned, so it neither quits short nor chatters at
	// the threshold. bIsTurningInPlace is the engaged flag.
	constexpr float DisengageAngle = 4.0f;
	if (!bCanTurn)
	{
		bIsTurningInPlace = false;
	}
	else if (!bFollowCamera)
	{
		// Free orbit: the body turns only for a turn-then-go. Its engage and exit angles
		// live on that flag (Move() sets it, the block above releases it) — the camera
		// alone never turns the standing cat.
		bIsTurningInPlace = bIsTurnThenGo;
	}
	else if (bIsTurningInPlace)
	{
		if (FMath::Abs(DeltaToTarget) <= DisengageAngle) bIsTurningInPlace = false;
	}
	else if (FMath::Abs(DeltaToTarget) >= TurnInPlaceThreshold)
	{
		bIsTurningInPlace = true;
	}

	float TargetTurnRate = 0.0f;
	if (bIsTurningInPlace)
	{
		// Rotate the capsule toward the camera by the shortest signed path, capped per
		// frame. FixedTurn clamps the final step to the remaining angle, so the rotation
		// eases out naturally as it lands on target — and it can never wrap the wrong way.
		const float TurnSpeedDegPerSec = bFollowCamera ? 150.0f : TurnGoRate();
		const float NewYaw       = FMath::FixedTurn(CurrentYaw, DesiredYaw, TurnSpeedDegPerSec * DeltaTime);
		const float AppliedDelta = FRotator::NormalizeAxis(NewYaw - CurrentYaw);
		SetActorRotation(FRotator(0.0f, NewYaw, 0.0f));

		// Footwork blend param for BS1_Cat_Turn: signed, normalized so a full-speed turn
		// reads as ±1 (the 90° step) and the ease-out near target settles toward 0 (idle).
		const float AppliedRate = (DeltaTime > KINDA_SMALL_NUMBER) ? AppliedDelta / DeltaTime : 0.0f;
		TargetTurnRate = FMath::Clamp(AppliedRate / TurnSpeedDegPerSec, -1.0f, 1.0f);

		SpeedType = ECatMoveType::Turn;   // drive the AnimBP Locomotion Turn state
	}
	else if (bIsPivoting)
	{
		// Moving pivot (runs earlier this frame): its footwork rides the same
		// TurnRateAnim interp and turn RPCs as turn-in-place.
		TargetTurnRate = PivotTurnRateTarget;
	}

	// Ease the blend param so the footwork fades in/out instead of popping. The pivot
	// uses a much faster attack: a plant is sudden and rotates hardest on its first
	// frames — the soft turn-in-place ramp left the footwork near the idle pose for
	// ~0.25 s while the body whipped (the "skating" in the 2026-07-18 sampler round:
	// TurnRateAnim 0.08 at pivot entry, ~0.9 only a quarter-second later).
	// The turn-then-go takes the same fast attack (2026-11-29): its body is at full rate
	// from the first frame, and at 10 the footwork was only ~half in after 0.06 s.
	const float TurnRateInterpSpeed = (bIsPivoting || bIsTurnThenGo) ? 30.0f : 10.0f;
	TurnRateAnim = FMath::FInterpTo(TurnRateAnim, TargetTurnRate, DeltaTime, TurnRateInterpSpeed);

	// Replicate the turn to other machines via the existing RPC infra: proxies enter the
	// Turn state from bGoTurn (else-branch) and read the replicated TurnRateAnim. On the
	// listen-server host (authority) these writes are already authoritative.
	// Turn-in-place body rotation does NOT replicate via the CMC: with orient-to-movement
	// the server DERIVES rotation from acceleration and never receives the client's
	// SetActorRotation — at zero acceleration (in-place) the server copy freezes (found in
	// the 2026-07-06 MP pass: the host saw the client cat's body never rotate). The yaw
	// therefore rides the turn RPCs explicitly; the server applies it and standard movement
	// replication carries it on to simulated proxies.
	const bool bTurnActive = bIsTurningInPlace || bIsPivoting;
	const float BodyYaw = GetActorRotation().Yaw;
	if (bGoTurn != bTurnActive)
	{
		bGoTurn = bTurnActive;
		LastSentBodyYaw = BodyYaw;
		if (!HasAuthority()) Server_SetTurnActive(bTurnActive, BodyYaw);
	}
	// Send on rate change OR yaw drift: a saturated full-speed turn holds TurnRateAnim
	// constant at ±1, so a rate-only throttle would starve the server of yaw mid-turn.
	if (FMath::Abs(TurnRateAnim - LastSentTurnRateAnim) > 0.05f
		|| (bTurnActive && FMath::Abs(FRotator::NormalizeAxis(BodyYaw - LastSentBodyYaw)) > 5.0f))
	{
		LastSentTurnRateAnim = TurnRateAnim;
		LastSentBodyYaw = BodyYaw;
		if (!HasAuthority()) Server_SetTurnRate(TurnRateAnim, BodyYaw);
	}
}

bool ACatBase::ShouldTurnBeforeMoving()
{
	// Already turning: keep holding the input back. UpdateTurnInPlace owns the release.
	if (bIsTurnThenGo)
	{
		return true;
	}

	if (bTurnInPlaceFollowsCamera || !bEnableTurnThenGo)
	{
		return false;
	}

	// A standing start only. Read the CMC directly: this runs from the input event,
	// BEFORE this frame's UpdateAnimationStates has refreshed Speed / MovementStage.
	const UCharacterMovementComponent* CMC = GetCharacterMovement();
	if (!CMC || !CMC->IsMovingOnGround())
	{
		return false;
	}
	if (JumpPhase != ECatJumpPhase::None || JumpAnticipationTimer > 0.0f)
	{
		return false;   // a jump (or its standstill coil) owns the moment
	}
	if (bIsGrabbing || bPivotRollout || bIsStartBursting)
	{
		return false;   // the carry tow / a rolling pivot exit / a launch already under way
	}
	if (GetVelocity().SizeSquared2D() > FMath::Square(TurnThenGoMaxSpeed))
	{
		return false;   // already moving: orient-to-movement and the pivot own moving turns
	}

	const float DeltaToInput = FRotator::NormalizeAxis(
		PivotLiveInputDir.Rotation().Yaw - GetActorRotation().Yaw);
	if (FMath::Abs(DeltaToInput) < TurnGoAngle())
	{
		return false;   // near enough to the facing: the ordinary start
	}

	bIsTurnThenGo        = true;
	TurnThenGoElapsed    = 0.0f;
	TurnThenGoStartAngle = DeltaToInput;
	UE_LOG(LogCatVentures, Log, TEXT("[TurnGo] %s ENGAGE | input %.0f deg off the facing"),
		*GetName(), DeltaToInput);
	return true;
}

// ── Cat Feel (2026-12-22): the numbers cat.Feel swaps ────────────────────
float ACatBase::TurnGoAngle() const { return CatFeel::IsOn() ? FeelTurnGoAngle : TurnThenGoAngle; }
float ACatBase::TurnGoExit() const  { return CatFeel::IsOn() ? FeelTurnGoExit : TurnThenGoExitAngle; }
float ACatBase::TurnGoRate() const  { return CatFeel::IsOn() ? FeelTurnGoRate : TurnThenGoSpeedDegPerSec; }
float ACatBase::FeelDelay(float Seconds) const { return CatFeel::IsOn() ? Seconds * FeelDelayScale : Seconds; }
float ACatBase::StartRamp() const { return CatFeel::IsOn() ? FeelStartRampTime : StartInputRampTime; }

bool ACatBase::IsFreeOnFoot() const
{
	const UCharacterMovementComponent* CMC = GetCharacterMovement();   // Move() runs before this frame's MovementStage is written
	return CMC && CMC->IsMovingOnGround()
		&& (JumpPhase == ECatJumpPhase::None || JumpPhase == ECatJumpPhase::Land) && JumpAnticipationTimer <= 0.0f && !bIsGrabbing
		&& !(ImpactResponse && ImpactResponse->IsStaggerSuppressing())
		&& !(Traversal && (Traversal->IsMantling() || Traversal->IsWallAttached() || Traversal->IsWallTransferring()));
}

float ACatBase::RampScale(float TimeLeft, float Duration) const
{
	if (!CatFeel::IsOn())
	{
		return 1.0f - TimeLeft / Duration;
	}
	const float Dt = GetWorld() ? GetWorld()->GetDeltaSeconds() : 0.0f;
	const float From = FMath::Clamp(Duration - TimeLeft, 0.0f, Duration);
	const float To = From + Dt;
	if (Dt < KINDA_SMALL_NUMBER || To <= Duration)
	{
		return 0.5f * (From + To) / Duration;
	}
	return ((Duration * Duration - From * From) / (2.0f * Duration) + (To - Duration)) / Dt;
}

// How the body carries a turn. Everything here is read from the capsule's own yaw, so the owner, the host and every
// other machine show the same thing and nothing is replicated. All of it eases to nothing with cat.Feel 0.
void ACatBase::UpdateFeelPose(float DeltaTime)
{
	const float Yaw = GetActorRotation().Yaw;
	if (!bFeelPoseSeeded)
	{
		FeelPrevYaw = Yaw;
		bFeelPoseSeeded = true;
	}
	const float Dt = FMath::Clamp(DeltaTime, 0.001f, 1.0f / 20.0f);
	const float Turned = FRotator::NormalizeAxis(Yaw - FeelPrevYaw);
	FeelPrevYaw = Yaw;
	// A teleport or a traversal's own spin is not a turn the hips should trail.
	const bool bTakeover = Traversal && (Traversal->IsMantling() || Traversal->IsWallAttached() || Traversal->IsWallTransferring());
	const bool bShow = CatFeel::IsOn() && bIsOnGround && !bIsGrabbing && !bTakeover && FMath::Abs(Turned) < 60.0f;

	FeelTurnRate = FMath::FInterpTo(FeelTurnRate, bShow ? Turned / Dt : 0.0f, Dt, 14.0f);

	// The hips are a damped spring towed by the chest: they start late, swing through and settle.
	if (bShow)
	{
		FeelTrailYaw -= Turned;
	}
	const float W = FeelHipSpring;
	for (int32 i = 0; i < 2; ++i)          // two half steps: the same curve at 30 and 120 frames a second
	{
		const float H = 0.5f * Dt;
		FeelTrailVel += (-W * W * FeelTrailYaw - 2.0f * 0.8f * W * FeelTrailVel) * H;
		FeelTrailYaw += FeelTrailVel * H;
	}
	const float Limit = FMath::Max(FeelHipYawMax, 0.1f);
	FeelTrailYaw = FMath::Clamp(FeelTrailYaw, -4.0f * Limit, 4.0f * Limit);
	FeelHipYaw   = Limit * FMath::Tanh(FeelTrailYaw / Limit);   // never a hard stop at the limit
	FeelChestYaw = -FeelHipYaw;

	if (!CatFeel::IsOn())
	{
		FeelGaitRate = 1.0f;
		FeelStride = 1.0f;
		bFeelNewGait = false;
		bFeelCarryStride = false;
		FeelCarrySign = 1.0f;
		FeelCarrySide = 0.0f;
		FeelLegAlpha = FeelFloorAlpha = FeelTailAlpha = FeelTailYaw = FeelTailYawVel = FeelBrace = 0.0f;
		return;
	}
	// A hard reversal, and nothing else: the tightest corner turns the body at 460 deg/s, a reversal at 720.
	const float Brace = (bShow && Speed > 60.0f)
		? FMath::GetMappedRangeValueClamped(FVector2D(470.0f, 640.0f), FVector2D(0.0f, 1.0f), FMath::Abs(Turned) / Dt) : 0.0f;
	FeelBrace = FMath::FInterpTo(FeelBrace, Brace, Dt, Brace > FeelBrace ? 25.0f : 9.0f);

	// Cadence, then stride: together they cover the ground the cat really covers. The second line is how fast the clips'
	// planted paws sweep back at that speed, measured from the clips (walk 22, trot 88, run 210 cm/s with their rates).
	const auto Along = [this](float Creep, float Walk, float Sprint)
	{
		return Speed < 240.0f
			? FMath::GetMappedRangeValueClamped(FVector2D(90.0f, 240.0f), FVector2D(Creep, Walk), Speed)
			: FMath::GetMappedRangeValueClamped(FVector2D(240.0f, 390.0f), FVector2D(Walk, Sprint), Speed);
	};
	// A cat turning hard takes quicker steps, most of all when it is going slowly.
	FeelGaitRate = Along(FeelCreepClipRate, FeelWalkClipRate, FeelSprintClipRate)
		* (1.0f + Along(0.7f, 0.15f, 0.0f) * FMath::Clamp(FMath::Abs(FeelTurnRate) / 500.0f, 0.0f, 1.0f));
	// A cat holding something keeps facing it, so it backs up and goes sideways, and there are only forward walks. Going back
	// the walk plays backwards; UCatAnimInstance turns the legs' swing to the way it is going. The feet only: the head and the
	// grip stay with the AnimBP.
	const bool bCarryFeet = bFeelCarryFeet && bIsGrabbing && bIsOnGround && !bTakeover;
	if (!bCarryFeet)
	{
		FeelCarrySign = 1.0f;
		FeelCarrySide = 0.0f;
	}
	else if (Speed > 5.0f)
	{
		const float Ahead = FVector::DotProduct(GetVelocity().GetSafeNormal2D(), GetActorForwardVector());
		FeelCarrySign = Ahead < -0.2f ? -1.0f : Ahead > 0.2f ? 1.0f : FeelCarrySign;   // straight sideways: as it was
		FeelCarrySide = FMath::FInterpTo(FeelCarrySide, 1.0f - Ahead * Ahead, Dt, 12.0f);
	}
	FeelGaitRate *= 1.0f + FeelCarrySideStep * FeelCarrySide;
	const float ClipSweep = Along(22.0f, 88.0f, 210.0f) * FMath::Min(Speed / 90.0f, 1.0f) * FeelGaitRate;
	FeelStride = FMath::Clamp(Speed / FMath::Max(ClipSweep, 1.0f), 1.0f, FeelStrideMax);
	// The new gaits are each made for one ground speed at their own pace, so nothing is sped up; UCatAnimInstance reads from the
	// clips' curves what speed the blend it is given really walks at, and evens out the rest. A carry keeps the old walk.
	bFeelNewGait = CatFeel::IsGaitOn() && !bIsGrabbing;
	if (bFeelNewGait)
	{
		FeelGaitRate = 1.0f + Along(0.5f, 0.12f, 0.0f) * FMath::Clamp(FMath::Abs(FeelTurnRate) / 500.0f, 0.0f, 1.0f);
	}
	FeelGaitRate *= FeelCarrySign;

	if (FeelLegAlpha <= 0.0f)
	{
		bFeelCarryStride = bCarryFeet;   // changes over only while the legs are the clip's own
	}
	// Only a cat walking on its own feet: the launch clip, a turn on the spot and a jump keep their own paws.
	const bool bStriding = (bShow || bCarryFeet) && bFeelCarryStride == bCarryFeet && !bGoStartStep && !bGoPivot && !bGoSkid && SpeedType != ECatMoveType::Turn;
	const float WantLegs = bStriding ? FMath::GetMappedRangeValueClamped(FVector2D(15.0f, 60.0f), FVector2D(0.0f, 1.0f), Speed) : 0.0f;
	FeelLegAlpha = FMath::FInterpConstantTo(FeelLegAlpha, WantLegs, Dt, bIsOnGround ? 8.0f : 16.0f);

	FeelFloorAlpha = FMath::FInterpConstantTo(FeelFloorAlpha, (bShow || bCarryFeet) ? 1.0f : 0.0f, Dt, bIsOnGround ? 8.0f : 16.0f);

	// The tail is up at a walk and streams out at a sprint; in a turn it swings wide and comes back late.
	FeelTailAlpha = FMath::FInterpConstantTo(FeelTailAlpha, bShow ? 1.0f : 0.0f, Dt, 5.0f);
	const float Raise = Speed < 200.0f
		? FMath::GetMappedRangeValueClamped(FVector2D(10.0f, 80.0f), FVector2D(FeelTailStand, FeelTailWalk), Speed)
		: FMath::GetMappedRangeValueClamped(FVector2D(250.0f, 370.0f), FVector2D(FeelTailWalk, FeelTailSprint), Speed);
	FeelTailRaise = FMath::FInterpTo(FeelTailRaise, Raise, Dt, 4.0f);
	const float TailGoal = FeelTailYawMax * FMath::Clamp(-FeelTurnRate / FMath::Max(FeelFullLeanTurnRate, 1.0f), -1.0f, 1.0f);
	for (int32 i = 0; i < 2; ++i)
	{
		const float H = 0.5f * Dt;
		FeelTailYawVel += (90.0f * (TailGoal - FeelTailYaw) - 9.0f * FeelTailYawVel) * H;
		FeelTailYaw += FeelTailYawVel * H;
	}
}

void ACatBase::BeginSwatTrace(USkeletalMeshComponent* MeshComp, FName SocketName)
{
	if (!HasAuthority()) return;

	SwatPreviousPawLocation = MeshComp->GetSocketLocation(SocketName);
	SwatAlreadyHitActors.Empty();
}

void ACatBase::ProcessSwatTraceTick(USkeletalMeshComponent* MeshComp, FName SocketName, float SweepRadius, float DeltaSeconds)
{
	if (!HasAuthority()) return;

	const FVector CurrentPawLocation = MeshComp->GetSocketLocation(SocketName);

	FHitResult HitResult;
	FCollisionQueryParams Params;
	Params.AddIgnoredActor(this);

	FCollisionObjectQueryParams ObjParams;
	ObjParams.AddObjectTypesToQuery(ECC_Pawn);
	ObjParams.AddObjectTypesToQuery(ECC_PhysicsBody);
	ObjParams.AddObjectTypesToQuery(ECC_Destructible);

	if (GetWorld()->SweepSingleByObjectType(
		HitResult,
		SwatPreviousPawLocation,
		CurrentPawLocation,
		FQuat::Identity,
		ObjParams,
		FCollisionShape::MakeSphere(SweepRadius),
		Params))
	{
		if (HitResult.GetActor() && !SwatAlreadyHitActors.Contains(HitResult.GetActor()))
		{
			SwatAlreadyHitActors.Add(HitResult.GetActor());
			HandleSwatHit(HitResult);
		}
	}

	SwatPreviousPawLocation = CurrentPawLocation;
}

void ACatBase::EndSwatTrace()
{
	if (!HasAuthority()) return;

	SwatAlreadyHitActors.Empty();
}

void ACatBase::HandleSwatHit(const FHitResult& HitResult)
{
	AActor* HitActor = HitResult.GetActor();
	if (!HitActor) return;

	FVector ImpulseDir = (HitActor->GetActorLocation() - GetActorLocation()).GetSafeNormal();

	// A loose object's actor never leaves the spot the map gave it (GetPropWorldLocation), so once it had been moved
	// the line above pushed it towards that spot, whichever side it was struck from (RV-14). Its body's middle, and
	// level: small things are lower than the cat's middle and were pressed into the floor. Cats, and anything that
	// does not simulate, keep the line above.
	if (const UPrimitiveComponent* Struck = HitResult.GetComponent();
		Struck && Struck->IsSimulatingPhysics() && !HitActor->IsA<ACatBase>() && CVarCatSwatFromProp.GetValueOnGameThread() != 0)
	{
		FVector Away = Struck->Bounds.Origin - GetActorLocation();
		Away.Z = 0.0f;
		ImpulseDir = Away.IsNearlyZero(1.0f) ? GetActorForwardVector() : Away.GetSafeNormal();
	}

	// Apply impulse to physics objects
	if (UPrimitiveComponent* HitComp = HitResult.GetComponent())
	{
		if (HitComp->IsSimulatingPhysics())
		{
			HitComp->AddImpulse(ImpulseDir * SwatImpulseForce, NAME_None, /*bVelChange=*/false);
		}
	}

	// Send 1 point of damage with the swat direction. The receiver (e.g. BPC_ChaosItem)
	// decides how to respond — the Cat has no knowledge of GC or destruction logic.
	UGameplayStatics::ApplyPointDamage(
		HitActor,
		1.0f,
		ImpulseDir,
		HitResult,
		GetController(),
		this,
		UDamageType::StaticClass()
	);

	// Attribution (2026-09-20): the swatter is the last cat to touch this prop.
	if (ACatGameMode* GM = GetWorld()->GetAuthGameMode<ACatGameMode>()) GM->NoteAttacker(HitActor, GetPlayerState());

	// Cat-vs-cat: route to the VICTIM's impact classifier (server-side by construction
	// — the swat trace only runs on authority). A direct C++ call, deliberately NOT the
	// damage event above: the swat sweep already hits ECC_Pawn and its ApplyPointDamage
	// was a no-op sink on cats, and binding a damage handler here would be the first
	// step toward the health system this project explicitly does not build.
	if (ACatBase* VictimCat = Cast<ACatBase>(HitActor))
	{
		if (VictimCat->ImpactResponse)
		{
			VictimCat->ImpactResponse->ReportSwatImpact(this, ImpulseDir);
		}
	}

	OnSwatHit.Broadcast(HitActor, HitResult.ImpactPoint);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Interaction ─────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::TriggerInteract()
{
	Server_Interact();
}

void ACatBase::Server_Interact_Implementation()
{
	PerformInteractTrace();
}

void ACatBase::PerformInteractTrace()
{
	const FVector Start = GetActorLocation();
	const FVector End   = Start + GetActorForwardVector() * InteractTraceLength;

	FHitResult HitResult;
	FCollisionQueryParams Params;
	Params.AddIgnoredActor(this);

	if (GetWorld()->SweepSingleByChannel(
		HitResult,
		Start,
		End,
		FQuat::Identity,
		ECC_Visibility,
		FCollisionShape::MakeSphere(30.0f),
		Params))
	{
		if (AActor* HitActor = HitResult.GetActor())
		{
			if (HitActor->GetClass()->ImplementsInterface(UInteractableInterface::StaticClass()))
			{
				IInteractableInterface::Execute_Interact(HitActor, this);
			}
		}
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Mouth Grab ──────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

// ── Listen-server RPC convention (BB-13) ──────────────────────────────────
// There are TWO shapes in this file and both are correct — the choice is decided by
// what the Server function does, not by taste:
//
//   ACTION RPC — the server function IS the work (traces, spawns, multicasts).
//     Call it UNCONDITIONALLY. On authority UE resolves a FUNC_NetServer call to
//     FunctionCallspace::Local and runs it in place, so the host executes the action
//     directly. Swat, Interact and Grab/Release are this shape.
//
//   MIRROR RPC — the owner already did the work locally and the RPC only tells the
//     server to match (the M1/M2/traversal pattern). Guard with
//     `if (!HasAuthority())`, because on the host the local call already ran and the
//     RPC would be a redundant second application.
//
// CLAUDE.md used to state that a Server RPC is "a no-op on the host" and must always
// be bypassed. That is wrong, and the proof shipped: TriggerSwat and TriggerInteract
// have always called theirs unconditionally and the host's swat multicasts fine.
// TriggerGrab/TriggerRelease used to hand-dispatch to _Implementation on authority —
// harmless, but a third shape that implied the doctrine was real.

// Grab logging runs on every machine, and PawPrint's log tap is process-wide — in a
// single-process PIE session both machines' lines land in ONE stream. Without a role
// tag you cannot tell the server's teardown from the client's, which is the entire
// question the grab lines exist to answer.
static const TCHAR* GrabRoleTag(const ACatBase* Cat)
{
	if (Cat->HasAuthority())        return TEXT("SRV");
	if (Cat->IsLocallyControlled()) return TEXT("OWN");
	return TEXT("SIM");
}

void ACatBase::TriggerGrab()
{
	// Client-side prediction: apply drag settings immediately so there is no
	// rubber-band stutter waiting for the server round-trip.
	ApplyDragMovementSettings();

	// Ask for the object that is lit on this screen. The server checks it; it takes that one or nothing.
	UPrimitiveComponent* Named = nullptr;
	if (GrabHighlight && CVarCatGrabFromBody.GetValueOnGameThread() != 0)
	{
		GrabHighlight->UpdateTarget(0.0f);
		Named = GrabHighlight->GetTarget();
	}
	Server_Grab(Named);
}

void ACatBase::TriggerRelease()
{
	// Client-side prediction: restore settings before the RPC so input feels instant.
	RestoreNormalMovementSettings();

	// A client simulating its own carry freezes the prop where it let go and tells the server,
	// which adopts that pose — otherwise the two copies' carry drift (up to ~1 m on a snaggy
	// carry, 2026-09-27) showed as a pop the moment the client went back to following.
	FTransform ReleasePose;
	const bool bHasClientPose = !HasAuthority()
		&& UCatPropSyncComponent::BeginPredictedRelease(Cast<UGeometryCollectionComponent>(GrabbedComponent.Get()), ReleasePose);
	Server_ReleaseGrab(bHasClientPose, ReleasePose.GetLocation(), ReleasePose.GetRotation());
}

void ACatBase::Server_Grab_Implementation(UPrimitiveComponent* Named)
{
	if (bIsGrabbing) return;

	// What to take, and the point to wake it from (and, from the body, to bite).
	const bool bFromBody = CVarCatGrabFromBody.GetValueOnGameThread() != 0;
	UPrimitiveComponent* HitComp = nullptr;
	FName   HitBone = NAME_None;
	FVector GripPoint = FVector::ZeroVector;
	FVector GripNormal = FVector::UpVector;

	if (bFromBody)
	{
		FString WhyNot;
		if (!FindBodyGrab(HitComp, HitBone, GripPoint, GripNormal, Named, &WhyNot))
		{
			UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab from the body — %s"), *GetName(),
				Named ? *FString::Printf(TEXT("the lit %s is not in reach here; nothing else is taken (%s)"), *GrabPropName(Named), *WhyNot)
					  : *FString::Printf(TEXT("nothing to take in front of the mouth (%s)"), *WhyNot));
			Client_GrabFailed();
			return;
		}
	}
	else
	{
		// The old grab (kept for comparison): a sweep along the ANIMATED socket_mouth, which follows
		// head-look — on the cat's own machine only — and so the camera.
		const FTransform MouthTransform = GetMesh()->GetSocketTransform(TEXT("socket_mouth"));
		const FVector    TraceStart     = MouthTransform.GetLocation();
		const FVector    TraceEnd       = TraceStart + MouthTransform.GetUnitAxis(EAxis::X) * GrabTraceLength;

		FHitResult HitResult;
		FCollisionQueryParams Params;
		Params.AddIgnoredActor(this);

		// Sweep against physics bodies (SM), destructibles (GC), and world dynamic actors.
		FCollisionObjectQueryParams ObjParams;
		ObjParams.AddObjectTypesToQuery(ECC_PhysicsBody);
		ObjParams.AddObjectTypesToQuery(ECC_Destructible);
		ObjParams.AddObjectTypesToQuery(ECC_WorldDynamic);

		const bool bHit = GetWorld()->SweepSingleByObjectType(
			HitResult,
			TraceStart,
			TraceEnd,
			FQuat::Identity,
			ObjParams,
			FCollisionShape::MakeSphere(GrabTraceRadius),
			Params);

		HitComp = bHit ? HitResult.GetComponent() : nullptr;
		if (!HitComp)
		{
			Client_GrabFailed();
			return;
		}
		HitBone   = HitResult.BoneName;
		GripPoint = HitResult.ImpactPoint;
	}

	// Refused BEFORE the kinematic field below, which would set a frozen plug dynamic again, or wake a lost
	// prop in the middle of being put back.
	if (IsGrabRefused(HitComp))
	{
		Client_GrabFailed();
		return;
	}

	// For Geometry Collections: wake the Chaos solver on the SERVER before the
	// IsSimulatingPhysics() check. The multicast will wake on all other machines.
	if (UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(HitComp))
	{
		GCC->ApplyKinematicField(GrabTraceRadius * 2.0f, GripPoint);
	}

	if (!HitComp->IsSimulatingPhysics())
	{
		UE_LOG(LogCatVentures, Verbose, TEXT("[%s] Grab failed — '%s' not simulating physics"),
			*GetName(), *GetNameSafe(HitComp->GetOwner()));
		Client_GrabFailed();
		return;
	}

	// Determine the bone to constrain. GC → root cluster (NAME_None) to avoid
	// crashing on individual cluster particles that lack rigid body handles.
	FName ConstraintBone = HitBone;
	if (HitComp->IsA<UGeometryCollectionComponent>())
	{
		ConstraintBone = NAME_None;
	}

	// Attribution (2026-09-20): carrying a prop is touching it.
	if (ACatGameMode* GM = GetWorld()->GetAuthGameMode<ACatGameMode>()) GM->NoteAttacker(HitComp->GetOwner(), GetPlayerState());

	// From the body, the joint is the server's: the bitten point in the prop's own frame, and where it is
	// held in the cat's own frame — as they stand now, so nothing jumps as it is taken. With mouth contact the
	// hold then travels to the teeth (UpdateGrabPull) and the prop is drawn after it.
	FVector PropBite = FVector::ZeroVector;
	FVector CatHold  = FVector::ZeroVector;
	// Mouth contact (Fix 2B): where the teeth will hold that point — the nearest place the head can put them.
	const bool bMouthContact = bFromBody && CVarCatGrabMouthContact.GetValueOnGameThread() != 0;
	FVector MouthHold = FVector::ZeroVector;
	if (bFromBody)
	{
		PropBite = GrabBodyFrame(HitComp, ConstraintBone).InverseTransformPosition(GripPoint);
		CatHold  = GetActorTransform().InverseTransformPosition(GripPoint);
		MouthHold = CatHold;
		if (bMouthContact)
		{
			float Pitch = 0.0f, Yaw = 0.0f;
			MouthTeethAt(CatHold, Pitch, Yaw, MouthHold);
			// A face turned toward the cat stops at its nose, not inside its mouth (see MouthFaceClearance).
			const FVector N = GetActorTransform().InverseTransformVectorNoScale(GripNormal);
			MouthHold.X += MouthFaceClearance * FMath::Clamp(-N.X, 0.0f, 1.0f);
		}
		UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab from the body — %s bitten %.0f cm from the mouth, held at (%.0f, %.0f, %.0f) in the cat's frame%s"),
			*GetName(), *GrabPropName(HitComp),
			FVector::Dist(GetActorTransform().TransformPosition(GrabMouthOffset), GripPoint), CatHold.X, CatHold.Y, CatHold.Z,
			bMouthContact
				? *FString::Printf(TEXT(" | mouth contact: drawn %.0f cm to the teeth at (%.0f, %.0f, %.0f)"),
					FVector::Dist(CatHold, MouthHold), MouthHold.X, MouthHold.Y, MouthHold.Z)
				: TEXT(" | held where bitten"));
	}

	// Server validated the trace — now multicast so ALL machines create their own
	// local constraint and modify their own Chaos solver state.
	Multicast_Grab(HitComp, ConstraintBone, bFromBody, PropBite, CatHold, bMouthContact, MouthHold, GrabClock(GetWorld()));
}

FTransform ACatBase::GrabBodyFrame(const UPrimitiveComponent* Comp, FName Bone)
{
	if (const UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(Comp))
	{
		return GCC->GetRootCurrentTransform();   // the component stays where the prop was placed
	}
	if (!Comp) return FTransform::Identity;
	return Bone != NAME_None ? Comp->GetSocketTransform(Bone) : Comp->GetComponentTransform();
}

void ACatBase::MouthTeethAt(const FVector& P, float& OutPitch, float& OutYaw, FVector& OutTeeth) const
{
	using namespace CatMouthReach;
	// Pitch: the head bowed or raised until the teeth are at P's height (as far as the clips go). Teeth height
	// rises with pitch, row to row, for any sensible MouthTeethOffset.
	auto TeethZ = [this](int32 I) { return Rows[I].JawZ + Rows[I].AxisZ * MouthTeethOffset; };
	auto TeethX = [this](int32 I) { return Rows[I].JawX + Rows[I].AxisX * MouthTeethOffset; };
	int32 I = 0;
	float F = 0.0f;
	if (P.Z >= TeethZ(NumRows - 1))
	{
		I = NumRows - 2;
		F = 1.0f;
	}
	else if (P.Z > TeethZ(0))
	{
		while (I < NumRows - 2 && P.Z > TeethZ(I + 1)) ++I;
		F = (P.Z - TeethZ(I)) / FMath::Max(TeethZ(I + 1) - TeethZ(I), KINDA_SMALL_NUMBER);
	}
	// Where a full turn takes the mouth's front: Side out to that side, Back nearer the body.
	auto TurnX = [this](int32 I) { return Rows[I].TurnJawX + Rows[I].TurnAxisX * MouthTeethOffset; };
	auto TurnY = [this](int32 I) { return Rows[I].TurnJawY + Rows[I].TurnAxisY * MouthTeethOffset; };
	const float X    = FMath::Lerp(TeethX(I), TeethX(I + 1), F);
	const float Z    = FMath::Lerp(TeethZ(I), TeethZ(I + 1), F);
	const float Side = FMath::Max(FMath::Lerp(TurnY(I), TurnY(I + 1), F), 1.0f);
	const float Back = FMath::Max(X - FMath::Lerp(TurnX(I), TurnX(I + 1), F), 0.0f);
	OutPitch = FMath::Lerp(Rows[I].Pitch, Rows[I + 1].Pitch, F);

	// Yaw (turn S = -1..1 of the full 90 degrees, the mouth then Side * S out and Back * S^2 nearer the body):
	// the lesser of the turn that puts the mouth level with P sideways and the turn that puts it on P's bearing
	// from the cat's middle. A point the mouth can reach satisfies both exactly; a point further off is turned
	// toward without over-turning; a point close in (a bite inside the head) is not swung out sideways.
	auto Bearing = [X, Side, Back](float S) { return FMath::Atan2(Side * S, FMath::Max(X - Back * S * S, 1.0f)); };
	const float Phi = FMath::Atan2(P.Y, FMath::Max(P.X, 1.0f));
	float SB = 0.0f;
	if (Phi <= Bearing(-1.0f))      SB = -1.0f;
	else if (Phi >= Bearing(1.0f))  SB = 1.0f;
	else
	{
		float Lo = -1.0f, Hi = 1.0f;
		for (int32 N = 0; N < 14; ++N)
		{
			SB = 0.5f * (Lo + Hi);
			(Bearing(SB) < Phi ? Lo : Hi) = SB;
		}
	}
	const float SY = FMath::Clamp(P.Y / Side, -1.0f, 1.0f);
	const float S  = (FMath::Abs(SY) < FMath::Abs(SB)) ? SY : SB;
	OutYaw   = 90.0f * S;
	OutTeeth = FVector(X - Back * S * S, Side * S, Z);
}

FString ACatBase::GrabPropName(const UPrimitiveComponent* Comp)
{
	const AActor* Owner = Comp ? Comp->GetOwner() : nullptr;
	if (!Owner) return TEXT("'<none>'");
	FString Label = Owner->GetName();
#if WITH_EDITOR
	Label = Owner->GetActorLabel();
#endif
	const FVector Size = Comp->Bounds.BoxExtent * 2.0f;
	return FString::Printf(TEXT("'%s' [%s, %.0fx%.0fx%.0f cm]"), *Label, *Owner->GetName(), Size.X, Size.Y, Size.Z);
}

void ACatBase::UpdateGrabPull()
{
	// The joint's cat end travels from where the bite was taken (GrabCatHold) to the teeth (GrabMouthHold) at
	// GrabPullSpeed, after GrabPullDelay, on the server's clock — the server and a carrying guest pull alike.
	// The prop is drawn after it by the joint's own spring: never placed, so walls and weight still win.
	const float Dist = FVector::Dist(GrabCatHold, GrabMouthHold);
	const float Elapsed = static_cast<float>(GrabClock(GetWorld()) - GrabPullStartTime) - GrabPullDelay;
	GrabPullAlpha = (Dist < 0.1f) ? 1.0f : FMath::Clamp(Elapsed * GrabPullSpeed / Dist, 0.0f, 1.0f);
	GrabHoldTarget = FMath::Lerp(GrabCatHold, GrabMouthHold, GrabPullAlpha);
	GrabConstraint->SetConstraintReferencePosition(EConstraintFrame::Frame1, GrabHoldTarget);

	// A moved joint target does not wake a resting prop (measured 2026-12-19: it slept through the whole pull,
	// then jumped the full distance at the cat's first step and the Lockdown box went over at 62 degrees). So it
	// is kept awake while its hold point travels — where this machine simulates it. A guest's follower copy of
	// a prop another cat holds is never woken (see Multicast_Grab).
	if (!UCatPropSyncComponent::IsFollower(Cast<UGeometryCollectionComponent>(GrabbedComponent.Get())))
	{
		GrabbedComponent->WakeRigidBody(GrabbedBone);
	}
}

bool ACatBase::IsGrabRefused(const UPrimitiveComponent* Comp)
{
	if (!Comp) return true;
	// Power-cord prototype (2026-12-12): a seated plug is locked in its socket.
	if (const ACatPowerCable* Cord = Cast<ACatPowerCable>(Comp->GetOwner()))
	{
		if (Cord->IsSeated()) return true;
	}
	// A lost prop being put back (Fix 1C, 2026-12-19) — held still below the world, or placed and not yet
	// proven. Nobody takes hold of it until it is dynamic again. Only the server knows of one.
	return UCatPropSyncComponent::IsRecovering(Cast<UGeometryCollectionComponent>(Comp));
}

UPrimitiveComponent* ACatBase::FindGrabTarget(const UPrimitiveComponent* Only) const
{
	UPrimitiveComponent* Comp = nullptr;
	FName Bone;
	FVector Bite, Normal;
	return FindBodyGrab(Comp, Bone, Bite, Normal, Only) && !IsGrabRefused(Comp) ? Comp : nullptr;
}

bool ACatBase::FindBodyGrab(UPrimitiveComponent*& OutComp, FName& OutBone, FVector& OutBite, FVector& OutBiteNormal,
	const UPrimitiveComponent* Only, FString* OutWhyNot) const
{
	OutComp = nullptr;
	OutBiteNormal = FVector::UpVector;
	const FTransform Body  = GetActorTransform();
	const FVector    Mouth = Body.TransformPosition(GrabMouthOffset);
	// Lines of sight start inside the body at mouth height — never inside a wall the nose is against.
	const FVector    Eye   = Body.TransformPosition(FVector(0.0f, 0.0f, GrabMouthOffset.Z));
	const float      Pitch = FMath::DegreesToRadians(BodyGrabPitchDown);
	const FVector    Dir   = (GetActorForwardVector() * FMath::Cos(Pitch) - FVector::UpVector * FMath::Sin(Pitch)).GetSafeNormal();

	FCollisionQueryParams Params(SCENE_QUERY_STAT(CatGrabFromBody), /*bTraceComplex=*/false, this);
	FCollisionObjectQueryParams Things;
	Things.AddObjectTypesToQuery(ECC_PhysicsBody);
	Things.AddObjectTypesToQuery(ECC_Destructible);
	Things.AddObjectTypesToQuery(ECC_WorldDynamic);
	FCollisionObjectQueryParams Sight = Things;   // ...and what is solid: walls, floors, furniture
	Sight.AddObjectTypesToQuery(ECC_WorldStatic);

	// Everything the mouth's sphere meets the way the body faces, nearest first; initial overlaps first of all.
	TArray<FHitResult> Hits;
	GetWorld()->SweepMultiByObjectType(Hits, Mouth, Mouth + Dir * BodyGrabLength, FQuat::Identity, Things,
		FCollisionShape::MakeSphere(BodyGrabRadius), Params);

	// The pick: the nearest bite, counting how far it lies off the cat's line — to the side, and above or
	// below the mouth — as extra distance: of two things about as near, the one in front of the mouth wins
	// (measured: a small box fallen beside the Lockdown box, 36 cm from the mouth at 45 degrees, beat the box
	// straight ahead at 37; the small box stacked ON it, bitten 19 cm above the mouth, now and then too).
	float BestScore = TNumericLimits<float>::Max();
	int32 Blocked = 0;
	TArray<const UPrimitiveComponent*, TInlineAllocator<8>> Seen;
	for (const FHitResult& Hit : Hits)
	{
		UPrimitiveComponent* Comp = Hit.GetComponent();
		if (!Comp || Seen.Contains(Comp) || (Only && Comp != Only)) continue;
		Seen.Add(Comp);
		// A world-dynamic fixture (the scale's deck, a gate) is not something to take — and no longer hides
		// the prop behind it.
		if (!Comp->IsA<UGeometryCollectionComponent>() && !Comp->IsSimulatingPhysics()) continue;

		// The bite: where a line from the cat's body to the middle of the prop first meets the prop — its
		// near surface, whether or not the sweep began inside it (an initial overlap has no impact point to
		// trust). The same line is the line of sight: anything static before the prop blocks the grab.
		TArray<FHitResult> Line;
		GetWorld()->LineTraceMultiByObjectType(Line, Eye, Comp->Bounds.Origin, Sight, Params);
		bool bFound = false, bBlocked = false;
		FVector Bite = FVector::ZeroVector;
		FVector BiteNormal = FVector::UpVector;
		for (const FHitResult& L : Line)
		{
			const UPrimitiveComponent* LComp = L.GetComponent();
			if (LComp == Comp)
			{
				bFound = !L.bStartPenetrating;
				Bite = L.ImpactPoint;
				BiteNormal = L.ImpactNormal;
				break;
			}
			if (LComp && LComp->GetCollisionObjectType() == ECC_WorldStatic)
			{
				bBlocked = true;
				break;
			}
		}
		// The line can miss a prop the sweep touched (its middle is round a corner of it): then the sweep's
		// own contact is the bite — if it is a real one and the body can see it.
		if (!bFound && !bBlocked && !Hit.bStartPenetrating)
		{
			FHitResult Wall;
			FCollisionObjectQueryParams Solid(ECC_WorldStatic);
			if (GetWorld()->LineTraceSingleByObjectType(Wall, Eye, Hit.ImpactPoint, Solid, Params))
			{
				bBlocked = true;
			}
			else
			{
				bFound = true;
				Bite = Hit.ImpactPoint;
				BiteNormal = Hit.ImpactNormal;
			}
		}
		if (bBlocked) { ++Blocked; continue; }
		if (!bFound) continue;

		const float Dist  = FVector::Dist(Mouth, Bite);
		const FVector Off = Body.InverseTransformPosition(Bite);
		const float Score = Dist + FMath::Abs(Off.Y) + FMath::Abs(Off.Z - GrabMouthOffset.Z);
		if (Dist <= BodyGrabLength + BodyGrabRadius && Score < BestScore)
		{
			BestScore = Score;
			OutComp  = Comp;
			OutBone  = Hit.BoneName;
			OutBite  = Bite;
			OutBiteNormal = BiteNormal;
		}
	}

	if (!OutComp && OutWhyNot)
	{
		*OutWhyNot = FString::Printf(TEXT("%d in reach, %d behind something solid"), Seen.Num(), Blocked);
	}
	return OutComp != nullptr;
}

void ACatBase::ForceReleaseGrab()
{
	// Server-initiated, like the drift auto-release in UpdateGrab: no client pose to adopt, so the
	// carrier's copy of the prop eases back onto the server's.
	if (HasAuthority() && bIsGrabbing)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab FORCE-RELEASE (%s)"), *GetName(), GrabRoleTag(this));
		Multicast_ReleaseGrab();
	}
}

void ACatBase::Client_GrabFailed_Implementation()
{
	// Roll back the drag-settings prediction from TriggerGrab. Without this, a
	// missed grab left the player at DragWalkSpeed with rotation locked until
	// they released the button.
	if (!bIsGrabbing)
	{
		RestoreNormalMovementSettings();

		UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab FAILED (%s) — drag prediction rolled back"),
			*GetName(), GrabRoleTag(this));
	}
}

void ACatBase::Multicast_Grab_Implementation(UPrimitiveComponent* GrabbedComp, FName BoneName, bool bFromBody, FVector_NetQuantize100 PropBite, FVector_NetQuantize100 CatHold,
	bool bMouthContact, FVector_NetQuantize100 MouthHold, double PullStartTime)
{
	if (!GrabbedComp) return;

	bGrabFromBody = bFromBody;
	GrabbedBone   = BoneName;
	GrabPropBite  = PropBite;
	GrabCatHold   = CatHold;
	// Mouth contact (Fix 2B): the hold starts where the bite was taken and travels to MouthHold (UpdateGrabPull).
	bGrabMouthContact = bFromBody && bMouthContact;
	GrabMouthHold     = bGrabMouthContact ? FVector(MouthHold) : FVector(CatHold);
	GrabHoldTarget    = CatHold;
	GrabPullStartTime = PullStartTime;
	GrabPullAlpha     = bGrabMouthContact ? 0.0f : 1.0f;

	// A client carrying a prop simulates it itself (2026-09-27) — it must be dynamic BEFORE the
	// constraint binds, or the tow would pull on a kinematic follower. See SetLocalCarry.
	if (!HasAuthority() && IsLocallyControlled())
	{
		UCatPropSyncComponent::SetLocalCarry(Cast<UGeometryCollectionComponent>(GrabbedComp), this, true);
	}

	// Create the constraint dynamically on this machine's physics solver.
	// No explicit name: a fixed name can collide with a previous, still-pending-kill
	// constraint during a fast release→re-grab.
	GrabConstraint = NewObject<UPhysicsConstraintComponent>(this);
	GrabConstraint->SetupAttachment(bFromBody ? GetCapsuleComponent() : GrabTargetLocation.Get());
	GrabConstraint->RegisterComponent();

	// Linear: position/velocity drive toward the anchor. The hard limit is OFF by default
	// (GrabLinearLimit 0, 2026-09-24) — a limited joint to the kinematic capsule outranks
	// collision, so the old 30 cm tether pulled props straight through walls. With the spring
	// alone, walls win and a snagged prop drops through the MaxGrabDistance auto-release.
	const ELinearConstraintMotion LinearMotion = (GrabLinearLimit > 0.0f) ? LCM_Limited : LCM_Free;
	GrabConstraint->SetLinearXLimit(LinearMotion, GrabLinearLimit);
	GrabConstraint->SetLinearYLimit(LinearMotion, GrabLinearLimit);
	GrabConstraint->SetLinearZLimit(LinearMotion, GrabLinearLimit);
	GrabConstraint->SetLinearPositionDrive(true, true, true);
	GrabConstraint->SetLinearVelocityDrive(true, true, true);
	GrabConstraint->SetLinearDriveParams(GrabConstraintStiffness, GrabConstraintDamping, GrabConstraintMaxForce);

	// Angular: free — let the object tumble naturally while being dragged.
	GrabConstraint->SetAngularSwing1Limit(EAngularConstraintMotion::ACM_Free, 0.0f);
	GrabConstraint->SetAngularSwing2Limit(EAngularConstraintMotion::ACM_Free, 0.0f);
	GrabConstraint->SetAngularTwistLimit(EAngularConstraintMotion::ACM_Free, 0.0f);

	// Disable collision between constrained bodies to prevent jitter.
	GrabConstraint->SetDisableCollision(true);

	// Where the joint goes. From the body (Fix 2): on the point the server's cat bit — found on THIS
	// machine's copy of the prop, so the prop's end of the joint is the same piece of the prop everywhere
	// whatever pose that copy had when this arrived (the cat's end is set below). The old grab: 80 cm
	// along the animated socket_mouth, as this machine's head happened to point.
	GrabConstraint->SetWorldLocation(bFromBody
		? GrabBodyFrame(GrabbedComp, BoneName).TransformPosition(PropBite)
		: GrabTargetLocation->GetComponentLocation());

	// Wake the target body on THIS machine's solver before binding the constraint — where this
	// machine simulates it: the server, the carrying client (SetLocalCarry above has just made its
	// copy a body of its own) and anything the prop sync does not track. A guest's copy of a prop
	// that some OTHER cat takes hold of is a follower and is NOT woken (2026-12-19). Until its first
	// pose has arrived, the engine's game-thread record of such a copy still says "asleep"; the wake
	// believes that and makes it a dynamic body on that guest, and from then on the server's poses
	// move only what is drawn — its collision stays wherever that guest's own physics left it.
	// After a cat had walked up to each of the pound's 162 synced props, 109 were still in that
	// state on a guest (Saved/Pound/Followup).
	if (!UCatPropSyncComponent::IsFollower(Cast<UGeometryCollectionComponent>(GrabbedComp)))
	{
		GrabbedComp->WakeRigidBody(BoneName);
	}

	// Anchor to this machine's local capsule physics body → grabbed component. On the server, a
	// REMOTE client's cat binds to the smoothed GrabAnchor instead — started exactly on the capsule,
	// so the constraint frames come out identical (see GrabAnchor).
	bGrabOnAnchor = HasAuthority() && !IsLocallyControlled() && IsPlayerControlled() && GrabAnchor;
	UPrimitiveComponent* TowBody = GetCapsuleComponent();
	if (bGrabOnAnchor)
	{
		GrabAnchorLoc = GetCapsuleComponent()->GetComponentLocation();
		GrabAnchorRot = GetCapsuleComponent()->GetComponentQuat();
		GrabAnchor->SetWorldLocationAndRotation(GrabAnchorLoc, GrabAnchorRot, false, nullptr, ETeleportType::TeleportPhysics);
		TowBody = GrabAnchor;
	}
	GrabConstraint->SetConstrainedComponents(TowBody, NAME_None, GrabbedComp, BoneName);
	if (bFromBody)
	{
		// ...and the cat's end where the server's cat held it, in the cat's own frame (the tow body is the
		// capsule, or GrabAnchor started exactly on it). A copy that stood a little apart from the server's
		// is drawn onto the server's grip by the same soft drive as any carry — nothing is snapped.
		GrabConstraint->SetConstraintReferencePosition(EConstraintFrame::Frame1, CatHold);
	}

	// Suppress collision-based strain on THIS machine's Chaos solver while dragging.
	if (UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(GrabbedComp))
	{
		GCC->SetEnableDamageFromCollision(false);
	}

	// The capsule's movement sweep ignores the held prop (2026-09-27). SetDisableCollision above
	// only covers solver contacts, not the CMC sweep — the carrier's sweep stalled on its own carry
	// (on a client, while its copy was still a kinematic follower of the server's, a near-deadlock:
	// a stalled cat never towed the server's copy). Every machine, so the server's copy of the cat
	// matches. Undone in Multicast_ReleaseGrab; a destroyed component is pruned by the engine.
	GetCapsuleComponent()->IgnoreComponentWhenMoving(GrabbedComp, true);

	GrabbedComponent = GrabbedComp;
	bIsGrabbing      = true;
	ApplyDragMovementSettings();

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab START (%s) — %s comp '%s' bone '%s'%s"),
		*GetName(), GrabRoleTag(this), *GrabPropName(GrabbedComp),
		*GrabbedComp->GetName(), *BoneName.ToString(),
		!bFromBody ? TEXT(" | old head-aimed grab") : (bGrabMouthContact ? TEXT(" | from the body, mouth contact") : TEXT(" | from the body, held where bitten")));
}

void ACatBase::Server_ReleaseGrab_Implementation(bool bHasClientPose, FVector_NetQuantize10 ClientPropLocation, FQuat ClientPropRotation)
{
	if (!bIsGrabbing) return;

	// Attribution (2026-09-20): the release re-stamps the touch, so a prop carried longer
	// than the window and then hurled still credits the thrower.
	if (GrabbedComponent.IsValid())
	{
		if (ACatGameMode* GM = GetWorld()->GetAuthGameMode<ACatGameMode>()) GM->NoteAttacker(GrabbedComponent->GetOwner(), GetPlayerState());
	}

	// Captured before the multicast resets it. The pose is adopted AFTER the constraint is gone.
	UGeometryCollectionComponent* HeldGC = Cast<UGeometryCollectionComponent>(GrabbedComponent.Get());

	Multicast_ReleaseGrab();

	if (bHasClientPose && HeldGC)
	{
		UCatPropSyncComponent::AdoptClientReleasePose(HeldGC, FTransform(ClientPropRotation, ClientPropLocation));
	}
}

void ACatBase::Multicast_ReleaseGrab_Implementation()
{
	// Captured before the reset below — the log line is the only place that still
	// wants to name what was being held.
	const FString HeldActor = GrabbedComponent.IsValid()
		? GrabPropName(GrabbedComponent.Get())
		: TEXT("'<already gone>'");

	// Restore the prop's DESIGNED collision-strain setting on THIS machine's Chaos solver —
	// the archetype's value, not a hardcoded true. This used to force it ON, a leftover from
	// before Phase B when the base prop shipped that way; with the base now OFF, a prop that
	// had ever been grabbed became the one kind that could shatter on its own in the solver
	// when dropped, bypassing ForceShatterGC and its Layer-1 collision flip — its chunks kept
	// BLOCKING pawns and pinned a cat in the pile (2-player round, 2026-09-21).
	if (UGeometryCollectionComponent* GCC = Cast<UGeometryCollectionComponent>(GrabbedComponent.Get()))
	{
		const UGeometryCollectionComponent* Designed = Cast<UGeometryCollectionComponent>(GCC->GetArchetype());
		GCC->SetEnableDamageFromCollision(Designed ? Designed->bEnableDamageFromCollision : false);
	}
	if (GrabConstraint)
	{
		GrabConstraint->DestroyComponent();
		GrabConstraint = nullptr;
	}
	bGrabOnAnchor = false;
	bGrabFromBody = false;
	bGrabMouthContact = false;
	if (GrabbedComponent.IsValid())
	{
		GetCapsuleComponent()->IgnoreComponentWhenMoving(GrabbedComponent.Get(), false);
		// The carrier's copy goes back to following the server (after the constraint is gone,
		// so the kinematic switch isn't fighting the tow).
		if (!HasAuthority() && IsLocallyControlled())
		{
			UCatPropSyncComponent::SetLocalCarry(Cast<UGeometryCollectionComponent>(GrabbedComponent.Get()), this, false);
		}
	}
	GrabbedComponent.Reset();
	bIsGrabbing = false;
	RestoreNormalMovementSettings();

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab RELEASE (%s) — %s"),
		*GetName(), GrabRoleTag(this), *HeldActor);
}

void ACatBase::UpdateGrab(float DeltaTime)
{
	if (!bIsGrabbing) return;

	// Local cleanup: if the grabbed actor was destroyed on this machine, tear down
	// the local constraint immediately. No multicast needed — each machine detects
	// destruction independently (GC fracture is simulated per-machine, so the grabbed
	// component can go invalid on a client while the server still holds it).
	if (!GrabbedComponent.IsValid())
	{
		// On a client bIsGrabbing stays true until the server's OnRep lands, so this
		// branch re-enters every tick until then. The constraint only exists on the
		// FIRST of those ticks, which makes it the natural once-per-machine log gate.
		const bool bToreDownConstraint = (GrabConstraint != nullptr);
		bGrabOnAnchor = false;

		if (GrabConstraint)
		{
			GrabConstraint->DestroyComponent();
			GrabConstraint = nullptr;
		}

		if (bToreDownConstraint)
		{
			UE_LOG(LogCatVentures, Log,
				TEXT("[%s] Grab AUTO-RELEASE (%s) — held component destroyed; constraint torn down, movement %s"),
				*GetName(), GrabRoleTag(this),
				(HasAuthority() || IsLocallyControlled()) ? TEXT("restored here") : TEXT("left to OnRep"));
		}

		// bIsGrabbing is replicated gameplay state and keeps ONE owner: the server
		// clears it and clients follow through OnRep_bIsGrabbing. A client clearing it
		// locally would just be overwritten on the next update — and would suppress the
		// very OnRep that restores its movement (a RepNotify doesn't fire when the value
		// arrives already matching).
		if (HasAuthority())
		{
			bIsGrabbing = false;
		}

		// The drag settings were client-PREDICTED on press (see TriggerGrab), so the
		// owner un-predicts them here rather than walking slow until the server notices.
		// Idempotent with the OnRep that follows.
		if (HasAuthority() || IsLocallyControlled())
		{
			RestoreNormalMovementSettings();
		}
		return;
	}

	// Server-authoritative auto-release: if the object drifted too far, the server
	// multicasts the release to all machines. Measured to the prop's REAL position — the GC
	// component stays where the prop was placed, so this used to fire the moment the cat was
	// MaxGrabDistance from the SPAWN spot, and every re-grab after that died in its first frame
	// (each one-frame grab yanked the two machines' copies differently: 25 cm → 284 cm gap).
	// Mouth contact (Fix 2B): the joint's cat end travels to the teeth first, so the drift below measures
	// from where it is NOW.
	if (bGrabMouthContact && GrabConstraint && GrabPullAlpha < 1.0f)
	{
		UpdateGrabPull();
	}

	// From the body (Fix 2) it is how far the grip has been pulled apart: the bitten point on the prop
	// against where the joint holds it (GrabHoldTarget: where it was bitten, or on its way to the teeth) —
	// neither follows the animated head.
	if (HasAuthority())
	{
		const float Dist = bGrabFromBody
			? FVector::Dist(GetActorTransform().TransformPosition(GrabHoldTarget),
				GrabBodyFrame(GrabbedComponent.Get(), GrabbedBone).TransformPosition(GrabPropBite))
			: FVector::Dist(GrabTargetLocation->GetComponentLocation(), GetPropWorldLocation(GrabbedComponent.Get()));

		if (Dist > MaxGrabDistance)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[%s] Grab AUTO-RELEASE (%s) — drift %.0f > %.0f"),
				*GetName(), GrabRoleTag(this), Dist, MaxGrabDistance);
			Multicast_ReleaseGrab();
			return;
		}
	}

	if (bGrabOnAnchor)
	{
		UpdateGrabAnchor(DeltaTime);
	}
}

void ACatBase::UpdateGrabAnchor(float DeltaTime)
{
	// Knobs are constexpr — a smoothing filter, not feel. Correction 0.08 s: long enough to
	// span a move-packet gap, short enough that turns don't visibly lag the cat.
	constexpr float CorrectTime = 0.08f;
	constexpr float SnapDistance = 100.0f;   // teleports, a mantle, a respawn

	if (!GrabAnchor || DeltaTime <= 0.0f) return;
	const FVector CapLoc = GetCapsuleComponent()->GetComponentLocation();
	const FQuat   CapRot = GetCapsuleComponent()->GetComponentQuat();

	// Predict along the cat's velocity (steady between packets — it's the client's reported
	// move velocity), then ease onto the stepping capsule.
	const FVector Predicted = GrabAnchorLoc + GetVelocity() * DeltaTime;
	const float Alpha = 1.0f - FMath::Exp(-DeltaTime / CorrectTime);
	if (FVector::DistSquared(Predicted, CapLoc) > SnapDistance * SnapDistance)
	{
		GrabAnchorLoc = CapLoc;
		GrabAnchorRot = CapRot;
	}
	else
	{
		GrabAnchorLoc = FMath::Lerp(Predicted, CapLoc, Alpha);
		GrabAnchorRot = FQuat::Slerp(GrabAnchorRot, CapRot, Alpha);
	}
	// No teleport flag: a kinematic target, so the solver sees the anchor MOVE and the joint's
	// velocity drive stays continuous.
	GrabAnchor->SetWorldLocationAndRotation(GrabAnchorLoc, GrabAnchorRot);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Sprint Gait (M1, weighty-movement pass) ───────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::OnSprintPressed()  { SetSprinting(true); }
void ACatBase::OnSprintReleased() { SetSprinting(false); }

void ACatBase::SetSprinting(bool bNewSprinting)
{
	if (bIsSprinting == bNewSprinting)
	{
		return;
	}

	// Owner prediction: apply the gait locally right away (same pattern as the
	// grab drag-settings prediction); the server copy follows via RPC/authority.
	bIsSprinting = bNewSprinting;
	ApplyGaitMovementSettings();

	if (!HasAuthority())
	{
		Server_SetSprinting(bNewSprinting);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[%s] Sprint %s"), *GetName(), bNewSprinting ? TEXT("ON") : TEXT("OFF"));
}

void ACatBase::Server_SetSprinting_Implementation(bool bNewSprinting)
{
	bIsSprinting = bNewSprinting;
	ApplyGaitMovementSettings();
}

void ACatBase::OnRep_bIsSprinting()
{
	ApplyGaitMovementSettings();
}

void ACatBase::ApplyGaitMovementSettings()
{
	// Drag settings own the CMC during a grab; RestoreNormalMovementSettings
	// re-applies the current gait on release.
	if (bIsGrabbing)
	{
		return;
	}

	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->MaxWalkSpeed = bIsSprinting ? SprintMaxWalkSpeed : MovementMaxWalkSpeed;
		CMC->RotationRate = FRotator(0.0f, bIsSprinting ? SprintRotationRateYaw : MovementRotationRateYaw, 0.0f);
	}
}

void ACatBase::ApplyDragMovementSettings()
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->MaxWalkSpeed              = DragWalkSpeed;
		CMC->bOrientRotationToMovement = false;
	}
}

void ACatBase::RestoreNormalMovementSettings()
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		CMC->MaxWalkSpeed              = bIsSprinting ? SprintMaxWalkSpeed : MovementMaxWalkSpeed;
		CMC->bOrientRotationToMovement = true;
	}
}

void ACatBase::OnRep_bIsGrabbing()
{
	if (bIsGrabbing)
		ApplyDragMovementSettings();
	else
		RestoreNormalMovementSettings();
}

// ══════════════════════════════════════════════════════════════════════════
// ── Replication Boilerplate ─────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);

	DOREPLIFETIME(ACatBase, SpeedType);
	DOREPLIFETIME(ACatBase, MovementStage);
	DOREPLIFETIME(ACatBase, JumpPhase);
	DOREPLIFETIME_CONDITION(ACatBase, bGoTurn, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoPivot, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, PivotProgress, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, PivotAngleDeg, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bPivotLeft, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoSkid, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, SkidProgress, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoStartStep, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, StartProgress, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoMantle, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, MantleProgress, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bMantleVault, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, MantleLedgeHeight, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoWallAttach, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bGoWallKick, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bWallKickRight, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, bWallKickArcPhase, COND_SkipOwner);
	DOREPLIFETIME_CONDITION(ACatBase, TurnRateAnim, COND_SkipOwner);
	DOREPLIFETIME(ACatBase, bIsGrabbing);
	DOREPLIFETIME(ACatBase, bIsSprinting);
}

void ACatBase::PossessedBy(AController* NewController)
{
	Super::PossessedBy(NewController);
	ForceWalkingMovementMode();
}

void ACatBase::UnPossessed()
{
	// The pawn OUTLIVES the controller here, which is what makes this the case that bites:
	// every CMC override is restored only by its own tick path, and those paths stop when
	// the input driving them does. An unpossessed cat mid-mantle keeps MOVE_Flying and
	// floats; mid-stop it brakes at StopBrakingDeceleration forever (BB-16).
	RestoreAllCMCOverrides();
	Super::UnPossessed();
}

void ACatBase::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	// A cat that leaves the game (its player quit or dropped) is destroyed straight from
	// APlayerController::Destroyed, with no UnPossessed first. Let go of what it holds through the
	// normal release, so the server's copy of the prop gets its designed collision-strain setting
	// back and its tow torn down, instead of the joint simply vanishing with the cat (2026-12-19).
	if (EndPlayReason == EEndPlayReason::Destroyed && HasAuthority())
	{
		ForceReleaseGrab();
	}

	// Belt-and-braces next to UnPossessed: on a plain Destroy the CMC dies with the pawn,
	// but level transitions and seamless travel can carry a pawn across, and this also
	// stops a live takeover driving SetActorLocation into teardown.
	RestoreAllCMCOverrides();
	Super::EndPlay(EndPlayReason);
}

void ACatBase::RestoreAllCMCOverrides()
{
	// Impact reactions sit ABOVE traversal in precedence (impact plan §7), so their
	// abort runs first of all. CONTRACT (plan §2, v1.2): AbortAllImpactReactions
	// touches ONLY impact-owned state — it must not clear or write any flag the
	// traversal or grounded restores below consult, because this chain's ordering
	// is deliberate and an early write here would re-introduce the BB-16
	// stranded-override class.
	if (ImpactResponse)
	{
		ImpactResponse->AbortAllImpactReactions();
	}

	// Traversal owns its own takeovers (movement mode, the rebound friction window, the
	// wall-kick yaw hold) — the component is the single restore point for all of them,
	// per the growth-watch decision. Run it FIRST among movement owners: its aborts hand
	// back the movement mode the grounded restores below assume.
	if (Traversal)
	{
		Traversal->AbortAllTraversal();
	}

	// Grounded systems: clear the owning flags BEFORE restoring, because the restores
	// consult them — ApplyStopBraking(false) re-asserts the pivot boost if bIsPivoting is
	// still set, which would leave exactly the override this function exists to clear.
	bIsPivoting      = false;
	bPivotRollout    = false;   // no CMC override of its own, but it redirects Move() — never strand it
	bIsTurnThenGo    = false;   // same class as bPivotRollout: holds Move()'s input back
	bTurnThenGoReleaseEdge = false;
	bIsStopping      = false;
	bIsStartCoiling  = false;
	bIsStartBursting = false;
	ApplyStopBraking(false);
	ApplyPivotBraking(false);
	ApplyStartBurstAccel(false);

	// Grab: the CMC half only. The constraint is a component and dies with the pawn, and
	// tearing down a live grab here would be a gameplay decision, not a restore.
	RestoreNormalMovementSettings();

	// Anim flags of the same class: each is set on a reliable enter edge and cleared on
	// the matching exit, so a stranded state freezes the scrub pose on every proxy.
	if (HasAuthority())
	{
		bGoPivot      = false;
		bGoSkid       = false;
		bGoStartStep  = false;
	}
}

void ACatBase::OnRep_PlayerState()
{
	Super::OnRep_PlayerState();
	ForceWalkingMovementMode();

	// Re-add mapping context — BeginPlay may have run before PlayerState replicated.
	if (const APlayerController* PC = Cast<APlayerController>(Controller))
	{
		if (UEnhancedInputLocalPlayerSubsystem* Subsystem =
			ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()))
		{
			Subsystem->AddMappingContext(DefaultMappingContext, 0);
		}
	}
}

void ACatBase::ForceWalkingMovementMode()
{
	if (UCharacterMovementComponent* CMC = GetCharacterMovement())
	{
		if (CMC->MovementMode == MOVE_None)
		{
			CMC->SetMovementMode(MOVE_Walking);
		}
	}
}

// ── OnRep Stubs ─────────────────────────────────────────────────────────
void ACatBase::OnRep_SpeedType()      {}
void ACatBase::OnRep_MovementStage()  {}
void ACatBase::OnRep_JumpPhase()
{
	OnJumpPhaseChanged.Broadcast(JumpPhase);
}

// ══════════════════════════════════════════════════════════════════════════
// ── UpdateAnimationStates ───────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::UpdateAnimationStates()
{
	const UCharacterMovementComponent* CMC = GetCharacterMovement();
	if (!CMC)
	{
		return;
	}

	// (a) Speed — 2D velocity magnitude (XY only, matching CharBP_Base)
	FVector Velocity2D = GetVelocity();
	Velocity2D.Z = 0.0f;
	Speed = Velocity2D.Size();

	// (b) HasMovementInput — derived from acceleration
	bHasMovementInput = CMC->GetCurrentAcceleration().SizeSquared() > KINDA_SMALL_NUMBER;

	// (c) IsOnGround
	bIsOnGround = CMC->IsMovingOnGround();

	// (d) IsFalling
	bIsFalling = CMC->IsFalling();

	// (e) MovementStage
	if (CMC->MovementMode == MOVE_Swimming)
	{
		MovementStage = ECatMovementStage::Swimming;
	}
	else if (bIsOnGround)
	{
		MovementStage = ECatMovementStage::OnGround;
	}
	else
	{
		MovementStage = ECatMovementStage::InAir;
	}

	// (e2) Jump phase — tick-driven phase transitions
	UpdateJumpPhase(DeltaTimeCached);

	// (f) SpeedType — threshold chain on ABSOLUTE speed (M1 gait pass). With sprint,
	// MaxWalkSpeed is gait-dependent, so normalizing by it would reclassify a full
	// trot (400/400 = 1.0) as Run. Absolute thresholds derived from the two gait
	// speeds agree on every machine regardless of the local CMC state:
	// Run is only reachable while sprinting; a full plain-W trot stays Trot.
	const float RunSpeedThreshold  = SprintMaxWalkSpeed * 0.8f;     // 520 at defaults
	const float TrotSpeedThreshold = MovementMaxWalkSpeed * 0.6f;   // 240 at defaults

	if (Speed >= RunSpeedThreshold)
	{
		SpeedType = ECatMoveType::Run;
	}
	else if (Speed >= TrotSpeedThreshold)
	{
		SpeedType = ECatMoveType::Trot;
	}
	else if (bHasMovementInput)
	{
		SpeedType = ECatMoveType::Walk;
	}
	else
	{
		SpeedType = ECatMoveType::Idle;
	}

	// (f2)–(f4): Aim yaw & turn detection — local only.
	// Simulated proxies and server copies of client pawns have no valid
	// ControlRotation; these values would be garbage and trigger false
	// Turn states / ghost rotation.
	if (IsLocallyControlled())
	{
		// (f2) AimYaw / AimPitch — only valid with a local controller
		const FRotator ControlRot = GetControlRotation();
		AimYaw   = FRotator::NormalizeAxis(ControlRot.Yaw - GetActorRotation().Yaw);
		AimPitch = FRotator::NormalizeAxis(ControlRot.Pitch);

		// Head-look target (the AnimX pack's two modes — see ECatHeadLook). AimYaw/AimPitch
		// stay the raw camera-vs-body angles (the turn systems and the logs read them);
		// the *Clamped pair is what the head is asked to do.
		//   CameraDirection: look where the camera looks, through the FULL ±180 sweep the
		//     aim clips bake (the old ±90 clamp left the head parked sideways once free
		//     orbit let the camera travel past the shoulder).
		//   AtCamera: look at the camera itself = the opposite direction, pitch mirrored.
		const float AbsAimYaw = FMath::Abs(AimYaw);
		if (HeadLookMode == ECatHeadLook::AtCamera)
		{
			AimYawClamped   = FRotator::NormalizeAxis(AimYaw + 180.0f);
			AimPitchClamped = FMath::Clamp(-AimPitch, -90.0f, 90.0f);
			// Pack: slow while the camera is behind (the head is fading in), quicker round the front.
			HeadLookYawInterpSpeed = FMath::GetMappedRangeValueClamped(
				FVector2D(0.0f, 120.0f), FVector2D(2.0f, 5.0f), AbsAimYaw);
		}
		else
		{
			AimYawClamped   = FMath::Clamp(AimYaw, -180.0f, 180.0f);
			AimPitchClamped = FMath::Clamp(AimPitch, -90.0f, 90.0f);
			// Pack: snappy for a small glance, slow for a look over the shoulder.
			HeadLookYawInterpSpeed = FMath::GetMappedRangeValueClamped(
				FVector2D(0.0f, 120.0f), FVector2D(10.0f, 2.0f), AbsAimYaw);
		}

		// Camera-idle clock for the head-look relax (HeadLookCameraIdleTime).
		if (ControlRot.Equals(HeadLookLastControlRot, 0.01f))
		{
			HeadLookCameraIdleSeconds += DeltaTimeCached;
		}
		else
		{
			HeadLookCameraIdleSeconds = 0.0f;
			HeadLookLastControlRot    = ControlRot;
		}

		// (f2b) Moving pivot — at speed, a hard sustained steer plants the cat and turns
		// it with footwork (sets SpeedType=Turn + PivotTurnRateTarget). Runs BEFORE
		// UpdateTurnInPlace: its SpeedType write gates turn-in-place off, and the shared
		// interp/RPC block there carries its footwork + yaw to the other machines.
		UpdateMovingPivot();

		// (f2c) Weighty stop — input release at speed swaps to constant-deceleration
		// braking for a real run-out + plant. Runs AFTER the pivot: a pivot supersedes,
		// and its input suppression must not read as a release here.
		UpdateWeightyStop();

		// (f2d) Weighty start — a fresh sprint start from near-standstill coils then
		// bursts (launch-step); also arms the M4 fresh-input ramp for plain starts.
		UpdateWeightyStart();

		// (f3) Turn-In-Place — when idle, procedurally rotate the body toward the camera
		// and drive the BS1_Cat_Turn footwork (sets SpeedType=Turn, bGoTurn, TurnRateAnim).
		UpdateTurnInPlace();

		UE_LOG(LogCatVentures, Verbose, TEXT("[%s] AimYaw: %.1f | TurningInPlace: %d"),
			*GetName(), AimYaw, bIsTurningInPlace);
	}
	else
	{
		// ── Non-local (server copy of client pawn + all simulated proxies) ──
		// bGoTurn is the authoritative replicated signal. Force SpeedType = Turn
		// regardless of local velocity noise — proxy Speed can flicker above the
		// Walk threshold (40 cm/s) due to network micro-corrections, which would
		// otherwise override the turn state every other frame causing animation pops.
		if (bGoTurn && MovementStage == ECatMovementStage::OnGround)
		{
			SpeedType = ECatMoveType::Turn;
		}

		// Smooth pursuit of the owning client's RPC'd turn yaw (server copies only —
		// bHasClientTurnTarget is set exclusively by the Server RPCs, so this is inert on
		// simulated proxies, whose rotation arrives via movement replication instead).
		// EXPONENTIAL smoothing, deliberately NOT a fixed-rate chase: a pursuit faster
		// than the real 150°/s catches each ~5° RPC step and stalls until the next one
		// (move-stop-move = the jitter in the 2026-07-06 MP retest). Velocity proportional
		// to remaining error stays continuous; the few degrees of steady-state lag are
		// invisible on a remote cat, and the reliable final yaw closes it at turn end.
		// Cat Feel (2026-12-22): once the guest is walking again its input owns the body. A target it had not quite
		// reached by then was never given up, and the host saw the guest run sideways, pulled back to an old facing.
		if (bHasClientTurnTarget && !bGoTurn && CatFeel::IsOn() && GetCharacterMovement()
			&& GetCharacterMovement()->GetCurrentAcceleration().SizeSquared2D() > 1.0f)
		{
			bHasClientTurnTarget = false;
		}
		if (bHasClientTurnTarget)
		{
			constexpr float PursuitInterpSpeed = 12.0f;
			const float CurYaw = GetActorRotation().Yaw;
			const float ErrDeg = FRotator::NormalizeAxis(ClientTurnTargetYaw - CurYaw);
			const float NewYaw = CurYaw + ErrDeg * FMath::Clamp(PursuitInterpSpeed * DeltaTimeCached, 0.0f, 1.0f);
			SetActorRotation(FRotator(0.0f, NewYaw, 0.0f));
			if (!bGoTurn && FMath::Abs(FRotator::NormalizeAxis(NewYaw - ClientTurnTargetYaw)) < 0.1f)
			{
				bHasClientTurnTarget = false;
			}
		}
	}

	UE_LOG(LogCatVentures, Verbose, TEXT("[%s] Tick — Speed: %.1f | Sprint: %d | SpeedType: %d | HasInput: %d | OnGround: %d"),
		*GetName(), Speed, (int32)bIsSprinting, (int32)SpeedType, bHasMovementInput, bIsOnGround);
}

// ══════════════════════════════════════════════════════════════════════════
// ── UpdateCosmeticInterpolation ───────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::UpdateCosmeticInterpolation(float DeltaTime)
{
	// ── (A) Breath ────────────────────────────────────────────────────
	// Idle breathing: strongest when standing still, eased out as the cat
	// gains speed (the locomotion anims already carry their own body motion).
	// (Was previously panting-after-exertion gated on TimeInRun, which left
	//  the idle pose frozen — TimeInRun is now unused; drop it on the next
	//  full rebuild rather than churn reflection data during live iteration.)
	AlphaPlayBreath = FMath::GetMappedRangeValueClamped(
		FVector2D(10.0f, 200.0f), FVector2D(1.0f, 0.0f), Speed);
	AlphaPlayBreathInterp = FMath::FInterpTo(AlphaPlayBreathInterp, AlphaPlayBreath, DeltaTime, 4.0f);

	// ── (B) Aim Interp ────────────────────────────────────────────────
	AlphaAim = FMath::GetMappedRangeValueClamped(FVector2D(0.0f, 800.0f), FVector2D(1.0f, 0.0f), Speed);
	// Wall states kill the head-look: the aim is a ground-locomotion layer, and at
	// cling speeds it sat at FULL weight pinning the head toward the camera through
	// the authored wall poses and the kick's in-pose twist (mannequin read, round 4
	// 2026-08-01). The interp below fades it, so engage/release are smooth.
	if (bGoWallAttach || bGoWallKick)
	{
		AlphaAim = 0.0f;
	}

	// Head-look mode rules (the AnimX pack's, decoded 2026-11-29 — see ECatHeadLook and
	// the "Head Look" knobs). Owner-local: only this machine has the camera. Each rule
	// only ever LOWERS the weight; the interp below turns every switch into a fade.
	float YawInterpSpeed = 5.0f;
	if (IsLocallyControlled())
	{
		YawInterpSpeed = HeadLookYawInterpSpeed;
		const float AbsAimYaw = FMath::Abs(AimYaw);
		switch (HeadLookMode)
		{
		case ECatHeadLook::Off:
			AlphaAim = 0.0f;
			break;

		case ECatHeadLook::CameraDirection:
			// Camera in front of the cat: the neutral head already faces it — and asking
			// for 140°+ would park the head over the cat's own back.
			if (AbsAimYaw > HeadLookFrontCutoffAngle)
			{
				AlphaAim = 0.0f;
			}
			// Zoomed far out the glance is unreadable and the pack drops it.
			if (HeadLookMaxBoomLength > 0.0f && CameraBoom
				&& CameraBoom->TargetArmLength > HeadLookMaxBoomLength)
			{
				AlphaAim = 0.0f;
			}
			break;

		case ECatHeadLook::AtCamera:
			// Camera directly behind: a cat cannot look straight back over itself.
			// Standing only — a moving cat watches where it is going.
			if (AbsAimYaw <= HeadLookBehindCutoffAngle || Speed > 10.0f)
			{
				AlphaAim = 0.0f;
			}
			break;
		}

		// The body is turning under the head (turn-then-go, pivot): mostly let it go.
		if (bIsTurningInPlace || bIsPivoting)
		{
			AlphaAim *= HeadLookTurnScale;
		}

		// Nobody has moved the camera for a while: the head relaxes; it wakes with the camera.
		if (HeadLookCameraIdleTime > 0.0f && HeadLookCameraIdleSeconds > HeadLookCameraIdleTime)
		{
			AlphaAim = 0.0f;
		}
	}

	// Mouth contact (Fix 2B): while the cat holds something its head goes to it — turned and bowed toward the
	// prop's bitten point (on THIS machine's copy) through the same head-look clips. Every machine, every cat:
	// unlike camera head-look it is not the owner's alone. On letting go, camera head-look (a remote cat's
	// neutral head) blends back in over GrabHeadReleaseSpeed.
	float YawTarget = AimYawClamped, PitchTarget = AimPitchClamped;
	float AlphaSpeed = 2.0f, PitchSpeed = 5.0f;
	{
		const bool bHeadToProp = bIsGrabbing && bGrabMouthContact && GrabbedComponent.IsValid();
		if (bHeadToProp)
		{
			const FVector Bite = GetActorTransform().InverseTransformPosition(
				GrabBodyFrame(GrabbedComponent.Get(), GrabbedBone).TransformPosition(GrabPropBite));
			FVector Teeth;
			MouthTeethAt(Bite, GrabHeadPitch, GrabHeadYaw, Teeth);
		}
		GrabHeadBlend = FMath::FInterpTo(GrabHeadBlend, bHeadToProp ? 1.0f : 0.0f, DeltaTime,
			bHeadToProp ? GrabHeadEngageSpeed : GrabHeadReleaseSpeed);
		if (GrabHeadBlend > KINDA_SMALL_NUMBER)
		{
			// The camera's aim counts only as much as camera head-look is showing (AlphaAim = its rules' weight
			// here): with the camera behind a standing cat that weight is 0 while its aim still says "180", and a
			// plain blend of the two angles swung the head out sideways on every take and let-go.
			const float CamWeight  = (1.0f - GrabHeadBlend) * AlphaAim;
			const float GrabWeight = GrabHeadBlend;
			const float Total      = CamWeight + GrabWeight;
			YawTarget      = (CamWeight * AimYawClamped   + GrabWeight * GrabHeadYaw)   / Total;
			PitchTarget    = (CamWeight * AimPitchClamped + GrabWeight * GrabHeadPitch) / Total;
			YawInterpSpeed = FMath::Lerp(YawInterpSpeed, GrabHeadEngageSpeed, GrabHeadBlend);
			PitchSpeed     = FMath::Lerp(PitchSpeed, GrabHeadEngageSpeed, GrabHeadBlend);
			AlphaSpeed     = FMath::Lerp(AlphaSpeed, GrabHeadEngageSpeed, GrabHeadBlend);
			if (!bGoWallAttach && !bGoWallKick)
			{
				AlphaAim = FMath::Min(Total, 1.0f);
			}
			// A head that is not showing yet is put straight onto its new aim, so it never sweeps round into view.
			if (AlphaAimInterp < 0.05f)
			{
				AimYawInterp   = YawTarget;
				AimPitchInterp = PitchTarget;
			}
		}
	}

	AlphaAimInterp = FMath::FInterpTo(AlphaAimInterp, AlphaAim, DeltaTime, AlphaSpeed);
	AimYawInterp = FMath::FInterpTo(AimYawInterp, YawTarget, DeltaTime, YawInterpSpeed);
	AimPitchInterp = FMath::FInterpTo(AimPitchInterp, PitchTarget, DeltaTime, PitchSpeed);

	// BS1_Cat_Aim inputs (kit AnimBP wiring: the aim clips bake the yaw sweep into their
	// timeline, so yaw scrubs NormalizedTime while pitch is the blend axis). Kit ranges:
	// yaw-max 180° → 0..1 (0.5 centered), pitch-max 60° → −1..+1. Non-local pawns keep
	// AimYaw/PitchInterp at 0 (no valid ControlRotation), so proxies hold a neutral head —
	// except while their cat holds something (the mouth-contact head above).
	AimBSYawTime = FMath::GetMappedRangeValueClamped(
		FVector2D(-180.0f, 180.0f), FVector2D(0.0f, 1.0f), AimYawInterp);
	AimBSPitch = FMath::GetMappedRangeValueClamped(
		FVector2D(-60.0f, 60.0f), FVector2D(-1.0f, 1.0f), AimPitchInterp);

	// ── (B1b) Jump rise scrub ─────────────────────────────────────────
	// 0→1 over the EXPECTED RISE TIME while in Launch; the ABP's Jump_Launch evaluators
	// scrub each clip's rise portion with it. Runs on every non-dedicated machine.
	// TIME-based, deliberately NOT height-based (2026-07-06): a height scrub is physically
	// exact but unreadable — the variable-height hold front-loads ~half the height into
	// 0.18 s, so the push-off frames flashed by as a "little leg jut" and the clip parked
	// in its airborne tuck (read as instant falling — Sean). Motion needs uniform screen
	// time; taps simply exit the state before the clip finishes and blend to Apex.
	{
		// 0..0.425 = anticipation coil (clip share of the crouch: 0.51/1.2), 0.425..1 = rise.
		constexpr float CoilShare = 0.425f;
		if (JumpPhase == ECatJumpPhase::Launch)
		{
			if (!bJumpRiseTracking)
			{
				JumpRiseStartZ = GetActorLocation().Z;   // kept for the per-jump rise log
				bJumpRiseTracking = true;
			}
			// Full-hold launch duration, derived from the jump knobs (2026-11-29 speed + jump
			// test; was the measured constant 0.53 — 0.18 + 700 / (980 x 2.0) = 0.537 at the
			// 2026-06 values) so a retimed jump keeps the clip spread over its real rise.
			const float RisingGravity = FMath::Max(
				FMath::Abs(GetWorld() ? GetWorld()->GetGravityZ() : -980.0f) * GravityScaleRising, 1.0f);
			const float ExpectedRiseTime = FMath::Max(
				JumpMaxHoldTimeTuning + JumpLaunchVelocity / RisingGravity, 0.05f);
			JumpRiseProgress = CoilShare
				+ (1.0f - CoilShare) * FMath::Clamp(JumpAirTime / ExpectedRiseTime, 0.0f, 1.0f);
		}
		else if (JumpPhase == ECatJumpPhase::None && JumpAnticipationTimer > 0.0f)
		{
			bJumpRiseTracking = false;
			JumpRiseProgress = CoilShare
				* (1.0f - JumpAnticipationTimer / FMath::Max(JumpAnticipationDuration, 0.01f));
		}
		else
		{
			if (bJumpRiseTracking && JumpPhase == ECatJumpPhase::Apex)
			{
				// One line per jump at the Launch→Apex hand-off — Sean reads feel, this
				// reads the numbers behind it (rise height/time and how much of the clip
				// scrub was consumed) from the log after a PIE session.
				UE_LOG(LogCatVentures, Log, TEXT("[%s] JumpRise: %.1f cm in %.2f s | scrub progress at apex %.2f"),
					*GetName(), GetActorLocation().Z - JumpRiseStartZ, JumpAirTime, JumpRiseProgress);
			}
			bJumpRiseTracking = false;
			// Hold 1 through Apex/Fall (the Launch state may still be blending out); reset
			// once grounded so the next hop starts from the clip's rise start.
			if (JumpPhase == ECatJumpPhase::None || JumpPhase == ECatJumpPhase::Land)
			{
				JumpRiseProgress = 0.0f;
			}
			else
			{
				JumpRiseProgress = 1.0f;
			}
		}
	}

	// ── (B2) Additive idle life — blink & ear-twitch pulses ──────────
	// Kit cadence (CharBP_Base "Idles & Add Anim" config, verified 2026-07-06): blink every
	// 3–7 s, ear twitch every 6–12 s, three equal-chance ear clips never repeated back-to-back.
	// Each machine rolls its own randomness — cosmetic divergence between clients is fine
	// (same policy as Geometry Collection debris).
	{
		constexpr float BlinkIntervalMin = 3.0f, BlinkIntervalMax = 7.0f;
		constexpr float EarsIntervalMin  = 6.0f, EarsIntervalMax  = 12.0f;
		constexpr int32 NumEarsClips = 3;
		// Must outlive one anim update but end before the SM's auto-return transition
		// finishes (shortest ears clip is 0.6 s), or the state would immediately retrigger.
		constexpr float PulseDuration = 0.2f;

		if (!bAdditiveTimersSeeded)
		{
			BlinkCountdown = FMath::FRandRange(0.0f, BlinkIntervalMax);
			EarsCountdown  = FMath::FRandRange(0.0f, EarsIntervalMax);
			bAdditiveTimersSeeded = true;
		}

		if (BlinkPulseRemaining > 0.0f)
		{
			BlinkPulseRemaining -= DeltaTime;
			if (BlinkPulseRemaining <= 0.0f)
			{
				bPlayBlink = false;
			}
		}
		else if ((BlinkCountdown -= DeltaTime) <= 0.0f)
		{
			bPlayBlink = true;
			BlinkPulseRemaining = PulseDuration;
			BlinkCountdown = FMath::FRandRange(BlinkIntervalMin, BlinkIntervalMax);
		}

		if (EarsPulseRemaining > 0.0f)
		{
			EarsPulseRemaining -= DeltaTime;
			if (EarsPulseRemaining <= 0.0f)
			{
				bPlayEarsTwitch = false;
			}
		}
		else if ((EarsCountdown -= DeltaTime) <= 0.0f)
		{
			// Pick a different clip than last time (kit "Get Random Index without repetitions").
			IndexEars = (IndexEars + FMath::RandRange(1, NumEarsClips - 1)) % NumEarsClips;
			bPlayEarsTwitch = true;
			EarsPulseRemaining = PulseDuration;
			EarsCountdown = FMath::FRandRange(EarsIntervalMin, EarsIntervalMax);
		}
	}

	// ── (C) PlayRate Interp ───────────────────────────────────────────
	// 2026-11-29 (feel audit, paw slide): PlayRate / PlayRateInterp were reserved and never
	// written. They now carry the playback rate of the Turn state's BS1_Cat_Turn FOOTWORK
	// (the ABP feeds PlayRateInterp to that blendspace player's PlayRate pin).
	// Why: the footwork is authored for TurnFootworkAuthoredDegPerSec of body turn at full
	// deflection (Turn-90 = 90 deg in its 1.0 s), played at 1x while the turn-then-go
	// rotates the body at TurnThenGoSpeedDegPerSec — at 220 the planted paws were dragged
	// ~130 deg/s. Both the clip's turn and the blend axis scale with TurnRateAnim, so the
	// rate that matches is one constant: turn speed / authored speed, capped at
	// TurnFootworkMaxPlayRate (past ~1.5x the stepping reads as frantic — the July pivot
	// finding). Derived on EVERY machine from replicated flags + the knobs, so proxies
	// agree with no new replication. The June follow-the-camera mode keeps its 1x.
	PlayRate = 1.0f;
	if (bGoTurn && !bGoPivot && !bTurnInPlaceFollowsCamera)
	{
		PlayRate = FMath::Clamp(
			TurnGoRate() / FMath::Max(TurnFootworkAuthoredDegPerSec, 1.0f),
			0.25f, FMath::Max(TurnFootworkMaxPlayRate, 0.25f));
	}
	PlayRateInterp = FMath::FInterpTo(PlayRateInterp, PlayRate, DeltaTime, 15.0f);

	// ── (D) Locomotion Lean ──────────────────────────────────────────
	// Banked turn lean from the SIGNED ANGLE between where the cat is moving
	// (velocity) and where the player is steering (input acceleration). Unlike a
	// yaw-RATE signal, this persists through the whole turn — when you tap A/D the
	// input snaps to the new direction while the body catches up, so a sustained
	// angle (and thus a sustained, blended lean) holds until velocity realigns.
	// Positive = steering right of current motion. Zeroed during Turn/Idle.
	{
		FVector Vel = GetVelocity();
		FVector InputAccel = GetCharacterMovement()
			? GetCharacterMovement()->GetCurrentAcceleration() : FVector::ZeroVector;
		Vel.Z = 0.0f; InputAccel.Z = 0.0f;

		float RawLean = 0.0f;
		if (Vel.SizeSquared() > 100.0f && InputAccel.SizeSquared() > 1.0f)
		{
			const FVector VelDir   = Vel.GetSafeNormal();
			const FVector InputDir = InputAccel.GetSafeNormal();
			const float Dot   = FVector::DotProduct(VelDir, InputDir);
			const float SignZ = FVector::CrossProduct(VelDir, InputDir).Z;   // + = input right of motion
			const float AngleDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Dot, -1.0f, 1.0f)))
				* FMath::Sign(SignZ);
			// 60° of steering offset maps to full lean (±1)
			RawLean = FMath::GetMappedRangeValueClamped(FVector2D(-60.0f, 60.0f), FVector2D(-1.0f, 1.0f), AngleDeg);
		}
		// Cat Feel (2026-12-22): the angle above is spent long before the body has turned, so the turning clips let go
		// half way round. The body's real turn rate lasts exactly as long as the turn, on every machine.
		const bool bFeel = CatFeel::IsOn();
		if (bFeel)
		{
			RawLean = FMath::Clamp(FeelTurnRate / FMath::Max(FeelFullLeanTurnRate, 1.0f), -1.0f, 1.0f);
		}

		// Gate: only lean while actually moving, never during Turn or Idle
		const bool bShouldLean = (Speed > 10.0f)
			&& (SpeedType != ECatMoveType::Turn)
			&& (SpeedType != ECatMoveType::Idle);
		const float TargetLean = bShouldLean ? RawLean : 0.0f;
		// Fast attack while steering, slower decay to bleed the bank out smoothly.
		const float LeanInterpSpeed = bShouldLean ? (bFeel ? 14.0f : 8.0f) : 3.0f;
		LeanAmount = FMath::FInterpTo(LeanAmount, TargetLean, DeltaTime, LeanInterpSpeed);

		UE_LOG(LogCatVentures, Verbose, TEXT("[%s] Lean -- Raw: %.3f | Final: %.3f | Gate: %d"),
			*GetName(), RawLean, LeanAmount, bShouldLean);
	}

	// ── (E) Longitudinal weight lean (accel / decel) ──────────────────
	// The body pitches into acceleration and braces back on deceleration. Driven by a
	// spring-damper (not a plain interp) so a hard stop overshoots past neutral and settles —
	// that overshoot is what reads as mass. Target is the signed change in speed, normalized
	// by the reference acceleration. Steady cruising -> accel ~0 -> lean settles to 0.
	{
		const float SafeDT = FMath::Max(DeltaTime, 0.001f);
		const float Accel = (Speed - PreviousLeanSpeed) / SafeDT;   // cm/s^2, signed
		PreviousLeanSpeed = Speed;

		const float Ref = (AccelLeanReference > KINDA_SMALL_NUMBER)
			? AccelLeanReference
			: (GetCharacterMovement() ? FMath::Max(GetCharacterMovement()->MaxAcceleration, 1.0f) : 1.0f);
		const float Target = FMath::Clamp(Accel / Ref, -1.0f, 1.0f);

		// Semi-implicit spring-damper toward Target. The integration step is CLAMPED
		// (2026-07-06 MP pass): a frame hitch making Damping×dt exceed 1 flips the
		// velocity's sign and grows it — the spring explodes, slams into the ±1.5 rail,
		// and the old clamp kept the position but not the velocity, parking the lean at
		// full bow forever (the "stuck landing pose" that survived every slope fix;
		// AccelLeanAmount read ±1.5 standing still on both machines). Rails now also
		// zero the velocity (anti-windup).
		const float SpringDT = FMath::Min(SafeDT, 1.0f / 30.0f);
		AccelLeanVelocity += (Target - AccelLeanAmount) * AccelLeanStiffness * SpringDT;
		AccelLeanVelocity -= AccelLeanVelocity * FMath::Min(AccelLeanDamping * SpringDT, 0.9f);
		AccelLeanAmount   += AccelLeanVelocity * SpringDT;
		if (FMath::Abs(AccelLeanAmount) >= 1.5f)
		{
			AccelLeanAmount   = FMath::Clamp(AccelLeanAmount, -1.5f, 1.5f);
			AccelLeanVelocity = 0.0f;
		}

		UE_LOG(LogCatVentures, Verbose, TEXT("[%s] AccelLean -- Accel: %.0f | Target: %.3f | Lean: %.3f"),
			*GetName(), Accel, Target, AccelLeanAmount);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── UpdateLandCushion ─────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// Damped vertical spring on the mesh's relative Z (AnimX pass Step 4 — the code
// replacement for the kit's HeightFixer physics rig). Landed() injects a downward
// velocity scaled by impact speed; this integrates the spring back to rest. The dip
// pushes the paws into the ground, and the upward-only foot IK (which runs right
// after this, same frame) snap-lifts them onto the surface — so the BODY dips while
// the PAWS stay planted and the legs visibly compress like springs taking the weight.
// Cosmetic and local: runs on every non-dedicated machine, never replicated.
void ACatBase::UpdateLandCushion(float DeltaTime)
{
	USkeletalMeshComponent* MeshComp = GetMesh();
	if (!MeshComp) return;

	// ── (A) Landing impulse spring ────────────────────────────────────
	if (!bEnableLandCushion
		|| (FMath::Abs(MeshCushionOffset) < 0.01f && FMath::Abs(MeshCushionVelocity) < 0.1f))
	{
		MeshCushionOffset = MeshCushionVelocity = 0.0f;
	}
	else
	{
		// Semi-implicit damped spring toward offset 0. Integration step clamped like the
		// accel-lean spring (2026-07-06): at a frame-hitch dt, ω²·dt explodes the update.
		const float CushionDT = FMath::Min(DeltaTime, 1.0f / 30.0f);
		const float W = LandCushionFrequency;
		const float Accel = (-W * W * MeshCushionOffset) - (2.0f * LandCushionDampingRatio * W * MeshCushionVelocity);
		MeshCushionVelocity += Accel * CushionDT;
		MeshCushionOffset = FMath::Clamp(MeshCushionOffset + MeshCushionVelocity * CushionDT,
		                                 -LandCushionMaxDip, LandCushionMaxDip * 0.25f);
	}

	// ── (B) Continuous slope ground-conform (kit HeightFixer role, 2026-07-06) ──
	// On an incline the capsule touches the slope uphill of its center, leaving the mesh
	// hanging above the surface directly below — the "cat floats on ramps" gap. Trace
	// under the capsule bottom and ease the mesh down onto the surface (drop only; on
	// flat ground the gap is ~0 and this stays inert). Runs before UpdateFootIK so the
	// paw solve and the spine control points see the conformed body height this frame.
	{
		constexpr float ConformMaxDrop = 10.0f;
		constexpr float ConformInterpSpeed = 8.0f;
		float ConformTarget = 0.0f;
		const UCapsuleComponent* Capsule = GetCapsuleComponent();
		if (bIsOnGround && Capsule && GetWorld())
		{
			const float CapsuleBottomZ = GetActorLocation().Z - Capsule->GetScaledCapsuleHalfHeight();
			const FVector Center = GetActorLocation();
			FHitResult Hit;
			FCollisionQueryParams Params(FName(TEXT("CatGroundConform")), false, this);
			if (GetWorld()->LineTraceSingleByChannel(Hit,
				FVector(Center.X, Center.Y, CapsuleBottomZ + 20.0f),
				FVector(Center.X, Center.Y, CapsuleBottomZ - ConformMaxDrop - 20.0f),
				ECC_Visibility, Params))
			{
				// Discontinuity rejection (2026-07-06): a gap LARGER than the conformable
				// range means a ledge/edge under the capsule center, not a slope — clamping
				// it sank the cat 10 cm into every platform lip. Conform only within range.
				const float Delta = Hit.ImpactPoint.Z - CapsuleBottomZ;
				ConformTarget = (Delta >= -ConformMaxDrop) ? FMath::Min(Delta, 0.0f) : 0.0f;
			}
		}
		MeshGroundConformZ = FMath::FInterpTo(MeshGroundConformZ, ConformTarget, DeltaTime, ConformInterpSpeed);
	}

	// ── (B3) Wall-hug conform (2026-07-30) — the §B role rotated 90°. While attached to
	// a wall (cling/scramble) or mantling, the capsule sits wherever the attach caught it
	// (the gap varies per catch) and the skeleton discards body translation, so the wall
	// clips render a fixed paw plane that floats off the surface. Trace the wall along
	// actor forward and slide the MESH so the paw plane meets it. Trace-miss decays to 0,
	// which self-resolves the mantle top-out (the capsule center rises past the lip).
	{
		float HugTarget = 0.0f;
		// During a mantle the hug only serves the wall-face half; releasing it there
		// (masked by the fast pull) instead of during the calm walk-out killed the
		// post-mantle backward mesh glide (Sean's "jitter after topping out").
		const bool bMantleHugPhase = bGoMantle && MantleProgress < 0.5f;
		// Wall transfer: keep the paw conform alive through the whole WALL phase (the
		// push fraction — 0.69 since the round-17 turn-at-the-wall cut): the clip's
		// paws work the face through the wind-up AND the turning footwork, and the
		// capsule is still at the held wall. The trace runs along actor-forward,
		// which the transfer holds facing that wall until the departure flip.
		const bool bTransferring = Traversal && Traversal->IsWallTransferring();
		const float TransferP = bTransferring ? Traversal->GetWallTransferProgress() : 0.0f;
		const bool bTransferHugPhase = bTransferring
			&& TransferP < Traversal->GetWallTransferPushFrac();
		// The climb clip's chest/head already ride AT the wall plane, so every uu of
		// mantle-phase hug is a uu of face interpenetration ("whole front of the cat
		// clips through the ledge") — cap it hard; the drop tables own paw contact.
		constexpr float MantleHugCap = 5.0f;
		// NOTE: the trace is SKIPPED during a transfer (see the condition below). The
		// actor yaws through the authored turn, so actor-forward stops pointing at the
		// wall, the trace misses, and the hug collapsed 22.5 -> 0 in ONE frame at 87%
		// of the wall phase (measured 2026-08-02). A transfer's capsule rides a known
		// authored curve, so the table owns the hug outright. GENERAL RULE, third time
		// this family has bitten: never aim a probe with a quantity the same move is
		// rotating (cf. the fence axis detector, the mantle-vs-cling heading).
		if (bEnableWallHug && (bGoWallAttach || bMantleHugPhase) && !bTransferHugPhase && GetWorld())
		{
			const FVector Start = GetActorLocation();
			const FVector Fwd   = GetActorForwardVector();
			FHitResult Hit;
			FCollisionQueryParams Params(FName(TEXT("CatWallHug")), false, this);
			if (GetWorld()->LineTraceSingleByChannel(Hit, Start,
					Start + Fwd * (WallHugMaxSlide + 30.0f), ECC_Visibility, Params)
				&& !Hit.bStartPenetrating          // the 07-21 start-penetrating trap
				&& Hit.ImpactNormal.Z < 0.5f)      // steeper than ~60° = a wall, not floor
			{
				HugTarget = FMath::Clamp(Hit.Distance - WallHugSurfaceBias - WallHugPawPlane,
				                         0.0f, bMantleHugPhase ? MantleHugCap : WallHugMaxSlide);
			}
		}
		// Kick-press growth cap (round 15): while a kick's push plays on the wall the
		// paws are LEAVING it — the live trace kept growing the hug through the peel
		// (measured 35 vs the ~30 settled cling) and pressed the pose through the
		// face. Latch the at-press value: the hug may decay during the push, never grow.
		if (bGoWallKick && (bGoWallAttach || bTransferHugPhase))
		{
			if (!bKickPressHugValid)
			{
				KickPressHug = WallHugForward;
				bKickPressHugValid = true;
			}
			HugTarget = FMath::Min(HugTarget, KickPressHug);
			// Turn backout — MEASURED off the authored motion (round 19b; replaces
			// round 18's guessed 0.36→0.56 window, which backed the mesh off before
			// the turn was even visible and floated all four paws). Composing the
			// clip's root curve with our retarget and sweeping every body bone: the
			// whole coil, pull-up and first half of the turn sit 4–11 uu BEHIND the
			// grip plane (full hug is correct and the paws are genuinely planted),
			// then the rear swings 16→27 uu past it over the last fifth as the body
			// comes around — in the source that space is open (it dismounts over a
			// wall TOP); in a chimney it is solid. So the cap is flat until 0.8 and
			// then rides the measured overshoot down. Snap-tracked, not interped:
			// a scrub-driven conform must sit exactly on its table (the skid lesson).
			if (bTransferring)
			{
				// Round 20 (re-measured for the turn+spring clip): through the coil and
				// pull-up the torso rides EXACTLY on the grip plane — full hug, real
				// contact. Then the authored turn swings body AND hind paws 20–26 uu
				// past where our wall is (the source turns over a wall TOP; a chimney
				// face keeps going), so the cap drops to put the paws back ON the face
				// rather than inside it — the opposite of round 18, where backing off
				// floated paws that were already correctly placed. The spring's own
				// across-motion takes over from ~0.9 and the hug ends at 0.
				static constexpr float TurnHugCap[11] =
					{ 30.0f, 30.0f, 30.0f, 30.0f, 30.0f, 20.0f, 6.0f, 7.0f, 8.0f, 4.0f, 0.0f };
				const float WallU = FMath::Clamp(
					TransferP / FMath::Max(Traversal->GetWallTransferPushFrac(), 0.01f), 0.0f, 1.0f);
				const float S = WallU * 10.0f;
				const int32 Seg = FMath::Min(FMath::FloorToInt32(S), 9);
				const float U = S - Seg;
				const float K0 = TurnHugCap[FMath::Max(Seg - 1, 0)], K1 = TurnHugCap[Seg];
				const float K2 = TurnHugCap[Seg + 1], K3 = TurnHugCap[FMath::Min(Seg + 2, 10)];
				const float Cap = 0.5f * ((2.f*K1) + (-K0+K2)*U + (2.f*K0-5.f*K1+4.f*K2-K3)*U*U
					+ (-K0+3.f*K1-3.f*K2+K3)*U*U*U);
				// BASE = the latched press hug, NOT HugTarget. The trace is disabled during
				// a transfer (above), so HugTarget is 0 here and min(0, Cap) pinned the hug
				// at ZERO for the whole wall phase — every paw floated ~31 uu off the face
				// for the entire move (PawPrint: WallHugSlide flat 0.0 until the catch).
				// Self-inflicted by the trace fix earlier the same day; the cap was only
				// ever meant to LIMIT the latched value, never to become the value.
				HugTarget = FMath::Min(KickPressHug, Cap);
				WallHugForward = HugTarget;
			}
		}
		else if (!bGoWallKick)
		{
			bKickPressHugValid = false;
		}
		// (Round 16: NO hug during the flight — round 15's pre-seed ramp slid a still-
		// LEVEL body 25 uu "forward", which for a horizontal cat is INTO the wall
		// face (the front-half burial, hug 25.4 at pitch −2 measured at the catch).
		// The full 30 is only correct for the VERTICAL cling pose, so the hug now
		// builds AT the catch through the fast attach window below — 25/s reaches
		// ~90% inside the 0.15 s cling crossfade, paws and pose land together.)
		// Corner-flap guard: during a mantle the wall distance is fixed by the takeover,
		// so LATCH the first computed hug and hold it — at a face's lateral edge the live
		// trace alternately hits and misses across the corner as the body moves, and the
		// resulting 0↔target flapping WAS the "jittery" corner mantle (2026-07-31).
		if (bMantleHugPhase)
		{
			if (MantleHugLatch < 0.0f)
			{
				MantleHugLatch = HugTarget;
			}
			HugTarget = MantleHugLatch;
		}
		else if (!bGoMantle)
		{
			MantleHugLatch = -1.0f;
		}
		// Downward hug moves during a mantle ease at HALF speed: the cling→mantle handoff
		// sheds the cling's full hug (~14) down to the mantle cap (5), and at full interp
		// that 9 uu pull-back reads as a hitch right at the takeover start (2026-07-31).
		// Rising moves in a fresh grip's first beats build fast (round 14; transfer-
		// tail half removed in round 16 with the pre-seed) — this window is what
		// syncs the catch hug against the cling crossfade. Release keeps base speed.
		const bool bCatchWindow =
			bGoWallAttach && Traversal && Traversal->GetWallAttachElapsed() < 0.3f;
		float HugInterp = WallHugInterpSpeed;
		if (bGoMantle && HugTarget < WallHugForward)
		{
			HugInterp = WallHugInterpSpeed * 0.5f;
		}
		else if (bCatchWindow && HugTarget > WallHugForward)
		{
			HugInterp = WallHugCatchInterpSpeed;
		}
		WallHugForward = FMath::FInterpTo(WallHugForward, HugTarget, DeltaTime, HugInterp);
		if (HugTarget == 0.0f && FMath::Abs(WallHugForward) < 0.01f)
		{
			WallHugForward = 0.0f;
		}
	}

	// ── (B2) Turn stance drop — ease the body down during turn footwork so the kit
	// turn clips' non-planting outside forepaw reaches contact (see TurnStanceDrop).
	// Asymmetric: engage must beat the Turn-state blend-in; release stays gentle.
	{
		// Pivot crouch drop (cm) by PivotProgress — the authored crouch envelope of the
		// Pivot90/180 clips (drop = 0.26 + 8.84 × envelope(progress); the clips' spine-
		// translation base is flattened in Blender so this analytic curve is exact for
		// BOTH clip lengths, verified 2026-07-22 within 0.15 cm). The clips' Spine
		// translation is discarded by the skeleton's all-SKELETON translation
		// retargeting, so the crouch is restored here procedurally; the clip legs were
		// IK-solved against the crouched hip, so drop + rotation-only pose reproduces
		// the authored pose exactly. Runs on every machine (bGoPivot and PivotProgress
		// both replicate COND_SkipOwner).
		static constexpr float PivotCrouchDrop[11] =
			{ 0.26f, 1.59f, 2.91f, 3.58f, 3.91f, 4.24f, 4.57f, 5.24f, 6.09f, 6.93f, 7.78f };

		// Skid crouch drop (cm) by SkidProgress — the authored brace envelope of the skid-stop
		// clip (rise into the plant → hold through the slide → release into the settle);
		// same retargeting doctrine as the pivot table above. Peak 7.8 matches the Land_run
		// source brace — shallower left the pitched pelvis's hind sockets beyond leg reach.
		static constexpr float SkidCrouchDrop[11] =
			{ 0.00f, 4.59f, 7.42f, 7.80f, 7.80f, 7.80f, 7.80f, 7.80f, 5.46f, 3.12f, 0.78f };

		constexpr float TurnDropReleaseSpeed = 8.0f;
		// While a scrub owns the drop, track the curve near-directly (it is already smooth and
		// the clip legs are solved for exactly this value each frame — the engage-speed interp
		// lagged it by ~1–1.5 cm on fast scrubs, floating all four paws, 2026-07-22 PawPrint
		// round). The high rate still smooths the enter edge; release keeps the gentle ease.
		constexpr float CurveDropTrackSpeed = 60.0f;
		auto SampleDropTable = [](const float (&Table)[11], float Progress)
		{
			const float P = FMath::Clamp(Progress, 0.0f, 1.0f) * 10.0f;
			const int32 Seg = FMath::Min(FMath::FloorToInt32(P), 9);
			return FMath::Lerp(Table[Seg], Table[Seg + 1], P - Seg);
		};
		bool bCurveDrop = false;
		float DropTarget = 0.0f;
		// The mantle drop releases through the GENTLE interp for its last 10% (and the
		// post-exit freeze): tracking the tables' steep settle tail exactly popped the
		// body up ~7.5 uu in 2–3 frames at the exit (TurnDropZ −7.66 → −0.13 in 0.1 s,
		// PawPrint 2026-07-31 — the residual end-jitter on running-jump mantles).
		if (bGoMantle && MantleCrouchScale > 0.0f && MantleProgress < 0.9f)
		{
			// Mantle deep-hang (2026-07-30) — the ONLY airborne curve drop, so it sits above
			// the grounded chain. The source Ledge_Climb_Up pelvis translation dives from
			// stance 25.8 to 3.9 uu mid-pull (the body hangs low against the wall face while
			// the root track rises past it) and is discarded by the skeleton's all-SKELETON
			// translation retargeting — without this valley the tucked hind rotations render
			// as legs sticking forward at body height (the kangaroo, frame-verified vs the
			// pack showcase). Sampled from the source IP pelvis at 11 points, scaled to our
			// pelvis height (30.2/25.8); the capsule curve carries the root track, this
			// carries the pelvis-local remainder — together they reproduce the authored
			// world trajectory exactly.
			// CONTACT-CALIBRATED 2026-07-30 (round 11): the raw source-pelvis sampling left
			// every paw 5–8.5 uu off both surfaces through progress 0.46–0.69 (Sean's
			// frame-37 all-airborne catch) — our legs are proportionally shorter than the
			// pelvis-height ratio assumes, so the body must ride DEEPER than the authored
			// dive for the paws to reach contact. Each entry = source-pelvis sample + the
			// measured shortfall of the lowest reachable paw vs a 1.5 uu contact target
			// (the TurnStanceDrop philosophy). Verified: min paw-surface distance ≤3.4 uu
			// across the whole mantle, matching the source's own contact profile.
			// RE-DERIVED 2026-07-31 (round 18): raw source-pelvis samples + ONE smooth
			// contact hump (amp 3.5, smoothstep 0.25–0.45 in / 0.85–1.0 out) instead of
			// per-knot exact corrections — the jagged correction envelope rode on top of
			// the smooth authored pelvis path and pumped the paws ("legs flapping",
			// measured 2–3× the authored paw wiggle; smoothing recovers ~15–20%).
			static constexpr float MantleCrouchDrop[11] =
				{ 0.00f, 3.18f, 13.61f, 23.57f, 28.39f, 23.42f, 16.95f, 10.52f, 6.13f, 3.33f, 0.00f };
			// Vault bucket (Ledge_050M): crouch-load coil, hop, landing gather — same
			// contact calibration (its gather window floated up to 8.7 uu uncorrected).
			// RE-DERIVED 2026-07-31 (round 21, the round-18 recipe): the source's
			// authored pelvis dive is load-peak 19.6 → hop release to 0 → a GENTLE
			// landing plateau of ~6.6 — but the per-knot contact calibration had
			// turned that plateau into a 16.4 spike arriving in 170 ms (2.5× the
			// authored motion), pumping the body through every vault landing (the
			// "jitter on all mantles" once vault-for-all shipped); its sharp 0-valley
			// also made Catmull overshoot NEGATIVE (a mesh pop-UP mid-hop). Now the
			// authored shape + smooth contact humps (load +2.5, gather +7 peaked
			// p0.65). Contact cost vs the calibrated knots ≤ ~4 uu, gather only.
			static constexpr float VaultCrouchDrop[11] =
				{ 0.00f, 13.50f, 22.00f, 4.00f, 0.50f, 5.50f, 14.00f, 13.00f, 10.00f, 5.00f, 0.00f };
			// Height-aware: each table is contact-calibrated at ONE height (climb 68,
			// vault 40); scale toward the actual ledge so bucket-edge heights stay
			// planted (ledge 47 played the 68-calibrated climb → all paws >25 uu off
			// every surface for half the mantle — MantlePawGapMin's first catch).
			const float CalibHeight = bMantleVault ? 40.0f : 68.0f;
			const float HeightScale = (MantleLedgeHeight > 1.0f)
				? FMath::Clamp(MantleLedgeHeight / CalibHeight, 0.8f, 1.1f) : 1.0f;
			// Catmull-Rom through the knots (mantle only): linear segments put a velocity
			// kink every 85 ms and the smooth clip pose pumps over each one.
			auto SampleSmooth = [](const float (&Table)[11], float Progress)
			{
				const float s = FMath::Clamp(Progress, 0.0f, 1.0f) * 10.0f;
				const int32 i = FMath::Min(FMath::FloorToInt32(s), 9);
				const float u = s - i;
				const float P0 = Table[FMath::Max(i - 1, 0)], P1 = Table[i];
				const float P2 = Table[i + 1], P3 = Table[FMath::Min(i + 2, 10)];
				return 0.5f * ((2.f*P1) + (-P0+P2)*u + (2.f*P0-5.f*P1+4.f*P2-P3)*u*u + (-P0+3.f*P1-3.f*P2+P3)*u*u*u);
			};
			DropTarget = -SampleSmooth(bMantleVault ? VaultCrouchDrop : MantleCrouchDrop,
			                           MantleProgress) * MantleCrouchScale * HeightScale;
			bCurveDrop = true;
		}
		else if (bIsOnGround)
		{
			if (bGoPivot && PivotCrouchScale > 0.0f)
			{
				DropTarget = -SampleDropTable(PivotCrouchDrop, PivotProgress) * PivotCrouchScale;
				bCurveDrop = true;
			}
			else if (bGoSkid && SkidCrouchScale > 0.0f)
			{
				DropTarget = -SampleDropTable(SkidCrouchDrop, SkidProgress) * SkidCrouchScale;
				bCurveDrop = true;
			}
			else if (bGoStartStep && StartCrouchScale > 0.0f)
			{
				// Start-step coil load: rise into the loaded coil by the clip's coil
				// portion, HELD through the push (the extension pose needs a low pelvis
				// with planted hinds), released at the stride handoff. Matches the
				// authored envelope exactly.
				static constexpr float StartCrouchDrop[11] =
					{ 0.00f, 1.88f, 3.75f, 4.50f, 4.20f, 3.80f, 3.20f, 2.00f, 0.80f, 0.15f, 0.00f };
				DropTarget = -SampleDropTable(StartCrouchDrop, StartProgress) * StartCrouchScale;
				bCurveDrop = true;
			}
			else if (SpeedType == ECatMoveType::Turn)
			{
				DropTarget = -TurnStanceDrop;
			}
		}
		// Sustained curve mode tracks EXACTLY — the clip legs are solved for the table
		// value at this frame's progress, so any lag is a paw float/penetration (the
		// speed-60 interp still lagged 0.3–0.95 cm on the skid's fast rise, PawPrint
		// 2026-07-22 evening round). Both tables start ≈0 at progress 0, so the first
		// curve frame has no edge to smooth; the interp covers enter/exit only.
		if (bCurveDrop && bCurveDropWasActive)
		{
			TurnStanceDropZ = DropTarget;
		}
		else
		{
			const float InterpSpeed = bCurveDrop ? CurveDropTrackSpeed
				: (DropTarget < TurnStanceDropZ) ? TurnStanceDropEngageSpeed : TurnDropReleaseSpeed;
			TurnStanceDropZ = FMath::FInterpTo(TurnStanceDropZ, DropTarget, DeltaTime, InterpSpeed);
		}
		bCurveDropWasActive = bCurveDrop;
	}

	// ── (C) Whole-body slope pitch — APPLY only ──────────────────────
	// MeshSlopePitch is COMPUTED in UpdateFootIK from the paw-floor traces (single source
	// of truth with the foot conform; runs after this function — 1-frame lag, invisible).
	// It originally had its own ±30 uu fore/aft probes here: standing at the ramp's BASE,
	// one probe caught the lip while the paws stood on flat ground — a persistent false
	// ~19° reading under the 25° rejection threshold, bowing the cat on level ground
	// (Sean's "stuck downward pose", snapshot-confirmed 2026-07-06: SpineInclineF 0.978
	// vs applied pitch 19.55). Paw-floor-derived pitch cannot disagree with the stance.

	// Wall-transfer trajectory pitch (round 14, #3): ease toward the component's
	// weighted tangent target. Shares the MeshSlopePitch compose slot — both are
	// "pitch the silhouette to the surface/trajectory" terms and are never nonzero
	// together (slope pitch levels out fast while airborne).

	// 25/s (round 15 — was 10): the analytic target is already smooth, so the interp
	// only exists as the abort path; at 10 it ate a third of the peak (26.6 vs 32).

	// Single transform write; skip once fully at rest (avoids per-tick transform writes).
	const float TotalOffset = MeshCushionOffset + MeshGroundConformZ + TurnStanceDropZ;
	FVector Rel = MeshComp->GetRelativeLocation();
	if (FMath::Abs(TotalOffset) < 0.01f && FMath::Abs(MeshSlopePitch) < 0.05f
		&& FMath::Abs(WallHugForward) < 0.01f
		&& FMath::IsNearlyEqual(Rel.Z, MeshCushionBaseZ, 0.01f)
		&& FMath::IsNearlyEqual(Rel.X, MeshBaseRelLocX, 0.01f))
	{
		return;
	}
	Rel.Z = MeshCushionBaseZ + TotalOffset;
	Rel.X = MeshBaseRelLocX + WallHugForward;   // wall-hug: actor-forward slide toward the wall
	// Slope pitch is about the ACTOR's lateral axis — compose it in parent space ahead of
	// the rig's authored relative rotation (the −90° yaw), then write both in one call.
	const FQuat RelQuat = FQuat(FRotator(MeshSlopePitch, 0.0f, 0.0f)) * FQuat(MeshBaseRelRot);
	MeshComp->SetRelativeLocationAndRotation(Rel, RelQuat.Rotator());
}

// ══════════════════════════════════════════════════════════════════════════
// ── UpdateCameraWeight ────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// M3 of the weighty-movement pass: per-gait spring-arm lag, landing dip, sprint
// FOV push, stop-settle. Runs only for the locally controlled cat (it owns the
// rendered camera) — purely cosmetic, nothing here replicates.
void ACatBase::UpdateCameraWeight(float DeltaTime)
{
	if (!CameraBoom || !FollowCamera) return;

	if (!bEnableCameraWeight)
	{
		// Kill any live dip so toggling the switch off can't strand the camera low.
		if (CamDipOffset != 0.0f || CamDipVelocity != 0.0f)
		{
			CamDipOffset = CamDipVelocity = 0.0f;
			FVector Socket = CameraBoom->SocketOffset;
			Socket.Z = CamBaseSocketOffsetZ;
			CameraBoom->SocketOffset = Socket;
		}
		return;
	}

	// ── (A) Per-gait lag — blended by ACTUAL speed, not sprint intent ──
	// The blend RISES with raw speed (the CMC accel already ramps that over
	// ~0.5 s) but RELAXES back through an interp: braking collapses Speed in a
	// few frames, and an instantaneous blend snaps the lag speeds back to base
	// mid-catch-up — the camera lurches onto the stopped cat (2026-07-14 PIE).
	const FVector2D GaitSpeedRange(MovementMaxWalkSpeed, SprintMaxWalkSpeed);
	const float SprintAlphaRaw = FMath::GetMappedRangeValueClamped(GaitSpeedRange, FVector2D(0.0f, 1.0f), Speed);
	CamGaitAlpha = (SprintAlphaRaw >= CamGaitAlpha)
		? SprintAlphaRaw
		: FMath::FInterpTo(CamGaitAlpha, SprintAlphaRaw, DeltaTime, CameraGaitRelaxSpeed);
	CameraBoom->CameraLagSpeed         = FMath::Lerp(CameraLagSpeed,         SprintCameraLagSpeed,         CamGaitAlpha);
	CameraBoom->CameraRotationLagSpeed = FMath::Lerp(CameraRotationLagSpeed, SprintCameraRotationLagSpeed, CamGaitAlpha);

	// ── (B) Sprint FOV push (shares the relaxed blend so the zoom-out eases with the lag) ──
	const float TargetFOV = CameraBaseFOV + SprintFOVPush * CamGaitAlpha;
	FollowCamera->SetFieldOfView(
		FMath::FInterpTo(FollowCamera->FieldOfView, TargetFOV, DeltaTime, CameraFOVInterpSpeed));

	// ── (C) Stop-settle — a sprint halting kicks a small dip ──────────
	// Peak-tracking: the kick scales by how fast the run WAS (mapped over the
	// trot→sprint band, so a plain trot stop stays silent).
	constexpr float StoppedSpeed = 60.0f;
	if (Speed >= StoppedSpeed)
	{
		CamPeakSpeedSinceStop = FMath::Max(CamPeakSpeedSinceStop, Speed);
	}
	else if (CamPeakSpeedSinceStop >= StoppedSpeed)
	{
		if (bIsOnGround && StopSettleDip > 0.0f)
		{
			const float SettleScale = FMath::GetMappedRangeValueClamped(
				GaitSpeedRange, FVector2D(0.0f, 1.0f), CamPeakSpeedSinceStop);
			CamDipVelocity -= StopSettleDip * SettleScale * CameraDipFrequency * UE_EULERS_NUMBER;
		}
		CamPeakSpeedSinceStop = 0.0f;
	}

	// ── (D) Dip spring (landing + stop-settle kicks) ──────────────────
	// Same clamped-step semi-implicit spring as the landing cushion, applied to
	// the spring arm's SocketOffset.Z (post-lag, so it reads as a camera dip).
	if (FMath::Abs(CamDipOffset) < 0.01f && FMath::Abs(CamDipVelocity) < 0.1f)
	{
		CamDipOffset = CamDipVelocity = 0.0f;
	}
	else
	{
		const float DipDT = FMath::Min(DeltaTime, 1.0f / 30.0f);
		const float W = CameraDipFrequency;
		const float Accel = (-W * W * CamDipOffset) - (2.0f * CameraDipDampingRatio * W * CamDipVelocity);
		CamDipVelocity += Accel * DipDT;
		CamDipOffset = FMath::Clamp(CamDipOffset + CamDipVelocity * DipDT,
		                            -CameraLandDipMax, CameraLandDipMax * 0.25f);
	}
	FVector Socket = CameraBoom->SocketOffset;
	Socket.Z = CamBaseSocketOffsetZ + CamDipOffset;
	CameraBoom->SocketOffset = Socket;
}

// ══════════════════════════════════════════════════════════════════════════
// ── UpdateFootIK ──────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════
//
// Quadruped foot planting. For each paw we trace straight down from the animated
// (FK) paw and publish only the VERTICAL offset needed to meet the ground. The
// AnimBP adds that offset to the IK goal VB (front: VB Pastern — the hand paw stays
// FK and rides the solved pastern; back: VB Foot) and lets Leg IK solve the chain —
// so the stride is fully preserved and only ground conform is layered on.
// FootIKAlpha scales the whole effect. Chain spec is the AnimX kit's (n=3, never
// through the front paw) — see Saved/.Aura/plans/quadruped-ik-port.md.
//
// Cosmetic and local: runs on every non-dedicated machine for every pawn (no
// replication), so each client plants feet against its own world.
void ACatBase::UpdateFootIK(float DeltaTime)
{
	USkeletalMeshComponent* MeshComp = GetMesh();
	UWorld* World = GetWorld();
	if (!MeshComp || !World) return;

	// Blend in when grounded, out while airborne — and out during TURN-IN-PLACE
	// (2026-07-06 MP pass): the turn clips are pure authored footwork (force_root_lock)
	// and the capsule rotates procedurally under them; per-frame paw traces lag that
	// rotation by a frame and the conform fights the stepping feet (leg jitter, most
	// visible on a remote copy driven by the turn-yaw pursuit).
	// Speed taper, reinstated 2026-07-08 (M1 gait pass) with a DIFFERENT band than the
	// kit's. The kit's 1.0→0.5-over-0..400 halved slope offsets at a normal walk (the
	// 2026-07-06 ramp bug) and was removed. But the M1 trot exposed the other failure
	// mode: at gait speeds the Leg IK node re-solves the near-straight front leg at full
	// stride reach and snaps between chain configurations — a visible shoulder pop —
	// while its measured useful contribution at steady trot is ±0.15 cm (sampler,
	// 2026-07-08). So: FULL alpha through every walk/blend speed (≤300, slope conform
	// untouched), fading to ZERO by 380 — below the 400 trot cruise, so the solver is
	// bypassed at trot/sprint. Ground conform at gait speeds is carried by the
	// whole-body slope pitch + mesh conform (coarse layers), as the kit intended.
	// Speed-driven, not phase-driven — per-paw swing fades stay banned (slope trap).
	// 2026-11-29 (speed + jump test): the band is now RELATIVE to the default gait's cruise
	// speed — 0.75x → 0.95x of MovementMaxWalkSpeed, which is the 300 → 380 above at the
	// 400 trot — so the fade still finishes just below the cruise if that speed changes.
	const float FootIKFadeStartSpeed = MovementMaxWalkSpeed * 0.75f;
	const float FootIKFadeEndSpeed   = MovementMaxWalkSpeed * 0.95f;
	const bool bTurningFootwork = (SpeedType == ECatMoveType::Turn);
	const float TargetAlpha = (bEnableFootIK && bIsOnGround && !bTurningFootwork)
		? FMath::GetMappedRangeValueClamped(
			FVector2D(FootIKFadeStartSpeed, FootIKFadeEndSpeed), FVector2D(1.0f, 0.0f), Speed)
		: 0.0f;

	// Spine-block weight: the kit fades its Spline-IK spine 1→0 over speed 0..800 (steeper
	// than the leg taper) and disables it in the air. Interp 10 (kit shared Interp helper).
	{
		const float SpineTarget = (bEnableFootIK && bIsOnGround)
			? FMath::GetMappedRangeValueClamped(FVector2D(0.0f, 800.0f), FVector2D(1.0f, 0.0f), Speed)
			: 0.0f;
		SpineIKAlpha = FMath::FInterpTo(SpineIKAlpha, SpineTarget, DeltaTime, 10.0f);
	}

	// Foot IK runs ONLY while grounded — never mid-air. (Pre-arming it during the fall made
	// the Leg IK reprocess the airborne pose and stretch the legs on the way down.) To still
	// avoid the first-grounded-frame pop, SNAP the alpha fully on at the moment of landing so
	// the offset-snap below plants the paws on the contact frame; ease normally otherwise
	// (e.g. decelerating into the slow-speed conform range).
	const bool bJustLanded = (TargetAlpha > 0.0f) && (JumpPhase == ECatJumpPhase::Land) && (FootIKAlpha < 1.0f);
	FootIKAlpha = bJustLanded
		? 1.0f
		: bGoMantle
			? 0.0f   // takeover owns the paws — a walk-up mantle's decaying alpha tail was
			         // dragging stale ground offsets through the pull-up (PawPrint 2026-07-30)
			: FMath::FInterpTo(FootIKAlpha, TargetAlpha, DeltaTime, FootIKInterpSpeed);

	// Fully blended out — settle every output to neutral and skip the traces.
	// EXCEPT when the zero came purely from the speed taper while grounded: the paw
	// layer is bypassed in the ABP by FootIKAlpha ≈ 0 anyway, but the rest of this
	// function must keep running — MeshSlopePitch (the coarse slope layer that carries
	// ramps at trot/sprint) and the spine/incline probes are computed below and would
	// level out / freeze if we returned here.
	const bool bZeroFromSpeedTaper = bEnableFootIK && bIsOnGround && !bTurningFootwork;
	if (TargetAlpha == 0.0f && FootIKAlpha < KINDA_SMALL_NUMBER && !bZeroFromSpeedTaper)
	{
		FootIKOffsetZ_HandL = FootIKOffsetZ_HandR = FootIKOffsetZ_FootL = FootIKOffsetZ_FootR = 0.0f;
		FootIKRot_HandL = FootIKRot_HandR = FootIKRot_FootL = FootIKRot_FootR = FRotator::ZeroRotator;
		MeshSlopePitch = FMath::FInterpTo(MeshSlopePitch, 0.0f, DeltaTime, 14.0f);   // airborne/off: level out fast
		SpineInclineF = FMath::FInterpTo(SpineInclineF, 1.0f, DeltaTime, 10.0f);
		SpineInclineS = FMath::FInterpTo(SpineInclineS, 0.0f, DeltaTime, 10.0f);
		UpTailAlpha   = FMath::GetMappedRangeValueClamped(FVector2D(1.0f, 1.2f), FVector2D(0.0f, 0.3f), SpineInclineF);
		PelvisDropZ = FMath::FInterpTo(PelvisDropZ, 0.0f, DeltaTime, 10.0f);
		ChestDropZ  = FMath::FInterpTo(ChestDropZ,  0.0f, DeltaTime, 10.0f);
		return;
	}

	// Per-paw solve results the spine/incline block below aggregates.
	struct FPawSolve
	{
		bool  bValidFloor = false;
		float FloorZ = 0.0f;        // trace impact Z (world)
		float GroundDeltaZ = 0.0f;  // ground under the paw relative to the capsule contact plane (<0 = downhill)
		FVector2D PawXY = FVector2D::ZeroVector;   // paw world XY — for the stance-span slope pitch
	};
	FPawSolve PawHandL, PawHandR, PawFootL, PawFootR;

	// Capsule contact plane — terrain deltas and the stance fade are measured against this.
	const UCapsuleComponent* Capsule = GetCapsuleComponent();
	const float ActorGroundZ = GetActorLocation().Z
		- (Capsule ? Capsule->GetScaledCapsuleHalfHeight() : 0.0f);

	auto SolveFoot = [&](const FName Bone, float& OutOffsetZ, FRotator& OutRot, FPawSolve& OutSolve)
	{
		const FVector PawWorld = MeshComp->GetSocketLocation(Bone);
		const FVector Start    = PawWorld + FVector(0.0f, 0.0f, FootIKTraceUpDistance);
		const FVector End      = PawWorld - FVector(0.0f, 0.0f, FootIKTraceDownDistance);

		FHitResult Hit;
		FCollisionQueryParams Params(FName(TEXT("CatFootIK")), /*bTraceComplex*/ false, this);
		bool bHit = World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params);

		// Wall-hit rejection (wall-pin jerk fix): pinned against a wall, the front paws
		// poke through the face (the body is longer than the capsule) and this trace
		// STARTS inside the wall's collision — UE reports a start-penetrating hit at the
		// trace start (~TraceUp above the paw), which railed the offset to
		// +FootIKTraceUpDistance and the penetration snap applied it in one frame (the
		// head/shoulder wrench; PawPrint-measured −0.1→+25.0 cm in one sample at wall
		// contact). A start-penetrating hit carries no floor information, and a
		// near-vertical surface isn't floor either — treat both as a miss so the paw
		// rides FK and the chest/incline aggregation sees no valid floor.
		// A Geometry-Collection chunk is never valid floor either (Phase B, 2026-09-12):
		// a fresh fracture pile presents a different chunk height under each paw, which
		// railed the offset to its clamp. Layer 1 sets fractured chunks to Ignore
		// ECC_Visibility, but this filter also covers an INTACT prop stood on and any
		// frame before the flip lands — same shape as the wall-pin filter above.
		if (bHit && (Hit.bStartPenetrating || Hit.ImpactNormal.Z < 0.5f
			|| Cast<UGeometryCollectionComponent>(Hit.GetComponent())))
		{
			bHit = false;
		}

		// Vertical-only correction, KIT MODEL (2026-07-06): the primary term is the pure
		// TERRAIN DELTA (ground under the paw vs the capsule contact plane) — it depends
		// only on geometry, so there is no feedback through the solved pose. (Both a
		// direct paw-error target and an integrator were tried on the 20° ramp first:
		// the paw error is measured on the POST-IK pose, so direct targeting converges
		// to half the lift and integrating winds up when Leg IK hits the fold limit.)
		// A direct anti-penetration lift is kept as a second term for the landing/cushion
		// dips the terrain term can't see; max() of the two applies whichever matters.
		float DesiredOffsetZ = 0.0f;
		FRotator RotTarget = FRotator::ZeroRotator;
		if (bHit)
		{
			// Direct paw residual (2026-07-06 final form): with the whole-body slope pitch +
			// ground conform doing the COARSE alignment (UpdateLandCushion §B/§C), the paw
			// offsets are small residuals again (≤ a few cm), so the direct measurement is
			// valid — its post-IK feedback halves the correction, which is invisible at this
			// magnitude (it only mattered when offsets carried the full 12 cm slope delta;
			// that era's terrain-delta model is superseded by the body pitch). No swing fade:
			// residuals this small can't yank a swinging paw visibly, and both fade bases
			// break one slope direction (local-ground kills downhill, capsule-plane uphill).
			DesiredOffsetZ = (Hit.ImpactPoint.Z + FootIKPawHeight) - PawWorld.Z;

			// Capture for the spine/incline aggregation. The pelvis/chest drop uses the GROUND
			// height under the paw relative to the capsule's contact plane (kit CompBP model:
			// "floor loc = paw XY at Root Z") — NOT the paw-to-ground distance. A back paw
			// floating over the downhill side mid-stride must still report the full ground
			// drop, and the swing fade below must not shrink it (that fade zeroed the drop
			// signal and left the back legs floating on ramps — found by Sean 2026-07-06).
			OutSolve.bValidFloor = true;
			OutSolve.FloorZ = Hit.ImpactPoint.Z;
			OutSolve.GroundDeltaZ = Hit.ImpactPoint.Z - ActorGroundZ;
			OutSolve.PawXY = FVector2D(PawWorld.X, PawWorld.Y);

			// ── Paw rotation from the surface normal (kit SetToeRot) ──────
			// Normal into MESH COMPONENT space — the ABP applies these as component-space
			// additive rotations, and the mesh component is yawed −90° from the actor, so
			// actor/world axes would mix roll into pitch. Kit formula on component axes:
			// Roll = atan2(N.Y, N.Z), Pitch = −atan2(N.X, N.Z). Faded by proximity to the
			// LOCAL surface — a paw only conforms its rotation when it's near the ground
			// it would be standing on (a swinging or gathered paw stays neutral).
			const float PawAboveLocal = FMath::Max(PawWorld.Z - Hit.ImpactPoint.Z, 0.0f);
			const float RotFade = 1.0f - FMath::Clamp((PawAboveLocal - 2.0f) / 8.0f, 0.0f, 1.0f);
			const FVector N = MeshComp->GetComponentTransform().InverseTransformVectorNoScale(Hit.ImpactNormal);
			const float RollDeg  = FMath::RadiansToDegrees(FMath::Atan2(N.Y, N.Z));
			const float PitchDeg = -FMath::RadiansToDegrees(FMath::Atan2(N.X, N.Z));
			RotTarget = FRotator(
				FMath::ClampAngle(PitchDeg, -45.0f, 45.0f) * RotFade,
				0.0f,
				FMath::ClampAngle(RollDeg, -45.0f, 45.0f) * RotFade);

			// ── Over-extension guard ──────────────────────────────────────
			// A downward pull on an already near-straight leg slams it to full
			// extension (the "snap straight" pop). Walk up the limb to find
			// its root + total reach, then fade the *downward* pull out as the leg
			// approaches full extension. Upward pulls (which bend the leg) are safe.
			if (DesiredOffsetZ < 0.0f)
			{
				if (const USkinnedAsset* Skinned = MeshComp->GetSkinnedAsset())
				{
					const FReferenceSkeleton& Ref = Skinned->GetRefSkeleton();
					FName Cur = Bone;
					FVector ChildPos = PawWorld;
					float Reach = 0.0f;
					// The cat's legs are 4-BONE limbs (digitigrade), so paw->root is 3
					// parents — NOT the 2 a biped 3-bone leg uses:
					//   front: Hand -> Pastern -> Forearm -> UpperArm
					//   back : Foot -> Hook    -> Shin    -> Thigh
					// Walking only 2 measured the lower sub-chain and never reached the
					// limb root, so Ext was meaningless and the guard never engaged.
					constexpr int32 LimbSegmentsToRoot = 3;   // 4-bone limb -> 3 parents
					for (int32 i = 0; i < LimbSegmentsToRoot; ++i)
					{
						const int32 Ci = Ref.FindBoneIndex(Cur);
						const int32 Pi = (Ci != INDEX_NONE) ? Ref.GetParentIndex(Ci) : INDEX_NONE;
						if (Pi == INDEX_NONE) break;
						const FName Parent = Ref.GetBoneName(Pi);
						const FVector ParentPos = MeshComp->GetSocketLocation(Parent);
						Reach += FVector::Dist(ChildPos, ParentPos);
						ChildPos = ParentPos;
						Cur = Parent;
					}
					if (Reach > 1.0f)
					{
						const float Ext = FVector::Dist(PawWorld, ChildPos) / Reach;  // ~1 = straight
						const float Slack = FMath::Clamp((0.95f - Ext) / 0.10f, 0.0f, 1.0f);
						DesiredOffsetZ *= Slack;   // -> 0 as the leg nears full extension
					}
				}
			}

		}
		// Bound by the trace window; the downhill reach can never exceed the real terrain
		// drop below the capsule plane (on flat ground the lower bound is 0 — a paw lifted
		// by the stride or the land-gather pose is never yanked to the floor; the June bug
		// the old upward-only rule fixed stays fixed).
		const float DownhillReach = FMath::Min(OutSolve.GroundDeltaZ + FootIKPawHeight, 0.0f);
		DesiredOffsetZ = FMath::Clamp(DesiredOffsetZ,
			FMath::Max(DownhillReach, -FootIKTraceDownDistance), FootIKTraceUpDistance);

		// Snap (don't smooth) when the paw is BELOW the ground: a landing paw is lifted to the
		// surface on the contact frame instead of easing up over ~0.2s. That ease-up was the
		// "slow paw rise with no animation" on landings. Smooth interp otherwise, so idle/slope
		// micro-adjustments stay soft.
		const bool bPenetrating = bHit && (PawWorld.Z < Hit.ImpactPoint.Z);
		OutOffsetZ = bPenetrating
			? DesiredOffsetZ
			: FMath::FInterpTo(OutOffsetZ, DesiredOffsetZ, DeltaTime, FootIKInterpSpeed);

		// Surface-conform rotation eases at the kit's RInterp speed 30 (both in and out —
		// a missed trace interps back to zero rather than snapping).
		OutRot = FMath::RInterpTo(OutRot, RotTarget, DeltaTime, 30.0f);

		if (bFootIKDebugDraw)
		{
			DrawDebugLine(World, Start, End, FColor::Yellow, false, -1.0f, 0, 0.5f);
			if (bHit)
			{
				DrawDebugPoint(World, Hit.ImpactPoint, 8.0f, FColor::Green, false, -1.0f);
			}
		}
	};

	SolveFoot(TEXT("Hand_L"), FootIKOffsetZ_HandL, FootIKRot_HandL, PawHandL);
	SolveFoot(TEXT("Hand_R"), FootIKOffsetZ_HandR, FootIKRot_HandR, PawHandR);
	SolveFoot(TEXT("Foot_L"), FootIKOffsetZ_FootL, FootIKRot_FootL, PawFootL);
	SolveFoot(TEXT("Foot_R"), FootIKOffsetZ_FootR, FootIKRot_FootR, PawFootR);

	// ── Spine incline + pelvis/chest drop (kit CompBP_IK_ANX math, 2026-07-06) ──
	// Fore/aft: front-vs-back floor height over the ~80 uu hand↔foot span, mapped to the
	// A_Cat_Add_Incline scrub (1.0 neutral ± 0.2). Side: left-vs-right over ±20 uu → |0..0.2|
	// squat weight. All derived from the four paw traces above — no extra casts.
	{
		constexpr float InclineFSpan = 80.0f;    // kit "Incline F - Dis Difference" 40 × 2
		constexpr float InclineFMult = 0.2f;
		constexpr float InclineSSpan = 20.0f;    // kit side map ±20 uu
		constexpr float InclineSMult = 0.2f;
		constexpr float InclineInterp = 10.0f;   // kit shared Interp helper default
		constexpr float MaxBodyDrop = 15.0f;     // sanity clamp on the pelvis/chest reach (cm)

		const bool bFront = PawHandL.bValidFloor && PawHandR.bValidFloor;
		const bool bBack  = PawFootL.bValidFloor && PawFootR.bValidFloor;

		float TargetF = 1.0f, TargetS = 0.0f;
		if (bFront && bBack)
		{
			const float FrontZ = 0.5f * (PawHandL.FloorZ + PawHandR.FloorZ);
			const float BackZ  = 0.5f * (PawFootL.FloorZ + PawFootR.FloorZ);
			TargetF = 1.0f + InclineFMult * FMath::Clamp((FrontZ - BackZ) / InclineFSpan, -1.0f, 1.0f);

			const float LeftZ  = 0.5f * (PawHandL.FloorZ + PawFootL.FloorZ);
			const float RightZ = 0.5f * (PawHandR.FloorZ + PawFootR.FloorZ);
			TargetS = FMath::Abs(InclineSMult * FMath::Clamp((LeftZ - RightZ) / InclineSSpan, -1.0f, 1.0f));
		}
		SpineInclineF = FMath::FInterpTo(SpineInclineF, TargetF, DeltaTime, InclineInterp);
		SpineInclineS = FMath::FInterpTo(SpineInclineS, TargetS, DeltaTime, InclineInterp);
		UpTailAlpha = FMath::GetMappedRangeValueClamped(FVector2D(1.0f, 1.2f), FVector2D(0.0f, 0.3f), SpineInclineF);

		// Pelvis/chest follow the LOWEST ground delta of their pair — SIGNED, like the kit
		// (drop toward downhill ground AND rise over uphill ground; the front legs hang off
		// Spine_3, so a rising chest CP is what gives them room to reach a 20° slope —
		// clamping to drop-only left the front paws buried to the wrist, 2026-07-06).
		// Measured RELATIVE to the whole-body ground conform (UpdateLandCushion §B) so the
		// Spline IK only bends for the fore/aft remainder (raw deltas double-counted the
		// drop and arched the spine). Kit SetPelvisOffset interps direction-dependently.
		auto DropTarget = [&](const FPawSolve& A, const FPawSolve& B) -> float
		{
			if (!A.bValidFloor || !B.bValidFloor) return 0.0f;
			const float Remainder = FMath::Min(A.GroundDeltaZ, B.GroundDeltaZ) - MeshGroundConformZ;
			return FMath::Clamp(Remainder, -MaxBodyDrop, MaxBodyDrop);
		};
		// Pelvis CP held at ZERO (2026-07-06): the back legs hang off the Pelvis bone, which
		// the Spline IK (Spine→Spine_3) never moves — dropping the spine's pelvis end toward
		// the downhill rear couldn't plant anything and read as a sagging lower back ("back
		// arch looks funny", Sean). Rear planting comes from the signed paw goals; downhill
		// body settle from the mesh ground-conform. The chest CP stays: Spine_3 carries the
		// shoulders, so its rise/drop genuinely repositions the front legs on slopes.
		const float PelvisTarget = 0.0f;
		// Chest CP is SIGNED again (2026-07-06 late revert to the Sean-approved 0f1c28b
		// slope stack): the rise-only clamp was treating a downhill "bow" whose real cause
		// was the railed accel-lean spring (now disabled) — with the villain gone, the
		// downhill chest drop is legitimate reach assistance, not a bow.
		const float ChestTarget  = DropTarget(PawHandL, PawHandR);
		PelvisDropZ = FMath::FInterpTo(PelvisDropZ, PelvisTarget, DeltaTime,
			(PelvisTarget < PelvisDropZ) ? 15.0f : 10.0f);
		ChestDropZ = FMath::FInterpTo(ChestDropZ, ChestTarget, DeltaTime,
			(ChestTarget < ChestDropZ) ? 15.0f : 10.0f);

		// ── Whole-body slope pitch target (applied by UpdateLandCushion §C) ──
		// REVERTED to the Sean-approved 0f1c28b stack (2026-07-06 late): capsule-anchored
		// probes (±30 uu along facing, pose-independent), FULL pitch, discontinuity
		// rejection. The MP-session layers (paw-floor veto, idle fraction) each traded leg
		// reach away to treat a "bow" whose real cause was the railed accel-lean spring —
		// with the spring disabled they cost more (floating paws on the ramp) than they
		// protect against. If the ramp-base false-positive resurfaces, prefer tightening
		// the rejection over re-stacking estimators (see the handoff plan §6).
		{
			constexpr float MaxSlopePitch = 25.0f;
			constexpr float ProbeDist = 30.0f;
			float PitchTarget = 0.0f;
			const FVector Fwd = GetActorForwardVector() * ProbeDist;
			const FVector Center = GetActorLocation();
			auto ProbeZ = [&](const FVector& XY, float& OutZ) -> bool
			{
				FHitResult PHit;
				FCollisionQueryParams PParams(FName(TEXT("CatSlopePitch")), false, this);
				if (World->LineTraceSingleByChannel(PHit,
					FVector(XY.X, XY.Y, ActorGroundZ + 30.0f), FVector(XY.X, XY.Y, ActorGroundZ - 40.0f),
					ECC_Visibility, PParams))
				{
					OutZ = PHit.ImpactPoint.Z;
					return true;
				}
				return false;
			};
			float FrontZ = 0.0f, BackZ = 0.0f;
			if (ProbeZ(Center + Fwd, FrontZ) && ProbeZ(Center - Fwd, BackZ))
			{
				const float RawPitch = FMath::RadiansToDegrees(FMath::Atan2(FrontZ - BackZ, 2.0f * ProbeDist));
				PitchTarget = (FMath::Abs(RawPitch) <= MaxSlopePitch) ? RawPitch : 0.0f;
			}
			// Asymmetric ease: settle onto a slope slowly (weight), recover to level fast.
			const float EaseSpeed = (FMath::Abs(PitchTarget) < FMath::Abs(MeshSlopePitch)) ? 14.0f : 6.0f;
			MeshSlopePitch = FMath::FInterpTo(MeshSlopePitch, PitchTarget, DeltaTime, EaseSpeed);
		}
	}

	// ── PawPrint: foot-IK stack channels (wall-pin jerk investigation) ──
	// Every head/shoulder-capable output of this function plus the front-paw trace
	// validity — the wall-pin oscillator must show in one of these, or it's the Leg IK
	// node's chain-config snap inside the ABP (by elimination).
	if (PawPrint && IsLocallyControlled())
	{
		static const FName ChIKAlpha(TEXT("IK_Alpha")),
		                   ChIKHandL(TEXT("IK_HandL")),           ChIKHandR(TEXT("IK_HandR")),
		                   ChIKFootL(TEXT("IK_FootL")),           ChIKFootR(TEXT("IK_FootR")),
		                   ChIKHandLFloor(TEXT("IK_HandL_Floor")), ChIKHandRFloor(TEXT("IK_HandR_Floor")),
		                   ChIKChest(TEXT("IK_ChestDropZ")),      ChIKPitch(TEXT("IK_SlopePitch")),
		                   ChIKInclineF(TEXT("IK_InclineF")),     ChIKHandLRotP(TEXT("IK_HandL_RotPitch"));
		PawPrint->SampleChannel(ChIKAlpha,      FootIKAlpha);
		PawPrint->SampleChannel(ChIKHandL,      FootIKOffsetZ_HandL);
		PawPrint->SampleChannel(ChIKHandR,      FootIKOffsetZ_HandR);
		PawPrint->SampleChannel(ChIKFootL,      FootIKOffsetZ_FootL);
		PawPrint->SampleChannel(ChIKFootR,      FootIKOffsetZ_FootR);
		PawPrint->SampleChannel(ChIKHandLFloor, PawHandL.bValidFloor ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChIKHandRFloor, PawHandR.bValidFloor ? 1.0f : 0.0f);
		PawPrint->SampleChannel(ChIKChest,      ChestDropZ);
		PawPrint->SampleChannel(ChIKPitch,      MeshSlopePitch);
		PawPrint->SampleChannel(ChIKInclineF,   SpineInclineF);
		PawPrint->SampleChannel(ChIKHandLRotP,  FootIKRot_HandL.Pitch);
	}
}

// ── Server RPC: Turn Active (Reliable) ────────────────────────────
void ACatBase::Server_SetTurnActive_Implementation(bool bNewGoTurn, float BodyYaw)
{
	bGoTurn = bNewGoTurn;
	// SpeedType derivation happens next frame in UpdateAnimationStates() else-branch.
	// bGoTurn replicates to all proxies via DOREPLIFETIME_CONDITION (COND_SkipOwner).
	ApplyClientTurnYaw(BodyYaw);
}

// ── Server RPC: Turn Rate (Unreliable) ────────────────────────────
void ACatBase::Server_SetTurnRate_Implementation(float NewTurnRateAnim, float BodyYaw)
{
	TurnRateAnim = NewTurnRateAnim;
	// Replicates to all proxies via DOREPLIFETIME_CONDITION (COND_SkipOwner).
	ApplyClientTurnYaw(BodyYaw);
}

void ACatBase::ApplyClientTurnYaw(float BodyYaw)
{
	// The owning client is authoritative for its cosmetic in-place body yaw. RPC yaws
	// arrive as discrete ~5° steps — store as a TARGET and let the per-frame interp in
	// UpdateAnimationStates rotate the server copy smoothly toward it (snapping here read
	// as jitter on the host, 2026-07-06 MP retest). Never applied to a locally controlled
	// pawn — the host's own turn logic owns that.
	if (!IsLocallyControlled())
	{
		ClientTurnTargetYaw = BodyYaw;
		bHasClientTurnTarget = true;
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Jump System ─────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatBase::SetJumpPhase(ECatJumpPhase NewPhase)
{
	if (JumpPhase == NewPhase) return;

	// A landing prediction only means something while falling.
	if (NewPhase != ECatJumpPhase::Fall)
	{
		bLandPredicted = false;
	}

	JumpPhase = NewPhase;
	OnJumpPhaseChanged.Broadcast(NewPhase);
}

void ACatBase::OnJumpInputPressed()
{
	// Arm the jump buffer, then forward to the standard jump. If the jump can't fire
	// right now (airborne beyond the coyote window), the buffer lets Landed() re-fire it.
	JumpBufferTimer = JumpBufferTime;
	bJumpInputHeld  = true;
	// A fresh press owns its own hold — a tap release armed by the previous press is void.
	bTapReleasePending  = false;
	bTapReleaseLaunched = false;

	// A jump press while airborne next to a wall is a WALL BOUNCE, not a dead input.
	// Checked before the coyote/anticipation paths: airborne-and-at-a-wall is
	// unambiguous, and the bounce consumes the buffer so it can't also queue a jump.
	if (Traversal && Traversal->TryWallBounce())
	{
		JumpBufferTimer = 0.0f;
		return;
	}

	// Standstill anticipation (2026-07-06, Sean: "all 4 legs/body coil downward and then
	// the up happens"): a grounded, near-stationary jump plays the authored crouch for
	// JumpAnticipationDuration before the physics launch. Running jumps stay instant —
	// an input delay at speed would hurt platforming. The buffered retry below is gated
	// on the timer, so nothing else fires the jump early.
	// "Near-stationary" = at or below half the default gait's cruise speed (200 at the 400
	// trot; relative since the 2026-11-29 speed test so it follows that speed).
	if (JumpAnticipationDuration > 0.0f && bIsOnGround
		&& Speed <= MovementMaxWalkSpeed * 0.5f && CanJump())
	{
		JumpAnticipationTimer = JumpAnticipationDuration;
		return;
	}
	Jump();
}

void ACatBase::OnJumpInputReleased()
{
	bJumpInputHeld = false;
	StopJumping();
}

void ACatBase::FireDeferredJump()
{
	Jump();
	// The button came up before this launch (a tap inside the standstill coil, or a tap just
	// before landing picked up by the buffer retry). The release's StopJumping already ran and
	// this Jump() re-set bPressedJump, which the engine would hold to JumpMaxHoldTime — so arm
	// the release for this launch instead (PR-01).
	if (!bJumpInputHeld)
	{
		bTapReleasePending  = true;
		bTapReleaseLaunched = false;
		TapReleaseTimeout   = 0.1f;
	}
}

void ACatBase::OnJumped_Implementation()
{
	if (bTapReleasePending)
	{
		bTapReleaseLaunched = true;   // UpdateJumpPhase releases on the next tick
	}
	bFallPending = false;
	FallTransitionHoldTimer = 0.0f;
	// A jump fired: consume the buffer and suppress coyote-time for this airborne span.
	JumpBufferTimer = 0.0f;
	CoyoteTimer = 0.0f;
	bLeftGroundByJumping = true;
	SetJumpPhase(ECatJumpPhase::Launch);
	LaunchVelocityZ = FMath::Abs(GetVelocity().Z);
	JumpAirTime = 0.0f;
}

void ACatBase::Landed(const FHitResult& Hit)
{
	bFallPending = false;
	FallTransitionHoldTimer = 0.0f;
	Super::Landed(Hit);

	// A landing ends the kick anim window — the SM funnels WallKick → Jump_Land.
	// No snap: the yaw stays wherever the ease got to, and grounded
	// orient-to-movement walks the remainder off naturally.
	FinishWallKickYawHold(/*bSnapToLaunchYaw=*/false);
	bGoWallKick = false;
	bWallKickArcPhase = false;
	WallKickAnimTimer = 0.0f;

	const float ImpactZ = FMath::Abs(GetCharacterMovement()->Velocity.Z);
	LandImpactIntensity = FMath::Clamp(ImpactZ / HardLandSpeedThreshold, 0.0f, 1.0f);
	LandRecoveryTimer = LandRecoveryDuration;

	// Post-mantle anim hold: DON'T clear here. Landing puts Anim_JumpPhase in its
	// brief Land window, and releasing bGoMantle inside it let the SM race out
	// through Mantle → Jump_Land — an ~0.08 s crouch-pose flash (the residual end
	// jitter, PawPrint 2026-07-31). Shortening the timer instead releases the hold
	// just AFTER the 0.05 recovery expires, so the SM always leaves at phase None
	// via the clean 0.25 Mantle → Idle/Move blends (Rule_MantleToLand is now
	// phase == Land only, serving abort-landings).
	const bool bPostMantleLanding = MantleAnimHoldTimer > 0.0f;
	if (bPostMantleLanding)
	{
		MantleAnimHoldTimer = 0.08f;
		// The 2 uu settle is not a real fall: the clip's walk-out already IS the
		// landing. A full recovery window + cushion kick here read as the cat
		// "bouncing" right after topping out (Sean's frame-19 catch) — collapse both
		// so the SM can leave for Idle/Move almost immediately and the mesh stays put.
		LandRecoveryTimer = 0.05f;
		LandImpactIntensity = 0.0f;
	}

	// Kick the landing-cushion spring: aim for DipPerImpact × impact speed of body dip.
	// v = dip × ω × e makes a critically-damped spring peak at ≈ the target dip.
	// Moving landings get a reduced kick: foot IK is speed-gated off at a run, so a
	// full dip there would sink the body without planted paws (Land_run's own motion
	// carries the weight instead). Skipped after a mantle (see above).
	if (bEnableLandCushion && !bPostMantleLanding)
	{
		// "Moving" = above 0.375x the default gait's cruise speed (150 at the 400 trot;
		// relative since the 2026-11-29 speed test).
		const float MoveScale = (Speed > MovementMaxWalkSpeed * 0.375f) ? 0.4f : 1.0f;
		const float DipTarget = FMath::Min(ImpactZ * LandCushionDipPerImpact, LandCushionMaxDip) * MoveScale;
		// -= not =, so a same-frame pivot-plant / stop-plant / start-coil kick composes
		// instead of being discarded (BB-18) — every other kick site already does this,
		// and their comments claim composition. Bounded by construction: the integrator
		// clamps MeshCushionOffset to ±LandCushionMaxDip every step regardless of how
		// much velocity is stored.
		MeshCushionVelocity -= DipTarget * LandCushionFrequency * UE_EULERS_NUMBER;
	}

	// Camera weight (M3): landing dip on the local player's camera. Additive into the
	// dip spring so it composes with an in-flight stop-settle instead of clobbering it.
	if (bEnableCameraWeight && IsLocallyControlled())
	{
		CamDipVelocity -= LandImpactIntensity * CameraLandDipMax * CameraDipFrequency * UE_EULERS_NUMBER;
	}

	SetJumpPhase(ECatJumpPhase::Land);
	OnCatLanded.Broadcast(LandImpactIntensity, JumpAirTime);

	// Kill any stale held-jump so merely *holding* the button doesn't auto-bounce on landing.
	// A *fresh* press near touchdown survives via JumpBufferTimer and is re-fired by the
	// per-frame buffer retry in UpdateJumpPhase — giving deterministic one-press-one-jump.
	StopJumping();
}

bool ACatBase::CanJumpInternal_Implementation() const
{
	if (JumpCooldownTimer > 0.0f) return false;

	// Normal grounded jump.
	if (Super::CanJumpInternal_Implementation()) return true;

	// Coyote time — allow a jump shortly after walking off a ledge (but not after jumping),
	// even though the CMC already reports falling. DoJump still applies JumpZVelocity.
	if (CoyoteTimer > 0.0f && !bLeftGroundByJumping)
	{
		return true;
	}

	return false;
}

void ACatBase::UpdateJumpGravity()
{
	UCharacterMovementComponent* CMC = GetCharacterMovement();
	if (!CMC) return;

	// Only authority and autonomous proxy need to drive physics.
	// Simulated proxies receive replicated position/velocity.
	if (!HasAuthority() && !IsLocallyControlled()) return;

	// On ground phases — snap the interpolator back to Rising so the next
	// airborne jump starts from the correct baseline, not a stale fall value.
	if (JumpPhase == ECatJumpPhase::None || JumpPhase == ECatJumpPhase::Land)
	{
		GravityScaleInterp = GravityScaleRising;
		CMC->GravityScale  = GravityScaleInterp;
		return;
	}

	const float Vz = GetVelocity().Z;
	float TargetGravityScale;

	if (Vz > ApexVelocityThreshold)
	{
		TargetGravityScale = GravityScaleRising;
	}
	else if (FMath::Abs(Vz) <= ApexVelocityThreshold)
	{
		TargetGravityScale = GravityScaleApex;
	}
	else
	{
		TargetGravityScale = GravityScaleFalling;
	}

	// Interpolate toward target — eliminates the single-frame Apex→Fall velocity spike.
	// DeltaTimeCached is set at the top of Tick() before this function is called.
	GravityScaleInterp = FMath::FInterpTo(GravityScaleInterp, TargetGravityScale, DeltaTimeCached, GravityScaleInterpSpeed);
	CMC->GravityScale  = GravityScaleInterp;
}

void ACatBase::UpdateJumpPhase(float DeltaTime)
{
	// ── Cooldown countdown ───────────────────────────────────────────
	if (JumpCooldownTimer > 0.0f)
	{
		JumpCooldownTimer -= DeltaTime;
	}

	// ── Coyote-time + jump-buffer timers ─────────────────────────────
	// bIsOnGround / bIsFalling are refreshed earlier in UpdateAnimationStates().
	if (bIsOnGround)
	{
		// Re-arm coyote every grounded frame; a fresh ground contact is not "left by jumping".
		CoyoteTimer = CoyoteTime;
		bLeftGroundByJumping = false;
	}
	else if (CoyoteTimer > 0.0f)
	{
		CoyoteTimer -= DeltaTime;
	}

	if (JumpBufferTimer > 0.0f)
	{
		JumpBufferTimer -= DeltaTime;
	}

	// Tap release for a deferred launch (PR-01): one tick after the launch, end the hold the
	// way a real tap would have. The timeout covers a Jump() that never became a launch, so
	// a stale bPressedJump can't fire a held jump later.
	if (bTapReleasePending)
	{
		TapReleaseTimeout -= DeltaTime;
		if (bTapReleaseLaunched || TapReleaseTimeout <= 0.0f)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Jump] %s tap released before its deferred launch — %s"),
				*GetName(), bTapReleaseLaunched ? TEXT("tap height") : TEXT("launch never fired, hold cleared"));
			bTapReleasePending  = false;
			bTapReleaseLaunched = false;
			StopJumping();
		}
	}

	// Standstill-anticipation countdown: the coil plays while this runs; the launch fires
	// the moment it expires. Runs BEFORE the buffer retry so the retry can't preempt it.
	if (JumpAnticipationTimer > 0.0f)
	{
		JumpAnticipationTimer -= DeltaTime;
		if (JumpAnticipationTimer <= 0.0f)
		{
			JumpAnticipationTimer = 0.0f;
			FireDeferredJump();
		}
	}

	// Per-frame buffer retry: a buffered press keeps trying until the jump is legal
	// (covers taps eaten by a same-frame release, land-recovery, and cooldown). OnJumped
	// clears the buffer on success, so exactly one jump fires per press. Held off while
	// the anticipation coil is playing.
	if (JumpBufferTimer > 0.0f && JumpAnticipationTimer <= 0.0f && IsLocallyControlled())
	{
		// Wall bounce gets the same buffer grace as a landing: a press made just before
		// the cat reaches the wall still kicks. Tried first — CanJump() is false while
		// airborne, so the bounce would otherwise never see a buffered press.
		if (Traversal && Traversal->TryWallBounce())
		{
			JumpBufferTimer = 0.0f;
		}
		else if (CanJump())
		{
			FireDeferredJump();
		}
	}

	// ── Air time accumulation ────────────────────────────────────────
	if (JumpPhase != ECatJumpPhase::None && JumpPhase != ECatJumpPhase::Land)
	{
		JumpAirTime += DeltaTime;
	}

	// ── Fall transition hold timer — counts down when Fall condition is detected ──
	// Gives the AnimBP time to finish the uncoil before SetJumpPhase(Fall) fires.
	if (bFallPending && FallTransitionHoldTimer > 0.0f)
	{
		FallTransitionHoldTimer -= DeltaTime;
	}

	const float Vz = GetVelocity().Z;

	// Fall-pose axis for the fall blendspaces — HEIGHT-ABOVE-GROUND based (AnimX pass,
	// Step 2 follow-up). The old |Vz|/impact-speed ratio saturated ~0.2 s into ANY fall
	// (falling gravity 5.5), so even a standstill hop swept the whole blendspace axis and
	// showed the Fall_low "skydive" leg-splay on the way down. Kit equivalent: "Lean Fall"
	// from the SetMaxHight ground probe — the splay belongs to how far the cat still has
	// to FALL, not how fast it is currently falling. The grid is symmetric (apex@0,
	// Fall_low@0.5, apex@1; ABP feeds 1-N), so:
	//   height <= GatherHeight -> N=1.0 (feed 0.0 -> gathered apex pose; ALL hops live here)
	//   height >= SpreadHeight -> N=0.5 (feed 0.5 -> full Fall_low skydive)
	// with a linear ramp between — a tall fall always gathers through the last
	// GatherHeight of descent, so the pose is collected by touchdown. Computed
	// continuously in every airborne phase so the axis is correct the instant Fall begins.
	if (JumpPhase != ECatJumpPhase::None && JumpPhase != ECatJumpPhase::Land)
	{
		// Raised from 150/350 (2026-07-06): those were tuned in the 125 cm tap-jump era —
		// a HELD jump apexes at ~240 cm, which sat mid-ramp and blended the fall splay in
		// right at the top of a deliberate jump (Sean's "back leg kickout at the apex").
		// Any jump apex now stays in the gathered pose; the splay is reserved for real
		// falls (walking off the taller JumpGym platforms).
		constexpr float GatherHeight = 260.0f;
		constexpr float SpreadHeight = 460.0f;
		float HeightAboveGround = SpreadHeight;   // no ground within reach -> treat as a high fall
		if (GetNetMode() != NM_DedicatedServer)   // cosmetic-only signal; skip the trace headless
		{
			FHitResult Hit;
			FCollisionQueryParams Params(FName(TEXT("CatFallHeight")), /*bTraceComplex*/ false, this);
			const FVector Feet = GetCharacterMovement()->GetActorFeetLocation();
			if (GetWorld()->LineTraceSingleByChannel(Hit, Feet, Feet - FVector(0.0f, 0.0f, SpreadHeight + 50.0f), ECC_Visibility, Params))
			{
				HeightAboveGround = Feet.Z - Hit.ImpactPoint.Z;
			}
		}
		const float SpreadAlpha = FMath::Clamp((HeightAboveGround - GatherHeight) / (SpreadHeight - GatherHeight), 0.0f, 1.0f);
		NormalizedFallSpeed = 1.0f - 0.5f * SpreadAlpha;

		// Wall transfer override (round 11, 2026-08-01): a chimney crossing is a
		// CONTROLLED move, not a fall — but the phase pins at Fall through it, this
		// probe kept running, and mid-chimney the distant floor drove the feed to the
		// Fall_low DIVE SPLAY for the whole crossing (Sean: "jump arch pose weirdly
		// pointed downwards"), whose head-down pose then pitched up into the vertical
		// cling at the catch in 0.15 s — the "crazy flip after it attaches". The cat
		// crosses GATHERED, like any deliberate hop. (Proxies don't know the transfer
		// state — cosmetic MP residual, parked with the other proxy-transfer polish.)
		if (Traversal && Traversal->IsWallTransferring())
		{
			NormalizedFallSpeed = 1.0f;
		}
	}

	switch (JumpPhase)
	{
	case ECatJumpPhase::Launch:
	{
		// Apex window reached — abort any pending fall and advance normally
		if (FMath::Abs(Vz) <= ApexVelocityThreshold)
		{
			bFallPending = false;
			FallTransitionHoldTimer = 0.0f;
			SetJumpPhase(ECatJumpPhase::Apex);
		}
		// Short hop — already past apex, heading down
		else if (Vz < -ApexVelocityThreshold)
		{
			if (!bFallPending)
			{
				// First frame the fall condition is detected: start the hold timer
				bFallPending = true;
				FallTransitionHoldTimer = MinFallTransitionHoldTime;
			}
			else if (FallTransitionHoldTimer <= 0.0f)
			{
				// Timer expired — safe to commit to Fall
				bFallPending = false;
				SetJumpPhase(ECatJumpPhase::Fall);
			}
		}
		// Safety: landed on a ledge while still rising
		if (bIsOnGround && JumpPhase == ECatJumpPhase::Launch)
		{
			bFallPending = false;
			FallTransitionHoldTimer = 0.0f;
			SetJumpPhase(ECatJumpPhase::None);
		}
		break;
	}
	case ECatJumpPhase::Apex:
	{
		if (Vz < -ApexVelocityThreshold)
		{
			if (!bFallPending)
			{
				bFallPending = true;
				FallTransitionHoldTimer = MinFallTransitionHoldTime;
			}
			else if (FallTransitionHoldTimer <= 0.0f)
			{
				bFallPending = false;
				SetJumpPhase(ECatJumpPhase::Fall);
			}
		}
		// Safety: caught a ledge at apex
		if (bIsOnGround && JumpPhase == ECatJumpPhase::Apex)
		{
			bFallPending = false;
			FallTransitionHoldTimer = 0.0f;
			SetJumpPhase(ECatJumpPhase::None);
		}
		break;
	}
	case ECatJumpPhase::Fall:
	{
		// Fall -> Land (gameplay) is handled by Landed() override, not tick.
		// NormalizedFallSpeed is updated continuously above (before the switch).
		// The ANIM Land phase can start earlier via the landing predictor below.
		UpdateLandPrediction();
		// Safety net (the Launch/Apex cases have the same): grounded WITHOUT a
		// Landed() impact — a movement-mode switch put us on the floor (traversal
		// takeover restore, future teleports). A normal landing never hits this
		// (Landed() fires during the CMC move and sets Land before this tick).
		if (bIsOnGround && JumpPhase == ECatJumpPhase::Fall)
		{
			bFallPending = false;
			FallTransitionHoldTimer = 0.0f;
			NormalizedFallSpeed = 0.0f;
			SetJumpPhase(ECatJumpPhase::None);
		}
		break;
	}
	case ECatJumpPhase::Land:
	{
		LandRecoveryTimer -= DeltaTime;
		// Decay LandImpactIntensity over the recovery window
		LandImpactIntensity = FMath::Max(LandImpactIntensity - (DeltaTime / FMath::Max(LandRecoveryDuration, 0.01f)), 0.0f);

		if (LandRecoveryTimer <= 0.0f)
		{
			LandRecoveryTimer = 0.0f;
			JumpCooldownTimer = JumpCooldown;
			NormalizedFallSpeed = 0.0f;
			SetJumpPhase(ECatJumpPhase::None);
		}
		break;
	}
	case ECatJumpPhase::None:
	default:
	{
		NormalizedFallSpeed = 0.0f;
		// Walked off a ledge without jumping — enter Fall directly
		if (bIsFalling && !bIsOnGround)
		{
			LaunchVelocityZ = FMath::Max(FMath::Abs(Vz), 100.0f);
			JumpAirTime = 0.0f;
			SetJumpPhase(ECatJumpPhase::Fall);
		}
		break;
	}
	}

	// ── Anim-facing phase (predictive landing, AnimX pass Step 2) ────
	// The ABP consumes AnimJumpPhase (not JumpPhase): identical except Land is
	// anticipated while falling with a positive prediction, so the land clip's
	// crouch-prep plays BEFORE impact (the kit's bGoLand behavior). Derived — never
	// latched: if the prediction drops (slid off a lip), this reverts to Fall and
	// the SM's Jump_Land -> Jump_Fall escape transition backs out of the land pose.
	AnimJumpPhase = (JumpPhase == ECatJumpPhase::Fall && bLandPredicted)
		? ECatJumpPhase::Land
		: JumpPhase;

	// Anticipation coil: the ABP enters Jump_Launch during the pre-launch crouch so the
	// authored anticipation frames play before the physics jump fires (gameplay JumpPhase
	// stays None until the real Jump()).
	if (JumpPhase == ECatJumpPhase::None && JumpAnticipationTimer > 0.0f)
	{
		AnimJumpPhase = ECatJumpPhase::Launch;
	}
}

void ACatBase::UpdateLandPrediction()
{
	// Cosmetic-only signal — no visuals on a dedicated server, so skip the trace.
	if (GetNetMode() == NM_DedicatedServer)
	{
		bLandPredicted = false;
		return;
	}

	const FVector Vel = GetVelocity();
	UWorld* World = GetWorld();
	if (!World || Vel.Z >= 0.0f)
	{
		bLandPredicted = false;
		return;
	}

	// Moving lands (Land_run) need less anticipation than standstill lands (Land_stop).
	const float PredictTime = bHasMovementInput ? LandPredictTimeMoving : LandPredictTimeStopping;
	const float LookaheadDist = Vel.Size() * PredictTime;
	if (LookaheadDist <= KINDA_SMALL_NUMBER)
	{
		bLandPredicted = false;
		return;
	}

	// Trace from the capsule's feet along the velocity direction — the same path the
	// cat will actually travel over the lookahead window (kit: BottomLoc + Vel×30/50).
	const FVector Start = GetCharacterMovement()->GetActorFeetLocation();
	const FVector End   = Start + Vel.GetSafeNormal() * LookaheadDist;

	FHitResult Hit;
	FCollisionQueryParams Params(FName(TEXT("CatLandPredict")), /*bTraceComplex*/ false, this);
	bLandPredicted = World->LineTraceSingleByChannel(Hit, Start, End, ECC_Visibility, Params);
}
