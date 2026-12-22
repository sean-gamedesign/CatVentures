// CatScaleGate.h — the first Lockdown milestone (2026-12-17): a scale, the gate it lifts, and the loose
// props that weigh it down.
//
// The encounter (Docs/game-direction.md §10, the creative bible's pressure-plate proposal, reworked
// with Sean on 2026-12-17): the way out of Cat Holding is shut by a sash gate. A walk-on scale lifts
// it IN PROPORTION to the weight on it — a cat, or anything loose. One cat on the scale lets a friend
// under the gate and is left behind; enough loose things on the scale let everyone through.
// No timer, no score, no objective text: the plate sinks and the gate rises, and that is the tutorial.
//
// Three actors, placed in the level by Tools/Pound/unreal/pound_lockdown.py and pound_catholding.py:
//   ACatLooseProp  — a kit prop made physical. Its body is a Geometry Collection built from the kit
//                    mesh (UCatPoundEditorLibrary::BuildLooseCollection), configured like the power
//                    plug's, so the mouth grab, the bump-push, the swat and the server-authoritative
//                    prop sync all apply to it unchanged (Docs/match-destruction.md → "Intact props are
//                    server-authoritative"). Unbreakable in this pass: the HeavyProp tag, no chaos item.
//   ACatScalePlate — the scale. The SERVER adds up what stands on the deck (cats on the ground inside
//                    its footprint, loose props whose centre is over it and that nobody is carrying) and
//                    replicates one number, Load, in cats. Every machine sinks its own deck from it.
//   ACatSashGate   — the gate. The SERVER moves Height toward what the load lifts and never lowers the
//                    leaf onto anything: it sweeps the space under it first and rests on whatever is
//                    there (a cat, a bucket). Height
//                    replicates; every machine moves its own leaf, collision included.
//
// Milestone 2 (2026-12-17) adds what a player SEES and will HEAR, and changes no rule: the gate's ram rod
// rides with the leaf, deck and leaf settle with a little spring, ACatGateIndicator shows red / amber /
// green from the gate's state, and every state change has a sound slot (all empty for now).
// Everything here is cosmetic and derived on each machine from the two replicated numbers.
//
// THE CATCH (2026-12-21): the scale alone lifts the leaf no higher than CatchHeight, which is too low for a cat.
// Once CatchLoad has stood on the scale for CatchHoldSeconds a mechanical catch takes the leaf. At that moment the area
// it lets cats out of clears (ACatLockdownArea, CatLockdownArea.h); the ram drives the leaf on to MaxLift, and it stays
// there for the rest of the adventure, whatever is on the scale.
//
// Weight is authored, not measured: a prop's Weight is set where it is placed (the same table gives its
// mass), a cat is CatWeight. Contact forces from the solver are noisy and differ per machine; positions
// on the server do not.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "CatScaleGate.generated.h"

class ACatBase;
class ACatSashGate;
class UAudioComponent;
class UBoxComponent;
class UGeometryCollection;
class UGeometryCollectionComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USceneComponent;
class USoundBase;
class UStaticMesh;
class UStaticMeshComponent;

// ══════════════════════════════════════════════════════════════════════════
// A loose prop
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the prop's base pivot, as the kit mesh has it. The actor and the body COMPONENT never
 *  leave the spot they were placed (only the physics moves) — read GetBodyPose() for where it is. */
UCLASS()
class CATVENTURES_API ACatLooseProp : public AActor
{
	GENERATED_BODY()

public:
	ACatLooseProp();

	virtual void Tick(float DeltaTime) override;

	/** What this weighs on a scale, in cats (a cat is 1). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose Prop", meta = (ClampMin = "0.0"))
	float Weight = 0.2f;

	/** Server: a cat this close (cm, to the body's centre) wakes the body. Props start ASLEEP so that
	 *  nothing settles, slides or topples before anybody touches it — on any machine. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Loose Prop", meta = (ClampMin = "0.0"))
	float WakeRadius = 150.0f;

	UGeometryCollectionComponent* GetBody() const { return Body; }

	/** The body's physics root in the world. */
	FTransform GetBodyPose() const;

	/** The middle of the body in the world (the pivot is at its base). */
	FVector GetBodyCentre() const;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose Prop")
	TObjectPtr<USceneComponent> Root;

	/** The physical prop. The generator assigns its rest collection (GC_Pound_<Thing>). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Loose Prop")
	TObjectPtr<UGeometryCollectionComponent> Body;

private:
	FVector LocalCentre = FVector::ZeroVector;   // the body's middle, in its physics root's space
	bool    bWoken      = false;
};

// ══════════════════════════════════════════════════════════════════════════
// The scale
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the centre of the scale's footprint on the floor. */
UCLASS()
class CATVENTURES_API ACatScalePlate : public AActor
{
	GENERATED_BODY()

public:
	ACatScalePlate();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** The deck's size in the actor's X and Y (cm). Things count while their centre is over it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale")
	FVector2D DeckSize = FVector2D(160.0f, 160.0f);

	/** Height of the deck's top above the actor origin with nothing on it (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale")
	float DeckRestHeight = 12.0f;

	/** How far the deck sinks at FullLoad (cm). Keep it within the cat's step (10). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.0", ClampMax = "10.0"))
	float DeckTravel = 9.0f;

	/** The load, in cats, at which the deck bottoms out. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.1"))
	float FullLoad = 2.0f;

	/** Deck drop = DeckTravel x (Load / FullLoad) ^ this. Below 1 the first small thing moves the
	 *  deck visibly (0.5: a bottle sinks it 1.5 cm, a cat 6.4 cm). 1 = strictly linear. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.2", ClampMax = "1.0"))
	float DeckResponse = 0.5f;

	/** The deck rides on a spring: how fast it answers (Hz) and how soon it settles (1 = no bounce at
	 *  all, lower = more). At the defaults a cat landing on it dips the deck about a fifth too far
	 *  and it is still again in under half a second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.5", ClampMax = "8.0"))
	float DeckSpringFrequency = 3.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.15", ClampMax = "1.0"))
	float DeckSpringDamping = 0.45f;

	/** Sound slots, empty until the sound pass: weight coming onto the deck (louder for more), and
	 *  weight leaving it. Played by each machine from the replicated load. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale|Sound")
	TObjectPtr<USoundBase> LoadSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale|Sound")
	TObjectPtr<USoundBase> UnloadSound;

	/** What a cat weighs. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "0.0"))
	float CatWeight = 1.0f;

	/** Things up to this far above the deck still count (cm) — a stack, a cat sitting on a box. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Scale", meta = (ClampMin = "10.0"))
	float MeasureHeight = 130.0f;

	/** The load on the deck, in cats. Decided by the server. */
	float GetLoad() const { return Load; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Scale")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Scale")
	TObjectPtr<UStaticMeshComponent> Base;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Scale")
	TObjectPtr<UStaticMeshComponent> Deck;

	UPROPERTY(Replicated, VisibleInstanceOnly, BlueprintReadOnly, Category = "Scale")
	float Load = 0.0f;

private:
	float ServerMeasure(int32& OutCats, int32& OutProps) const;
	bool  IsOverDeck(const FVector& WorldPoint, float BelowCm) const;
	float DropForLoad(float InLoad) const;
	void  ApplyDeck();

	float DeckDrop        = 0.0f;
	float DeckVelocity    = 0.0f;
	float HeardLoad       = 0.0f;   // the load the last sound was played for
	float LastLoggedLoad  = -1.0f;
};

// ══════════════════════════════════════════════════════════════════════════
// The gate
// ══════════════════════════════════════════════════════════════════════════

/** What a gate is to a cat. */
UENUM(BlueprintType)
enum class ECatGateState : uint8
{
	Shut,       // down
	Partial,    // lifting, or not enough weight
	Caught      // the catch has it: it opens fully and stays open
};

/** Actor origin = the wall face the frame is fixed to, at the centre of the door opening, on the floor.
 *  The leaf slides straight up. */
UCLASS()
class CATVENTURES_API ACatSashGate : public AActor
{
	GENERATED_BODY()

public:
	ACatSashGate();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** The scale that lifts this gate. None = the gate stays shut (the locked aisle door). */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Sash Gate")
	TObjectPtr<ACatScalePlate> Plate;

	/** The weight, in cats, that brings the leaf up to the catch. One cat is not enough; one cat and a small box is. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Catch", meta = (ClampMin = "0.1"))
	float CatchLoad = 1.17f;

	/** Where the catch takes the leaf (cm above the floor): the most the scale can lift it. Keep it under a cat's
	 *  46.2, so that nobody leaves before the gate has opened for good. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Catch", meta = (ClampMin = "1.0"))
	float CatchHeight = 40.0f;

	/** Below the catch, height = CatchHeight x (Load / CatchLoad) ^ this. Above 1 one cat leaves a gap that can be
	 *  seen from the scale (1.6: 8.9 cm; a straight line, 1: 5.8 cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Catch", meta = (ClampMin = "0.5", ClampMax = "4.0"))
	float LiftCurve = 1.6f;

	/** How long the leaf must stand at the catch with enough weight before the catch takes it (s). Something that
	 *  only flies or rolls across the scale does not count. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Catch", meta = (ClampMin = "0.0"))
	float CatchHoldSeconds = 0.5f;

	/** How fast the ram drives a caught leaf up to MaxLift (cm/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Catch", meta = (ClampMin = "1.0"))
	float DriveSpeed = 50.0f;

	/** The leaf's full travel (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "0.0"))
	float MaxLift = 135.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "1.0"))
	float RaiseSpeed = 70.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "1.0"))
	float LowerSpeed = 45.0f;

	/** The leaf stops this far above whatever is under it (cm), so it never squeezes a body. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "0.2"))
	float RestGap = 1.5f;

	/** How far the leaf springs past where it stops after rising, and how far it bounces when it
	 *  shuts (cm). Cosmetic, and only ever UPWARD: the leaf never dips below where the server put it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "0.0", ClampMax = "6.0"))
	float SettleBounce = 2.2f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate", meta = (ClampMin = "0.0", ClampMax = "6.0"))
	float ShutBounce = 1.0f;

	/** Sound slots, empty until the sound pass. Each machine plays them from what its own leaf does:
	 *  it starts to move, it runs (a loop), it stops, it shuts, the catch takes it (PassableSound). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> StartSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> MoveLoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> StopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> ShutSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> PassableSound;

	/** The mechanical catch falls into place, and the ram that then drives the leaf (a loop until it is up). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> CatchSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sash Gate|Sound")
	TObjectPtr<USoundBase> RamLoopSound;

	/** How far the leaf is up (cm). Decided by the server. */
	float GetHeight() const { return Height; }

	/** Where the bottom of the leaf IS on this machine right now (cm above the floor), spring and all:
	 *  what a cat here physically meets. */
	float GetClearance() const;

	/** The same without the spring: where the leaf rests on this machine. */
	float GetShownHeight() const { return ShownHeight; }

	ECatGateState GetGateState() const;

	/** How far a load lifts the leaf while the catch does not have it (cm). */
	UFUNCTION(BlueprintPure, Category = "Sash Gate")
	float LiftForLoad(float InLoad) const;

	/** Server: the catch takes the leaf for good. The ram drives it to MaxLift, and it stays there whatever is on
	 *  the scale. The gate does this itself; the debug command that clears an area does it too. */
	void Latch();

	/** Server, debug: release the catch; the leaf follows the scale again. The catch will not take it again until
	 *  the scale has been seen with too little weight, so what was left standing on it cannot trip it at once. */
	void Unlatch();

	/** Caught, and all the way up. */
	UFUNCTION(BlueprintPure, Category = "Sash Gate")
	bool IsFullyOpen() const { return IsLatched() && Height >= MaxLift - 0.1f; }

	bool IsLatched() const { return LatchTime >= 0.0f; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	/** When the catch took the leaf, in the game state's server time; below zero = not latched. Replicated so
	 *  that a player who joins long after it sees the leaf already up, not rising in front of them. */
	UPROPERTY(ReplicatedUsing = OnRep_LatchTime, VisibleInstanceOnly, BlueprintReadOnly, Category = "Sash Gate")
	float LatchTime = -1.0f;

	UFUNCTION()
	void OnRep_LatchTime();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sash Gate")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sash Gate")
	TObjectPtr<UStaticMeshComponent> Frame;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sash Gate")
	TObjectPtr<UStaticMeshComponent> Leaf;

	/** The hydraulic ram's rod and lift arm: no collision, attached to the leaf, so it rides with it.
	 *  No mesh = no ram (the locked gate). */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Sash Gate")
	TObjectPtr<UStaticMeshComponent> Rod;

	UPROPERTY(Replicated, VisibleInstanceOnly, BlueprintReadOnly, Category = "Sash Gate")
	float Height = 0.0f;

private:
	/** Server: is there enough weight, and has it stood long enough? */
	void  ServerWatchCatch(float InLoad, float DeltaTime);

	/** Server: the lowest the leaf's bottom edge may go between FromHeight and ToHeight. */
	float ClampToWhatIsUnder(float FromHeight, float ToHeight, FString& OutRestingOn) const;
	void  ApplyLeaf();

	/** Every machine: what the leaf just did, for the spring and the sounds. */
	void  TrackMotion(float PreviousShown, float DeltaTime);
	float BounceOffset() const;

	float   ShownHeight    = 0.0f;
	float   BounceAmp      = 0.0f;                  // the spring after a stop: starting size ...
	float   BounceAge      = 0.0f;                  // ... and how long ago it started
	float   RunStart       = 0.0f;                  // where the current run began
	int32   RunDir         = 0;                     // +1 rising, -1 lowering, 0 still
	float   StillTime      = 0.0f;
	bool    bWasCaught     = false;
	float   HeldFor        = 0.0f;                  // server: how long enough weight has held the leaf at the catch
	bool    bCatchReady    = true;                  // server: false after a debug release, until the scale is seen light
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> MoveLoop;
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> RamLoop;
	bool  bRamRuns = false;
	FVector LeafBoxCentre  = FVector::ZeroVector;   // the leaf's collision box in its own space
	FVector LeafBoxExtent  = FVector(71.5f, 10.0f, 80.0f);
	float   LastLoggedHeight = -1.0f;
	FString LastRestingOn;
};

// ══════════════════════════════════════════════════════════════════════════
// The counterweight
// ══════════════════════════════════════════════════════════════════════════

/** What the catch looks like (2026-12-21, a working prototype in plain blocks): the gate's counterweight, on a
 *  two-to-one pulley, comes down onto a stop. The gap left between the two is the weight still missing on the scale.
 *  When the catch takes the gate the stop gives way and the weight goes down to the floor as the gate goes up.
 *
 *  It decides nothing. Every machine works it out each frame from its own gate's height and nothing else, so it is
 *  right for a late joiner and after a debug reset, and nothing is replicated for it. The moving parts have no
 *  collision; Guard, a box that stands still, keeps cats and props out of the space they move in.
 *
 *  Actor origin = the wall face, on the floor, under the weight; +Y points out of the wall. The visible blocks are the
 *  generator's (pound_lockdown.py), attached to Weight, Stop and the two sheaves. */
UCLASS()
class CATVENTURES_API ACatGateCounterweight : public AActor
{
	GENERATED_BODY()

public:
	ACatGateCounterweight();

	virtual void Tick(float DeltaTime) override;

	/** The gate it balances. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Counterweight")
	TObjectPtr<ACatSashGate> Gate;

	/** The stop's upper face (cm above the floor): the weight's underside rests on it while the gate is at the catch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight")
	float StopTop = 100.0f;

	/** The pad's upper face: the lowest the weight goes. After that the rope's slack is the take-up reel's. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight")
	float PadTop = 10.0f;

	/** How far the weight moves for each centimetre of the gate. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight", meta = (ClampMin = "0.5"))
	float PulleyRatio = 2.0f;

	/** The stop swings down out of the way by this many degrees within StopReach of the gate's rise past the catch. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight")
	float StopSwing = 88.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight", meta = (ClampMin = "0.1"))
	float StopReach = 3.0f;

	/** Where the ropes leave the head sheave, and where the weight's rope is made fast above its underside (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight")
	float RopeTop = 318.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight")
	float RopeEye = 52.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight", meta = (ClampMin = "1.0"))
	float HeadSheaveRadius = 13.75f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight", meta = (ClampMin = "1.0"))
	float GateSheaveRadius = 6.0f;

	/** Sound slots, empty until the sound pass: the sheaves turning (a loop), the weight coming down on the stop, and the
	 *  weight coming down on its pad once the catch has let it past. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight|Sound")
	TObjectPtr<USoundBase> PulleyLoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight|Sound")
	TObjectPtr<USoundBase> WeightOnStopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Counterweight|Sound")
	TObjectPtr<USoundBase> WeightLandsSound;

	/** The gap between the weight and the stop on this machine (cm): above zero = more weight is needed, zero = it
	 *  rests on the stop, below zero = the catch has the gate and the weight has gone past. */
	UFUNCTION(BlueprintPure, Category = "Counterweight")
	float GetGap() const { return WeightZ - StopTop; }

	/** 0 = the stop is out under the weight, 1 = it hangs out of the way. */
	UFUNCTION(BlueprintPure, Category = "Counterweight")
	float GetStopOpen() const { return StopOpen; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<USceneComponent> Root;

	/** Keeps cats and loose props out from under the weight. It never moves; the camera ignores it. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<UBoxComponent> Guard;

	/** Moves up and down; its origin is the weight's underside. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<USceneComponent> Weight;

	/** Swings about its own X; its origin is the hinge. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<USceneComponent> Stop;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<USceneComponent> HeadSheave;

	/** Rides up with the gate from where it is placed. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<USceneComponent> GateSheave;

	/** The ropes: to the weight, and down to the gate's sheave and up again. A mesh 100 high, centred; stretched here. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<UStaticMeshComponent> RopeWeight;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<UStaticMeshComponent> RopeGateDown;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Counterweight")
	TObjectPtr<UStaticMeshComponent> RopeGateUp;

private:
	void Apply();
	void Stretch(UStaticMeshComponent* Rope, float FromZ, float ToZ) const;

	void Listen(float DeltaTime);

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> PulleyLoop;
	float HeardZ         = -1.0f;   // where the weight was when it was last listened to
	float QuietFor       = 1.0f;
	bool  bPulleyRuns    = false;

	float WeightZ        = 0.0f;    // the weight's underside
	float StopOpen       = 0.0f;
	float GateSheaveHome = 0.0f;    // the gate's sheave with the gate shut
};

// ══════════════════════════════════════════════════════════════════════════
// The indicator
// ══════════════════════════════════════════════════════════════════════════

/** Three lamps, one above the other, that say what the gate is doing: red shut, amber lifting or
 *  not enough weight, green caught, so it opens fully and stays open (2026-12-21; before the catch, green
 *  meant a cat fits). It reads the gate on its own machine (ACatSashGate::GetGateState).
 *  Nothing is replicated for it. Actor origin = the mounting face, at the bottom of the housing. */
UCLASS()
class CATVENTURES_API ACatGateIndicator : public AActor
{
	GENERATED_BODY()

public:
	ACatGateIndicator();

	virtual void Tick(float DeltaTime) override;

	/** The gate this reports. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Indicator")
	TObjectPtr<ACatSashGate> Gate;

	/** The housing mesh's three lens slots, top to bottom. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FName RedSlot = TEXT("MI_Pound_Lens_Red");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FName AmberSlot = TEXT("MI_Pound_Lens_Amber");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FName GreenSlot = TEXT("MI_Pound_Lens_Green");

	/** A lens's "Glow" when lit and when dark. Dark is not zero: you can still tell the three apart. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "0.0"))
	float LitGlow = 12.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "0.0"))
	float DarkGlow = 0.3f;

	/** Seconds a lamp takes to come on or go off — a filament, not a pixel. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "0.01"))
	float FadeTime = 0.12f;

	/** When the catch takes the gate the green lamp comes on this much brighter and falls back
	 *  over FlashTime: the one moment the mechanism says "now". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "1.0"))
	float FlashBoost = 2.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "0.05"))
	float FlashTime = 0.45f;

	/** The light the lit lamp throws on the wall and floor around it (candelas). No shadows. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator", meta = (ClampMin = "0.0"))
	float SpillIntensity = 5.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FLinearColor RedLight = FLinearColor(1.0f, 0.10f, 0.06f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FLinearColor AmberLight = FLinearColor(1.0f, 0.50f, 0.08f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator")
	FLinearColor GreenLight = FLinearColor(0.15f, 1.0f, 0.28f);

	/** Sound slot, empty until the sound pass: the relay click when the lamps change. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Indicator|Sound")
	TObjectPtr<USoundBase> RelaySound;

	ECatGateState GetShownState() const { return State; }

	/** The area's power. Without it all three lamps are dark. */
	void SetPowered(bool bOn) { bPowered = bOn; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Indicator")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Indicator")
	TObjectPtr<UStaticMeshComponent> Housing;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Indicator")
	TObjectPtr<UPointLightComponent> Spill;

	/** What it shows now. Not replicated: each machine works it out from its own gate. */
	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Indicator")
	ECatGateState State = ECatGateState::Shut;

private:
	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Lens[3];   // red, amber, green

	float Level[3] = { 0.0f, 0.0f, 0.0f };          // 0 dark .. 1 lit, eased
	float FlashAge = 1000.0f;
	bool  bStarted = false;
	bool  bPowered = true;
};

// ══════════════════════════════════════════════════════════════════════════
// Editor helper
// ══════════════════════════════════════════════════════════════════════════

UCLASS()
class CATVENTURES_API UCatPoundEditorLibrary : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
#if WITH_EDITOR
	/** Editor only (called by Tools/Pound/unreal/pound_loose.py): empty Collection and rebuild it as ONE
	 *  unfractured piece from Mesh — its geometry, its materials and, when the mesh has authored simple
	 *  collision, that collision too (the kit's boxes), with a mass in kg. It is what the engine's own
	 *  Geometry Collection factory does, minus its "Choose Dataflow Setup" dialog, which cannot be
	 *  answered from a script. Returns false if either object is missing. */
	UFUNCTION(BlueprintCallable, Category = "CatVentures|Pound")
	static bool BuildLooseCollection(UGeometryCollection* Collection, UStaticMesh* Mesh, float MassKg);
#endif
};
