// CatLockdownArea.h — the facility's lockdown states, first milestone (States M1, 2026-12-21).
//
// The direction (Sean, 2026-12-20; his rulings of 2026-12-21; Docs/pound-environment.md §13 → "The lockdown
// states"): the facility has three environmental states, and light — not HUD markers — tells players how far
// they have come. Operational: the working lights. Lockdown: the fluorescents off, red emergency light on,
// daylight still there. Cleared: the red goes out, daylight and ambient light remain. An area clears when all
// its puzzles are solved; Cat Holding's rule is that every participating cat is outside it at the same time,
// for about a second. Once cleared it stays cleared for the adventure, and the hatch out of it latches fully open.
//
// Two classes, placed by Tools/Pound/unreal/pound_lockstates.py (zone LockStates of Pound_Facility):
//   ACatLockdownArea — one per area. The SERVER decides the state (and, if the area has the rule, watches the
//                      cats) and replicates two values: the state and the server time it changed. Every machine
//                      then switches its own lights from them — lights are cosmetic, like the gate's lamps. A
//                      change that is a few seconds old when it arrives (a late joiner) is shown at once; a live
//                      one plays its transition.
//                      What belongs to an area is what STANDS INSIDE its room boxes: the house lamps (on only in
//                      Operational; a lamp tagged LockdownAmbient — the warm pool — is out in Lockdown and back
//                      on once Cleared), the ceiling fittings' lamp faces (MI_Pound_Lamp → an unlit material), the
//                      area lights below, and the exposure volumes (locked exposure, blended to the state's value).
//   ACatAreaLight    — a temporary emergency fitting (a red spot light with a stand-in fitting and lens) or a
//                      standby light (dim, warm, no shadow) for a room no daylight reaches. Not replicated:
//                      each machine's area lights its own. Dark in the editor, so the map looks as built there.
//
// Debug (console, run on the host; in the editor any play window works): cat.Lockdown.Status,
// cat.Lockdown.Clear [Area], cat.Lockdown.Reset [Area], cat.Lockdown.Set <Area> <Operational|Lockdown|Cleared>,
// cat.Lockdown.Show [Seconds]. M1's "Operational" is the lighting as committed (the white working light is M2).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CatLockdownArea.generated.h"

class ACatBase;
class ACatSashGate;
class APostProcessVolume;
class ULightComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USceneComponent;
class USpotLightComponent;
class UStaticMeshComponent;

/** An area's environmental state. */
UENUM(BlueprintType)
enum class ECatLockdownState : uint8
{
	Operational,   // the working lights (M1: the lighting as committed)
	Lockdown,      // fluorescents off, red emergency light, daylight
	Cleared        // the red out; daylight, the ambient light and any standby light
};

/** What an area light is for. */
UENUM(BlueprintType)
enum class ECatAreaLightRole : uint8
{
	Emergency,     // lit in Lockdown
	Standby        // lit once Cleared, where daylight does not reach
};

// ══════════════════════════════════════════════════════════════════════════
// An area light
// ══════════════════════════════════════════════════════════════════════════

/** Actor origin = the light's position; the actor turns only in yaw, the light's own pitch is its aim. */
UCLASS()
class CATVENTURES_API ACatAreaLight : public AActor
{
	GENERATED_BODY()

public:
	ACatAreaLight();

	virtual void Tick(float DeltaTime) override;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light")
	ECatAreaLightRole LightRole = ECatAreaLightRole::Emergency;

	/** The fitting's material slot that glows with the light. Below zero = no lens. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light")
	int32 LensMaterialIndex = 1;

	/** The lens's "Glow" lit and dark, and its "Tint". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light", meta = (ClampMin = "0.0"))
	float LensLitGlow = 20.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light", meta = (ClampMin = "0.0"))
	float LensDarkGlow = 0.05f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light")
	FLinearColor LensTint = FLinearColor(1.0f, 0.035f, 0.02f);

	/** Seconds the lens takes to come on or go out. The light itself switches at once (by visibility, not by
	 *  dimming, so a dark light costs nothing). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light", meta = (ClampMin = "0.01"))
	float LensFadeTime = 0.25f;

	void SetLit(bool bOn, bool bInstant);

	UFUNCTION(BlueprintPure, Category = "Area Light")
	bool IsLit() const { return bLit; }

	USpotLightComponent* GetLight() const { return Light; }

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Area Light")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Area Light")
	TObjectPtr<USpotLightComponent> Light;

	/** The fitting you see (M1: a stand-in). No collision. Empty = a light with no fitting. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Area Light")
	TObjectPtr<UStaticMeshComponent> Fitting;

private:
	void ApplyLens();

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Lens;

	bool  bLit      = false;
	float LensLevel = 0.0f;   // 0 dark .. 1 lit
};

// ══════════════════════════════════════════════════════════════════════════
// An area
// ══════════════════════════════════════════════════════════════════════════

UCLASS()
class CATVENTURES_API ACatLockdownArea : public AActor
{
	GENERATED_BODY()

public:
	ACatLockdownArea();

	virtual void Tick(float DeltaTime) override;
	virtual void GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const override;

	/** What the debug commands and the log call it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	FName AreaName;

	/** The area's rooms, in WORLD space: floor to roof, walls to their centre lines; the open doorway out of it
	 *  reaches to the far side of its gate's leaf. A cat is inside while its capsule touches one of them; what
	 *  stands inside one belongs to the area. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	TArray<FBox> Rooms;

	/** The state the adventure starts in (until the opening exists: Lockdown). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	ECatLockdownState StartState = ECatLockdownState::Lockdown;

	/** The completion rule: the area clears when every cat in the game is outside it at the same time, for
	 *  ClearAfterSeconds — once a cat has been inside it since the lockdown began. Off = it never clears by
	 *  itself (an area without a puzzle yet). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	bool bClearsWhenEveryCatIsOut = false;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown", meta = (ClampMin = "0.0"))
	float ClearAfterSeconds = 1.0f;

	/** Server: how often the cats are looked at (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown", meta = (ClampMin = "0.02"))
	float CheckInterval = 0.1f;

	/** The gate that latches fully open when the area clears. Empty = the gate with a scale whose leaf stands in
	 *  one of the rooms (looked for when play begins). */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Lockdown")
	TObjectPtr<ACatSashGate> LatchGate;

	/** Locked exposure (EV100) in Lockdown and in Cleared; Operational keeps what the map was built with. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	float LockdownExposure = 0.9f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	float ClearedExposure = 0.45f;

	/** How long the exposure takes to move to a new state's value (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look", meta = (ClampMin = "0.0"))
	float ExposureBlendSeconds = 3.0f;

	/** A ceiling fitting's lamp face while its lamp is on, and what replaces it while it is off. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	TObjectPtr<UMaterialInterface> LampOnMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	TObjectPtr<UMaterialInterface> LampOffMaterial;

	/** A house lamp with this tag is ambient light, not working light: out in Lockdown (Sean's preferred reference
	 *  has it off) and back on in Cleared and Operational. The warm pool over the trolley bay. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	FName AmbientTag = TEXT("LockdownAmbient");

	/** Server: change the state. Clearing latches LatchGate; leaving Cleared releases it. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Lockdown")
	void SetLockdownState(ECatLockdownState NewState, const FString& Why);

	UFUNCTION(BlueprintPure, Category = "Lockdown")
	ECatLockdownState GetLockdownState() const { return State; }

	/** Whether a cat's capsule touches one of the rooms. */
	UFUNCTION(BlueprintPure, Category = "Lockdown")
	bool IsCatInside(const ACatBase* Cat) const;

	/** Whether a point lies in one of the rooms. */
	UFUNCTION(BlueprintPure, Category = "Lockdown")
	bool ContainsPoint(const FVector& Point) const;

	/** The exposure this machine shows the area at right now. */
	UFUNCTION(BlueprintPure, Category = "Lockdown")
	float GetShownExposure() const { return ShownExposure; }

	/** One line for the log and the tests: the state, its age, the cats, the lights. */
	UFUNCTION(BlueprintPure, Category = "Lockdown")
	FString Describe() const;

	/** Every area in a world, or only the one with this name. */
	static TArray<ACatLockdownArea*> FindAreas(UWorld* World, FName OnlyArea = NAME_None);

	/** Debug: draw the rooms on this machine for a while. */
	void DrawRooms(float Seconds) const;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnRep_State();

	UPROPERTY(ReplicatedUsing = OnRep_State, VisibleInstanceOnly, BlueprintReadOnly, Category = "Lockdown")
	ECatLockdownState State = ECatLockdownState::Lockdown;

	/** When State last changed, in the game state's server time. */
	UPROPERTY(Replicated, VisibleInstanceOnly, BlueprintReadOnly, Category = "Lockdown")
	float StateTime = -1000.0f;

private:
	struct FWorkLight
	{
		TWeakObjectPtr<ULightComponent> Light;
		bool bWasVisible = true;
		bool bAmbient    = false;
	};
	struct FLampFace
	{
		TWeakObjectPtr<UStaticMeshComponent> Mesh;
		int32 Index = 0;
	};
	struct FExposure
	{
		TWeakObjectPtr<APostProcessVolume> Volume;
		float Built = 0.9f;
	};

	double ServerNow() const;
	void   CollectMembers();
	void   ApplyState(bool bInstant, float Age);
	void   ApplyExposure(float Value);
	void   ServerWatchCats(float DeltaTime);
	void   FindLatchGate();
	float  ExposureFor(ECatLockdownState For) const;

	// every machine
	TArray<FBox>       Boxes;              // Rooms, made valid
	TArray<FWorkLight> WorkLights;
	TArray<FLampFace>  LampFaces;
	TArray<FExposure>  Exposures;
	TArray<TWeakObjectPtr<ACatAreaLight>> Emergency;
	TArray<TWeakObjectPtr<ACatAreaLight>> Standby;
	bool  bCollected     = false;
	bool  bApplied       = false;
	ECatLockdownState AppliedState = ECatLockdownState::Lockdown;
	float ShownExposure  = 0.9f;
	float ExposureFrom   = 0.9f;
	float ExposureTo     = 0.9f;
	float ExposureAge    = 0.0f;
	bool  bExposureMoving = false;

	// server
	bool  bArmed     = false;   // a cat has been inside since the lockdown began
	float CheckClock = 0.0f;
	float OutFor     = -1.0f;   // how long every cat has been out; below zero = not everyone is
	int32 LastCounted = -1;
	TMap<TWeakObjectPtr<ACatBase>, bool> WasInside;
};
