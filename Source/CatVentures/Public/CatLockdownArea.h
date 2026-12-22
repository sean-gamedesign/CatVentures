// CatLockdownArea.h — the facility's lockdown states, first milestone (States M1, 2026-12-21).
//
// The direction (Sean, 2026-12-20; his rulings of 2026-12-21; Docs/pound-environment.md §13 → "The lockdown
// states"): the facility has three environmental states, and light — not HUD markers — tells players how far
// they have come. Operational: the working lights. Lockdown: the fluorescents off, red emergency light on,
// daylight still there. Cleared: the red goes out, daylight and ambient light remain. An area clears when all
// its puzzles are solved. Cat Holding clears the moment the catch takes its goods hatch, held up by enough weight on the
// scale (Sean, later on 2026-12-21: the players should be inside the room to see it change, and at the catch the gate is
// still too low for anyone to have left; the first
// build's rule, every cat outside at once, is retired). Once cleared it stays cleared for the adventure.
//
// Two classes, placed by Tools/Pound/unreal/pound_lockstates.py (zone LockStates of Pound_Facility):
//   ACatLockdownArea — one per area. The SERVER decides the state (and, if the area has a gate, watches for
//                      the catch to take it) and replicates two values: the state and the server time it changed. Every machine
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
class ACatGateIndicator;
class ACatKennelDoor;
class ACatSashGate;
class APostProcessVolume;
class ULightComponent;
class UAudioComponent;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class USceneComponent;
class USoundBase;
class USpotLightComponent;
class UStaticMeshComponent;

/** An area's environmental state. */
UENUM(BlueprintType)
enum class ECatLockdownState : uint8
{
	Operational,   // the working lights (M1: the lighting as committed)
	Lockdown,      // fluorescents off, red emergency light, daylight
	Cleared,       // the red out; daylight, the ambient light and any standby light
	PowerFailure   // the opening only: every powered lamp dead, daylight alone, until the emergency supply takes over
};

/** What an area light is for. */
UENUM(BlueprintType)
enum class ECatAreaLightRole : uint8
{
	Emergency,     // lit in Lockdown
	Standby        // lit in Lockdown and once Cleared, where daylight does not reach: the maintained fitting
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

	// ── The rotating beacon (2026-12-21). Without a reflector mesh and a sweep material this is a plain fitting. ──
	//
	// The lamp stands still and keeps the one shadow it has drawn. What turns is a light function - a picture the lamp
	// shines through - and the reflector you see in the dome, by the same angle. A turning shadow-casting lamp would
	// have every shadow it throws drawn again each frame, thirteen times over.

	/** A light-function material with the parameters Angle, Pitch, Steady and Peak. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon")
	TObjectPtr<UMaterialInterface> SweepMaterial;

	/** Turns a second, and where it is when it starts: none of them turn together. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon")
	float TurnsPerSecond = 0.38f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon")
	float StartAngle = 0.0f;

	/** The light that is always there, and how much the passing beam adds, as parts of the lamp's intensity. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon", meta = (ClampMin = "0.0"))
	float Steady = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon", meta = (ClampMin = "0.0"))
	float Peak = 1.7f;

	/** Seconds to come up to speed, and to coast to a stop when the power goes. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon", meta = (ClampMin = "0.05"))
	float SpinUpTime = 1.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Beacon", meta = (ClampMin = "0.05"))
	float SpinDownTime = 3.5f;

	/** Sound slots, empty until the sound pass: the relay that brings it on, the motor's loop, the motor running down. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Sound")
	TObjectPtr<USoundBase> RelaySound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Sound")
	TObjectPtr<USoundBase> MotorLoopSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Area Light|Sound")
	TObjectPtr<USoundBase> SpinDownSound;

	/** DelaySeconds: it comes on this much later (the emergency lamps wake one after another). */
	void SetLit(bool bOn, bool bInstant, float DelaySeconds = 0.0f);

	/** Turns a second at this moment. */
	UFUNCTION(BlueprintPure, Category = "Area Light")
	float GetSpin() const { return Spin * TurnsPerSecond; }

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

	/** The beacon's red dome (translucent; parameters Tint, Level, Beam) and the reflector turning in it. No shadows. */
	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Area Light")
	TObjectPtr<UStaticMeshComponent> Dome;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Area Light")
	TObjectPtr<UStaticMeshComponent> Reflector;

private:
	void ApplyLevel();
	void ApplySweep();
	bool IsBeacon() const { return Sweep != nullptr; }

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Lens;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Sweep;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> DomeGlass;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> MotorLoop;

	bool  bLit        = false;
	float DelayLeft   = 0.0f;
	float Level       = 0.0f;   // 0 dark .. 1 lit
	float BuiltCandela = 0.0f;
	float Spin        = 0.0f;   // 0 still .. 1 at speed
	float Angle       = 0.0f;   // degrees, about the actor's up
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

	/** The area's rooms, in WORLD space: floor to roof, walls to their centre lines. What stands
	 *  inside one belongs to the area. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	TArray<FBox> Rooms;

	/** The state the adventure starts in (until the opening exists: Lockdown). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown")
	ECatLockdownState StartState = ECatLockdownState::Lockdown;

	/** The gate out of the area. The area clears when the catch takes this gate. Empty = the area never clears
	 *  by itself (no puzzle yet). Clearing the area by the debug command catches the gate too. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Lockdown")
	TObjectPtr<ACatSashGate> ExitGate;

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

	/** The working light, colder and harder than the lamps were built (2026-12-21): their colour temperature (zero = as
	 *  built), how much light each gives straight below it on the floor (lux; the lamp's strength follows from its height,
	 *  so a 9 m hall and a 4 m room are lit alike; zero = as built), the lamp face's material (none = LampOnMaterial) and the exposure
	 *  (below zero = as built). The ambient lamp keeps its own. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	float WorkingKelvin = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look", meta = (ClampMin = "0.0"))
	float WorkingLux = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	TObjectPtr<UMaterialInterface> LampWorkingMaterial;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	float WorkingExposure = -1.0f;

	/** Exposure once the power has failed: a little more open than the working light's, as eyes get used to it. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	float PowerFailureExposure = 0.9f;

	/** Seconds the ambient lamp takes to come back when the area clears. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look", meta = (ClampMin = "0.0"))
	float AmbientFadeSeconds = 2.5f;

	/** The emergency lamps wake one after another, this far apart (s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look", meta = (ClampMin = "0.0"))
	float WakeStagger = 0.16f;

	// ── Sound (slots, empty until the sound pass; Docs/pound-environment.md section 13) ──

	/** The siren calls without a break for this long, then only reminds: one short call every so often. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound", meta = (ClampMin = "0.0"))
	float AlarmUrgentSeconds = 15.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound", meta = (ClampMin = "1.0"))
	float AlarmReminderEvery = 22.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> VentilationLoop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> FluorescentLoop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> PowerCutSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> EmergencyPowerSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> AlarmLoop;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> AlarmReminderSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> AlarmWindDownSound;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Sound")
	TObjectPtr<USoundBase> ClearedSound;

	/** A house lamp with this tag is ambient light, not working light: out in Lockdown (Sean's preferred reference
	 *  has it off) and back on in Cleared and Operational. The warm pool over the trolley bay. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Lockdown|Look")
	FName AmbientTag = TEXT("LockdownAmbient");

	/** Server: change the state. Clearing catches ExitGate (if it is not caught already); any other state releases it. */
	UFUNCTION(BlueprintCallable, BlueprintAuthorityOnly, Category = "Lockdown")
	void SetLockdownState(ECatLockdownState NewState, const FString& Why);

	UFUNCTION(BlueprintPure, Category = "Lockdown")
	ECatLockdownState GetLockdownState() const { return State; }

	/** Whether a cat's capsule touches one of the rooms. For the status line and the tests; no rule reads it. */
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
		bool  bWasVisible = true;
		bool  bAmbient    = false;
		float Height      = 400.0f;  // above its room's floor
		float Built       = 0.0f;    // its intensity as built
		float BuiltKelvin = 6500.0f;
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
	void   ApplyAmbient();
	double FloorBelow(const FVector& Point) const;
	void   ApplySound(ECatLockdownState Was, bool bInstant);
	void   TickAlarm();
	float  ExposureFor(ECatLockdownState For) const;

	// every machine
	TArray<FBox>       Boxes;              // Rooms, made valid
	TArray<FWorkLight> WorkLights;
	TArray<FLampFace>  LampFaces;
	TArray<FExposure>  Exposures;
	TArray<TWeakObjectPtr<ACatAreaLight>> Emergency;
	TArray<TWeakObjectPtr<ACatAreaLight>> Standby;
	TArray<TWeakObjectPtr<ACatGateIndicator>> Indicators;    // they and the kennel strikes go dark with the power
	TArray<TWeakObjectPtr<ACatKennelDoor>>    Strikes;
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> VentilationPlaying;
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> FluorescentPlaying;
	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> AlarmPlaying;
	bool  bAlarmCalling  = false;
	float NextReminder   = 0.0f;           // age in Lockdown of the next reminder
	float AmbientLevel   = 1.0f;           // the ambient lamp, 0 .. 1 of its own strength
	bool  bAmbientMoving = false;
	bool  bCollected     = false;
	bool  bApplied       = false;
	ECatLockdownState AppliedState = ECatLockdownState::Lockdown;
	float ShownExposure  = 0.9f;
	float ExposureFrom   = 0.9f;
	float ExposureTo     = 0.9f;
	float ExposureAge    = 0.0f;
	bool  bExposureMoving = false;
};

/** Shared by the debug commands of the lockdown, the kennels and the opening. */
namespace CatLockdownDebug
{
	void    Say(const FString& Msg);
	UWorld* HostWorld(UWorld* Given);
}
