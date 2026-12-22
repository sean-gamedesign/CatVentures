// CatLockdownArea.cpp — see the header for the model.

#include "CatLockdownArea.h"
#include "CatBase.h"
#include "CatKennelRelease.h"
#include "CatScaleGate.h"
#include "CatSoundHook.h"
#include "CatVenturesLog.h"
#include "Components/CapsuleComponent.h"
#include "Components/LightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/Engine.h"
#include "Engine/Light.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerState.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "Net/UnrealNetwork.h"

namespace
{
	const TCHAR* AreaRole(const AActor* Actor)
	{
		return Actor->HasAuthority() ? TEXT("SRV") : TEXT("CLI");
	}

	const TCHAR* StateName(ECatLockdownState S)
	{
		switch (S)
		{
		case ECatLockdownState::Operational: return TEXT("Operational");
		case ECatLockdownState::Lockdown:    return TEXT("Lockdown");
		case ECatLockdownState::Cleared:     return TEXT("Cleared");
		case ECatLockdownState::PowerFailure: return TEXT("PowerFailure");
		}
		return TEXT("?");
	}

	// A change older than this when a machine first hears of it is shown at once (a late joiner), not played.
	constexpr float LateChangeSeconds = 2.0f;
}

// ══════════════════════════════════════════════════════════════════════════
// ACatAreaLight
// ══════════════════════════════════════════════════════════════════════════

ACatAreaLight::ACatAreaLight()
{
	PrimaryActorTick.bCanEverTick          = true;
	PrimaryActorTick.bStartWithTickEnabled = false;   // only while the lens fades
	// Not replicated: every machine's area lights its own.

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	SetRootComponent(Root);

	// The study's emergency fitting (2026-12-20): a spot light needs one shadow view where a rect lamp needs six,
	// and a small reach keeps it cheap. The generator sets each one's own numbers.
	Light = CreateDefaultSubobject<USpotLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetMobility(EComponentMobility::Movable);
	Light->SetIntensityUnits(ELightUnits::Candelas);
	Light->SetIntensity(160.0f);
	Light->SetAttenuationRadius(900.0f);
	Light->SetInnerConeAngle(15.0f);
	Light->SetOuterConeAngle(62.0f);
	Light->SetSourceRadius(6.0f);
	Light->SetLightColor(FLinearColor(1.0f, 0.02f, 0.012f));
	Light->SetVisibility(false);   // dark until an area lights it: in the editor the map looks as built

	Fitting = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Fitting"));
	Fitting->SetupAttachment(Root);
	Fitting->SetMobility(EComponentMobility::Static);
	Fitting->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Fitting->SetCanEverAffectNavigation(false);

	// Inside the lamp's own light: they must not throw shadows, or the lamp would redraw its shadows as they turn.
	Dome = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Dome"));
	Dome->SetupAttachment(Root);
	Dome->SetMobility(EComponentMobility::Static);
	Reflector = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Reflector"));
	Reflector->SetupAttachment(Root);
	Reflector->SetMobility(EComponentMobility::Movable);
	for (UStaticMeshComponent* C : { Dome.Get(), Reflector.Get() })
	{
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		C->SetAffectDynamicIndirectLighting(false);
	}
}

void ACatAreaLight::BeginPlay()
{
	Super::BeginPlay();
	if (Fitting->GetStaticMesh() && LensMaterialIndex >= 0 && LensMaterialIndex < Fitting->GetNumMaterials())
	{
		Lens = Fitting->CreateDynamicMaterialInstance(LensMaterialIndex);
		if (Lens)
		{
			Lens->SetVectorParameterValue(TEXT("Tint"), LensTint);
		}
	}
	BuiltCandela = Light->Intensity;
	Angle        = StartAngle;
	if (SweepMaterial)
	{
		Sweep = UMaterialInstanceDynamic::Create(SweepMaterial, this);
		Sweep->SetScalarParameterValue(TEXT("Pitch"),  FMath::DegreesToRadians(Light->GetRelativeRotation().Pitch));
		Sweep->SetScalarParameterValue(TEXT("TanCone"), FMath::Tan(FMath::DegreesToRadians(FMath::Min(Light->OuterConeAngle, 80.0f))));
		Sweep->SetScalarParameterValue(TEXT("Steady"), Steady);
		Sweep->SetScalarParameterValue(TEXT("Peak"),   Peak);
		Light->SetLightFunctionMaterial(Sweep);
	}
	if (Dome->GetStaticMesh())
	{
		DomeGlass = Dome->CreateDynamicMaterialInstance(0);
	}
	Level = Spin = bLit ? 1.0f : 0.0f;
	ApplyLevel();
	ApplySweep();
}

void ACatAreaLight::ApplyLevel()
{
	const bool bOn = Level > 0.002f;
	if (Light->IsVisible() != bOn) Light->SetVisibility(bOn);      // a dark lamp costs nothing
	if (bOn) Light->SetIntensity(BuiltCandela * Level * Level);
	if (Lens)      Lens->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(LensDarkGlow, LensLitGlow, Level));
	if (DomeGlass) DomeGlass->SetScalarParameterValue(TEXT("Level"), Level);
}

void ACatAreaLight::ApplySweep()
{
	if (Sweep) Sweep->SetScalarParameterValue(TEXT("Angle"), FMath::DegreesToRadians(Angle));
	Reflector->SetRelativeRotation(FRotator(0.0f, Angle, 0.0f));
	if (DomeGlass)
	{
		const FVector Beam = FRotator(0.0f, GetActorRotation().Yaw + Angle, 0.0f).Vector();
		DomeGlass->SetVectorParameterValue(TEXT("Beam"), FLinearColor(Beam.X, Beam.Y, 0.0f, 0.0f));
	}
}

void ACatAreaLight::SetLit(bool bOn, bool bInstant, float DelaySeconds)
{
	const bool bWas = bLit;
	bLit      = bOn;
	DelayLeft = bInstant ? 0.0f : DelaySeconds;
	if (bInstant)
	{
		Level = Spin = bOn ? 1.0f : 0.0f;
		ApplyLevel();
	}
	if (bWas != bOn && IsBeacon())
	{
		if (!bOn && !bInstant) CatSound::Play(this, SpinDownSound, GetActorLocation(), TEXT("BeaconSpinDown"));
		if (!bOn || bInstant)  CatSound::Loop(this, Root, MotorLoopSound, MotorLoop, bOn, TEXT("BeaconMotor"));
	}
	SetActorTickEnabled(true);
}

void ACatAreaLight::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (DelayLeft > 0.0f)
	{
		DelayLeft -= DeltaTime;
		if (DelayLeft > 0.0f) return;
		CatSound::Play(this, RelaySound, GetActorLocation(), TEXT("EmergencyLampRelay"), 0.6f);
		if (IsBeacon()) CatSound::Loop(this, Root, MotorLoopSound, MotorLoop, bLit, TEXT("BeaconMotor"));
	}
	const float Target = bLit ? 1.0f : 0.0f;
	if (Level != Target)
	{
		Level = FMath::FInterpConstantTo(Level, Target, DeltaTime, 1.0f / FMath::Max(LensFadeTime, 0.01f));
		ApplyLevel();
	}
	if (IsBeacon())
	{
		// Up to speed under power; without it the reflector coasts, slowing as it goes.
		Spin = bLit ? FMath::Min(1.0f, Spin + DeltaTime / SpinUpTime) : FMath::Max(0.0f, Spin - DeltaTime / SpinDownTime * (0.35f + Spin));
		Angle = FMath::Fmod(Angle + 360.0f * TurnsPerSecond * Spin * DeltaTime, 360.0f);
		ApplySweep();
	}
	if (Level == Target && (!IsBeacon() || (!bLit && Spin <= 0.0f)))
	{
		SetActorTickEnabled(false);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ACatLockdownArea
// ══════════════════════════════════════════════════════════════════════════

ACatLockdownArea::ACatLockdownArea()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;   // a joiner must have every area's state from the start ...
	NetPriority     = 3.0f;   // ... and among the first actors it receives (as a pawn or a controller)
	SetNetUpdateFrequency(2.0f);   // it changes once; a change forces an update

	USceneComponent* SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SceneRoot->SetMobility(EComponentMobility::Static);
	SetRootComponent(SceneRoot);
}

void ACatLockdownArea::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatLockdownArea, State);
	DOREPLIFETIME(ACatLockdownArea, StateTime);
}

double ACatLockdownArea::ServerNow() const
{
	const UWorld* World = GetWorld();
	if (!World) return 0.0;
	if (const AGameStateBase* GS = World->GetGameState())
	{
		return GS->GetServerWorldTimeSeconds();
	}
	return World->GetTimeSeconds();
}

bool ACatLockdownArea::ContainsPoint(const FVector& Point) const
{
	const TArray<FBox>& Use = bCollected ? Boxes : Rooms;
	for (const FBox& B : Use)
	{
		if (FBox(B.Min, B.Max).IsInsideOrOn(Point)) return true;
	}
	return false;
}

bool ACatLockdownArea::IsCatInside(const ACatBase* Cat) const
{
	if (!IsValid(Cat)) return false;
	const UCapsuleComponent* Cap = Cat->GetCapsuleComponent();
	const float R  = Cap ? Cap->GetScaledCapsuleRadius() : 25.0f;
	const float HH = Cap ? Cap->GetScaledCapsuleHalfHeight() : 25.0f;
	const FVector L = Cat->GetActorLocation();
	// One centimetre less than the capsule, so a cat pressed against the far side of a wall is out.
	const FBox Body = FBox(L - FVector(R, R, HH), L + FVector(R, R, HH)).ExpandBy(-1.0f);
	const TArray<FBox>& Use = bCollected ? Boxes : Rooms;
	for (const FBox& B : Use)
	{
		if (FBox(B.Min, B.Max).Intersect(Body)) return true;
	}
	return false;
}

double ACatLockdownArea::FloorBelow(const FVector& Point) const
{
	// Whatever the lamp shines on first: the plant gallery's lamps hang over its own floor, not over the aisle's.
	FHitResult Hit;
	FCollisionObjectQueryParams Still(ECC_WorldStatic);
	if (GetWorld()->LineTraceSingleByObjectType(Hit, Point - FVector(0.0, 0.0, 30.0), Point - FVector(0.0, 0.0, 1500.0), Still)) return Hit.ImpactPoint.Z;
	return Point.Z - 400.0;
}

TArray<ACatLockdownArea*> ACatLockdownArea::FindAreas(UWorld* World, FName OnlyArea)
{
	TArray<ACatLockdownArea*> Out;
	if (!World) return Out;
	for (TActorIterator<ACatLockdownArea> It(World); It; ++It)
	{
		if (OnlyArea.IsNone() || It->AreaName == OnlyArea) Out.Add(*It);
	}
	return Out;
}

void ACatLockdownArea::CollectMembers()
{
	Boxes.Reset();
	for (const FBox& B : Rooms)
	{
		Boxes.Add(FBox(B.Min, B.Max));   // a box made by a script may not say it is valid
	}
	WorkLights.Reset();
	LampFaces.Reset();
	Exposures.Reset();
	Emergency.Reset();
	Standby.Reset();
	Indicators.Reset();
	Strikes.Reset();

	UWorld* World = GetWorld();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || A == this || !ContainsPoint(A->GetActorLocation())) continue;

		if (ACatAreaLight* AL = Cast<ACatAreaLight>(A))
		{
			(AL->LightRole == ECatAreaLightRole::Emergency ? Emergency : Standby).Add(AL);
		}
		else if (ACatGateIndicator* I = Cast<ACatGateIndicator>(A))
		{
			Indicators.Add(I);
		}
		else if (ACatKennelDoor* D = Cast<ACatKennelDoor>(A))
		{
			Strikes.Add(D);
		}
		else if (ALight* L = Cast<ALight>(A))
		{
			if (ULightComponent* LC = L->GetLightComponent())
			{
				FWorkLight& W = WorkLights.AddDefaulted_GetRef();
				W.Light       = LC;
				W.bWasVisible = LC->IsVisible();
				W.bAmbient    = !AmbientTag.IsNone() && A->ActorHasTag(AmbientTag);
				W.Height      = LC->GetComponentLocation().Z - FloorBelow(LC->GetComponentLocation());
				W.Built       = LC->Intensity;
				W.BuiltKelvin = LC->Temperature;
			}
		}
		else if (APostProcessVolume* V = Cast<APostProcessVolume>(A))
		{
			if (!V->bUnbound && V->Settings.bOverride_AutoExposureMinBrightness)
			{
				FExposure& E = Exposures.AddDefaulted_GetRef();
				E.Volume = V;
				E.Built  = V->Settings.AutoExposureMinBrightness;
			}
		}
		else if (AStaticMeshActor* SM = Cast<AStaticMeshActor>(A))
		{
			UStaticMeshComponent* C = SM->GetStaticMeshComponent();
			if (C && LampOnMaterial)
			{
				for (int32 i = 0; i < C->GetNumMaterials(); ++i)
				{
					if (C->GetMaterial(i) == LampOnMaterial)
					{
						LampFaces.Add({ C, i });
					}
				}
			}
		}
	}
	// The lamps wake in order from the north-west, not in the order the level happens to list them.
	Emergency.Sort([](const TWeakObjectPtr<ACatAreaLight>& A, const TWeakObjectPtr<ACatAreaLight>& B)
	{
		const FVector P = A->GetActorLocation(), Q = B->GetActorLocation();
		return P.X + 0.6f * P.Y < Q.X + 0.6f * Q.Y;
	});
	bCollected = true;
	ShownExposure = Exposures.Num() ? Exposures[0].Built : LockdownExposure;

	int32 Ambient = 0;
	for (const FWorkLight& W : WorkLights) Ambient += W.bAmbient ? 1 : 0;
	UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] %s '%s': %d room box(es) | %d house lamp(s), %d kept as ambient | %d emergency, %d standby | %d lamp face(s) | %d exposure volume(s)%s"),
		AreaRole(this), *AreaName.ToString(), Boxes.Num(), WorkLights.Num(), Ambient, Emergency.Num(), Standby.Num(),
		LampFaces.Num(), Exposures.Num(), LampOnMaterial ? TEXT("") : TEXT(" (no lamp material: fittings left as they are)"));
}

float ACatLockdownArea::ExposureFor(ECatLockdownState For) const
{
	switch (For)
	{
	case ECatLockdownState::Operational: return WorkingExposure >= 0.0f ? WorkingExposure : Exposures.Num() ? Exposures[0].Built : LockdownExposure;
	case ECatLockdownState::PowerFailure: return PowerFailureExposure;
	case ECatLockdownState::Lockdown:    return LockdownExposure;
	case ECatLockdownState::Cleared:     return ClearedExposure;
	}
	return LockdownExposure;
}

void ACatLockdownArea::ApplyExposure(float Value)
{
	ShownExposure = Value;
	for (const FExposure& E : Exposures)
	{
		if (APostProcessVolume* V = E.Volume.Get())
		{
			// Operational puts each volume back to its own value; the others share one.
			const float Use = (State == ECatLockdownState::Operational && WorkingExposure < 0.0f && !bExposureMoving) ? E.Built : Value;
			V->Settings.AutoExposureMinBrightness = Use;
			V->Settings.AutoExposureMaxBrightness = Use;
		}
	}
}

void ACatLockdownArea::ApplyState(bool bInstant, float Age)
{
	if (!bCollected || GetNetMode() == NM_DedicatedServer) return;

	// House lamps are on only in Operational. An ambient lamp (the warm pool) is out in Lockdown too — Sean's
	// preferred Lockdown reference (l2, 2026-12-20) has it off, and his ruling keeps it for Cleared — and back on
	// once the area clears.
	const ECatLockdownState Was = AppliedState;
	const bool bWork      = State == ECatLockdownState::Operational;
	const bool bPowered   = State != ECatLockdownState::PowerFailure;
	const bool bAmbientOn = bWork || State == ECatLockdownState::Cleared;
	for (const FWorkLight& W : WorkLights)
	{
		ULightComponent* LC = W.Light.Get();
		if (!LC || W.bAmbient) continue;
		LC->SetVisibility(W.bWasVisible && bWork);
		if (bWork)
		{
			LC->SetIntensity(WorkingLux > 0.0f ? WorkingLux * FMath::Square(W.Height * 0.01f) : W.Built);
			if (WorkingKelvin > 0.0f) LC->SetTemperature(WorkingKelvin);
		}
	}
	// The ambient lamp comes back gently when the area clears; everywhere else it is a switch.
	bAmbientMoving = bAmbientOn && !bInstant && State == ECatLockdownState::Cleared && AmbientLevel < 1.0f && AmbientFadeSeconds > 0.0f;
	if (!bAmbientMoving) AmbientLevel = bAmbientOn ? 1.0f : 0.0f;
	ApplyAmbient();
	if (LampOffMaterial || bWork)
	{
		UMaterialInterface* Working = LampWorkingMaterial ? LampWorkingMaterial.Get() : LampOnMaterial.Get();
		for (const FLampFace& F : LampFaces)
		{
			if (UStaticMeshComponent* C = F.Mesh.Get())
			{
				C->SetMaterial(F.Index, bWork ? Working : LampOffMaterial.Get());
			}
		}
	}
	for (int32 i = 0; i < Emergency.Num(); ++i)
	{
		if (Emergency[i].IsValid()) Emergency[i]->SetLit(State == ECatLockdownState::Lockdown, bInstant, State == ECatLockdownState::Lockdown ? 0.1f + WakeStagger * i : 0.0f);
	}
	for (const TWeakObjectPtr<ACatAreaLight>& L : Standby)
	{
		if (L.IsValid()) L->SetLit(State == ECatLockdownState::Cleared || State == ECatLockdownState::Lockdown, bInstant, 0.05f);
	}
	for (const TWeakObjectPtr<ACatGateIndicator>& I : Indicators) if (I.IsValid()) I->SetPowered(bPowered);
	for (const TWeakObjectPtr<ACatKennelDoor>& D : Strikes)       if (D.IsValid()) D->SetPowered(bPowered);
	ApplySound(bApplied ? Was : ECatLockdownState::Lockdown, bInstant || !bApplied);

	const float Target = ExposureFor(State);
	if (bInstant || ExposureBlendSeconds <= 0.0f || Age >= ExposureBlendSeconds)
	{
		bExposureMoving = false;
		ApplyExposure(Target);
	}
	else
	{
		ExposureFrom    = ShownExposure;
		ExposureTo      = Target;
		ExposureAge     = FMath::Max(0.0f, Age);
		bExposureMoving = !FMath::IsNearlyEqual(ExposureFrom, ExposureTo, 0.001f);
		if (!bExposureMoving) ApplyExposure(Target);
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] %s '%s' shows %s%s (exposure %.2f -> %.2f)"),
		AreaRole(this), *AreaName.ToString(), StateName(State),
		bInstant ? TEXT(" at once") : *FString::Printf(TEXT(", changed %.1f s ago"), Age), ShownExposure, Target);
	bApplied     = true;
	AppliedState = State;
}

void ACatLockdownArea::ApplyAmbient()
{
	for (const FWorkLight& W : WorkLights)
	{
		ULightComponent* LC = W.Light.Get();
		if (!LC || !W.bAmbient) continue;
		LC->SetVisibility(W.bWasVisible && AmbientLevel > 0.002f);
		if (AmbientLevel > 0.002f) LC->SetIntensity(W.Built * FMath::SmoothStep(0.0f, 1.0f, AmbientLevel));
	}
}

void ACatLockdownArea::ApplySound(ECatLockdownState Was, bool bInstant)
{
	USceneComponent* On = GetRootComponent();
	const FVector Here = GetActorLocation();
	const bool bRunning = State == ECatLockdownState::Operational;
	if (bRunning != (bApplied && Was == ECatLockdownState::Operational))
	{
		CatSound::Loop(this, On, VentilationLoop, VentilationPlaying, bRunning, TEXT("Ventilation"), bRunning ? 1.0f : 2.5f);   // it dies away
		CatSound::Loop(this, On, FluorescentLoop, FluorescentPlaying, bRunning, TEXT("Fluorescents"), 0.05f);
	}
	if (!bInstant)
	{
		if (State == ECatLockdownState::PowerFailure) CatSound::Play(this, PowerCutSound, Here, TEXT("PowerCut"));
		if (State == ECatLockdownState::Lockdown)     CatSound::Play(this, EmergencyPowerSound, Here, TEXT("EmergencyPower"));
		if (State == ECatLockdownState::Cleared)
		{
			CatSound::Play(this, AlarmWindDownSound, Here, TEXT("AlarmWindDown"));
			CatSound::Play(this, ClearedSound, Here, TEXT("RoomCleared"));
		}
	}
	NextReminder = 0.0f;
	if (State != ECatLockdownState::Lockdown && bAlarmCalling)
	{
		bAlarmCalling = false;
		CatSound::Loop(this, On, AlarmLoop, AlarmPlaying, false, TEXT("Alarm"), 0.8f);
	}
}

void ACatLockdownArea::TickAlarm()
{
	if (State != ECatLockdownState::Lockdown || GetNetMode() == NM_DedicatedServer) return;
	const float Age = (float)(ServerNow() - StateTime);
	const bool bUrgent = Age < AlarmUrgentSeconds;
	if (bUrgent != bAlarmCalling)
	{
		bAlarmCalling = bUrgent;
		CatSound::Loop(this, GetRootComponent(), AlarmLoop, AlarmPlaying, bUrgent, TEXT("Alarm"), bUrgent ? 0.1f : 1.5f);
	}
	if (!bUrgent)
	{
		// On the server's clock, so every machine's reminder sounds together, a joiner's too.
		const float Next = AlarmUrgentSeconds + AlarmReminderEvery * (1.0f + FMath::FloorToFloat((Age - AlarmUrgentSeconds) / AlarmReminderEvery));
		if (NextReminder > 0.0f && Age >= NextReminder) CatSound::Play(this, AlarmReminderSound, GetActorLocation(), TEXT("AlarmReminder"), 0.6f);
		NextReminder = Next;
	}
}

void ACatLockdownArea::BeginPlay()
{
	Super::BeginPlay();
	CollectMembers();

	if (HasAuthority())
	{
		State     = StartState;
		StateTime = (float)ServerNow();
		if (State == ECatLockdownState::Lockdown) StateTime -= AlarmUrgentSeconds + 1.0f;   // it has been going a while: no urgent alarm
		ApplyState(/*bInstant=*/true, 0.0f);
		UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' starts in %s%s"), *AreaName.ToString(), StateName(State),
			ExitGate ? *FString::Printf(TEXT(" — clears when '%s' is caught"), *ExitGate->GetName()) : TEXT(""));
	}
	else
	{
		// Whatever has replicated by now; a later change arrives through OnRep_State.
		const float Age = (float)(ServerNow() - StateTime);
		ApplyState(/*bInstant=*/true, Age);
	}
}

void ACatLockdownArea::OnRep_State()
{
	if (!bCollected) return;   // BeginPlay will show it
	const float Age = (float)(ServerNow() - StateTime);
	ApplyState(/*bInstant=*/Age >= LateChangeSeconds, Age);
}

void ACatLockdownArea::SetLockdownState(ECatLockdownState NewState, const FString& Why)
{
	if (!HasAuthority() || NewState == State) return;
	const ECatLockdownState Was = State;
	State     = NewState;
	StateTime = (float)ServerNow();
	UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' %s -> %s: %s"), *AreaName.ToString(), StateName(Was), StateName(NewState), *Why);

	if (ExitGate)
	{
		if (NewState == ECatLockdownState::Cleared) ExitGate->Latch();
		else                                        ExitGate->Unlatch();
	}
	ForceNetUpdate();
	ApplyState(/*bInstant=*/false, 0.0f);   // the host sees the change too; OnRep runs only on clients
}

void ACatLockdownArea::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority() && State == ECatLockdownState::Lockdown && ExitGate && ExitGate->IsLatched())
	{
		SetLockdownState(ECatLockdownState::Cleared, FString::Printf(TEXT("the catch has '%s'"), *ExitGate->GetName()));
	}

	TickAlarm();
	if (bAmbientMoving)
	{
		AmbientLevel   = FMath::Min(1.0f, AmbientLevel + DeltaTime / FMath::Max(AmbientFadeSeconds, 0.01f));
		bAmbientMoving = AmbientLevel < 1.0f;
		ApplyAmbient();
	}

	if (bExposureMoving)
	{
		ExposureAge += DeltaTime;
		const float A = FMath::Clamp(ExposureAge / FMath::Max(ExposureBlendSeconds, 0.01f), 0.0f, 1.0f);
		const float E = FMath::Lerp(ExposureFrom, ExposureTo, FMath::SmoothStep(0.0f, 1.0f, A));
		if (A >= 1.0f) bExposureMoving = false;
		ApplyExposure(E);
	}
}

FString ACatLockdownArea::Describe() const
{
	int32 LitEmergency = 0, LitStandby = 0, OnLamps = 0;
	for (const TWeakObjectPtr<ACatAreaLight>& L : Emergency) LitEmergency += (L.IsValid() && L->IsLit()) ? 1 : 0;
	for (const TWeakObjectPtr<ACatAreaLight>& L : Standby)   LitStandby   += (L.IsValid() && L->IsLit()) ? 1 : 0;
	for (const FWorkLight& W : WorkLights) OnLamps += (W.Light.IsValid() && W.Light->IsVisible()) ? 1 : 0;

	int32 Counted = 0, Inside = 0;
	if (const AGameStateBase* GS = GetWorld() ? GetWorld()->GetGameState() : nullptr)
	{
		for (APlayerState* PS : GS->PlayerArray)
		{
			const ACatBase* Cat = PS ? Cast<ACatBase>(PS->GetPawn()) : nullptr;
			if (!IsValid(Cat)) continue;
			++Counted;
			Inside += IsCatInside(Cat) ? 1 : 0;
		}
	}
	return FString::Printf(TEXT("%s '%s' %s for %.1f s | cats %d, %d inside | lamps on %d of %d, emergency lit %d of %d, standby lit %d of %d | exposure %.2f | gate %s"),
		AreaRole(this), *AreaName.ToString(), StateName(State), (float)(ServerNow() - StateTime), Counted, Inside,
		OnLamps, WorkLights.Num(), LitEmergency, Emergency.Num(), LitStandby, Standby.Num(), ShownExposure,
		ExitGate ? *FString::Printf(TEXT("%s %.0f cm%s"), *ExitGate->GetName(), ExitGate->GetHeight(), ExitGate->IsLatched() ? TEXT(" CAUGHT") : TEXT("")) : TEXT("-"));
}

void ACatLockdownArea::DrawRooms(float Seconds) const
{
#if ENABLE_DRAW_DEBUG
	const FColor C = State == ECatLockdownState::Lockdown ? FColor::Red : State == ECatLockdownState::Cleared ? FColor::Green : FColor::White;
	for (const FBox& B : (bCollected ? Boxes : Rooms))
	{
		DrawDebugBox(GetWorld(), B.GetCenter(), B.GetExtent(), C, false, Seconds, 0, 3.0f);
	}
#endif
}

// ══════════════════════════════════════════════════════════════════════════
// Debug commands
// ══════════════════════════════════════════════════════════════════════════

namespace CatLockdownDebug
{
	void Say(const FString& Msg)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] %s"), *Msg);
#if !UE_BUILD_SHIPPING
		if (GEngine) GEngine->AddOnScreenDebugMessage(-1, 6.0f, FColor::Yellow, Msg);
#endif
	}

	/** The world that decides: the one typed in if it is the host's, else (in the editor) the play session's host. */
	UWorld* HostWorld(UWorld* Given)
	{
		if (Given && Given->IsGameWorld() && Given->GetNetMode() != NM_Client) return Given;
#if WITH_EDITOR
		if (GEngine)
		{
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				UWorld* W = Ctx.World();
				if (W && W->IsGameWorld() && W->GetNetMode() != NM_Client && ACatLockdownArea::FindAreas(W).Num()) return W;
			}
		}
#endif
		return nullptr;
	}

	FName AreaArg(const TArray<FString>& Args, int32 At)
	{
		return Args.IsValidIndex(At) ? FName(*Args[At]) : NAME_None;
	}

	void Status(const TArray<FString>& Args, UWorld* World)
	{
		UWorld* W = World && World->IsGameWorld() ? World : HostWorld(World);
		const TArray<ACatLockdownArea*> Areas = ACatLockdownArea::FindAreas(W, AreaArg(Args, 0));
		if (!Areas.Num()) { Say(TEXT("no lockdown area here")); return; }
		for (const ACatLockdownArea* A : Areas) Say(A->Describe());
	}

	void SetTo(UWorld* World, FName Area, ECatLockdownState S, const TCHAR* Why)
	{
		UWorld* W = HostWorld(World);
		if (!W) { Say(TEXT("only the host can change an area")); return; }
		TArray<ACatLockdownArea*> Areas = ACatLockdownArea::FindAreas(W, Area);
		if (Area.IsNone()) Areas.RemoveAll([](const ACatLockdownArea* A) { return !A->ExitGate; });
		if (!Areas.Num()) { Say(FString::Printf(TEXT("no area '%s'"), *Area.ToString())); return; }
		for (ACatLockdownArea* A : Areas)
		{
			A->SetLockdownState(S, Why);
			Say(A->Describe());
		}
	}

	void Clear(const TArray<FString>& Args, UWorld* World) { SetTo(World, AreaArg(Args, 0), ECatLockdownState::Cleared, TEXT("debug: cat.Lockdown.Clear")); }
	void Reset(const TArray<FString>& Args, UWorld* World) { SetTo(World, AreaArg(Args, 0), ECatLockdownState::Lockdown, TEXT("debug: cat.Lockdown.Reset")); }

	void Set(const TArray<FString>& Args, UWorld* World)
	{
		if (Args.Num() < 2) { Say(TEXT("cat.Lockdown.Set <Area> <Operational|Lockdown|Cleared>")); return; }
		const FString& S = Args[1];
		const ECatLockdownState To = S.Equals(TEXT("Operational"), ESearchCase::IgnoreCase) ? ECatLockdownState::Operational
			: S.Equals(TEXT("Cleared"), ESearchCase::IgnoreCase) ? ECatLockdownState::Cleared
			: S.Equals(TEXT("PowerFailure"), ESearchCase::IgnoreCase) ? ECatLockdownState::PowerFailure : ECatLockdownState::Lockdown;
		SetTo(World, AreaArg(Args, 0), To, TEXT("debug: cat.Lockdown.Set"));
	}

	void Show(const TArray<FString>& Args, UWorld* World)
	{
		UWorld* W = World && World->IsGameWorld() ? World : HostWorld(World);
		const float Seconds = Args.Num() ? FCString::Atof(*Args[0]) : 15.0f;
		for (const ACatLockdownArea* A : ACatLockdownArea::FindAreas(W)) A->DrawRooms(Seconds > 0.0f ? Seconds : 15.0f);
		Status({}, W);
	}
}

static FAutoConsoleCommandWithWorldAndArgs GCatLockdownStatus(TEXT("cat.Lockdown.Status"),
	TEXT("Every lockdown area: its state, the cats in it, its lights, its exit gate. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Status));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownClear(TEXT("cat.Lockdown.Clear"),
	TEXT("Host: clear an area now (default: every area with an exit gate) and catch its gate. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Clear));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownReset(TEXT("cat.Lockdown.Reset"),
	TEXT("Host: put an area back into Lockdown and release its gate (default: every area with an exit gate). The catch takes the gate again only once the scale has been seen with too little weight. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Reset));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownSet(TEXT("cat.Lockdown.Set"),
	TEXT("Host: <Area> <Operational|PowerFailure|Lockdown|Cleared>."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Set));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownShow(TEXT("cat.Lockdown.Show"),
	TEXT("Draw every area's room boxes on this machine (red Lockdown, green Cleared) and print the status. [Seconds, default 15]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Show));
