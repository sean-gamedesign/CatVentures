// CatToyBench.h — M0 of The All Clear: the toys of Proto_ToyBench (2026-12-22). PROTOTYPES: placed only in that map.
//
// They exist to find out what is fun and what works online before anything enters the Pound. Plain shapes, no assets.
//
// The network rule all of them share: the SERVER decides, and replicates a small state plus the server time it began.
// Every machine works out what to show from those two, so a late joiner is right at once.
//
//   ACatToySlab      — a deck that travels back and forth: can a guest ride it?
//   ACatToyLift      — basket and cradle on one rope: get into the high one and the low one comes up. Finishes and stays.
//   ACatToyStriker   — the High Striker: the water jumps as high as you fell from. Too high blows the lid.
//   ACatToyTank      — drums in a tank raise the water; a pedal throws one back out.
//   ACatToyBoiler    — both at once: ballast lifts the float pipe, a landing on the pump throws it further (2026-12-23).
//   ACatToyLauncher  — swat it round, drop a ball in the dish. ACatToyRing is what it is aimed at.
//   ACatToyButton    — swat it: resets its bay, or switches the swat between old and new.
//
// Console (host): cat.Toy.Reset [bay], cat.Toy.Go <bay>, cat.Toy.Status.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CatToyBench.generated.h"

class ACatBase;
class ACatLooseProp;
class UBoxComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USceneComponent;
class UStaticMesh;
class UStaticMeshComponent;
class UTextRenderComponent;

// ══════════════════════════════════════════════════════════════════════════
// What the toys share
// ══════════════════════════════════════════════════════════════════════════

UCLASS(Abstract)
class CATVENTURES_API ACatToy : public AActor
{
	GENERATED_BODY()

public:
	ACatToy();

	virtual void Tick(float DeltaTime) override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	/** Which bay it stands in: what a reset asks for. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Toy")
	FName Bay;

	/** Server: as the map placed it. The bay's loose props are sent home separately. */
	virtual void ServerReset() {}

	virtual FString Describe() const { return FString(); }

	/** Server: everything in a bay (None = every bay) back as it was placed. */
	static void ResetBay(UWorld* World, FName Bay);

	/** Server: throw a cat. Its own machine launches it at once and the server takes that machine's word for where it is
	 *  until it lands, so a guest is not pulled back and thrown a second time. */
	void ServerLaunchCat(ACatBase* Cat, const FVector& Velocity);

protected:
	virtual void BeginPlay() override;

	UFUNCTION(NetMulticast, Reliable)
	void Multicast_LaunchCat(ACatBase* Cat, FVector_NetQuantize10 Velocity);

	double ServerNow() const;

	/** A plain coloured part. */
	UStaticMeshComponent* Part(const TCHAR* Name, USceneComponent* Parent, UStaticMesh* Mesh, const FVector& Centre,
		const FVector& Size, const FLinearColor& Color, bool bSolid);
	void Recolor(UStaticMeshComponent* Mesh, const FLinearColor& Color, float Glow = 0.0f);

	/** Loose props of the world nobody is holding. */
	void FreeProps(TArray<ACatLooseProp*>& Out) const;
	static float PropMass(const ACatLooseProp* Prop);
	static void  PushProp(const ACatLooseProp* Prop, const FVector& DeltaVelocity);

	UPROPERTY(VisibleAnywhere, Category = "Toy")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(Transient) TObjectPtr<UStaticMesh> CubeMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> CylinderMesh;
	UPROPERTY(Transient) TObjectPtr<UStaticMesh> TorusMesh;

private:
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Parts;
	UPROPERTY(Transient) TArray<FLinearColor> PartColors;

	struct FThrown { TWeakObjectPtr<ACatBase> Cat; double Since = 0.0; FVector Velocity = FVector::ZeroVector; FVector Was = FVector::ZeroVector; bool bSeenFalling = false; };
	TArray<FThrown> Thrown;   // server: guests whose own word is being taken
	void EndThrow(ACatBase* Cat) const;
};

// ══════════════════════════════════════════════════════════════════════════
// Things that move under cats
// ══════════════════════════════════════════════════════════════════════════

/** Where a mover is along its path, in seconds of travel. */
USTRUCT()
struct FCatToyClock
{
	GENERATED_BODY()

	UPROPERTY() float  Phase    = 0.0f;    // at Since
	UPROPERTY() double Since    = 0.0;     // server time
	UPROPERTY() bool   bRunning = false;
	UPROPERTY() uint8  Jump     = 0;       // changes when it was put somewhere: show it there at once
};

UCLASS(Abstract)
class CATVENTURES_API ACatToyMover : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyMover();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

protected:
	virtual void BeginPlay() override;

	/** Put the decks where they belong at this phase. */
	virtual void Place(float Phase) {}
	/** Where a deck is at this phase (relative), for looking ahead. */
	virtual FVector DeckAt(int32 Deck, float Phase) const { return FVector::ZeroVector; }
	virtual float EndPhase() const { return -1.0f; }         // < 0: it never ends
	virtual void ServerDecide() {}

	void  ServerSet(float Phase, bool bRun, bool bJump);
	float TruePhase() const;
	bool  StandsOn(const ACatBase* Cat, const UStaticMeshComponent* Deck) const;
	bool  ServerMustWait() const;
	void  MoveDeck(UStaticMeshComponent* Deck, const FVector& To);

	UPROPERTY(Replicated)
	FCatToyClock Clock;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Decks;

	bool  bWants     = false;   // server: it would be moving if nobody were in the way
	float ShownPhase = 0.0f;
	float LastDelta  = 0.0f;
	bool  bPutThere  = false;   // this frame the decks jump: that is no speed to pass on

private:
	uint8 ShownJump = 255;
};

UCLASS()
class CATVENTURES_API ACatToySlab : public ACatToyMover
{
	GENERATED_BODY()

public:
	ACatToySlab();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	UPROPERTY(EditAnywhere, Category = "Toy") FVector Travel = FVector(0.0f, 0.0f, 300.0f);
	UPROPERTY(EditAnywhere, Category = "Toy") FVector DeckSize = FVector(220.0f, 220.0f, 12.0f);
	UPROPERTY(EditAnywhere, Category = "Toy") float TravelSeconds = 4.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float RestSeconds = 1.5f;

protected:
	virtual void BeginPlay() override;
	virtual void Place(float Phase) override;
	virtual FVector DeckAt(int32 Deck, float Phase) const override;
};

UCLASS()
class CATVENTURES_API ACatToyLift : public ACatToyMover
{
	GENERATED_BODY()

public:
	ACatToyLift();
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaTime) override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** Where each hangs: its deck's top, relative to the actor. */
	UPROPERTY(EditAnywhere, Category = "Toy") FVector BasketAt = FVector(0.0f, 0.0f, 500.0f);
	UPROPERTY(EditAnywhere, Category = "Toy") FVector CradleAt = FVector(290.0f, 180.0f, 380.0f);
	UPROPERTY(EditAnywhere, Category = "Toy") float Stroke = 410.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float StrokeSeconds = 5.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float BeamHeight = 1130.0f;
	/** Weight in the basket that lets the brake go, in cats. */
	UPROPERTY(EditAnywhere, Category = "Toy") float TripLoad = 0.95f;
	/** The fallback nobody rides: the cat's weight on the basket's place lifts an empty cradle; the basket barely gives. */
	UPROPERTY(EditAnywhere, Category = "Toy") bool bNobodyRides = false;

protected:
	virtual void Place(float Phase) override;
	virtual FVector DeckAt(int32 Deck, float Phase) const override;
	virtual float EndPhase() const override { return StrokeSeconds; }
	virtual void ServerDecide() override;

private:
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Basket;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Cradle;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Ropes;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Pulleys;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Beam;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
	float RopeY(int32 Deck) const;
	bool  bEmptied = true;    // server: nobody was in the basket since the last reset
	float Load = 0.0f;
	int8  LampShown = -1;
};

// ══════════════════════════════════════════════════════════════════════════
// Pressure 1: the High Striker
// ══════════════════════════════════════════════════════════════════════════

USTRUCT()
struct FCatToyStrike
{
	GENERATED_BODY()

	UPROPERTY() float  Peak   = 0.0f;      // cm: how high the water goes = how far the cat fell
	UPROPERTY() double At     = -100.0;    // server time of the landing
	UPROPERTY() double BlewAt = -100.0;    // server time the lid blew
};

UCLASS()
class CATVENTURES_API ACatToyStriker : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyStriker();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** The brass: from here to here (cm of fall) the water is caught. */
	UPROPERTY(EditAnywhere, Category = "Toy") float BandLow  = 262.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float BandHigh = 342.0f;
	/** A second cat landing within this long adds this share of its own height. */
	UPROPERTY(EditAnywhere, Category = "Toy") float TogetherSeconds = 0.40f;
	UPROPERTY(EditAnywhere, Category = "Toy") float TogetherShare = 0.30f;
	/** Weight that keeps the lid down, in cats: more than one cat. */
	UPROPERTY(EditAnywhere, Category = "Toy") float LidHoldLoad = 1.17f;
	UPROPERTY(EditAnywhere, Category = "Toy") float LidThrow = 1000.0f;

	static constexpr float PadTop    = 8.0f;
	static constexpr float PipeTop   = 420.0f;
	static constexpr float RiseTime  = 0.50f;

private:
	void  ServerLanded(ACatBase* Cat, float Height);
	void  ServerSettle();
	float LidLoad(TArray<ACatBase*>* Cats = nullptr, TArray<ACatLooseProp*>* Props = nullptr) const;
	float WaterNow() const;

	UPROPERTY(Replicated) FCatToyStrike Strike;
	UPROPERTY(Replicated) bool bCaught = false;

	struct FAir { float Apex = 0.0f; bool bAir = false; };
	TMap<TWeakObjectPtr<ACatBase>, FAir> Air;
	bool  bUnsettled = false;
	float LastHeight = 0.0f;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pad;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Water;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mark;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lid;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Jet;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Brass;
	float MarkShown = 0.0f;
	int8  LampShown = -1;
};

// ══════════════════════════════════════════════════════════════════════════
// Pressure 2: the drum tank
// ══════════════════════════════════════════════════════════════════════════

UCLASS()
class CATVENTURES_API ACatToyTank : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyTank();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** Small drum 1, large drum 2, a cat 1. The pipes meet at Target. */
	UPROPERTY(EditAnywhere, Category = "Toy") float Target = 3.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float Tolerance = 0.45f;
	UPROPERTY(EditAnywhere, Category = "Toy") float HoldSeconds = 1.0f;
	/** Where the scoop throws to, relative to the actor. */
	UPROPERTY(EditAnywhere, Category = "Toy") FVector ThrowTo = FVector(20.0f, 125.0f, 130.0f);
	UPROPERTY(EditAnywhere, Category = "Toy") float ThrowSeconds = 1.0f;

	static constexpr float HalfX = 130.0f;
	static constexpr float HalfY = 62.0f;
	static constexpr float WallTop = 90.0f;
	static constexpr float WaterBase = 40.0f;
	static constexpr float WaterPerUnit = 8.0f;
	static constexpr float PipePerUnit = 26.0f;
	static constexpr float PipeBase = 96.0f;

private:
	bool  Inside(const FVector& World, float Above) const;
	void  ServerFloat(float DeltaTime, const TArray<ACatLooseProp*>& InTank);
	void  ServerScoop(const TArray<ACatLooseProp*>& InTank, const TArray<ACatBase*>& CatsIn);

	UPROPERTY(Replicated) float  Units   = 0.0f;
	UPROPERTY(Replicated) double ScoopAt = -100.0;
	UPROPERTY(Replicated) bool   bJoined = false;

	TSet<TWeakObjectPtr<ACatBase>> OnPedal;
	TMap<TWeakObjectPtr<const ACatLooseProp>, float> HalfHeight;
	float Held = 0.0f;
	float ShownUnits = 0.0f;
	int8  LampShown = -1;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> WaterBox;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pedal;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Fork;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pipe;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mouth;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Collar;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
};

// ══════════════════════════════════════════════════════════════════════════
// Pressure 3: the boiler room. Ballast puts the socket in the way of the pipe; a landing drives the pipe (2026-12-23)
// ══════════════════════════════════════════════════════════════════════════

UENUM()
enum class ECatToySurge : uint8 { None, Short, Caught, Over };

USTRUCT()
struct FCatToySurge
{
	GENERATED_BODY()

	UPROPERTY() float  From   = 0.0f;      // where the pipe's lip was when the cat landed
	UPROPERTY() float  Fall   = 0.0f;      // how far the cat fell, cm
	UPROPERTY() double At     = -100.0;    // server time of the landing
	UPROPERTY() ECatToySurge Result = ECatToySurge::None;
};

/**
 * X runs from the ledges over the pump to the tank, so that whoever lands is looking at the pipe.
 * Two things and nothing else: only the pump moves the blue pipe, only what is in the water moves the brass socket.
 * Dry, the socket hangs low and to the side, and a strong stroke goes up past it and sprays out. With a drum or a
 * friend in the tank it stands over the pipe, and the same stroke goes home.
 */
UCLASS()
class CATVENTURES_API ACatToyBoiler : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyBoiler();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** A fall of this many cm gives the pipe its whole stroke. The upper ledge does (a small hop is enough), the lower does not. */
	UPROPERTY(EditAnywhere, Category = "Toy") float FullFall = 430.0f;
	/** Seconds the socket takes from one end of its rail to the other. */
	UPROPERTY(EditAnywhere, Category = "Toy") float SlideTime = 1.3f;

	static constexpr float PadTop   = 4.0f;        // what is stood on; the yellow plate above it is only seen, so nothing trips
	static constexpr float PadUp    = 12.0f;
	static constexpr float PadHeld  = 5.0f;
	static constexpr float RiseTime = 0.35f;
	static constexpr float HangTime = 0.45f;
	static constexpr float VentTime = 1.10f;       // a miss at full stroke hangs and sprays for this long
	static constexpr float SinkTime = 0.70f;
	static constexpr float GaugeX = 195.0f;        // all of it inside what a cat sees on landing
	static constexpr float GaugeY = 20.0f;
	static constexpr float LipRest  = 20.0f;       // heights of the blue pipe's lip
	static constexpr float LipHeld  = 32.0f;       // somebody stands on the pad
	static constexpr float LipFull  = 104.0f;
	static constexpr float LipHome  = 90.0f;      // inside the socket
	static constexpr float BellTall = 32.0f;
	static constexpr float TankX = 425.0f;
	static constexpr float HalfX = 110.0f;
	static constexpr float HalfY = 100.0f;
	static constexpr float WallTop = 62.0f;
	static constexpr float FrontTop = 130.0f;      // the front glass: a swatted drum meets it and drops in
	static constexpr float WaterBase = 12.0f;
	static constexpr float WaterPerUnit = 28.0f;

private:
	/** The socket's opening, in the gauge's own space: 0 = dry, low and aside; 1 = at the stop, over the pipe. */
	static FVector BellAt(float Slide) { return FMath::Lerp(FVector(95.0f, 0.0f, 34.0f), FVector(0.0f, 0.0f, 80.0f), Slide); }
	static float   WaterAt(float InUnits) { return WaterBase + WaterPerUnit * FMath::Min(InUnits, 1.0f); }
	float LipPeak() const;
	float LipNow() const;
	bool  Inside(const FVector& World) const;
	bool  AnyoneOnPad() const;
	void  ServerLanded(ACatBase* Cat, float Height);
	void  ServerFloat(float DeltaTime, const TArray<ACatLooseProp*>& InTank);
	void  ServerFetchStray(float DeltaTime, const TArray<ACatLooseProp*>& Free);
	void  ShowJet(float Age);

	UPROPERTY(Replicated) FCatToySurge Surge;
	UPROPERTY(Replicated) float Units = 0.0f;
	UPROPERTY(Replicated) bool  bCaught = false;

	struct FAir { float Apex = 0.0f; bool bAir = false; };
	TMap<TWeakObjectPtr<ACatBase>, FAir> Air;
	TMap<TWeakObjectPtr<const ACatLooseProp>, float> HalfHeight;
	bool  bPeakDue   = false;
	bool  bSlideSet  = false;      // a machine that joins shows the socket where it is, without the ride
	float StrayFor   = 0.0f;

	float Slide = 0.0f, ShownLevel = WaterBase, Lip = LipRest, Pressed = 0.0f, CollarShown = 0.0f, WheelTurn = 0.0f;
	int8  LampShown  = -1;

	static constexpr int32 JetParts = 7;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Gauge;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Plate;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pad;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> WaterBox;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Riser;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pipe;       // the pale lip on top of it
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mouth;      // the brass socket, open below
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Throat;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Collar;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shoe;       // rides the rail behind the socket
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> FloatBall;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sleeve;     // the strut from the float to the socket
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ram;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel;      // two crossed vanes
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel2;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Puddle;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Jet;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Drops;
};

// ══════════════════════════════════════════════════════════════════════════
// Fetch
// ══════════════════════════════════════════════════════════════════════════

UCLASS()
class CATVENTURES_API ACatToyRing : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyRing();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** The ring's middle above the actor, and the hole's radius. The actor's X is the way balls come through. */
	UPROPERTY(EditAnywhere, Category = "Toy") float RingHeight = 230.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float HoleRadius = 58.0f;

	FVector RingCentre() const { return GetActorTransform().TransformPosition(FVector(0.0f, 0.0f, RingHeight)); }

private:
	UPROPERTY(Replicated) int32  Hits  = 0;
	UPROPERTY(Replicated) double HitAt = -100.0;

	TMap<TWeakObjectPtr<ACatLooseProp>, FVector> Was;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Hang;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Gate;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
	float GateShown = 0.0f;
	int8  LampShown = -1;
};

UCLASS()
class CATVENTURES_API ACatToyLauncher : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyLauncher();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** The speed is worked out from this: straight at the ring is a hit. */
	UPROPERTY(EditInstanceOnly, Category = "Toy") TObjectPtr<ACatToyRing> Ring;
	UPROPERTY(EditAnywhere, Category = "Toy") float StartYaw = -45.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float YawStep = 15.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float YawLimit = 60.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float Elevation = 35.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float LoadSeconds = 0.5f;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnSwatted(AActor* DamagedActor, float Damage, AController* InstigatedBy, FVector HitLocation, UPrimitiveComponent* HitComponent,
		FName BoneName, FVector ShotFromDirection, const UDamageType* DamageType, AActor* DamageCauser);
	FVector DishAt() const;
	float   FireSpeed(const FVector& From) const;

	UPROPERTY(Replicated) float  Yaw    = -45.0f;
	UPROPERTY(Replicated) double FireAt = -100.0;

	TWeakObjectPtr<ACatLooseProp> Loaded;
	float LoadedFor = 0.0f;
	int32 Shots = 0;
	struct FShot { TWeakObjectPtr<ACatLooseProp> Ball; FVector Was = FVector::ZeroVector; double At = 0.0; };
	TArray<FShot> InFlight;

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Turn;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Kick;
	float ShownYaw = -45.0f, YawVelocity = 0.0f;
};

// ══════════════════════════════════════════════════════════════════════════
// The button
// ══════════════════════════════════════════════════════════════════════════

UENUM()
enum class ECatToyButton : uint8 { ResetBay, SwatOldNew };

UCLASS()
class CATVENTURES_API ACatToyButton : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyButton();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void EndPlay(const EEndPlayReason::Type Reason) override;

	UPROPERTY(EditAnywhere, Category = "Toy") ECatToyButton Action = ECatToyButton::ResetBay;

protected:
	virtual void BeginPlay() override;

private:
	UFUNCTION()
	void OnSwatted(AActor* DamagedActor, float Damage, AController* InstigatedBy, FVector HitLocation, UPrimitiveComponent* HitComponent,
		FName BoneName, FVector ShotFromDirection, const UDamageType* DamageType, AActor* DamageCauser);

	UPROPERTY(Replicated) double PressedAt = -100.0;
	UPROPERTY(Replicated) bool   bNewSwat  = true;

	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Cap;
	UPROPERTY(Transient) TObjectPtr<UTextRenderComponent> Label;
	int8 Shown = -1;
};
