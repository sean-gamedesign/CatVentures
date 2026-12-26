// CatBoilerRoom.h — the Pound's boiler room, playable blockout (2026-12-23). Placed by Tools/Pound/unreal/pound_boiler.py.
//
// Staff load floats into a channel; the current takes them to a tank; what is in the tank decides where the copper socket
// stands; a landing on the pump decides how high the blue pipe goes. Pipe into socket = the main runs again, for good.
// It grew out of the Toy Bench's flume (CatToyFlume.h), which stays as it is: its water, socket and pump numbers are kept.
//
// The stock is secured in three ways, each undone by something a cat does anyway:
//   the rack ..... two barrels behind a real chock (a loose prop): paw it or pull it away and they roll in, one by one.
//   the trolley .. the broad barrel, on a dead-man's brake: it rolls only while somebody stands on the bar, then tips.
//   the sling .... a barrel hung over the channel, balanced by another in a basket: knock that one out and it comes down.
//
// Network rule, as on the bench: the server decides and replicates a few numbers; every machine draws the rest from them.

#pragma once

#include "CoreMinimal.h"
#include "CatToyBench.h"
#include "CatBoilerRoom.generated.h"

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FCatBoilerConnected);

UENUM()
enum class ECatBoilerStroke : uint8 { None, Short, Caught, Over, Blown };

USTRUCT()
struct FCatBoilerStroke
{
	GENERATED_BODY()

	UPROPERTY() float  From   = 0.0f;      // where the pipe's lip was
	UPROPERTY() float  Fall   = 0.0f;      // how far the cat fell, cm
	UPROPERTY() float  Units  = 0.0f;      // what was in the tank then
	UPROPERTY() double At     = -100.0;    // server time of the landing
	UPROPERTY() ECatBoilerStroke Result = ECatBoilerStroke::None;
};

/** The crane's last lift, for drawing its arm. */
USTRUCT()
struct FCatBoilerLift
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<ACatLooseProp> Thing = nullptr;
	UPROPERTY() double At = -100.0;
};

/** The actor stands in the middle of the room's floor. +Y is the plan's north, +X its west (placed with yaw 180). */
UCLASS()
class CATVENTURES_API ACatBoilerRoom : public ACatToy
{
	GENERATED_BODY()

public:
	ACatBoilerRoom();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** The pipe has caught the socket. Fires once on every machine; for a late joiner as it learns of it. Nothing listens yet. */
	UPROPERTY(BlueprintAssignable, Category = "Boiler Room") FCatBoilerConnected OnWaterConnected;
	UFUNCTION(BlueprintPure, Category = "Boiler Room") bool IsWaterConnected() const { return bCaught; }

	/** Falls (cm) from which the pipe makes its low and its strong stroke. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float LowFall    = 165.0f;
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float StrongFall = 300.0f;
	/** A landing from less than this is a step, not a jump: no water. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float DryFall    = 14.0f;
	/** Speed of the water, cm/s. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float Current    = 115.0f;
	/** Seconds the socket takes for one unit. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float UnitTime   = 0.65f;
	/** How far off 3 or 4 the tank may be: a bottle or the chock in it does not spoil an answer. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float UnitSlack  = 0.2f;
	/** Speed of the trolley, cm/s, and seconds the sling takes to come down. */
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float TrolleySpeed = 75.0f;
	UPROPERTY(EditAnywhere, Category = "Boiler Room") float SlingTime    = 2.4f;

private:
	enum class EGoal : uint8 { Rack, Trolley, Sling, Water, Deck };
	/** A thing the machine has in hand. */
	struct FHold
	{
		TWeakObjectPtr<ACatLooseProp> Thing;
		EGoal   Goal = EGoal::Rack;
		int32   Slot = 0;
		uint8   Stage = 0;                 // 0 woken, 1 asked to be kinematic, 2 still, and its offset read: it may be moved
		bool    bDone = false;             // it is where it was going
		uint64  Frame = 0;
		double  Since = 0.0, T0 = 0.0, Delay = 0.0;
		float   Seconds = 0.0f, Arc = 0.0f;
		FTransform RootInComp;
		FVector From = FVector::ZeroVector, To = FVector::ZeroVector;
		FQuat   TurnFrom = FQuat::Identity;
		FVector CentreInRoot = FVector::ZeroVector;
	};
	struct FKnown
	{
		FQuat Upright = FQuat::Identity;
		float Radius = 20.0f;
		float Idle = 0.0f;                 // seconds it has lain where it should not
		float Stuck = 0.0f;
		bool  bWet = true;                 // every machine: for its splash
		int8  Place = -1;                  // where it starts: 0, 1 rack, 2 trolley, 3 sling, 4 basket
	};

	static FVector BellAt(float InUnits);
	static float   WaterAt(float InUnits) { return 14.0f + 10.0f * FMath::Clamp(InUnits, 0.0f, 6.0f); }
	static FVector SlotAt(int32 Slot, float Radius);
	static FVector SpotAt(int32 Spot, float Radius);
	static FVector Along(float Distance, float* OutYaw = nullptr);
	static float   ChannelLength();
	static bool    InChannel(const FVector& L, FVector& OutFlow, FVector& OutAside);
	FVector TrolleyAt(float Pos) const;
	FVector SlingAt(float Drop, float Radius) const;
	FVector HoldAt(const FHold& H) const;
	float   RadiusOf(const ACatLooseProp* Thing) const;

	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World); }
	bool  InTank(const FVector& World) const;
	bool  AnyoneOn(const FVector2D& At, float HX, float HY, float Floor) const;
	bool  ClearAt(const FVector& At, float Room, const ACatLooseProp* Except) const;
	bool  Good(float InUnits, float Want) const { return FMath::Abs(InUnits - Want) <= UnitSlack; }
	void  FindBarrels();

	const FHold* HoldOf(const ACatLooseProp* Thing) const;
	FHold* HoldOf(const ACatLooseProp* Thing);
	void  ServerTake(ACatLooseProp* Thing, EGoal Goal, int32 Slot, const FVector& To, float Seconds, float Arc, float Delay);
	void  Place(FHold& H, const FVector& Centre, const FQuat& Turn);
	void  ServerCarry();
	void  ServerWater(float DeltaTime);
	void  ServerStrays(float DeltaTime);
	int32 FreeSpot(const ACatLooseProp* For) const;
	void  ServerRack();
	void  ServerTrolley(float DeltaTime);
	void  ServerSling(float DeltaTime);
	void  ServerLift();
	void  ServerLanded(ACatBase* Cat, float Height);
	void  ServerLandings();

	float LipPeak() const;
	float LipNow() const;
	void  Connected();
	void  ShowSpray();
	void  ShowMain(float DeltaTime);
	void  Splash(const FVector& At, float Size);
	void  ShowWater(float DeltaTime);
	void  ShowBarrels();
	void  ShowCrane();
	void  ShowStock(float DeltaTime);

	UFUNCTION() void OnRep_Caught();

	UPROPERTY(Replicated) FCatBoilerStroke Stroke;
	UPROPERTY(Replicated) FCatBoilerLift Lift;
	UPROPERTY(Replicated) double HopAt = -100.0;       // the last landing on the pump, whatever came of it
	UPROPERTY(Replicated) float  HopFall = 0.0f;
	UPROPERTY(Replicated) float  Units = 0.0f;
	UPROPERTY(ReplicatedUsing = OnRep_Caught) bool bCaught = false;
	UPROPERTY(Replicated) float  Trolley = 0.0f;       // 0 at its stand, 1 at the channel
	UPROPERTY(Replicated) float  Drop = 0.0f;          // the sling: 0 up, 1 in the water

	UPROPERTY(Transient) TArray<TObjectPtr<ACatLooseProp>> Barrels;      // by name, so every machine has the same list
	UPROPERTY(Transient) TObjectPtr<ACatLooseProp> Chock;
	FVector ChockSeat = FVector::ZeroVector;
	TArray<FKnown> Known;
	TArray<FHold>  Holds;
	TArray<ACatLooseProp*> Free;       // server, this frame: what lies loose in the room
	struct FAir { float Apex = 0.0f; bool bAir = false; };
	TMap<TWeakObjectPtr<ACatBase>, FAir> Air;
	double StockAt = 1.2;              // server: from when the machine takes its barrels (after the prop sync has them)
	double RackLetGo = -100.0, SlingEmpty = -100.0, ChockPushed = -100.0, LastNear = 0.0;
	bool   bStockDue = true, bPeakDue = false, bPaddleWas = false, bChockOut = false, bChockGoing = false, bBrakeWas = false, bTold = false;
	double Born = -1.0;

	float JetSplash = 0.0f, HopSplash = 0.0f;
	float ShownUnits = 0.0f, ShownLevel = 14.0f, Lip = 20.0f, Pressed = 0.0f, CollarShown = 0.0f, WheelTurn = 0.0f, PaddleShown = 0.0f, BrakeShown = 0.0f, Kick = 0.0f;
	float ShownTrolley = 0.0f, ShownTip = 0.0f, ShownDrop = 0.0f, Filled = 0.0f, Flow = 0.0f;
	int8  LampShown = -1;
	int32 NextSplash = 0;
	struct FSplash { FVector At = FVector::ZeroVector; double T0 = -100.0; float Size = 1.0f; };
	static constexpr int32 SplashSets = 4;
	FSplash Splashes[SplashSets];

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Gauge;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Cart;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Basket;
	UPROPERTY(Transient) TMap<FName, TObjectPtr<UStaticMeshComponent>> Named;      // the parts that move
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Jet;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Spray;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Foam;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Drops;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Ribs;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Hose;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Beads;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Ropes;
	UStaticMeshComponent* P(const TCHAR* Name) const { return Named.FindRef(FName(Name)); }
};
