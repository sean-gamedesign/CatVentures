// CatPropSyncComponent.cpp — see the header for the model and why it exists.

#include "CatPropSyncComponent.h"
#include "CatBase.h"
#include "CatCenterpiece.h"
#include "CatVenturesLog.h"
#include "EngineUtils.h"
#include "Engine/ActorChannel.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/World.h"
#include "Field/FieldSystemObjects.h"
#include "GameFramework/GameStateBase.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Net/DataReplication.h"
#include "TimerManager.h"

namespace
{
	// "Moved" thresholds for the server's send filter. Below these a resting prop's solver
	// jitter would keep it on the wire forever.
	constexpr float MoveEpsilonCm  = 0.5f;
	constexpr float MoveEpsilonRad = 0.0087f;   // 0.5 deg

	// Server velocity estimate: per-tick samples, exponentially smoothed (2026-09-27). A carried
	// prop is towed by the server's copy of its cat, which on a listen server moves only when a
	// client move packet lands — the raw per-frame speed alternates ~70/220 cm/s around a steady
	// 150, and a two-sample estimate taken at a send tick carried that noise into every client's
	// extrapolation.
	constexpr float VelocitySmoothTime = 0.08f;

	// Predicted release (2026-09-27). The server adopts the carrier's release pose within
	// MaxAdoptCm; meanwhile the client holds the prop there and drops server poses more than
	// HoldAcceptCm from it (in flight from before the adopt) for up to HoldTime.
	constexpr float MaxAdoptCm   = 150.0f;
	constexpr float HoldAcceptCm = 25.0f;
	constexpr float HoldTime     = 0.5f;

	// The adopt counts as landed when the root, read a frame after the placement, is this close
	// to the target; otherwise it is re-placed, up to AdoptMaxPlaces times before going dynamic anyway.
	constexpr float AdoptLandedCm  = 5.0f;
	constexpr int32 AdoptMaxPlaces = 3;

	// Placing a follower (2026-12-19). The root's place in its component is taken when two readings
	// in a row agree with the one before to this — the copy has stopped, so the reading is true. A
	// copy still moving after OffsetPatience is taken as it reads, so that none is left unplaced.
	constexpr float  OffsetAgreeCm   = 0.05f;
	constexpr float  OffsetAgreeRad  = 0.001f;
	constexpr double OffsetPatience  = 0.5;
	// A prop that snaps frame after frame says so once in this many seconds; the 5 s line counts them all.
	constexpr double SnapLogInterval = 1.0;

	// Is a copy at rest where it was put? (2026-12-19) Looked at CheckDelayFrames after its last
	// placement — the placement is carried out by the next physics step and can be read a frame after
	// that — and counted as landed within these. One that has not landed has been moved by something
	// other than this component: it is made a follower again, at most MaxRestores times running.
	constexpr float  FollowerLandedCm  = 1.0f;
	constexpr float  FollowerLandedRad = 0.0175f;   // 1 deg
	constexpr uint64 CheckDelayFrames  = 4;
	constexpr uint8  MaxRestores       = 3;

	// Delivery (2026-12-18). A pose is about 38 bytes on the wire (measured: 1803 bytes for 48);
	// 24 a batch keeps every bunch under the unreliable size limit.
	constexpr int32 PosesPerBatch = 24;

	// Of every send, one part in this many is kept for the resting props whose repeat is due,
	// however much is moving (8 of 48). It is far more than they need — 212 displaced props
	// repeating every 2 s are 3.5 poses a send — so a room that never comes to rest cannot hold
	// up a late joiner; what they don't use goes to the moving props, and the other way round.
	constexpr int32 CatchUpShare = 6;

	// How many times the engine will carry one unreliable multicast before its actor's next net
	// update; it drops every further call (FObjectReplicator::QueueRemoteFunctionBunch). Read from
	// the engine's own setting, so a project that changes it cannot put the two out of step.
	int32 MaxBatchesPerNetUpdate()
	{
		static const IConsoleVariable* CVar = IConsoleManager::Get().FindConsoleVariable(TEXT("net.MaxRPCPerNetUpdate"));
		return CVar ? FMath::Max(1, CVar->GetInt()) : 2;
	}

	bool PoseMoved(const FTransform& A, const FTransform& B)
	{
		return FVector::DistSquared(A.GetLocation(), B.GetLocation()) > MoveEpsilonCm * MoveEpsilonCm
			|| A.GetRotation().AngularDistance(B.GetRotation()) > MoveEpsilonRad;
	}
}

UCatPropSyncComponent::UCatPropSyncComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	SetIsReplicatedByDefault(true);
}

void UCatPropSyncComponent::BeginPlay()
{
	Super::BeginPlay();
}

bool UCatPropSyncComponent::IsClient() const
{
	return GetNetMode() == NM_Client;
}

UCatPropSyncComponent* UCatPropSyncComponent::Get(const UWorld* World)
{
	const AGameStateBase* GS = World ? World->GetGameState() : nullptr;
	return GS ? GS->FindComponentByClass<UCatPropSyncComponent>() : nullptr;
}

// ── Field + transform helpers ───────────────────────────────────────

void UCatPropSyncComponent::SetDynamicState(UGeometryCollectionComponent* GCC, bool bKinematic)
{
	if (!GCC) return;
	// A uniform dynamic-state field over the whole collection. SetSimulatePhysics(false) does
	// NOT make a GC kinematic (tested 2026-09-24: the proxy kept simulating); this does.
	UUniformInteger* Node = NewObject<UUniformInteger>(GetTransientPackage());
	Node->Magnitude = static_cast<int32>(bKinematic ? EObjectStateTypeEnum::Chaos_Object_Kinematic
	                                                : EObjectStateTypeEnum::Chaos_Object_Dynamic);
	GCC->ApplyPhysicsField(true, EGeometryCollectionPhysicsTypeEnum::Chaos_DynamicState, nullptr, Node);
	if (!bKinematic)
	{
		GCC->WakeAllRigidBodies();
	}
}

void UCatPropSyncComponent::PlaceRootAt(UGeometryCollectionComponent* GCC, const FTransform& RootPose)
{
	// The GC component is NOT where the prop is (it stays where the prop was placed — see
	// ACatBase::GetPropWorldLocation), so solve for the component transform that puts the
	// ROOT at RootPose, keeping the root's current offset from the component. A kinematic
	// root follows a component transform set (FGeometryCollectionPhysicsProxy::
	// SetWorldTransform_Internal moves kinematic roots only — verified in PIE: exact to 1e-5 cm).
	const FTransform RootNow = GCC->GetRootCurrentTransform();
	const FTransform CompNow = GCC->GetComponentTransform();
	const FTransform RootInComp = RootNow.GetRelativeTransform(CompNow);
	FTransform NewComp = RootInComp.Inverse() * RootPose;
	NewComp.SetScale3D(CompNow.GetScale3D());
	GCC->SetWorldTransform(NewComp, false, nullptr, ETeleportType::TeleportPhysics);
}

// ── Placing a follower (client, 2026-12-19) ─────────────────────────
//
// PlaceRootAt reads the root back to work out where the component must go. That is right for one
// placement of a copy at rest — the server's release adopt — and wrong for a follower placed every
// frame: the root that can be read is the one from BEFORE the last placement landed (the physics
// step that carries it out starts after this component ticks, and the result is read a frame later
// still). Each placement was therefore corrected by the one before. With the eased follow that only
// rang; with a snap on every frame (a gap over SnapDistance) and a server copy that was also
// TURNING, the corrections stopped cancelling and the component ran away — doubling every 0.44 s,
// 3.69e19 cm in 25 s, then not-a-number, and with it NaN bounds, an invalid physics tree and a
// thousand failed raycasts a second on that guest (measured, Saved/Pound/Followup).
//
// A kinematic root keeps its place in its component for as long as only the component moves it, so
// that place is taken ONCE, while nothing is moving the copy, and every placement is made from it.
// Nothing is read back. Where the copy is — to ease from, to measure a snap from — is the pose
// last asked for. The offset is taken again whenever the copy has been a body of its own on this
// machine (the local cat's carry): its root has then moved and its component has not.

bool UCatPropSyncComponent::IsUsablePose(const FVector& Location, const FQuat& Rotation) const
{
	// ContainsNaN is "not finite": it catches infinities too.
	return !Location.ContainsNaN() && !Rotation.ContainsNaN() && Rotation.IsNormalized()
		&& FMath::Abs(Location.X) <= FollowLimit
		&& FMath::Abs(Location.Y) <= FollowLimit
		&& FMath::Abs(Location.Z) <= FollowLimit;
}

bool UCatPropSyncComponent::TakeOffset(FTracked& T, UGeometryCollectionComponent* GCC, double Now)
{
	const FTransform Seen = GCC->GetRootCurrentTransform().GetRelativeTransform(GCC->GetComponentTransform());
	if (Seen.ContainsNaN() || Seen.GetLocation().GetAbsMax() > FollowLimit)
	{
		// Nothing to build on. Begin again next tick; the copy is not placed meanwhile.
		T.OffsetSince = -1.0;
		T.OffsetAgree = 0;
		return false;
	}
	if (T.OffsetSince < 0.0)
	{
		T.OffsetSince = Now;
		T.OffsetSeen  = Seen;
		T.OffsetAgree = 0;
		return false;
	}

	const bool bAgrees =
		FVector::DistSquared(Seen.GetLocation(), T.OffsetSeen.GetLocation()) <= OffsetAgreeCm * OffsetAgreeCm
		&& Seen.GetRotation().AngularDistance(T.OffsetSeen.GetRotation()) <= OffsetAgreeRad;
	T.OffsetSeen  = Seen;
	T.OffsetAgree = bAgrees ? static_cast<uint8>(T.OffsetAgree + 1) : uint8(0);
	if (T.OffsetAgree < 2 && Now - T.OffsetSince < OffsetPatience) return false;

	T.RootInComp  = Seen;
	T.bHasOffset  = true;
	T.bPlaced     = false;   // where it is must be read once more, now that the reading is true
	T.OffsetSince = -1.0;
	T.OffsetAgree = 0;
	return true;
}

bool UCatPropSyncComponent::PlaceFollower(FTracked& T, UGeometryCollectionComponent* GCC, const FTransform& RootPose)
{
	FTransform NewComp = T.RootInComp.Inverse() * RootPose;
	NewComp.SetScale3D(GCC->GetComponentTransform().GetScale3D());
	NewComp.NormalizeRotation();
	if (NewComp.ContainsNaN() || NewComp.GetLocation().GetAbsMax() > 2.0 * FollowLimit)
	{
		return false;   // never hand physics a transform like that; the caller takes the offset again
	}
	GCC->SetWorldTransform(NewComp, false, nullptr, ETeleportType::TeleportPhysics);
	T.Placed  = RootPose;
	T.bPlaced = true;
	return true;
}

void UCatPropSyncComponent::CheckFollower(FTracked& T, const AActor* Prop)
{
	// A follower is only ever moved by this component, so at rest its root is where it was last put.
	// If it is not, the copy has been a body of its own on this machine — woken and dragged or pushed
	// by this machine's physics — or its offset is stale. Reading the root back says so even once
	// such a body has gone to sleep, now that the offset is fixed and no longer absorbs the difference.
	// (One thing it cannot see: a copy that was made dynamic and has not moved at all. Its collision is
	// still where it is drawn; nothing that reaches the game thread tells the two apart.)
	T.CheckFrame = 0;
	UGeometryCollectionComponent* GCC = T.GCC.Get();
	if (!GCC || !T.bPlaced) return;

	const FTransform Root = GCC->GetRootCurrentTransform();
	const float Miss = FVector::Dist(Root.GetLocation(), T.Placed.GetLocation());
	const float Turn = Root.GetRotation().AngularDistance(T.Placed.GetRotation());
	const bool bLanded = !Root.ContainsNaN() && Miss <= FollowerLandedCm && Turn <= FollowerLandedRad;
	if (bLanded)
	{
		T.Restores = 0;
		return;
	}
	if (T.Restores >= MaxRestores)
	{
		if (T.Restores == MaxRestores)
		{
			++T.Restores;   // said once; a later placement that lands clears it
			UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] CLI '%s' is still %.1f cm from where the server has it after being made a follower %d times — left until the server moves it again"),
				*GetNameSafe(Prop), Miss, static_cast<int32>(MaxRestores));
		}
		return;
	}

	++T.Restores;
	SetDynamicState(GCC, /*bKinematic=*/true);
	// Its place in the component is taken afresh once it is still (TakeOffset), and it is then put
	// back on the server's last pose like any other target.
	T.bHasOffset  = false;
	T.bPlaced     = false;
	T.OffsetSince = -1.0;
	T.OffsetAgree = 0;
	T.bHasTarget  = T.TargetTime > 0.0;
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI '%s' was not where it was put (%.1f cm, %.1f deg off) — it had moved on its own here; made a follower again (%d of %d)"),
		*GetNameSafe(Prop), Miss, FMath::RadiansToDegrees(Turn), static_cast<int32>(T.Restores), static_cast<int32>(MaxRestores));
}

// ── Registry ────────────────────────────────────────────────────────

void UCatPropSyncComponent::Scan()
{
	bScanned = true;
	UWorld* World = GetWorld();
	if (!World) return;

	const bool bClient = IsClient();
	int32 Count = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		// The shrine is kinematic and server-driven already; unreplicated actors have no
		// stable net identity to address in the batch.
		if (!A || A->IsA<ACatCenterpiece>() || !A->GetIsReplicated()) continue;
		UGeometryCollectionComponent* GCC = A->FindComponentByClass<UGeometryCollectionComponent>();
		if (!GCC || !GCC->IsSimulatingPhysics() || GCC->IsRootBroken()) continue;

		FTracked T;
		T.GCC       = GCC;
		T.SpawnPose = GCC->GetRootCurrentTransform();
		T.LastSent  = T.SpawnPose;
		if (bClient)
		{
			SetDynamicState(GCC, /*bKinematic=*/true);
			T.bFollower = true;
		}
		Props.Add(A, T);
		++Count;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] %s tracking %d intact prop(s)%s"),
		bClient ? TEXT("CLI") : TEXT("SRV"), Count,
		bClient ? TEXT(" — kinematic followers of the server's copy") : TEXT(" — authoritative, sending poses"));
}

bool UCatPropSyncComponent::IsFollower(const UGeometryCollectionComponent* GCC)
{
	if (!GCC) return false;
	const UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || !Sync->IsClient() || !Sync->bEnablePropSync) return false;
	const FTracked* T = Sync->Props.Find(GCC->GetOwner());
	return T && T->bFollower && !T->bReleased && !T->bLocalCarry;
}

void UCatPropSyncComponent::ReleaseFollower(UGeometryCollectionComponent* GCC)
{
	if (!GCC) return;
	UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || !Sync->IsClient()) return;
	if (FTracked* T = Sync->Props.Find(GCC->GetOwner()))
	{
		Sync->ReleaseTracked(*T, GCC->GetOwner());
	}
}

void UCatPropSyncComponent::ReleaseTracked(FTracked& T, const AActor* Prop)
{
	if (!T.bFollower || T.bReleased) return;
	T.bReleased  = true;
	T.bHasTarget = false;
	UGeometryCollectionComponent* GCC = T.GCC.Get();
	if (!GCC) return;

	SetDynamicState(GCC, /*bKinematic=*/false);
	// Again next tick: the pieces a break releases can keep the state their parent had when
	// it was set (the kinematic shrine sections hung in the air until this ran after the break).
	TWeakObjectPtr<UGeometryCollectionComponent> WeakGCC = GCC;
	GetWorld()->GetTimerManager().SetTimerForNextTick([WeakGCC]()
	{
		if (UGeometryCollectionComponent* G = WeakGCC.Get()) SetDynamicState(G, /*bKinematic=*/false);
	});

	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI released '%s' to local physics for its break"), *GetNameSafe(Prop));
}

void UCatPropSyncComponent::SetLocalCarry(UGeometryCollectionComponent* GCC, const ACatBase* Carrier, bool bCarrying)
{
	if (!GCC) return;
	UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || !Sync->IsClient()) return;
	FTracked* T = Sync->Props.Find(GCC->GetOwner());
	if (!T || !T->bFollower || T->bReleased) return;

	if (bCarrying)
	{
		if (T->bLocalCarry) return;
		T->bLocalCarry = true;
		T->Carrier     = Carrier;
		T->CheckFrame  = 0;   // a body of its own from here on: nothing to check until it follows again
		SetDynamicState(GCC, /*bKinematic=*/false);
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI local carry START '%s' — simulated here until release"),
			*GetNameSafe(GCC->GetOwner()));
	}
	else if (T->bLocalCarry)
	{
		Sync->EndLocalCarry(*T, GCC->GetOwner());
	}
}

bool UCatPropSyncComponent::BeginPredictedRelease(UGeometryCollectionComponent* GCC, FTransform& OutPose)
{
	if (!GCC) return false;
	UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || !Sync->IsClient()) return false;
	FTracked* T = Sync->Props.Find(GCC->GetOwner());
	if (!T || !T->bLocalCarry || T->bReleased) return false;

	OutPose = GCC->GetRootCurrentTransform();
	Sync->EndLocalCarry(*T, GCC->GetOwner());   // kinematic now; logs what the pop would have been

	// Hold here rather than easing to the pre-release server pose EndLocalCarry just targeted.
	const double Now = Sync->GetWorld()->GetTimeSeconds();
	T->Target           = FTransform(OutPose.GetRotation(), OutPose.GetLocation(), FVector::OneVector);
	T->TargetVelocity   = FVector::ZeroVector;
	T->TargetTime       = Now;
	T->bHasTarget       = true;
	T->ReleaseHoldUntil = Now + HoldTime;
	T->ReleaseHoldLoc   = OutPose.GetLocation();
	T->HoldSkipped      = 0;
	return true;
}

void UCatPropSyncComponent::AdoptClientReleasePose(UGeometryCollectionComponent* GCC, const FTransform& Pose)
{
	if (!GCC || GCC->IsRootBroken()) return;
	UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || Sync->IsClient() || !Sync->bEnablePropSync) return;

	const FTransform Root = GCC->GetRootCurrentTransform();
	const float Dist = FVector::Dist(Root.GetLocation(), Pose.GetLocation());
	if (Dist > MaxAdoptCm)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV release pose REJECTED for '%s' — %.0f cm from the server's copy (> %.0f)"),
			*GetNameSafe(GCC->GetOwner()), Dist, MaxAdoptCm);
		return;
	}

	FTracked* T = Sync->Props.Find(GCC->GetOwner());
	if (!T)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] SRV release pose for '%s' not adopted — prop is not tracked"),
			*GetNameSafe(GCC->GetOwner()));
		return;
	}

	// The documented way to move a simulating GC — kinematic, place the ROOT, dynamic again — but
	// ONE STEP PER FRAME (2026-10-03). Done in one frame on the server's DYNAMIC copy, the placement
	// could land before the kinematic field did (the proxy moves kinematic roots only) and the copy
	// stayed put: 2 of 6 releases on 09-27 logged "adopted" while the server stayed 82 / 104 cm away.
	// The 09-24 recipe was only ever verified on client copies that were ALREADY kinematic.
	// This frame: the field. ServerTick → StepAdopt does the rest on later frames.
	SetDynamicState(GCC, /*bKinematic=*/true);
	T->AdoptStep   = 1;
	T->AdoptFrame  = GFrameCounter;
	T->AdoptPlaces = 0;
	T->AdoptTarget = FTransform(Pose.GetRotation(), Pose.GetLocation(), Root.GetScale3D());
	T->AdoptFromCm = Dist;
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV adopting the carrier's release pose for '%s' (%.0f cm away) — kinematic now, placing next frame"),
		*GetNameSafe(GCC->GetOwner()), Dist);
}

void UCatPropSyncComponent::StepAdopt(FTracked& T, const AActor* Prop)
{
	// Each step needs a physics step + results sync since the previous one. The release RPC can
	// arrive before this component ticks in the same frame, so gate on the frame counter.
	if (GFrameCounter <= T.AdoptFrame) return;
	UGeometryCollectionComponent* GCC = T.GCC.Get();
	if (!GCC) { T.AdoptStep = 0; return; }
	T.AdoptFrame = GFrameCounter;

	if (T.AdoptStep == 1)
	{
		PlaceRootAt(GCC, T.AdoptTarget);
		++T.AdoptPlaces;
		T.AdoptStep = 2;
		return;
	}

	// Step 2: read the root a frame AFTER the placement. GetRootCurrentTransform() is the
	// physics-synced component-space root × the CURRENT component transform, so read in the same
	// frame as PlaceRootAt it always reports the target; only after a sync does it show whether
	// the physics body actually moved.
	const float Miss = FVector::Dist(GCC->GetRootCurrentTransform().GetLocation(), T.AdoptTarget.GetLocation());
	if (Miss > AdoptLandedCm && T.AdoptPlaces < AdoptMaxPlaces)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV adopt on '%s' — root still %.0f cm off after place %d, placing again"),
			*GetNameSafe(Prop), Miss, T.AdoptPlaces);
		PlaceRootAt(GCC, T.AdoptTarget);
		++T.AdoptPlaces;
		return;
	}

	SetDynamicState(GCC, /*bKinematic=*/false);
	T.AdoptStep        = 0;
	T.SmoothedVelocity = FVector::ZeroVector;
	T.LastMovedTime    = GetWorld()->GetTimeSeconds();   // settle-resend covers a landing under the send epsilon
	if (Miss <= AdoptLandedCm)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV adopted the carrier's release pose for '%s' (moved %.0f cm) — landed %.1f cm from target after %d place(s), dynamic again"),
			*GetNameSafe(Prop), T.AdoptFromCm, Miss, T.AdoptPlaces);
	}
	else
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] SRV adopt on '%s' DID NOT LAND — root %.0f cm from target after %d place(s); dynamic again where it is"),
			*GetNameSafe(Prop), Miss, T.AdoptPlaces);
	}
}

void UCatPropSyncComponent::EndLocalCarry(FTracked& T, const AActor* Prop)
{
	T.bLocalCarry = false;
	T.Carrier.Reset();
	UGeometryCollectionComponent* GCC = T.GCC.Get();
	if (!GCC || T.bReleased) return;   // broke while carried — its debris is local now

	SetDynamicState(GCC, /*bKinematic=*/true);
	// It was a body of its own here: its root has moved and its component has not, so its place in
	// the component is taken again once it has stopped (TakeOffset), and it is placed from there.
	T.bHasOffset  = false;
	T.bPlaced     = false;
	T.OffsetSince = -1.0;
	T.OffsetAgree = 0;
	// Poses kept arriving through the carry, so the target is current: ease onto it.
	T.bHasTarget = T.TargetTime > 0.0;
	const float Gap = T.bHasTarget
		? FVector::Dist(GCC->GetRootCurrentTransform().GetLocation(), T.Target.GetLocation()) : -1.0f;
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI local carry END '%s' — back to following, gap to server %.0f cm"),
		*GetNameSafe(Prop), Gap);
}

// ── Tick ────────────────────────────────────────────────────────────

void UCatPropSyncComponent::TickComponent(float DeltaTime, ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	// Standalone has nobody to agree with.
	if (!bEnablePropSync || GetNetMode() == NM_Standalone) return;

	if (!bScanned)
	{
		ScanDelay -= DeltaTime;
		if (ScanDelay > 0.0f) return;
		Scan();
	}

	if (GetOwner()->HasAuthority()) ServerTick(DeltaTime);
	else                            ClientTick(DeltaTime);

	StatsAccum += DeltaTime;
	if (StatsAccum >= 5.0f)
	{
		if (StatsSent > 0 || StatsReceived > 0 || StatsSnaps > 0 || StatsRefused > 0)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[PropSync] %s last 5 s: %d pose(s) sent, %d received, %d snap(s), at most %d left waiting by one send, %d refused"),
				IsClient() ? TEXT("CLI") : TEXT("SRV"), StatsSent, StatsReceived, StatsSnaps, StatsWaiting, StatsRefused);
		}
		StatsAccum = 0.0f; StatsSent = StatsReceived = StatsSnaps = StatsWaiting = StatsRefused = 0;
	}
}

void UCatPropSyncComponent::ServerTick(float DeltaTime)
{
	const double Now = GetWorld()->GetTimeSeconds();

	// Velocity every tick, smoothed (see VelocitySmoothTime) — the GC's own component velocity is
	// not the prop's (the component never moves on the server).
	for (auto It = Props.CreateIterator(); It; ++It)
	{
		FTracked& T = It.Value();
		UGeometryCollectionComponent* GCC = T.GCC.Get();
		// Broken props leave the registry: from the break on, every machine owns its debris.
		if (!It.Key().Get() || !GCC || GCC->IsRootBroken()) { It.RemoveCurrent(); continue; }

		if (T.AdoptStep != 0)
		{
			// Mid-adopt the root jumps by the adopt distance: keep that out of the velocity
			// estimate, and resume sampling from wherever the adopt leaves it.
			StepAdopt(T, It.Key().Get());
			T.PrevSampleLoc  = GCC->GetRootCurrentTransform().GetLocation();
			T.PrevSampleTime = Now;
			continue;
		}

		const FVector Loc = GCC->GetRootCurrentTransform().GetLocation();
		if (T.PrevSampleTime >= 0.0 && Now > T.PrevSampleTime)
		{
			const float Dt = static_cast<float>(Now - T.PrevSampleTime);
			const FVector Raw = (Loc - T.PrevSampleLoc) / Dt;
			T.SmoothedVelocity = FMath::Lerp(T.SmoothedVelocity, Raw, 1.0f - FMath::Exp(-Dt / VelocitySmoothTime));
		}
		T.PrevSampleLoc  = Loc;
		T.PrevSampleTime = Now;
	}

	// ── Send ────────────────────────────────────────────────────────
	const float SendInterval = 1.0f / SendRate;
	// Capped: with nobody connected, or while waiting for room below, the credit must not pile up.
	SendAccum = FMath::Min(SendAccum + DeltaTime, 2.0f * SendInterval);
	if (SendAccum < SendInterval) return;

	// What the engine will still carry — see the header and SendAllowance. Until 2026-12-18 every
	// prop that qualified went out in the same tick, in as many batches as it took, and was booked as
	// sent whether or not the engine carried it. Past two batches the rest was dropped, tick after
	// tick the same props (the registry's order): with more than 48 moving the others stood still on
	// every client, and the repeat of more than 48 displaced props never reached a late joiner
	// (measured 2026-12-18: 162 displaced, 114 never arrived).
	int32 RoomForAll = 0;
	const int32 RoomForSome = SendAllowance(RoomForAll);
	int32 Batches = RoomForAll;
	if (Batches <= 0 && RoomForSome > 0)
	{
		// One client could take a send and another still holds the last one. Clients that are sent
		// the same thing run out of room together, so this is a frame's difference: give the slower
		// one about a send interval to come level, then go on without it. (Going on at once cost
		// each of two clients a quarter to a third of the poses in a long storm, measured
		// 2026-12-18; a client that stays behind — one still loading in — loses the send, as it
		// always has, and the repeat reaches it.)
		const int32 Patience = FMath::Max(1, FMath::RoundToInt(SendInterval / FMath::Max(DeltaTime, UE_KINDA_SMALL_NUMBER)));
		if (SendsHeld++ >= Patience) Batches = RoomForSome;
	}
	if (Batches <= 0)
	{
		// The batches of the last send are still waiting to go out — net updates and send ticks do
		// not line up frame for frame, and a connection that has used up its bandwidth is put off to
		// a later frame — or nobody is connected at all (a session played alone). Anything sent now
		// would be dropped, so wait: the credit stays, nothing is booked, and the next send goes out
		// as soon as there is room, with the poses as they are then.
		return;
	}
	SendsHeld = 0;
	const int32 Budget = Batches * PosesPerBatch;
	// Carry the remainder: a reset to 0 turned the 30 Hz cadence into an irregular one (at
	// 120 fps, 4 frames fell a hair short of the interval, so it sent every 5th = 24 Hz).
	SendAccum = FMath::Fmod(SendAccum, SendInterval);

	// What a cat has in its mouth goes first, whatever else is happening: the cats watching a carry
	// must not see it stutter because a shelf came down in the next room.
	TArray<const UPrimitiveComponent*, TInlineAllocator<4>> HeldBodies;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent())
		{
			HeldBodies.Add(It->GetGrabbedComponent());
		}
	}

	// Who wants to go out this tick. Nothing is queued and no pose is kept from one tick to the
	// next: a prop left waiting is looked at afresh next time, with the pose it has then.
	struct FCandidate
	{
		AActor*    Prop;
		FTracked*  Tracked;   // into Props — nothing is added or removed below
		FTransform Pose;
		int32      Ordinal;   // its place in the registry's order: what the cursors count in
	};
	TArray<FCandidate, TInlineAllocator<4>> Held;
	TArray<FCandidate> Live;   // moving, or just stopped
	TArray<FCandidate> Due;    // at rest away from its placed spot, and its repeat is due

	int32 Ordinal = -1;
	for (auto It = Props.CreateIterator(); It; ++It)
	{
		++Ordinal;
		AActor* Prop = It.Key().Get();
		FTracked& T  = It.Value();
		UGeometryCollectionComponent* GCC = T.GCC.Get();
		// Mid-adopt the pose isn't authoritative yet (the old spot, or a placement not yet proven);
		// the landed pose goes out once StepAdopt finishes (it moved, or the settle-resend window).
		if (!Prop || !GCC || T.AdoptStep != 0) continue;

		const FTransform Pose = GCC->GetRootCurrentTransform();

		// Measured against the pose that last WENT OUT: a prop that had to wait stays "moved" until
		// it has been sent, and its settle window starts from then.
		const bool bMoved = PoseMoved(Pose, T.LastSent);
		if (bMoved) T.LastMovedTime = Now;

		if (bMoved || Now - T.LastMovedTime < SettleResendTime)
		{
			// Moving, or settling (the batches are unreliable: the final pose is repeated for a while).
			if (HeldBodies.Contains(GCC)) Held.Add(FCandidate{ Prop, &T, Pose, Ordinal });
			else                          Live.Add(FCandidate{ Prop, &T, Pose, Ordinal });
		}
		else if (Now - T.LastSentTime >= KeyframeInterval && PoseMoved(Pose, T.SpawnPose))
		{
			// The periodic catch-up: packet loss, and a client that started following late.
			Due.Add(FCandidate{ Prop, &T, Pose, Ordinal });
		}
	}

	TArray<FCatPropPose> Out;
	Out.Reserve(FMath::Min(Budget, Held.Num() + Live.Num() + Due.Num()));

	// Only here is a prop booked as sent.
	auto Emit = [&Out, Now](const FCandidate& C)
	{
		C.Tracked->LastSent     = C.Pose;
		C.Tracked->LastSentTime = Now;
		FCatPropPose& P = Out.AddDefaulted_GetRef();
		P.Prop     = C.Prop;
		P.Location = C.Pose.GetLocation();
		P.Rotation = C.Pose.GetRotation();
		P.Velocity = C.Tracked->SmoothedVelocity;
	};

	// A list that does not fit its share is taken up where the last send left it and round again
	// (the registry's order), so nobody waits longer than ceil(waiting / share) sends, and nobody
	// is passed over because of where it stands in the registry.
	auto EmitShare = [&Emit](const TArray<FCandidate>& List, int32& Cursor, int32 Share)
	{
		const int32 Num = List.Num();
		Share = FMath::Min(Share, Num);
		if (Share <= 0) return;

		int32 Start = 0;
		if (Share < Num)
		{
			while (Start < Num && List[Start].Ordinal < Cursor) ++Start;
			if (Start == Num) Start = 0;
		}
		for (int32 i = 0; i < Share; ++i)
		{
			Emit(List[(Start + i) % Num]);
		}
		Cursor = List[(Start + Share - 1) % Num].Ordinal + 1;
	};

	for (const FCandidate& C : Held)
	{
		if (Out.Num() < Budget) Emit(C);
	}
	const int32 CatchUp = FMath::Min(Due.Num(), FMath::Max(1, Budget / CatchUpShare));
	EmitShare(Live, LiveCursor, Budget - Out.Num() - CatchUp);
	EmitShare(Due,  DueCursor,  Budget - Out.Num());

	StatsWaiting = FMath::Max(StatsWaiting, Held.Num() + Live.Num() + Due.Num() - Out.Num());
	if (Out.Num() > 0) SendBatched(Out);
}

void UCatPropSyncComponent::SendBatched(const TArray<FCatPropPose>& Poses)
{
	// Never more than the caller's budget: every batch here is one the engine will carry.
	for (int32 i = 0; i < Poses.Num(); i += PosesPerBatch)
	{
		TArray<FCatPropPose> Batch(Poses.GetData() + i, FMath::Min(PosesPerBatch, Poses.Num() - i));
		Multicast_PropPoses(Batch);
	}
	StatsSent += Poses.Num();
}

int32 UCatPropSyncComponent::SendAllowance(int32& OutRoomForAll)
{
	// The engine counts the calls of an unreliable multicast per client, in that client's channel
	// for the owning actor, from the moment the channel last replicated; at net.MaxRPCPerNetUpdate
	// it drops (FObjectReplicator::QueueRemoteFunctionBunch) — and the count is cleared only when
	// the queued calls are really written out (FObjectReplicator::ReplicateProperties), which is
	// NOT every time the actor comes up for an update: a client that has used its bandwidth for the
	// frame is skipped and keeps what it holds. So read the count itself rather than keep one here
	// (a count of our own, cleared in PreReplication, lost a third of the poses in a burst,
	// measured 2026-12-18).
	OutRoomForAll = 0;
	const UWorld* World = GetWorld();
	const UNetDriver* Driver = World ? World->GetNetDriver() : nullptr;
	if (!Driver) return 0;

	static const FName PoseRPC = GET_FUNCTION_NAME_CHECKED(UCatPropSyncComponent, Multicast_PropPoses);
	const int32 MaxCalls = MaxBatchesPerNetUpdate();

	// Returned: the room of the client that has the most. OutRoomForAll: of the one that has the least.
	int32 Room = 0;
	int32 Least = MAX_int32;
	for (UNetConnection* Connection : Driver->ClientConnections)
	{
		UActorChannel* Channel = Connection ? Connection->FindActorChannelRef(GetOwner()) : nullptr;
		if (!Channel) continue;   // no game state on that client yet: it is sent nothing either way

		int32 Calls = 0;
		if (const TSharedRef<FObjectReplicator>* Replicator = Channel->ReplicationMap.Find(this))
		{
			for (const FObjectReplicator::FRPCCallInfo& Info : (*Replicator)->RemoteFuncInfo)
			{
				if (Info.FuncName == PoseRPC)
				{
					Calls = Info.Calls;
					break;
				}
			}
		}
		const int32 Left = FMath::Max(0, MaxCalls - Calls);
		Room  = FMath::Max(Room, Left);
		Least = FMath::Min(Least, Left);
	}
	OutRoomForAll = (Least == MAX_int32) ? 0 : Least;
	return Room;
}

void UCatPropSyncComponent::Multicast_PropPoses_Implementation(const TArray<FCatPropPose>& Poses)
{
	if (GetOwner()->HasAuthority() || !bEnablePropSync) return;   // the server IS the source
	for (const FCatPropPose& P : Poses)
	{
		FTracked* T = P.Prop ? Props.Find(P.Prop.Get()) : nullptr;
		if (!T || !T->bFollower || T->bReleased) continue;

		// Nothing that is not finite, or is out of the world, gets as far as a target (2026-12-19).
		// The copy keeps the last pose it accepted; nothing about it is changed, so the next usable
		// pose is followed like any other. Said once per prop each way — a prop that has fallen out
		// of the world on the server is sent on every send for as long as it falls.
		const FVector PoseLoc(P.Location);
		if (!IsUsablePose(PoseLoc, P.Rotation) || FVector(P.Velocity).ContainsNaN())
		{
			++StatsRefused;
			if (!T->bRefusing)
			{
				T->bRefusing = true;
				UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] CLI refusing the server's poses for '%s' — not finite, or more than %.0f cm out (%s); its copy stays where it last was"),
					*GetNameSafe(P.Prop.Get()), FollowLimit, *PoseLoc.ToCompactString());
			}
			continue;
		}
		if (T->bRefusing)
		{
			T->bRefusing = false;
			UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI following '%s' again — the server's pose is usable (%s)"),
				*GetNameSafe(P.Prop.Get()), *PoseLoc.ToCompactString());
		}

		if (T->ReleaseHoldUntil > 0.0)
		{
			// Predicted release: poses sent before the server adopted our release pose would
			// flick the prop back toward the old server copy — drop them until one agrees.
			const float Dist = FVector::Dist(FVector(P.Location), T->ReleaseHoldLoc);
			const bool bAgrees = Dist <= HoldAcceptCm;
			if (!bAgrees && GetWorld()->GetTimeSeconds() < T->ReleaseHoldUntil)
			{
				++T->HoldSkipped;
				continue;
			}
			UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI release hold on '%s' ended — %s (%d stale pose(s) dropped, %.0f cm)"),
				*GetNameSafe(P.Prop.Get()), bAgrees ? TEXT("server agrees") : TEXT("timed out, easing"), T->HoldSkipped, Dist);
			T->ReleaseHoldUntil = 0.0;
			T->HoldSkipped      = 0;
		}
		T->Target         = FTransform(P.Rotation, P.Location, FVector::OneVector);
		T->TargetVelocity = P.Velocity;
		T->TargetTime     = GetWorld()->GetTimeSeconds();
		T->bHasTarget     = true;
		++StatsReceived;
	}
}

void UCatPropSyncComponent::ClientTick(float DeltaTime)
{
	const float Alpha = 1.0f - FMath::Exp(-FollowRate * DeltaTime);
	const double WorldNow = GetWorld()->GetTimeSeconds();
	for (auto It = Props.CreateIterator(); It; ++It)
	{
		FTracked& T = It.Value();
		if (T.bLocalCarry)
		{
			// Simulated here while the local cat carries it. Self-heal: however the carry ended
			// (release, drift drop, stagger drop, the pawn going away), stop simulating it here.
			const ACatBase* Carrier = T.Carrier.Get();
			if (!Carrier || !Carrier->IsGrabbing()) EndLocalCarry(T, It.Key().Get());
			continue;
		}
		if (!T.bFollower || T.bReleased) continue;
		if (T.bHasOffset && !T.bHasTarget)
		{
			// At rest where the server has it — once its last placement has had time to land, see that it did.
			if (T.CheckFrame != 0 && GFrameCounter >= T.CheckFrame) CheckFollower(T, It.Key().Get());
			continue;
		}
		UGeometryCollectionComponent* GCC = T.GCC.Get();
		if (!GCC) { It.RemoveCurrent(); continue; }
		if (GCC->IsRootBroken())
		{
			// Broke by a path that skipped ForceShatterGC — hand it back all the same.
			ReleaseTracked(T, It.Key().Get());
			continue;
		}

		// The root's place in its component first: nothing is placed until it is known.
		if (!T.bHasOffset && !TakeOffset(T, GCC, WorldNow)) continue;
		if (!T.bHasTarget) continue;

		// The server's pose is already a send interval + an ease behind the cat that is moving
		// it; run the target ahead along the server's velocity by the sample's age (capped) so
		// a carried prop keeps up. A resting prop sends ~zero velocity, so it lands exactly.
		//
		// Plus one frame (2026-12-19). A placement made now is carried out by the NEXT physics step, so
		// the copy is where it was put one frame late. PlaceRootAt's stale reading used to make up for
		// that by accident — it over-corrected by about a frame of travel — and placing from the pose
		// last asked for does not: measured at 19 fps, a prop the host carried trailed 6.0 cm on the
		// guests instead of 1.1 until the frame was added here.
		const float Age = FMath::Min(static_cast<float>(WorldNow - T.TargetTime) + DeltaTime, MaxExtrapolation);
		FTransform Goal = T.Target;
		Goal.AddToTranslation(T.TargetVelocity * Age);
		if (!IsUsablePose(Goal.GetLocation(), Goal.GetRotation()))
		{
			Goal = T.Target;   // the sample was usable; run ahead, it is not — follow the sample itself
		}

		// Where the copy is: the pose last asked for. Read back, the root is still the one from
		// before that placement landed (see the note above TakeOffset) — except just after the
		// offset was taken, when nothing has been placed yet and the reading is true.
		const FTransform From = T.bPlaced ? T.Placed : GCC->GetRootCurrentTransform();
		const float Gap = FVector::Dist(From.GetLocation(), Goal.GetLocation());
		FTransform Next;
		if (Gap > SnapDistance)
		{
			Next = Goal;
			++StatsSnaps;
			if (WorldNow - T.LastSnapLog >= SnapLogInterval)
			{
				T.LastSnapLog = WorldNow;
				UE_LOG(LogCatVentures, Log, TEXT("[PropSync] CLI snapped '%s' %.0f cm to the server's pose"),
					*GetNameSafe(It.Key().Get()), Gap);
			}
		}
		else
		{
			Next.SetLocation(FMath::Lerp(From.GetLocation(), Goal.GetLocation(), Alpha));
			Next.SetRotation(FQuat::Slerp(From.GetRotation(), Goal.GetRotation(), Alpha));
		}

		// Arrived at a prop that has stopped — idle until the server moves it again. (A moving
		// target keeps following: its extrapolated goal keeps advancing between samples.)
		if (!PoseMoved(Next, Goal) && T.TargetVelocity.SizeSquared() < 1.0f)
		{
			Next = Goal;
			T.bHasTarget = false;
		}
		Next.SetScale3D(From.GetScale3D());
		if (!PlaceFollower(T, GCC, Next))
		{
			// The transform worked out for it is not one to give physics. Leave the copy where it
			// is and take its offset afresh; the next pose from the server starts it following again.
			++StatsRefused;
			T.bHasTarget  = false;
			T.bHasOffset  = false;
			T.bPlaced     = false;
			T.OffsetSince = -1.0;
			T.OffsetAgree = 0;
		}
		else if (!T.bHasTarget)
		{
			T.CheckFrame = GFrameCounter + CheckDelayFrames;   // arrived: see in a few frames that it landed
		}
	}
}
