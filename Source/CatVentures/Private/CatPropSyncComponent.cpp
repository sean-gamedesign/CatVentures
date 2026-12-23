// CatPropSyncComponent.cpp — see the header for the model and why it exists.

#include "CatPropSyncComponent.h"
#include "CatBase.h"
#include "CatCenterpiece.h"
#include "CatVenturesLog.h"
#include "EngineUtils.h"
#include "Engine/ActorChannel.h"
#include "Engine/NetConnection.h"
#include "Engine/NetDriver.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "Field/FieldSystemObjects.h"
#include "GameFramework/GameStateBase.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Net/DataReplication.h"
#include "Net/UnrealNetwork.h"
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

	// Lost props (Fix 1C, 2026-12-19). A lost prop whose place is taken looks again this often, for as
	// long as it takes: nothing is ever dropped onto a cat or a prop. The place counts as taken only
	// where something is more than ReturnClearanceCm inside the prop's own box there — the dressing was
	// authored a few cm inside its neighbours (lids 2 cm into their tubs). A prop lost again within
	// QuickLossWindow of being put back, MaxQuickLosses times running, has a place that keeps losing
	// it (a hole, or authored inside the floor): it is isolated and reported, not put back forever.
	constexpr double RecoverRetryInterval = 1.0;
	constexpr float  ReturnClearanceCm    = 3.0f;
	constexpr double QuickLossWindow      = 10.0;
	constexpr uint8  MaxQuickLosses       = 3;
	// A placement is read back no sooner than this many frames after it was asked for: the results a
	// component reads during its tick are a physics step old, and with the new component transform
	// they report the target whatever the body did (measured 2026-12-19: "landed 0.0 cm" one frame on,
	// for a body that had not moved yet).
	constexpr uint64 RecoverVerifyFrames  = 2;
	// Still means slower than this (cm/s) on the game thread's own reading.
	constexpr float  StillSpeed           = 1.0f;
	// A prop the map put inside a lost prop's box stays out of its way only while it is still within
	// this of where the map put it — a woken stack settles by a few cm (loose props ease out of what
	// they were authored inside).
	constexpr float  NeighbourStaysCm     = 5.0f;
	constexpr float  NeighbourStaysRad    = 0.087f;   // 5 deg
	// A lost prop's place is first looked at this long after it was lost: what it held up (a box on a
	// box) is still falling into that place the moment it goes, and was judged clear and then landed on
	// (measured 2026-12-19: the Lockdown box put back 16 cm off, under its fallen top box). And a prop
	// the map put with it that is still moving counts as being in the way.
	constexpr double FirstLookDelay       = 1.0;
	constexpr float  SettledSpeed         = 5.0f;     // cm/s
	// Every step of a return waits for the prop to be held still — kinematic, and not moving on the game
	// thread's reading. One that has not been for this long will never be (something made it dynamic, or
	// its body has gone bad): it is isolated and reported (Fix 1C review, 2026-12-19). Waiting for a taken
	// place or for a support is not counted — those waits start only once it is held still.
	constexpr double RecoverStillTimeout  = 5.0;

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

void UCatPropSyncComponent::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(UCatPropSyncComponent, Isolated);
}

// ── Lost-prop settings (Fix 1C) ─────────────────────────────────────

UCatPropRecoverySettings::UCatPropRecoverySettings()
{
	CategoryName = TEXT("Game");
}

bool UCatPropRecoverySettings::FindRecoverBelowZ(const UWorld* World, float& OutZ)
{
	if (!World || !World->GetPackage()) return false;
	// A play-in-editor world's package is /Game/Maps/UEDPIE_<n>_<map>: compare the map's own name.
	const FString Here = UWorld::RemovePIEPrefix(World->GetPackage()->GetName());
	for (const FCatPropRecoveryMap& Entry : GetDefault<UCatPropRecoverySettings>()->Maps)
	{
		if (!Entry.Map.IsNull() && Entry.Map.ToSoftObjectPath().GetLongPackageName() == Here)
		{
			OutZ = Entry.RecoverBelowZ;
			return true;
		}
	}
	return false;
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
	const bool bOffline = GetNetMode() == NM_Standalone;
	int32 Count = 0;
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		// The shrine is kinematic and server-driven already; unreplicated actors have no
		// stable net identity to address in the batch.
		if (!A || A->IsA<ACatCenterpiece>() || !A->GetIsReplicated()) continue;
		UGeometryCollectionComponent* GCC = A->FindComponentByClass<UGeometryCollectionComponent>();
		if (Isolated.Contains(A))
		{
			IsolateHere(A, GCC);   // a guest joining after the server took it out of physics
			continue;
		}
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
		else
		{
			// Fix 1C: its box where the map placed it, in its root's frame — what a lost prop's place
			// is checked with before it is put back. (Exact while the root has no rotation inside its
			// component, as for every one-piece prop; a little larger otherwise.)
			const FTransform RootInComp(GCC->GetRootCurrentComponentSpaceTransform());
			const FBox RootBox = GCC->CalcBounds(RootInComp.Inverse()).GetBox();
			T.SpawnBoxCentre = RootBox.GetCenter();
			T.SpawnBoxExtent = RootBox.GetExtent();
		}
		Props.Add(A, T);
		++Count;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] %s tracking %d intact prop(s)%s"),
		bClient ? TEXT("CLI") : (bOffline ? TEXT("OFF") : TEXT("SRV")), Count,
		bClient ? TEXT(" — kinematic followers of the server's copy")
		        : (bOffline ? TEXT(" — offline: nothing is sent, only lost props are looked after") : TEXT(" — authoritative, sending poses")));

	if (bClient) return;
	bRecoveryOn = UCatPropRecoverySettings::FindRecoverBelowZ(World, RecoverBelowZ);
	if (!bRecoveryOn)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] no line for lost props on this map (Project Settings → Game → Prop Recovery): a prop that falls out keeps falling"));
		return;
	}
	// Every prop is where the map placed it. The props already inside a prop's box now are ones the map
	// put there (a lid on its tub, a box on a box): while such a neighbour stays exactly where the map
	// put it, it does not keep the prop from coming back. Anything else that reads as taken now — a cat
	// standing in a place, or a place inside something that is not a prop — is said here, because a
	// lost prop would wait there for good.
	for (auto& Pair : Props)
	{
		const FVector Scale  = Pair.Value.SpawnPose.GetScale3D().GetAbs();
		const FVector Half   = (Pair.Value.SpawnBoxExtent * Scale - FVector(ReturnClearanceCm)).ComponentMax(FVector(1.0));
		const FVector Centre = Pair.Value.SpawnPose.TransformPosition(Pair.Value.SpawnBoxCentre);
		FCollisionObjectQueryParams Types;
		Types.AddObjectTypesToQuery(ECC_Destructible);
		Types.AddObjectTypesToQuery(ECC_PhysicsBody);
		FCollisionQueryParams Params(SCENE_QUERY_STAT(CatPropReturn), /*bTraceComplex=*/false, Pair.Key.Get());
		TArray<FOverlapResult> Hits;
		World->OverlapMultiByObjectType(Hits, Centre, Pair.Value.SpawnPose.GetRotation(), Types, FCollisionShape::MakeBox(Half), Params);
		for (const FOverlapResult& Hit : Hits)
		{
			AActor* A = Hit.GetActor();
			if (A && A != Pair.Key.Get() && Props.Contains(A)) Pair.Value.AuthoredNeighbours.AddUnique(A);
		}
	}
	TArray<FString> Taken;
	int32 WithNeighbours = 0;
	for (const auto& Pair : Props)
	{
		WithNeighbours += Pair.Value.AuthoredNeighbours.Num() > 0 ? 1 : 0;
		if (const AActor* InTheWay = WhatOccupies(Pair.Value, Pair.Key.Get()))
		{
			Taken.Add(FString::Printf(TEXT("%s (by %s)"), *GetNameSafe(Pair.Key.Get()), *GetNameSafe(InTheWay)));
		}
	}
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] lost props: %d place(s) hold props the map put inside each other; those neighbours do not keep each other out while they stay put"),
		WithNeighbours);
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] lost props: below z %.0f a prop is put back where the map placed it; %d of %d places already read as taken%s%s"),
		RecoverBelowZ, Taken.Num(), Props.Num(), Taken.Num() ? TEXT(": ") : TEXT(""), *FString::Join(Taken, TEXT(", ")));
}

bool UCatPropSyncComponent::IsFollower(const UGeometryCollectionComponent* GCC)
{
	if (!GCC) return false;
	const UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || !Sync->IsClient() || !Sync->bEnablePropSync) return false;
	const FTracked* T = Sync->Props.Find(GCC->GetOwner());
	return T && T->bFollower && !T->bReleased && !T->bLocalCarry;
}

bool UCatPropSyncComponent::IsRecovering(const UGeometryCollectionComponent* GCC)
{
	if (!GCC) return false;
	const UCatPropSyncComponent* Sync = Get(GCC->GetWorld());
	if (!Sync || Sync->IsClient()) return false;
	const FTracked* T = Sync->Props.Find(GCC->GetOwner());
	return T && T->RecoverStep != 0;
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

// ── Lost props (authority, Fix 1C, 2026-12-19) ──────────────────────
//
// A prop that tunnels through a floor falls for good: its actor never moves (only the physics does),
// so the engine's KillZ never sees it, and nothing brought it back. Now, on a map with a line, an
// intact prop whose root goes below it is (1) let go by whoever holds it and held still where it is —
// kinematic, so it neither falls further nor is towed; (2) put back where the map placed it, as soon as
// that place is clear of cats and props (looked at once a second, for as long as it takes); (3) checked
// a frame later that it landed (placed again up to three times); (4) left one more frame — the physics
// step after a kinematic move clears the speed of the move — then made dynamic, at rest and awake.
// The steps are the release adopt's (StepAdopt), each on a later frame than the one before.
// A prop whose pose is not finite is not put back anywhere: it is isolated (see Isolate).

void UCatPropSyncComponent::RecoveryTick()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (auto It = Props.CreateIterator(); It; ++It)
	{
		AActor* Prop = It.Key().Get();
		FTracked& T  = It.Value();
		UGeometryCollectionComponent* GCC = T.GCC.Get();
		// The gone and the broken are dropped by ServerTick; an adopt in flight finishes first.
		if (!Prop || !GCC || GCC->IsRootBroken() || T.AdoptStep != 0) continue;

		// Not finite. The game thread never takes a not-finite pose from physics — the root keeps its last
		// good one — but the speed it reads does go not-a-number, for about a tenth of a second (measured
		// 2026-12-19), while the body is already poisoning the solver's tree and every query near it.
		// Checked BEFORE a return in progress too (Fix 1C review, 2026-12-19): a body that went bad in the
		// one physics step between its loss being seen and its switch to kinematic never took that switch,
		// was never isolated, and left invalid bounds in the solver's tree every frame (Saved/Pound/Fix1C/Review).
		const FTransform Root = GCC->GetRootCurrentTransform();
		const FVector Speed   = GCC->GetPhysicsLinearVelocity();
		if (Root.ContainsNaN() || Speed.ContainsNaN())
		{
			Isolate(Prop, GCC, Root.ContainsNaN() ? TEXT("its pose is not finite") : TEXT("its speed is not finite"), Root.GetLocation());
			It.RemoveCurrent();
			continue;
		}

		if (T.RecoverStep != 0)
		{
			if (!StepRecovery(T, Prop, Now)) It.RemoveCurrent();
			continue;
		}

		if (bRecoveryOn && Root.GetLocation().Z < RecoverBelowZ && !BeginRecovery(T, Prop, Root, Now))
		{
			It.RemoveCurrent();
		}
	}
}

bool UCatPropSyncComponent::BeginRecovery(FTracked& T, AActor* Prop, const FTransform& Root, double Now)
{
	UGeometryCollectionComponent* GCC = T.GCC.Get();
	T.QuickLosses = (Now - T.LastRecovered < QuickLossWindow) ? static_cast<uint8>(T.QuickLosses + 1) : uint8(0);
	if (T.QuickLosses >= MaxQuickLosses)
	{
		Isolate(Prop, GCC, FString::Printf(TEXT("it left the world again within %.0f s of being put back, %d times running"),
			QuickLossWindow, static_cast<int32>(T.QuickLosses)), Root.GetLocation());
		return false;
	}

	ReleaseGrabsOn(GCC);   // nothing tows it while it is moved, and no joint is left to it
	SetDynamicState(GCC, /*bKinematic=*/true);
	// No collision until it is back and still. A placement arrives in ONE physics step, with the whole
	// move as its speed (~61 000 cm/s for 10 m), and anything it touched there was hit at that speed: a
	// tub put back under its lid sent the lid 12 km (measured 2026-12-19). The actor-level switch is the
	// one a Geometry Collection passes to its physics (OnActorEnableCollisionChanged → its filter data).
	T.bCollisionWas = Prop->GetActorEnableCollision();
	Prop->SetActorEnableCollision(false);
	T.RecoverStep      = 1;
	T.RecoverFrame     = GFrameCounter;
	T.RecoverPlaces    = 0;
	T.RecoverSince     = Now;
	T.NextClearCheck   = Now + FirstLookDelay;
	T.bLoggedWaiting   = false;
	T.NotStillSince    = -1.0;
	T.SmoothedVelocity = FVector::ZeroVector;
	if (T.bSentHome)
	{
		UE_LOG(LogCatVentures, Verbose, TEXT("[PropSync] SRV '%s' is sent home by a reset"), *GetNameSafe(Prop));
	}
	else
	{
		UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV '%s' left the playable world (z %.0f, below %.0f) — held still; it goes back where the map placed it"),
			*GetNameSafe(Prop), Root.GetLocation().Z, RecoverBelowZ);
	}
	return true;
}

int32 UCatPropSyncComponent::ReturnAllHome(const UWorld* World, FName OnlyTagged)
{
	UCatPropSyncComponent* Sync = Get(World);
	if (!Sync || !Sync->GetOwner()->HasAuthority()) return 0;
	const double Now = World->GetTimeSeconds();
	int32 Sent = 0;
	for (auto It = Sync->Props.CreateIterator(); It; ++It)
	{
		FTracked& T = It.Value();
		AActor* Prop = It.Key().Get();
		UGeometryCollectionComponent* GCC = T.GCC.Get();
		if (!Prop || !GCC || GCC->IsRootBroken() || T.RecoverStep != 0 || T.AdoptStep != 0) continue;
		if (!OnlyTagged.IsNone() && !Prop->ActorHasTag(OnlyTagged)) continue;
		const FTransform Root = GCC->GetRootCurrentTransform();
		if (FVector::Dist(Root.GetLocation(), T.SpawnPose.GetLocation()) < 2.0f && Root.GetRotation().AngularDistance(T.SpawnPose.GetRotation()) < 0.05f) continue;
		T.LastRecovered = -1000.0;   // asked for, not lost: it does not count towards a place that keeps losing its prop
		// Awake first. A body asleep takes the switch to kinematic without reporting it, so HeldStill waited
		// for ever and the prop was isolated after RecoverStillTimeout (measured 2026-12-21). A lost prop is
		// falling, so it is always awake.
		GCC->WakeAllRigidBodies();
		T.bSentHome = true;
		if (!Sync->BeginRecovery(T, Prop, Root, Now)) { It.RemoveCurrent(); continue; }
		++Sent;
	}
	return Sent;
}

bool UCatPropSyncComponent::StepRecovery(FTracked& T, AActor* Prop, double Now)
{
	// Each step needs a physics step since the one before (see StepAdopt).
	if (GFrameCounter <= T.RecoverFrame) return true;
	UGeometryCollectionComponent* GCC = T.GCC.Get();

	// Every step below waits for this. Not holding still for RecoverStillTimeout means it never will: made
	// dynamic by something else, it falls for ever with no collision; a body gone bad as it was lost never
	// took its switch to kinematic (both measured 2026-12-19, Saved/Pound/Fix1C/Review). Isolated, said once.
	// The clock stops whenever it is still — so a taken place, a support coming back first and the once-a-
	// second look, which all wait AFTER this, never count.
	const bool bStill = HeldStill(GCC);
	if (bStill)
	{
		T.NotStillSince = -1.0;
	}
	else if (T.NotStillSince < 0.0)
	{
		T.NotStillSince = Now;
	}
	else if (Now - T.NotStillSince > RecoverStillTimeout)
	{
		if (T.bSentHome)
		{
			// Nothing was wrong with it: it stays where it is, in play.
			UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] SRV '%s' could not be sent home; it stays where it is"), *GetNameSafe(Prop));
			Prop->SetActorEnableCollision(T.bCollisionWas);
			SetDynamicState(GCC, /*bKinematic=*/false);
			T.bSentHome     = false;
			T.RecoverStep   = 0;
			T.NotStillSince = -1.0;
			return true;
		}
		Isolate(Prop, GCC, FString::Printf(TEXT("it would not hold still while being put back (%.0f s at step %d)"),
			Now - T.NotStillSince, static_cast<int32>(T.RecoverStep)), GCC->GetRootCurrentTransform().GetLocation());
		return false;
	}

	if (T.RecoverStep == 1)
	{
		// Not until the game thread itself reads it as kinematic and still. Placed the frame after it was
		// made kinematic, while this side still had it as a falling body, the body was sent off again with
		// the whole speed of the move — 61 000 cm/s, into the roof slab (measured 2026-12-19); a prop that
		// waited for its place a second first came back exactly.
		if (!bStill) return true;
		// What the map put under it comes back first: a lid put back over the empty place of its lost
		// tub falls into that place and keeps the tub out.
		for (const TWeakObjectPtr<AActor>& Neighbour : T.AuthoredNeighbours)
		{
			const FTracked* N = Props.Find(Neighbour);
			if (N && N->RecoverStep != 0 && N->SpawnPose.GetLocation().Z < T.SpawnPose.GetLocation().Z) return true;
		}
		if (Now < T.NextClearCheck) return true;
		T.NextClearCheck = Now + RecoverRetryInterval;
		if (const AActor* InTheWay = WhatOccupies(T, Prop))
		{
			if (!T.bLoggedWaiting)
			{
				T.bLoggedWaiting = true;
				UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV '%s' waits — its place is taken by '%s'; looked at again every %.0f s"),
					*GetNameSafe(Prop), *GetNameSafe(InTheWay), RecoverRetryInterval);
			}
			return true;
		}
		ReleaseGrabsOn(GCC);
		PlaceRootAt(GCC, T.SpawnPose);   // one placement of a copy held still: PlaceRootAt's case
		++T.RecoverPlaces;
		T.RecoverStep  = 2;
		T.RecoverFrame = GFrameCounter;
		return true;
	}

	if (T.RecoverStep == 2)
	{
		// Read RecoverVerifyFrames after the placement, and once the speed of the kinematic move has been
		// cleared by the step after it (Chaos does that for a kinematic body): before then the reading is
		// the old step's root under the new component transform, which always agrees.
		if (GFrameCounter < T.RecoverFrame + RecoverVerifyFrames || !bStill) return true;
		const FTransform Root = GCC->GetRootCurrentTransform();
		const float Miss = Root.ContainsNaN() ? -1.0f : FVector::Dist(Root.GetLocation(), T.SpawnPose.GetLocation());
		if (Miss < 0.0f || Miss > AdoptLandedCm)
		{
			if (Miss >= 0.0f && T.RecoverPlaces < AdoptMaxPlaces)
			{
				PlaceRootAt(GCC, T.SpawnPose);
				++T.RecoverPlaces;
				T.RecoverFrame = GFrameCounter;
				return true;
			}
			Isolate(Prop, GCC, Miss < 0.0f ? FString(TEXT("its pose stopped being finite while it was put back"))
				: FString::Printf(TEXT("it could not be put back: still %.0f cm off after %d placements"), Miss, T.RecoverPlaces), Root.GetLocation());
			return false;
		}
		T.RecoverMiss  = Miss;
		T.RecoverStep  = 3;
		T.RecoverFrame = GFrameCounter;
		// Collision back while it is still kinematic and at rest: whatever the map put against it is met
		// at no speed, and eases apart as it did when the level started.
		Prop->SetActorEnableCollision(T.bCollisionWas);
		return true;
	}

	// Step 3: landed, and still: dynamic again from rest. (A body switched to dynamic keeps whatever speed
	// it had — FieldSystemProxyHelper's ReportDynamicStateResult clears it only going the other way.)
	if (!bStill) return true;
	SetDynamicState(GCC, /*bKinematic=*/false);
	T.RecoverStep      = 0;
	T.bSentHome        = false;
	T.LastRecovered    = Now;
	T.SmoothedVelocity = FVector::ZeroVector;
	UE_LOG(LogCatVentures, Log, TEXT("[PropSync] SRV '%s' put back where the map placed it — landed %.1f cm off, %.1f s after it was lost"),
		*GetNameSafe(Prop), T.RecoverMiss, Now - T.RecoverSince);
	return true;
}

bool UCatPropSyncComponent::HeldStill(const UGeometryCollectionComponent* GCC)
{
	return GCC && !GCC->IsSimulatingPhysics() && GCC->GetPhysicsLinearVelocity().SizeSquared() < StillSpeed * StillSpeed;
}

const AActor* UCatPropSyncComponent::WhatOccupies(const FTracked& T, const AActor* Prop) const
{
	// The prop's own box at the place the map gave it, a little smaller: a cat or another prop inside
	// it means the place is taken. Furniture and walls do not count — the prop was placed against them.
	const FVector Scale  = T.SpawnPose.GetScale3D().GetAbs();
	const FVector Half   = (T.SpawnBoxExtent * Scale - FVector(ReturnClearanceCm)).ComponentMax(FVector(1.0));
	const FVector Centre = T.SpawnPose.TransformPosition(T.SpawnBoxCentre);

	FCollisionObjectQueryParams Types;
	Types.AddObjectTypesToQuery(ECC_Pawn);
	Types.AddObjectTypesToQuery(ECC_Destructible);
	Types.AddObjectTypesToQuery(ECC_PhysicsBody);
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CatPropReturn), /*bTraceComplex=*/false, Prop);

	TArray<FOverlapResult> Hits;
	GetWorld()->OverlapMultiByObjectType(Hits, Centre, T.SpawnPose.GetRotation(), Types, FCollisionShape::MakeBox(Half), Params);
	for (const FOverlapResult& Hit : Hits)
	{
		const AActor* A = Hit.GetActor();
		if (!A || A == Prop) continue;
		if (T.AuthoredNeighbours.Contains(A))
		{
			// The map put it here too: it is no obstacle while it is still where the map put it.
			const FTracked* N = Props.Find(A);
			const UGeometryCollectionComponent* NGCC = N ? N->GCC.Get() : nullptr;
			if (NGCC)
			{
				const FTransform Now = NGCC->GetRootCurrentTransform();
				if (FVector::Dist(Now.GetLocation(), N->SpawnPose.GetLocation()) <= NeighbourStaysCm
					&& Now.GetRotation().AngularDistance(N->SpawnPose.GetRotation()) <= NeighbourStaysRad) continue;
			}
		}
		return A;
	}
	// What the map put with it and is still moving may be about to land in its place.
	for (const TWeakObjectPtr<AActor>& Neighbour : T.AuthoredNeighbours)
	{
		const FTracked* N = Props.Find(Neighbour);
		const UGeometryCollectionComponent* NGCC = N ? N->GCC.Get() : nullptr;
		if (NGCC && N->RecoverStep == 0 && NGCC->GetPhysicsLinearVelocity().SizeSquared() > SettledSpeed * SettledSpeed)
		{
			return Neighbour.Get();
		}
	}
	return nullptr;
}

void UCatPropSyncComponent::ReleaseGrabsOn(const UGeometryCollectionComponent* GCC) const
{
	// ForceReleaseGrab multicasts the release: every machine destroys its joint to the prop.
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent() == GCC) It->ForceReleaseGrab();
	}
}

void UCatPropSyncComponent::Isolate(AActor* Prop, UGeometryCollectionComponent* GCC, const FString& Why, const FVector& At)
{
	// Nothing is rebuilt from a pose that cannot be trusted. The prop leaves physics and the picture on
	// every machine (Isolated is replicated; a guest joining later takes it out in Scan) and is said
	// once; it is no longer tracked, sent, or put back. A not-finite body left in the solver spreads:
	// on 12-18 one took a guest's physics tree and every raycast near it down with it.
	ReleaseGrabsOn(GCC);
	IsolateHere(Prop, GCC);
	Isolated.AddUnique(Prop);
	UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] SRV '%s' ISOLATED — %s (at %s). Hidden and out of physics on every machine; it will not be put back"),
		*GetNameSafe(Prop), *Why, *At.ToCompactString());
}

void UCatPropSyncComponent::IsolateHere(AActor* Prop, UGeometryCollectionComponent* GCC)
{
	if (!Prop) return;
	Prop->SetActorHiddenInGame(true);
	Prop->SetActorEnableCollision(false);
	Prop->SetActorTickEnabled(false);
	if (GCC && GCC->IsPhysicsStateCreated()) GCC->DestroyPhysicsState();
}

void UCatPropSyncComponent::OnRep_Isolated()
{
	for (AActor* A : Isolated)
	{
		if (!A) continue;
		UGeometryCollectionComponent* GCC = A->FindComponentByClass<UGeometryCollectionComponent>();
		const bool bFirstTime = !A->IsHidden() || (GCC && GCC->IsPhysicsStateCreated());
		Props.Remove(A);   // no longer followed
		if (!bFirstTime) continue;
		IsolateHere(A, GCC);
		UE_LOG(LogCatVentures, Warning, TEXT("[PropSync] CLI '%s' isolated by the server — hidden and out of physics here too"), *GetNameSafe(A));
	}
}

// ── Tick ────────────────────────────────────────────────────────────

void UCatPropSyncComponent::TickComponent(float DeltaTime, ELevelTick TickType,
	FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!bEnablePropSync) return;

	if (!bScanned)
	{
		ScanDelay -= DeltaTime;
		if (ScanDelay > 0.0f) return;
		Scan();
	}

	if (GetOwner()->HasAuthority())
	{
		// Lost props are looked after wherever the world is decided: a server with guests, a host
		// alone, and an offline game (Fix 1C). Offline has nobody to agree with: nothing else runs.
		RecoveryTick();
		if (GetNetMode() == NM_Standalone) return;
		ServerTick(DeltaTime);
	}
	else
	{
		ClientTick(DeltaTime);
	}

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

		if (T.RecoverStep >= 2)
		{
			// Being put back (Fix 1C): the same jump, the same answer.
			T.PrevSampleLoc  = GCC->GetRootCurrentTransform().GetLocation();
			T.PrevSampleTime = Now;
			continue;
		}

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
		// The same while a lost prop is placed and not yet proven (Fix 1C). While it waits, held still
		// below the world, it is sent like any prop at rest: a guest who joins meanwhile is told where
		// it really is, not left showing it where the map placed it.
		if (!Prop || !GCC || T.AdoptStep != 0 || T.RecoverStep >= 2) continue;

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
		else if (Now - T.LastSentTime >= KeyframeInterval && (T.LastSentTime >= 0.0 || PoseMoved(Pose, T.SpawnPose)))
		{
			// The periodic catch-up: packet loss, and a client that started following late. Also for a
			// prop that has ever been sent, wherever it rests (Fix 1C): one back on exactly the spot the
			// map placed it — a lost prop that was put back — may still be wherever its last poses left
			// it on a guest that missed them (measured 2026-12-19: 20.8 cm wrong for good). A prop never
			// sent is still where every machine loaded it, so none of those is repeated.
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
