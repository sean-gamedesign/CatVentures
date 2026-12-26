// CatFront.h — M1 · The Front (2026-12-24). The Main Hall's four shutters and what opens them.
// Placed by Tools/Pound/unreal/pound_front.py (zone TheFront of Pound_Facility).
//
// In a lockdown a steel shutter stands in each of the four front arches, one for each wing: Cats, Clinic, Below, Dogs.
// A wing that is put right lets its shutter go: it rises 20 cm, enough to see out and not enough to leave. The foot
// treadle before them turns the shaft that lifts all four, but a piece of the drive is missing. With the piece home and
// four wings clear, a FRESH step on the treadle opens the front. Beyond it stands a safety fence: M1 lets nobody out.
//
// Network rule, as on the bench: the server decides and replicates a few times; every machine draws the rest from them.
//   DoneAt[wing]  when that wing was put right (< 0: not yet). Kept for the adventure, in any order.
//   Press         the last stroke of the treadle, and what it did.
//   bSeated       the missing piece is home.
//   OpenAt        the front opened.
// What a shutter LOOKS like is each machine's own: it rises when that machine's cat is there to see it, so no friend's
// arrival uses up yours. Nothing solid moves with it, so the pictures cannot push or trap anybody.

#pragma once

#include "CoreMinimal.h"
#include "CatToyBench.h"
#include "CatFront.generated.h"

class ACatBoilerRoom;
class UBoxComponent;
class UInstancedStaticMeshComponent;

/** The wings, west to east as the shutters stand. Part is no wing: the missing piece's own line and sign. */
UENUM(BlueprintType)
enum class ECatFrontWing : uint8 { Cats, Clinic, Below, Dogs, Part };

UENUM()
enum class ECatFrontPress : uint8
{
	None,
	Gap,     // the collar crosses the empty gap and comes back
	Turns,   // the shaft turns, tugs at the freed shutters and springs back: something still holds the others
	Opens    // everything runs
};

USTRUCT()
struct FCatFrontPress
{
	GENERATED_BODY()

	UPROPERTY() double At = -100.0;      // server time
	UPROPERTY() ECatFrontPress Kind = ECatFrontPress::None;
};

/** The signs: a cat's head, a cross, a drop, a bone, the missing piece. Built from cubes and discs. */
namespace CatFrontArt
{
	/** At: the sign's middle; its X is right, its Y up, its Z out of the surface. Distance: cm from the front along its line. */
	void Emblem(UInstancedStaticMeshComponent* Cubes, UInstancedStaticMeshComponent* Discs, UInstancedStaticMeshComponent* Back,
		const FTransform& At, ECatFrontWing Wing, float Size, float Distance);
}

/** Actor origin: the floor before the middle pier, on the shutters' plane. +X is east, +Y south (out of doors). */
UCLASS()
class CATVENTURES_API ACatFront : public ACatToy
{
	GENERATED_BODY()

public:
	ACatFront();
	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;
	virtual void ServerReset() override;
	virtual FString Describe() const override;

	/** Server: a wing has been put right. What the Clinic and the Dog Wing will call; Cat Holding and the boiler room are
	 *  watched from here. A wing stays clear for the adventure. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "The Front")
	void SetWingClear(ECatFrontWing Wing, const FString& Why);

	UFUNCTION(BlueprintPure, Category = "The Front")
	bool IsWingClear(ECatFrontWing Wing) const { return int32(Wing) < 4 ? DoneAt[int32(Wing)] >= 0.0 : bSeated; }

	UFUNCTION(BlueprintPure, Category = "The Front") bool IsPartHome() const { return bSeated; }
	UFUNCTION(BlueprintPure, Category = "The Front") bool IsOpen() const { return OpenAt >= 0.0; }

	/** How high this machine shows a shutter's lower edge (cm). */
	UFUNCTION(BlueprintPure, Category = "The Front") float GetShownLift(int32 Shutter) const { return Shutter >= 0 && Shutter < 4 ? Lift[Shutter] : 0.0f; }
	/** Where the collar stands in the gap, 0 (home) to 1 (across), and how far the shaft has turned (degrees). */
	UFUNCTION(BlueprintPure, Category = "The Front") float GetCollar() const { return Collar; }
	UFUNCTION(BlueprintPure, Category = "The Front") float GetShaftAngle() const { return Shaft; }

	/** The area whose Cleared state is the Cats wing. */
	UPROPERTY(EditAnywhere, Category = "The Front") FName CatsArea = TEXT("CatHolding");

	/** How far a freed shutter rises (cm). A cat needs 44. */
	UPROPERTY(EditAnywhere, Category = "The Front") float FreedLift = 20.0f;

	/** The ground a cat or the piece may stand on, in the world, seen from above. The rest of the ground is out of doors. */
	UPROPERTY(EditAnywhere, Category = "The Front") TArray<FBox> Grounds;
	/** The rooms on the piece's way home: left there, it waits for as long as it takes. */
	UPROPERTY(EditAnywhere, Category = "The Front") TArray<FBox> PartRooms;
	/** Left anywhere else with no cat near for this long, it goes back to its rack. */
	UPROPERTY(EditAnywhere, Category = "The Front") float PartForgottenAfter = 120.0f;

	/** Paint for the signs, one for each wing and the piece; Steel for the slats. */
	UPROPERTY(EditAnywhere, Category = "The Front") TArray<TObjectPtr<UMaterialInterface>> WingMaterials;
	UPROPERTY(EditAnywhere, Category = "The Front") TObjectPtr<UMaterialInterface> SteelMaterial;
	UPROPERTY(EditAnywhere, Category = "The Front") TObjectPtr<UMaterialInterface> BackMaterial;

	/** Debug only (cat.Front.*): one move of the state, whatever play has done. */
	void DebugSeat();

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	FVector Local(const FVector& World) const { return GetActorTransform().InverseTransformPosition(World); }
	static bool InBoxes(const TArray<FBox>& Boxes, const FVector& P, float Margin);

	void BuildSigns();
	void ServerSources();
	void ServerTreadle();
	void ServerStep(double SteppedAt);
	void ServerPart();
	void ServerSeat(const TCHAR* Why);
	void ServerOutside();
	void ShowPart();
	void ShowShutters(double Now, float DeltaTime);
	void ShowDrive(double Now, float DeltaTime);
	bool CanSee(int32 Shutter) const;
	void SetLift(int32 Shutter, float Height);

	UFUNCTION() void HandleWater();

	UPROPERTY(Replicated) double DoneAt[4];
	UPROPERTY(Replicated) FCatFrontPress Press;
	UPROPERTY(Replicated) bool   bSeated = false;
	UPROPERTY(Replicated) double OpenAt = -1.0;

	UPROPERTY(Transient) TObjectPtr<ACatLooseProp> Piece;
	FVector PieceHome = FVector::ZeroVector;

	// server
	struct FFoot { bool bOn = false; double OffAt = -100.0; };
	TMap<TWeakObjectPtr<ACatBase>, FFoot> Feet;
	struct FGround { FVector Spot = FVector::ZeroVector; FVector Older = FVector::ZeroVector; FRotator Facing = FRotator::ZeroRotator; double Since = -1.0; int32 Samples = 0; };
	TMap<TWeakObjectPtr<ACatBase>, FGround> LastGround;
	double PendingStep = -1.0, ReadyAt = -1.0, NextLook = 0.0, NextGround = 0.0, PartSeen = 0.0, PartOut = -1.0;

	// every machine
	double Born = -1.0, NextShow = 0.0, SeatShownAt = -100.0;
	bool   bShown[4] = { false, false, false, false };
	double ShownAt[4] = { -100.0, -100.0, -100.0, -100.0 };
	float  Lift[4] = { -1.0f, -1.0f, -1.0f, -1.0f };
	int8   Lamp[4] = { -1, -1, -1, -1 };
	bool   bSeatShown = false, bOpenShown = false;
	FTransform SeatFrom;
	float  Collar = 0.0f, Shaft = 0.0f, Sunk = 0.0f;

	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Curtain;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> BottomBar;
	UPROPERTY(Transient) TArray<TObjectPtr<UStaticMeshComponent>> Lens;
	UPROPERTY(Transient) TArray<TObjectPtr<USceneComponent>> Leaf;
	UPROPERTY(Transient) TArray<TObjectPtr<UBoxComponent>> Block;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> SignCubes;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> SignDiscs;
	UPROPERTY(Transient) TArray<TObjectPtr<UInstancedStaticMeshComponent>> SignBack;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Slats;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> TreadPlate;
	UPROPERTY(Transient) TObjectPtr<UStaticMeshComponent> PushRod;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> CollarAt;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> CollarLever;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Coupling;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Stub;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> Riser;
	UPROPERTY(Transient) TObjectPtr<USceneComponent> LineShaft;
};

/** A painted line on the floor from the front to a wing. Painted = still to do; once its wing is clear it is lit, and the
 *  light runs along it to the front. Each machine draws it from the front's state. */
UCLASS()
class CATVENTURES_API ACatFrontLine : public AActor
{
	GENERATED_BODY()

public:
	ACatFrontLine();
	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, Category = "Front Line") ECatFrontWing Wing = ECatFrontWing::Cats;
	/** From the front outwards, in the world, just above the floor. */
	UPROPERTY(EditAnywhere, Category = "Front Line") TArray<FVector> Points;
	UPROPERTY(EditAnywhere, Category = "Front Line") float Width = 14.0f;
	/** A dash and the space after it (cm); no space = an unbroken line. */
	UPROPERTY(EditAnywhere, Category = "Front Line") float Dash = 200.0f;
	UPROPERTY(EditAnywhere, Category = "Front Line") float Space = 0.0f;
	/** Signs and arrowheads, in the world: X right, Y up (an arrow points along Y), Z out of the surface; the scale is the size in metres. */
	UPROPERTY(EditAnywhere, Category = "Front Line") TArray<FTransform> Signs;
	UPROPERTY(EditAnywhere, Category = "Front Line") TArray<FTransform> Arrows;
	UPROPERTY(EditAnywhere, Category = "Front Line") TObjectPtr<UMaterialInterface> Paint;
	UPROPERTY(EditAnywhere, Category = "Front Line") TObjectPtr<UMaterialInterface> BackPaint;

	UFUNCTION(BlueprintPure, Category = "Front Line") bool IsLit() const { return bLit; }

protected:
	virtual void BeginPlay() override;
	virtual void OnConstruction(const FTransform& Transform) override;

private:
	void Build();
	float DistanceAt(const FVector& P) const;

	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Cubes;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Discs;
	UPROPERTY(Transient) TObjectPtr<UInstancedStaticMeshComponent> Back;
	TWeakObjectPtr<ACatFront> Front;
	bool bLit = false;
};
