// CatPropSyncComponent.h — server-authoritative INTACT prop motion (2026-09-24).
//
// Why this exists: every machine used to simulate every prop in its own Chaos solver, and a
// Geometry Collection's motion is not replicated (turning the engine's GC replication on was
// tried and reverted 2026-09-21 — see Docs/match-destruction.md). Any contact that resolved
// differently split the copies for good: a carried prop snagged behind a wall on one machine
// and not the other ended 467 cm apart, and a split copy is an invisible wall / a ghost push
// for the other machine's cats (2P PIE, 2026-09-24).
//
// The model: INTACT props simulate ONLY on the server. On clients they are kinematic followers
// driven by the poses this component multicasts. Breaking stays local — ForceShatterGC calls
// ReleaseFollower first, which hands the client copy back to its own physics before the break
// (the fracture and debris were always per-machine; this changes nothing after the break).
//
// Owned by ACatGameState: it is replicated and always relevant, so every client has it.
//
// Delivery (2026-12-18). The poses travel in ONE unreliable multicast, 24 a batch, and the engine
// carries a multicast at most net.MaxRPCPerNetUpdate (2) times per net update of its actor: every
// further call is dropped without a word. The server therefore asks the engine before every send
// how many batches it is still holding for each client and never hands over more than it will
// carry, books a prop as sent only when it has really gone out, and shares a send that is too small
// for everything between what is carried, what is moving and what is waiting to be repeated — see
// ServerTick.
//
// Lost props (2026-12-19, Fix 1C). On maps listed in Project Settings → Game → Prop Recovery, an
// intact prop whose root falls below that map's line has left the playable world. The authority —
// a server, a host alone, or an offline game, where nothing else of this component runs — lets go of
// any grab on it, holds it still, and puts it back where the map placed it, at rest, as soon as that
// place is clear of cats and props: see RecoveryTick. A prop whose pose is not finite is taken out of
// physics and hidden on every machine instead (Isolated) and reported; nothing tries to rebuild it.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/DeveloperSettings.h"
#include "CatPropSyncComponent.generated.h"

class UGeometryCollectionComponent;
class ACatBase;

/** One map's line for lost props (Fix 1C, 2026-12-19). */
USTRUCT()
struct FCatPropRecoveryMap
{
	GENERATED_BODY()

	// Untracked: a line here must not pull its map into a package (Proto_ToyBench); MapsToCook decides that.
	UPROPERTY(EditAnywhere, Category = "Prop Recovery", meta = (Untracked))
	TSoftObjectPtr<UWorld> Map;

	/** World height (cm). An intact prop whose physics root goes below this has left the playable
	 *  world and is put back where the map placed it. Keep it well under the lowest floor anything
	 *  can be carried or knocked down to: in Pound_Facility the basement floors are at −494 and the
	 *  lowest geometry ends at −514. */
	UPROPERTY(EditAnywhere, Category = "Prop Recovery")
	float RecoverBelowZ = -1000.0f;
};

/** Project Settings → Game → Prop Recovery. A map that is not listed has no recovery: a prop that
 *  falls out of it keeps falling, as before (guests stop following it 10 km out — FollowLimit). */
UCLASS(Config = Game, DefaultConfig, meta = (DisplayName = "Prop Recovery"))
class CATVENTURES_API UCatPropRecoverySettings : public UDeveloperSettings
{
	GENERATED_BODY()

public:
	UCatPropRecoverySettings();

	UPROPERTY(Config, EditAnywhere, Category = "Prop Recovery")
	TArray<FCatPropRecoveryMap> Maps;

	/** This world's line, or false when its map is not listed. Works in play-in-editor worlds too. */
	static bool FindRecoverBelowZ(const UWorld* World, float& OutZ);
};

/** One prop's root pose, as the server's solver has it. */
USTRUCT()
struct FCatPropPose
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<AActor> Prop = nullptr;

	UPROPERTY()
	FVector_NetQuantize10 Location = FVector::ZeroVector;

	UPROPERTY()
	FQuat Rotation = FQuat::Identity;

	/** Measured from the server's pose samples; clients extrapolate the target by it. */
	UPROPERTY()
	FVector_NetQuantize10 Velocity = FVector::ZeroVector;
};

UCLASS(ClassGroup = (CatVentures))
class CATVENTURES_API UCatPropSyncComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCatPropSyncComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType,
		FActorComponentTickFunction* ThisTickFunction) override;

	/** Called by ACatBase::ForceShatterGC on EVERY machine before it breaks a prop. On a client
	 *  whose copy is a kinematic follower, hands it back to local physics (dynamic-state field
	 *  now and again next tick — released pieces otherwise keep the kinematic state, the shrine
	 *  lesson). No-op on the server and for anything that isn't a tracked follower. */
	static void ReleaseFollower(UGeometryCollectionComponent* GCC);

	/** Client only: the LOCAL cat's carry of a prop is simulated here, not followed (2026-09-27).
	 *  Following the server made the carrier's own prop hitch — the server tows it with its copy
	 *  of the client cat, which moves only when a move packet lands (measured 0/300/0/300 cm/s at
	 *  120 fps), and every pose then corrected the client's extrapolation by a few cm. On start the
	 *  prop goes dynamic and the grab constraint tows it exactly as the host's does; on end it goes
	 *  kinematic again and eases to the latest server pose (the poses keep arriving throughout).
	 *  Self-heals if the carrier stops grabbing by any path. No-op on the server / for untracked props. */
	static void SetLocalCarry(UGeometryCollectionComponent* GCC, const ACatBase* Carrier, bool bCarrying);

	/** Client, on the release PRESS: if this prop is the local carry, freeze it where it is
	 *  (kinematic), hold it there until the server's copy has caught up, and return that pose so
	 *  the release RPC can carry it. False = not a local carry (nothing to send). 2026-09-27. */
	static bool BeginPredictedRelease(UGeometryCollectionComponent* GCC, FTransform& OutPose);

	/** Server, after the release: move the server's copy to where the carrier let go, if within a
	 *  sanity range — the copies drift during a carry (up to ~1 m measured), and this makes the
	 *  carrier's view the one that stands, so the release doesn't pop for them. Runs over three
	 *  frames (kinematic → place → verify + dynamic) from ServerTick — see StepAdopt. */
	static void AdoptClientReleasePose(UGeometryCollectionComponent* GCC, const FTransform& Pose);

	/** True on a client whose copy of this prop is a follower right now: tracked, intact and not the
	 *  local cat's carry. Such a copy is fixed in place and moved only by the server's poses, and
	 *  must never be woken — see ACatBase::Multicast_Grab (2026-12-19). False on the server, for the
	 *  local cat's own carry, and for anything the sync does not track. */
	static bool IsFollower(const UGeometryCollectionComponent* GCC);

	/** Authority only: true while a lost prop is being put back (Fix 1C) — held still below the
	 *  world, or placed and not yet proven. Nothing else may take hold of it or wake it meanwhile:
	 *  ACatBase::Server_Grab and ACatLooseProp ask. */
	static bool IsRecovering(const UGeometryCollectionComponent* GCC);

	/** Authority: put every loose prop that is not where the map placed it back there, the way a lost one is put back
	 *  (each waits for its place to be free). For the puzzle reset and the replay of the opening. Returns how many.
	 *  OnlyTagged: just the props with this actor tag (a toy bay's own, CatToyBench.h). */
	static int32 ReturnAllHome(const UWorld* World, FName OnlyTagged = NAME_None);

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Flip a whole Geometry Collection kinematic or dynamic with a uniform dynamic-state field —
	 *  the only switch a GC honours (SetSimulatePhysics(false) does nothing to its proxy). Public
	 *  since 2026-12-12: the power-cord prototype freezes a seated plug with it (CatPowerCord.cpp). */
	static void SetDynamicState(UGeometryCollectionComponent* GCC, bool bKinematic);

	/** Master switch. Off = every machine simulates its own props again (the pre-09-24 model). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync")
	bool bEnablePropSync = true;

	/** Server: pose batches per second for props that are moving. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "2.0", ClampMax = "60.0"))
	float SendRate = 30.0f;

	/** Server: seconds a prop that stopped keeps re-sending its final pose (the batches are
	 *  unreliable — this is what makes a dropped last packet harmless). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "0.0"))
	float SettleResendTime = 1.0f;

	/** Server: a prop at rest anywhere but where the level placed it has its pose sent again N
	 *  seconds after it last went out — covers packet loss and a client that started following
	 *  late. Each prop keeps its own clock (2026-12-18), so the repeats are spread over the sends
	 *  instead of arriving as one burst that the engine would cut off after 48. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "0.5"))
	float KeyframeInterval = 2.0f;

	/** Client: exponential follow rate toward the latest server pose (1/s). Higher = snappier,
	 *  lower = smoother but further behind. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "1.0"))
	float FollowRate = 30.0f;

	/** Client: how far ahead (s) the target may be extrapolated along the server's velocity —
	 *  covers the send interval + the follow ease so a carried prop keeps up with the cat.
	 *  0 = no extrapolation (pure follow). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "0.0", ClampMax = "0.5"))
	float MaxExtrapolation = 0.15f;

	/** Client: a gap bigger than this is snapped instead of eased (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "10.0"))
	float SnapDistance = 300.0f;

	/** Client: a server pose further than this from the world origin on any axis is refused (cm),
	 *  as is one that is not finite. The copy stays at the last pose it accepted and follows again
	 *  with the next usable one. The default is the engine's own world half-size. (2026-12-19: a
	 *  prop that fell out of the world on the server took the guests' copies to 1e19 cm and then
	 *  to not-a-number.) */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Prop Sync", meta = (ClampMin = "10000.0"))
	float FollowLimit = 1000000.0f;

protected:
	virtual void BeginPlay() override;

	UFUNCTION(NetMulticast, Unreliable)
	void Multicast_PropPoses(const TArray<FCatPropPose>& Poses);

	/** Props taken out of physics and hidden on every machine because their pose was not finite (or
	 *  they could not be put back). Replicated, so a guest who joins later takes them out too. */
	UPROPERTY(ReplicatedUsing = OnRep_Isolated)
	TArray<TObjectPtr<AActor>> Isolated;

	UFUNCTION()
	void OnRep_Isolated();

private:
	struct FTracked
	{
		TWeakObjectPtr<UGeometryCollectionComponent> GCC;
		FTransform SpawnPose;
		FTransform LastSent;              // server: the pose that last really went out
		double LastSentTime  = -1000.0;   // server: world time it went out — the clock of its repeat
		double LastMovedTime = -1000.0;
		bool bFollower = false;   // client: kinematic, driven by this component
		bool bReleased = false;   // client: handed back to local physics for its break
		bool bHasTarget = false;
		bool bLocalCarry = false; // client: the local cat is carrying it — simulated here, not followed
		TWeakObjectPtr<const ACatBase> Carrier;
		double ReleaseHoldUntil = 0.0;    // client: ignore stale server poses until then (predicted release)
		FVector ReleaseHoldLoc = FVector::ZeroVector;
		int32 HoldSkipped = 0;
		FTransform Target;
		FVector TargetVelocity = FVector::ZeroVector;
		double TargetTime = 0.0;          // client: world time the target arrived
		// Client: placing a follower (2026-12-19) — see TakeOffset and PlaceFollower.
		FTransform RootInComp = FTransform::Identity;   // the root's place in its component, taken while nothing moved the copy
		FTransform OffsetSeen = FTransform::Identity;   // the last reading while it is being taken
		double OffsetSince  = -1.0;       // world time the taking began (< 0: not begun)
		uint8  OffsetAgree  = 0;          // readings in a row that agreed with the one before
		bool   bHasOffset   = false;      // RootInComp is good; nothing is placed until it is
		bool   bPlaced      = false;      // Placed is where this copy is, or is on its way to
		bool   bRefusing    = false;      // the server's poses for it are being refused (logged once each way)
		FTransform Placed   = FTransform::Identity;     // the root pose last asked for
		double LastSnapLog  = -1000.0;    // world time of this prop's last snap line
		// Client: is a copy at rest really where it was put? (2026-12-19) — see CheckFollower.
		uint64 CheckFrame  = 0;          // GFrameCounter from which it may be looked at (0: nothing owed)
		uint8  Restores    = 0;          // times running it has been made a follower again without landing
		FVector PrevSampleLoc = FVector::ZeroVector;   // server: for the velocity estimate
		double PrevSampleTime = -1.0;
		FVector SmoothedVelocity = FVector::ZeroVector; // server: per-tick samples, exponentially smoothed
		// Server: a release-pose adopt in flight, one step per frame (see AdoptClientReleasePose).
		uint8  AdoptStep = 0;             // 0 none · 1 kinematic requested, place next · 2 placed, verify next
		uint64 AdoptFrame = 0;            // GFrameCounter of the last step — the next runs on a LATER frame
		int32  AdoptPlaces = 0;
		FTransform AdoptTarget;
		float  AdoptFromCm = 0.0f;
		// Authority: lost-prop recovery (Fix 1C, 2026-12-19) — see RecoveryTick.
		FVector SpawnBoxCentre = FVector::ZeroVector;   // its box where the map placed it, in its root's frame
		FVector SpawnBoxExtent = FVector::ZeroVector;
		TArray<TWeakObjectPtr<AActor>> AuthoredNeighbours;   // props the map placed inside its box (a lid on its tub)
		bool   bSentHome      = false;    // the puzzle reset asked for it (ReturnAllHome); it was not lost, so it is never isolated for this
		uint8  RecoverStep    = 0;        // 0 none · 1 held still, waiting for its place · 2 placed, waiting to verify · 3 landed, dynamic next
		bool   bCollisionWas  = true;     // its actor's collision before it was found lost (off until it is back and still)
		uint64 RecoverFrame   = 0;        // GFrameCounter of the last step — the next runs on a LATER frame
		int32  RecoverPlaces  = 0;
		double RecoverSince   = 0.0;      // world time it was found lost
		double NextClearCheck = 0.0;      // world time its place is looked at next
		bool   bLoggedWaiting = false;    // "waits" said once per loss
		double NotStillSince  = -1.0;     // world time it stopped holding still while being put back (-1: still)
		float  RecoverMiss    = 0.0f;
		double LastRecovered  = -1000.0;  // world time it was last put back
		uint8  QuickLosses    = 0;        // lost again soon after being put back, times running
	};

	TMap<TWeakObjectPtr<AActor>, FTracked> Props;
	bool  bScanned      = false;
	float ScanDelay     = 0.5f;   // let every prop's BeginPlay + physics creation finish first
	float SendAccum     = 0.0f;
	float StatsAccum    = 0.0f;
	int32 StatsSent     = 0;
	int32 StatsReceived = 0;
	int32 StatsSnaps    = 0;
	int32 StatsRefused  = 0;   // client: poses refused as not finite or out of the world
	int32 StatsWaiting  = 0;   // server: the most props one send had to leave for the next

	// Server: delivery bookkeeping (see ServerTick).
	int32 LiveCursor = 0;   // registry position the moving props are taken up from when they don't all fit
	int32 DueCursor  = 0;   // the same for the resting props whose repeat is due
	int32 SendsHeld  = 0;   // due sends in a row held back for a client that still holds the last one

	// Authority: this map's line for lost props (Fix 1C) — off when the map is not listed.
	bool  bRecoveryOn   = false;
	float RecoverBelowZ = 0.0f;

	void Scan();
	void ServerTick(float DeltaTime);
	void ClientTick(float DeltaTime);
	void SendBatched(const TArray<FCatPropPose>& Poses);
	int32 SendAllowance(int32& OutRoomForAll);   // server: pose batches the engine will still carry right now
	void ReleaseTracked(FTracked& T, const AActor* Prop);
	void EndLocalCarry(FTracked& T, const AActor* Prop);
	void StepAdopt(FTracked& T, const AActor* Prop);

	// Client: how a follower is placed (2026-12-19). The server's release adopt keeps PlaceRootAt.
	bool IsUsablePose(const FVector& Location, const FQuat& Rotation) const;
	bool TakeOffset(FTracked& T, UGeometryCollectionComponent* GCC, double Now);
	bool PlaceFollower(FTracked& T, UGeometryCollectionComponent* GCC, const FTransform& RootPose);
	void CheckFollower(FTracked& T, const AActor* Prop);

	// Authority: lost props (Fix 1C, 2026-12-19). A false return means the prop was isolated: drop it.
	void RecoveryTick();
	bool BeginRecovery(FTracked& T, AActor* Prop, const FTransform& Root, double Now);
	bool StepRecovery(FTracked& T, AActor* Prop, double Now);
	const AActor* WhatOccupies(const FTracked& T, const AActor* Prop) const;
	static bool HeldStill(const UGeometryCollectionComponent* GCC);
	void ReleaseGrabsOn(const UGeometryCollectionComponent* GCC) const;
	void Isolate(AActor* Prop, UGeometryCollectionComponent* GCC, const FString& Why, const FVector& At);
	static void IsolateHere(AActor* Prop, UGeometryCollectionComponent* GCC);

	static void PlaceRootAt(UGeometryCollectionComponent* GCC, const FTransform& RootPose);
	static UCatPropSyncComponent* Get(const UWorld* World);
	bool IsClient() const;
};
