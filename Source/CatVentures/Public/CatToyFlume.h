// CatToyFlume.h — bay 8 of the Toy Bench: the Boiler Room flume (2026-12-23). PROTOTYPE: placed only in Proto_ToyBench.
//
// Staff store floats on a sloped rack, drop them one at a time into a channel, and the current takes them to a tank. What
// is in the tank decides where the brass socket stands; a landing on the pump decides how high the blue pipe goes.
//
// The network rule of the bench (CatToyBench.h): the server decides and replicates a few numbers; every machine draws the
// rest from those. The barrels are ordinary loose props that the prop sync carries. While the machine has one in hand (on
// the rack, in the crane) the server holds it kinematic and moves it; in the water it is a body like any other.

#pragma once

#include "CoreMinimal.h"
#include "CatToyBench.h"
#include "CatToyFlume.generated.h"

UENUM()
enum class ECatFlumeStroke : uint8 { None, Short, Caught, Over, Blown };

USTRUCT()
struct FCatFlumeStroke
{
	GENERATED_BODY()

	UPROPERTY() float  From   = 0.0f;      // where the pipe's lip was
	UPROPERTY() float  Fall   = 0.0f;      // how far the cat fell, cm
	UPROPERTY() float  Units  = 0.0f;      // what was in the tank then
	UPROPERTY() double At     = -100.0;    // server time of the landing
	UPROPERTY() ECatFlumeStroke Result = ECatFlumeStroke::None;
};

/** The crane's last lift, for drawing its arm. */
USTRUCT()
struct FCatFlumeLift
{
	GENERATED_BODY()

	UPROPERTY() TObjectPtr<ACatLooseProp> Barrel = nullptr;
	UPROPERTY() double At = -100.0;
};

/**
 * The actor stands in the middle of the room's floor. +Y is the plan's north, +X its west.
 */
UCLASS()
class CATVENTURES_API ACatToyFlume : public ACatToy
{
	GENERATED_BODY()

public:
	ACatToyFlume();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** Falls (cm) from which the pipe makes its low and its strong stroke. */
	UPROPERTY(EditAnywhere, Category = "Toy") float LowFall    = 165.0f;
	UPROPERTY(EditAnywhere, Category = "Toy") float StrongFall = 300.0f;
	/** Speed of the water, cm/s. */
	UPROPERTY(EditAnywhere, Category = "Toy") float Current = 115.0f;
	/** Seconds the socket takes for one unit. */
	UPROPERTY(EditAnywhere, Category = "Toy") float UnitTime = 0.65f;

	static constexpr float ChanX     = 379.0f;     // the channel's middle along the west wall, and (as Y) along the north wall
	static constexpr float ChanHalf  = 42.0f;
	static constexpr float ChanStart = -190.0f;
	static constexpr float BendAt    = 280.0f;     // the bend's centre, in X and in Y
	static constexpr float ChanFloor = 84.0f;
	static constexpr float ChanWater = 108.0f;
	static constexpr float ChanRim   = 134.0f;
	static constexpr float TankX     = 60.0f;
	static constexpr float TankY     = 344.0f;
	static constexpr float TankHX    = 110.0f;
	static constexpr float TankHY    = 79.0f;
	static constexpr float TankRim   = 140.0f;
	static constexpr float PadX      = -30.0f;
	static constexpr float PadY      = 35.0f;
	static constexpr float PadHX     = 110.0f;
	static constexpr float PadHY     = 115.0f;
	static constexpr float PadTop    = 4.0f;
	static constexpr float GaugeX    = -178.0f;
	static constexpr float GaugeY    = 50.0f;
	static constexpr float GaugeYaw  = 80.0f;      // its track runs back towards the tank; its face is to the cat that jumps from the bench
	static constexpr float LipRest   = 20.0f;
	static constexpr float LipHeld   = 32.0f;
	static constexpr float LipLow    = 72.0f;
	static constexpr float LipStrong = 106.0f;
	static constexpr float BellTall  = 30.0f;
	static constexpr float RiseTime  = 0.35f;
	static constexpr float HangTime  = 0.55f;
	static constexpr float VentTime  = 1.20f;
	static constexpr float SinkTime  = 0.70f;
	static constexpr float ShelfX    = 296.0f;
	static constexpr float ShelfTop  = 155.0f;
	static constexpr int32 ShelfSpots = 5;
	static constexpr int32 JetParts   = 8;
	static constexpr int32 Streaks    = 20;
	static constexpr int32 SplashSets = 3;
	static constexpr int32 SplashDrops = 7;
	static constexpr int32 MaxRibs    = 16;

private:
	enum class EGoal : uint8 { Rack, Water, Shelf };
	/** A barrel the machine has in hand. */
	struct FHold
	{
		TWeakObjectPtr<ACatLooseProp> Barrel;
		EGoal   Goal = EGoal::Rack;
		int32   Slot = 0;
		uint8   Stage = 0;                 // 0 woken, 1 asked to be kinematic, 2 still, and its offset read: it may be moved
		bool    bDone = false;             // it is where it was going
		bool    bUnfelt = false;           // moved a long way at once: no collision meanwhile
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
		bool  bRack = false;
	};

	static FVector BellAt(float InUnits);
	static float   WaterAt(float InUnits) { return 14.0f + 10.0f * FMath::Clamp(InUnits, 0.0f, 6.0f); }
	static FVector SlotAt(int32 Slot, float Radius) { return FVector(ChanX, -248.0f - 54.0f * Slot, 142.0f + 9.0f * Slot + Radius); }
	static FVector SpotAt(int32 Spot, float Radius) { return FVector(ShelfX, 26.0f + 51.0f * Spot, ShelfTop + Radius + 0.5f); }
	static FVector Along(float Distance, float* OutYaw = nullptr);
	static float   ChannelLength();
	static bool    InChannel(const FVector& L, FVector& OutFlow, FVector& OutAside);

	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World); }
	bool  InTank(const FVector& World) const;
	bool  AnyoneOn(float X, float Y, float HX, float HY) const;
	void  FindBarrels();

	FHold* HoldOf(const ACatLooseProp* Barrel);
	void  ServerTake(ACatLooseProp* Barrel, EGoal Goal, int32 Slot, const FVector& To, float Seconds, float Arc, float Delay, bool bUnfelt);
	void  Place(FHold& H, const FVector& Centre, const FQuat& Turn);
	void  ServerCarry();
	void  ServerWater(float DeltaTime, const TSet<const ACatLooseProp*>& Free);
	void  ServerStrays(float DeltaTime, const TSet<const ACatLooseProp*>& Free);
	int32 FreeSpot(const ACatLooseProp* For);
	void  ServerRelease();
	void  ServerLift();
	void  ServerLanded(ACatBase* Cat, float Height);
	void  ServerLandings();

	float LipPeak() const;
	float LipNow() const;
	void  ShowJets();
	void  Splash(const FVector& At, float Size);
	void  ShowWater(float DeltaTime);
	void  ShowBarrels(float DeltaTime);
	void  ShowCrane();

	UPROPERTY(Replicated) FCatFlumeStroke Stroke;
	UPROPERTY(Replicated) FCatFlumeLift Lift;
	UPROPERTY(Replicated) float  Units = 0.0f;
	UPROPERTY(Replicated) bool   bCaught = false;
	UPROPERTY(Replicated) double ReleaseAt = -100.0;
	UPROPERTY(Replicated) uint8  Order = 0;           // which of the three places in the queue the broad barrel has

	UPROPERTY(Transient) TArray<TObjectPtr<ACatLooseProp>> Barrels;      // by name, so every machine has the same list
	TArray<FKnown> Known;
	TArray<FHold>  Holds;
	struct FAir { float Apex = 0.0f; bool bAir = false; };
	TMap<TWeakObjectPtr<ACatBase>, FAir> Air;
	double RackAt = 1.2;               // server: from when the rack takes its barrels (after the prop sync has them)
	int32  Resets = 0;
	bool   bRackDue = true, bPeakDue = false, bPedalWas = false, bPaddleWas = false;
	bool   bJustJoined = true;
	double Born = -1.0;

	float JetSplash = 0.0f;
	float ShownUnits = 0.0f, ShownLevel = 14.0f, Lip = LipRest, Pressed = 0.0f, CollarShown = 0.0f, WheelTurn = 0.0f, PedalShown = 0.0f, PaddleShown = 0.0f, Kick = 0.0f;
	int8  LampShown = -1;
	int32 NextSplash = 0;
	struct FSplash { FVector At = FVector::ZeroVector; double T0 = -100.0; float Size = 1.0f; };
	FSplash Splashes[SplashSets];

	UPROPERTY(Transient) TObjectPtr<USceneComponent> Gauge;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Plate;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pad;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pedal;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Paddle;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Gate;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> TankWater;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Fall;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Riser;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Pipe;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Mouth;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Throat;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Collar;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Lamp;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Shoe;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> FloatBall;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Sleeve;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Ram;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Wheel2;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> Puddle;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> CraneArm;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> CraneHook;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Jet;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Foam;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Drops;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Ribs;
};
