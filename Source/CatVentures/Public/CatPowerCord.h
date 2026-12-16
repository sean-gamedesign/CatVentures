// CatPowerCord.h — the power-cord PROTOTYPE (2026-12-12, branch proto/power-cord).
//
// Sean's first "physical problem" for the pound room (Docs/game-direction.md §4): cords come out of
// wall boxes, each ends in a plug a cat carries in its mouth, and a gate opens when every socket it
// needs has a plug in it. One cat makes two trips; two cats make one each.
//
// Three actors, placed in the level:
//   ACatPowerCable  — a wall box, a cord and the PLUG. The plug is a Geometry Collection configured
//                     exactly like BP_Destructible_Base's, so the mouth grab, the server-authoritative
//                     prop sync and the smooth client carry all apply to it unchanged
//                     (Docs/match-destruction.md → "Intact props are server-authoritative"). It carries
//                     the HeavyProp tag, so a sprint charge cannot shatter it. The cord itself is a
//                     UCableComponent: cosmetic, simulated on every machine, never replicated.
//   ACatPowerSocket — takes one plug. Seating is decided by the SERVER (the cable's tick): a free plug
//                     within SnapRadius of the mouth seats itself, carried or not, and stays seated.
//   ACatPowerGate   — opens when all of its RequiredSockets are powered.
//
// Networking: each actor replicates one piece of state (the cable's SeatedSocket, the socket's
// SeatedCable, the gate's bOpen) and every machine plays its own cosmetics off the RepNotify. The
// plug's motion is the prop sync's job, not ours.
//
// Not built, deliberately (prototype): unplugging, sound, a physical cord (the jam's constraint
// chain stretched ~3x and never held — GameJams Docs/jam-3-connect.md), holding the cat back at the
// cord's end (the held plug is dropped instead).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CatPowerCord.generated.h"

class ACatBase;
class ACatPowerCable;
class ACatPowerSocket;
class UCableComponent;
class UGeometryCollectionComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class USceneComponent;
class UStaticMeshComponent;

// ══════════════════════════════════════════════════════════════════════════
// The cable: wall box + cord + plug
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the foot of the wall box, +X pointing into the room. */
UCLASS()
class CATVENTURES_API ACatPowerCable : public AActor
{
	GENERATED_BODY()

public:
	ACatPowerCable();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	// ── Knobs ───────────────────────────────────────────────────────────

	/** How far the plug can be CARRIED from the wall box (cm). Past this plus LeashSlack the server
	 *  makes the carrier let go. A loose plug can still be knocked further — the cord is visual. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord", meta = (ClampMin = "100.0"))
	float CordLength = 1000.0f;

	/** Give past CordLength before a carried plug drops (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord", meta = (ClampMin = "0.0"))
	float LeashSlack = 20.0f;

	/** On a leash drop the plug is tossed back toward its box at this speed (cm/s), so it comes to
	 *  rest inside its reach. 0 = it just falls where it was let go. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord", meta = (ClampMin = "0.0"))
	float LeashKickSpeed = 150.0f;

	/** Seconds the plug takes to drive home into the socket (cosmetic, every machine). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord", meta = (ClampMin = "0.01"))
	float SeatTime = 0.25f;

	/** Cord thickness (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord", meta = (ClampMin = "1.0"))
	float CordWidth = 7.0f;

	/** The cord collides with the world (floor, walls). Off = it may sag through the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord")
	bool bCordCollision = true;

	/** Where the cord leaves the wall box, relative to the actor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Cord")
	FVector AnchorOffset = FVector(48.0f, 0.0f, 40.0f);

	// ── Read by the socket, the gate and ACatBase ───────────────────────

	bool IsSeated() const { return SeatedSocket != nullptr; }

	/** Where the plug IS (its physics root — the component stays where it was placed). */
	FVector GetPlugLocation() const;

	FVector GetAnchorLocation() const;

	/** Half the plug's length along its own Z (cm). */
	float GetPlugHalfLength() const;

	UGeometryCollectionComponent* GetPlug() const { return Plug; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION()
	void OnRep_SeatedSocket();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<UStaticMeshComponent> WallBox;

	/** The plug. Same Geometry Collection setup as the breakable placeholders (S band), minus the
	 *  breaking: no chaos item, collision damage off, HeavyProp tag on the actor. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<UGeometryCollectionComponent> Plug;

	/** Stand-in for the plug while it drives home and once it is seated — the real one is frozen
	 *  and hidden by then. No collision. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<UStaticMeshComponent> SeatedPlugMesh;

	/** Rides the plug (or its seated stand-in) every tick; the cord's far end is attached to it.
	 *  The cord finds it BY THIS PROPERTY NAME — do not rename without SetAttachEndTo. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<USceneComponent> PlugFollow;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<UCableComponent> Rope;

	/** The socket this plug is locked into. Set by the server, never cleared (no unplugging yet). */
	UPROPERTY(ReplicatedUsing = OnRep_SeatedSocket, VisibleInstanceOnly, BlueprintReadOnly, Category = "Power Cord")
	TObjectPtr<ACatPowerSocket> SeatedSocket;

private:
	void ApplyCordSettings();
	void ServerTick();
	void ServerSeat(ACatPowerSocket* Socket);
	/** Every machine: hide the real plug, show the stand-in, start the drive home. */
	void ApplySeated();
	/** Server: every cat whose mouth grab holds this plug lets go. Returns the first of them. */
	ACatBase* ReleaseHolders();
	ACatBase* FindHolder() const;

	bool       bSeatApplied  = false;
	bool       bSeatLanded   = false;
	float      SeatElapsed   = 0.0f;
	FTransform SeatFrom;
	bool       bWasHeld      = false;
	float      HeldMinDist   = 0.0f;
};

// ══════════════════════════════════════════════════════════════════════════
// The socket
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the centre of the socket's FACE (the mouth), +X pointing out of the wall.
 *  The housing extends back along -X. */
UCLASS()
class CATVENTURES_API ACatPowerSocket : public AActor
{
	GENERATED_BODY()

public:
	ACatPowerSocket();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** A free plug whose centre comes within this of the mouth seats itself (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Socket", meta = (ClampMin = "10.0"))
	float SnapRadius = 90.0f;

	/** How far the plug's tip sits inside the face once seated (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Socket", meta = (ClampMin = "0.0"))
	float SeatDepth = 12.0f;

	/** Depth (into the wall side), width, height of the housing block (cm). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Socket")
	FVector HousingSize = FVector(40.0f, 80.0f, 80.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Socket")
	FLinearColor WaitingColor = FLinearColor(1.0f, 0.45f, 0.05f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Socket")
	FLinearColor PoweredColor = FLinearColor(0.1f, 1.0f, 0.25f);

	bool CanSeat() const   { return SeatedCable == nullptr; }
	bool IsPowered() const { return SeatedCable != nullptr; }

	FVector GetMouthLocation() const;

	/** Where a plug's centre and rotation end up when seated (plug +Z points into the socket). */
	FTransform GetSeatTransform(float PlugHalfLength) const;

	/** Server only — called by the cable that just seated here. */
	void ServerSetSeatedCable(ACatPowerCable* Cable);

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION()
	void OnRep_SeatedCable();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Socket")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Socket")
	TObjectPtr<UStaticMeshComponent> Housing;

	/** Indicator bulb on top of the housing: amber while waiting, green once powered. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Socket")
	TObjectPtr<UStaticMeshComponent> Lamp;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Socket")
	TObjectPtr<UPointLightComponent> StatusLight;

	UPROPERTY(ReplicatedUsing = OnRep_SeatedCable, VisibleInstanceOnly, BlueprintReadOnly, Category = "Power Socket")
	TObjectPtr<ACatPowerCable> SeatedCable;

private:
	void ApplyLayout();
	void RefreshColor();

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> LampMID;
};

// ══════════════════════════════════════════════════════════════════════════
// The gate
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the floor at the centre of the door opening; the door's thin axis is X. */
UCLASS()
class CATVENTURES_API ACatPowerGate : public AActor
{
	GENERATED_BODY()

public:
	ACatPowerGate();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Every one of these must be powered for the gate to open. Set per placed gate. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Power Gate")
	TArray<TObjectPtr<ACatPowerSocket>> RequiredSockets;

	/** Thickness, width, height of the door slab (cm) — 180 x 360 is the world-metrics door. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Gate")
	FVector DoorSize = FVector(30.0f, 180.0f, 360.0f);

	/** Where the slab goes when open, relative to its closed spot (default: down into the floor). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Gate")
	FVector OpenOffset = FVector(0.0f, 0.0f, -365.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Power Gate", meta = (ClampMin = "0.05"))
	float OpenTime = 1.5f;

	bool IsOpen() const { return bOpen; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

	UFUNCTION()
	void OnRep_bOpen();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Gate")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Power Gate")
	TObjectPtr<UStaticMeshComponent> Door;

	UPROPERTY(ReplicatedUsing = OnRep_bOpen, VisibleInstanceOnly, BlueprintReadOnly, Category = "Power Gate")
	bool bOpen = false;

private:
	void ApplyLayout();

	float OpenAlpha   = 0.0f;
	int32 LastPowered = -1;
};
