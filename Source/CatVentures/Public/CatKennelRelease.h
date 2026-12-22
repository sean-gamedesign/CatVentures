// CatKennelRelease.h — the evacuation system's kennel release (2026-12-21).
//
// What the staff have it for: if the building has to be emptied, nobody can go round 31 kennels by hand. Every fixed
// kennel bank is wired to one evacuation circuit (the blue conduit up each bank, a relay box on top), and each
// door has an electric strike. When the circuit trips, every connected door is let go, whether or not anyone is in —
// the system cannot know (Sean, 2026-12-21). The portable carriers are not wired to anything and stay as they are.
//
//   ACatKennelDoor    — one kennel's leaf and strike. Not replicated: each machine swings its own from what the
//                       controller says. A leaf waits rather than push a cat, on every machine.
//   ACatKennelRelease — the circuit. The SERVER trips it; one value is replicated, the server time it tripped. A
//                       machine that hears of it late (a joiner) shows the doors already open.
//
// Releasing the kennels never clears the room's lockdown: nothing here knows about it.
//
// A cat can neither leave a closed kennel nor get into one: the leaf is solid, and the climbing verbs, which test only
// where the cat would land, ask CrossesClosedDoor (CatTraversalComponent).
//
// Console (host): cat.Kennels.Release, cat.Kennels.Reset, cat.Kennels.Status.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CatKennelRelease.generated.h"

class UMaterialInstanceDynamic;
class USceneComponent;
class USoundBase;
class UStaticMeshComponent;

/** Actor origin = the leaf's hinge axis, at its foot, turned as the bank is: the leaf runs along -X, the room is +Y. */
UCLASS()
class CATVENTURES_API ACatKennelDoor : public AActor
{
	GENERATED_BODY()

public:
	ACatKennelDoor();

	virtual void Tick(float DeltaTime) override;

	/** How far it opens (degrees). The generator gives each its own, clear of what stands beside it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door")
	float OpenAngle = 88.0f;

	/** Seconds after the circuit trips that this strike lets go: they do not all go at once. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door", meta = (ClampMin = "0.0"))
	float ReleaseDelay = 0.0f;

	/** The leaf falls open on a sprung hinge: how quick (rad/s) and how much it rocks before it settles (1 = not at all). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door", meta = (ClampMin = "0.5"))
	float SwingRate = 3.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door", meta = (ClampMin = "0.3", ClampMax = "1.0"))
	float SwingDamping = 0.75f;

	/** The kennel behind it, in this actor's own space. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door")
	FVector InteriorMin = FVector(-104.0f, -96.0f, -1.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door")
	FVector InteriorMax = FVector(0.0f, 0.0f, 85.0f);

	/** The strike's lamp: which slot, and its glow. Red = held, green = let go, dark = no power. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door")
	FName LensSlot = TEXT("MI_Pound_Lens_Red");

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door", meta = (ClampMin = "0.0"))
	float LensGlow = 3.0f;

	/** Sound slots, empty until the sound pass. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door|Sound")
	TObjectPtr<USoundBase> StrikeSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door|Sound")
	TObjectPtr<USoundBase> SwingSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door|Sound")
	TObjectPtr<USoundBase> SettleSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Door|Sound")
	TObjectPtr<USoundBase> LockSound;

	/** Let go Age seconds ago (or shut and held). bInstant: no movement, the end of it. */
	void SetReleased(bool bNewReleased, float Age, bool bInstant);

	/** The area's power: off, the strike's lamp is dark. The strike itself holds without power. */
	void SetPowered(bool bOn);

	UFUNCTION(BlueprintPure, Category = "Kennel Door")
	float GetAngle() const { return Angle; }

	UFUNCTION(BlueprintPure, Category = "Kennel Door")
	bool IsReleased() const { return bReleased; }

	/** A cat is in the way and the leaf is waiting for it. */
	UFUNCTION(BlueprintPure, Category = "Kennel Door")
	bool IsWaiting() const { return bWaiting; }

	UFUNCTION(BlueprintPure, Category = "Kennel Door")
	bool IsInside(const FVector& Point) const;

	/** True when a cat going from one point to the other would pass a kennel door that is held shut. */
	static bool CrossesClosedDoor(const UWorld* World, const FVector& From, const FVector& To);

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Kennel Door")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Kennel Door")
	TObjectPtr<UStaticMeshComponent> Leaf;

	/** The strike on the kennel's jamb, with its lamp and its length of conduit. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Kennel Door")
	TObjectPtr<UStaticMeshComponent> Strike;

private:
	float SwingAt(float T) const;                          // the angle T seconds after it was let go
	bool  IsCatInTheWay(float From, float To);

	/** The cats it is waiting for. Remembered: a door that has crept up to touch one still waits for it. */
	TSet<TWeakObjectPtr<const AActor>> WaitingFor;
	void  SetAngle(float NewAngle);
	void  ShowLens();

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Lens;

	float Angle     = 0.0f;
	float SwingTime = 0.0f;    // below zero: the strike has not let go yet
	bool  bReleased = false;
	bool  bPowered  = true;
	bool  bWaiting  = false;
	bool  bStruck   = false;
};

UCLASS()
class CATVENTURES_API ACatKennelRelease : public AActor
{
	GENERATED_BODY()

public:
	ACatKennelRelease();

	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** Every door on the circuit. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Kennel Release")
	TArray<TObjectPtr<ACatKennelDoor>> Doors;

	/** The doors stand open from the start (set by the opening director when the opening is skipped). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Release")
	bool bStartReleased = false;

	/** Sound slot: the circuit trips — one heavy relay, somewhere in the wall, before the strikes go. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Kennel Release|Sound")
	TObjectPtr<USoundBase> TripSound;

	/** Server: trip the circuit. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Kennel Release")
	void Release(const FString& Why, bool bAtOnce = false);

	/** Server, debug and replay: shut every door and hold it. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Kennel Release")
	void ShutAll(const FString& Why, bool bAtOnce = false);

	UFUNCTION(BlueprintPure, Category = "Kennel Release")
	bool IsReleased() const { return ReleaseTime > 0.0f; }

	UFUNCTION(BlueprintPure, Category = "Kennel Release")
	FString Describe() const;

	static ACatKennelRelease* Find(const UWorld* World);

protected:
	virtual void BeginPlay() override;

	/** The server time the circuit tripped; zero = held. */
	UPROPERTY(ReplicatedUsing = OnRep_ReleaseTime, VisibleInstanceOnly, BlueprintReadOnly, Category = "Kennel Release")
	float ReleaseTime = 0.0f;

	UFUNCTION()
	void OnRep_ReleaseTime();

private:
	float ServerNow() const;
	void  Show(bool bAtOnce);
};
