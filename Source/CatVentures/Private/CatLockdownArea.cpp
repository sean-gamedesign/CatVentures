// CatLockdownArea.cpp — see the header for the model.

#include "CatLockdownArea.h"
#include "CatBase.h"
#include "CatScaleGate.h"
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
		}
		return TEXT("?");
	}

	FString CatLabel(const ACatBase* Cat)
	{
		if (!Cat) return TEXT("<none>");
		const APlayerState* PS = Cat->GetPlayerState();
		return PS ? FString::Printf(TEXT("%s (%s)"), *PS->GetPlayerName(), *Cat->GetName()) : Cat->GetName();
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
	LensLevel = bLit ? 1.0f : 0.0f;
	ApplyLens();
}

void ACatAreaLight::ApplyLens()
{
	if (Lens)
	{
		Lens->SetScalarParameterValue(TEXT("Glow"), FMath::Lerp(LensDarkGlow, LensLitGlow, LensLevel));
	}
}

void ACatAreaLight::SetLit(bool bOn, bool bInstant)
{
	bLit = bOn;
	Light->SetVisibility(bOn);
	if (bInstant || !Lens)
	{
		LensLevel = bOn ? 1.0f : 0.0f;
		ApplyLens();
		SetActorTickEnabled(false);
	}
	else
	{
		SetActorTickEnabled(true);
	}
}

void ACatAreaLight::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Target = bLit ? 1.0f : 0.0f;
	LensLevel = FMath::FInterpConstantTo(LensLevel, Target, DeltaTime, 1.0f / FMath::Max(LensFadeTime, 0.01f));
	ApplyLens();
	if (FMath::IsNearlyEqual(LensLevel, Target))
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
	// One centimetre less than the capsule, so a cat pressed against the far side of a shut leaf is out.
	const FBox Body = FBox(L - FVector(R, R, HH), L + FVector(R, R, HH)).ExpandBy(-1.0f);
	const TArray<FBox>& Use = bCollected ? Boxes : Rooms;
	for (const FBox& B : Use)
	{
		if (FBox(B.Min, B.Max).Intersect(Body)) return true;
	}
	return false;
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

	UWorld* World = GetWorld();
	for (TActorIterator<AActor> It(World); It; ++It)
	{
		AActor* A = *It;
		if (!IsValid(A) || A == this || !ContainsPoint(A->GetActorLocation())) continue;

		if (ACatAreaLight* AL = Cast<ACatAreaLight>(A))
		{
			(AL->LightRole == ECatAreaLightRole::Emergency ? Emergency : Standby).Add(AL);
		}
		else if (ALight* L = Cast<ALight>(A))
		{
			if (ULightComponent* LC = L->GetLightComponent())
			{
				FWorkLight& W = WorkLights.AddDefaulted_GetRef();
				W.Light       = LC;
				W.bWasVisible = LC->IsVisible();
				W.bAmbient    = !AmbientTag.IsNone() && A->ActorHasTag(AmbientTag);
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
	case ECatLockdownState::Operational: return Exposures.Num() ? Exposures[0].Built : LockdownExposure;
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
			const float Use = (State == ECatLockdownState::Operational && !bExposureMoving) ? E.Built : Value;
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
	const bool bWork = State == ECatLockdownState::Operational;
	const bool bAmbientOn = State != ECatLockdownState::Lockdown;
	for (const FWorkLight& W : WorkLights)
	{
		if (ULightComponent* LC = W.Light.Get())
		{
			LC->SetVisibility(W.bWasVisible && (W.bAmbient ? bAmbientOn : bWork));
		}
	}
	if (LampOffMaterial || bWork)
	{
		for (const FLampFace& F : LampFaces)
		{
			if (UStaticMeshComponent* C = F.Mesh.Get())
			{
				C->SetMaterial(F.Index, bWork ? LampOnMaterial.Get() : LampOffMaterial.Get());
			}
		}
	}
	for (const TWeakObjectPtr<ACatAreaLight>& L : Emergency)
	{
		if (L.IsValid()) L->SetLit(State == ECatLockdownState::Lockdown, bInstant);
	}
	for (const TWeakObjectPtr<ACatAreaLight>& L : Standby)
	{
		if (L.IsValid()) L->SetLit(State == ECatLockdownState::Cleared, bInstant);
	}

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

void ACatLockdownArea::FindLatchGate()
{
	if (LatchGate || !bClearsWhenEveryCatIsOut) return;
	for (TActorIterator<ACatSashGate> It(GetWorld()); It; ++It)
	{
		if (!It->Plate) continue;
		const FBox B = It->GetComponentsBoundingBox(/*bNonColliding=*/true);
		for (const FBox& R : Boxes)
		{
			if (R.Intersect(B.ExpandBy(5.0f)))
			{
				LatchGate = *It;
				UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' latches '%s' (found by place)"), *AreaName.ToString(), *It->GetName());
				return;
			}
		}
	}
	UE_LOG(LogCatVentures, Warning, TEXT("[Lockdown] SRV '%s' clears when every cat is out but has no gate to latch"), *AreaName.ToString());
}

void ACatLockdownArea::BeginPlay()
{
	Super::BeginPlay();
	CollectMembers();

	if (HasAuthority())
	{
		FindLatchGate();
		State     = StartState;
		StateTime = (float)ServerNow();
		bArmed    = false;
		OutFor    = -1.0f;
		ApplyState(/*bInstant=*/true, 0.0f);
		UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' starts in %s%s"), *AreaName.ToString(), StateName(State),
			bClearsWhenEveryCatIsOut ? *FString::Printf(TEXT(" — clears when every cat is out for %.1f s%s"), ClearAfterSeconds,
				LatchGate ? *FString::Printf(TEXT(", latching '%s'"), *LatchGate->GetName()) : TEXT("")) : TEXT(""));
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
	OutFor    = -1.0f;
	if (NewState == ECatLockdownState::Lockdown)
	{
		bArmed = false;   // it arms again once a cat is inside
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' %s -> %s: %s"), *AreaName.ToString(), StateName(Was), StateName(NewState), *Why);

	if (LatchGate)
	{
		if (NewState == ECatLockdownState::Cleared) LatchGate->Latch();
		else                                        LatchGate->Unlatch();
	}
	ForceNetUpdate();
	ApplyState(/*bInstant=*/false, 0.0f);   // the host sees the change too; OnRep runs only on clients
}

void ACatLockdownArea::ServerWatchCats(float DeltaTime)
{
	CheckClock += DeltaTime;
	if (CheckClock < CheckInterval) return;
	const float Step = CheckClock;
	CheckClock = 0.0f;

	const AGameStateBase* GS = GetWorld()->GetGameState();
	if (!GS) return;

	// Who counts: every player whose cat is in the world. A player who has left has no pawn any more (and no
	// player state in this list); a player whose cat has not spawned yet is not counted.
	int32 Counted = 0, Inside = 0;
	for (APlayerState* PS : GS->PlayerArray)
	{
		ACatBase* Cat = PS ? Cast<ACatBase>(PS->GetPawn()) : nullptr;
		if (!IsValid(Cat) || Cat->IsPendingKillPending()) continue;
		++Counted;
		const bool bIn = IsCatInside(Cat);
		Inside += bIn ? 1 : 0;
		bool& Was = WasInside.FindOrAdd(Cat, !bIn);
		if (Was != bIn)
		{
			Was = bIn;
			UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s': %s is %s"), *AreaName.ToString(), *CatLabel(Cat), bIn ? TEXT("IN") : TEXT("OUT"));
		}
	}
	for (auto It = WasInside.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid()) It.RemoveCurrent();
	}
	if (Counted != LastCounted)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s': counting %d cat(s), %d inside"), *AreaName.ToString(), Counted, Inside);
		LastCounted = Counted;
	}

	if (State != ECatLockdownState::Lockdown) return;
	if (Inside > 0 && !bArmed)
	{
		bArmed = true;
		UE_LOG(LogCatVentures, Log, TEXT("[Lockdown] SRV '%s' armed: a cat is inside"), *AreaName.ToString());
	}
	if (bArmed && Counted > 0 && Inside == 0)
	{
		// The clock starts at the first look that finds everyone out (OutFor below zero = they were not), so the
		// wait is never short of ClearAfterSeconds.
		OutFor = OutFor < 0.0f ? 0.0f : OutFor + Step;
		if (OutFor >= ClearAfterSeconds)
		{
			SetLockdownState(ECatLockdownState::Cleared, FString::Printf(TEXT("all %d cat(s) outside for %.1f s"), Counted, OutFor));
		}
	}
	else
	{
		OutFor = -1.0f;
	}
}

void ACatLockdownArea::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority() && bClearsWhenEveryCatIsOut)
	{
		ServerWatchCats(DeltaTime);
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
	return FString::Printf(TEXT("%s '%s' %s for %.1f s | cats %d, %d inside%s | lamps on %d of %d, emergency lit %d of %d, standby lit %d of %d | exposure %.2f | gate %s"),
		AreaRole(this), *AreaName.ToString(), StateName(State), (float)(ServerNow() - StateTime), Counted, Inside,
		HasAuthority() && bClearsWhenEveryCatIsOut ? (bArmed ? TEXT(", armed") : TEXT(", not armed")) : TEXT(""),
		OnLamps, WorkLights.Num(), LitEmergency, Emergency.Num(), LitStandby, Standby.Num(), ShownExposure,
		LatchGate ? *FString::Printf(TEXT("%s %.0f cm%s"), *LatchGate->GetName(), LatchGate->GetHeight(), LatchGate->IsLatched() ? TEXT(" LATCHED") : TEXT("")) : TEXT("-"));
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
		if (Area.IsNone()) Areas.RemoveAll([](const ACatLockdownArea* A) { return !A->bClearsWhenEveryCatIsOut; });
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
			: S.Equals(TEXT("Cleared"), ESearchCase::IgnoreCase) ? ECatLockdownState::Cleared : ECatLockdownState::Lockdown;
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
	TEXT("Every lockdown area: its state, the cats in it, its lights, the gate it latches. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Status));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownClear(TEXT("cat.Lockdown.Clear"),
	TEXT("Host: clear an area now (default: every area with a completion rule) and latch its gate. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Clear));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownReset(TEXT("cat.Lockdown.Reset"),
	TEXT("Host: put an area back into Lockdown and release its gate (default: every area with a completion rule). It clears again once a cat has been in and every cat is out. [Area]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Reset));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownSet(TEXT("cat.Lockdown.Set"),
	TEXT("Host: <Area> <Operational|Lockdown|Cleared>. Operational is the lighting as committed (M1)."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Set));
static FAutoConsoleCommandWithWorldAndArgs GCatLockdownShow(TEXT("cat.Lockdown.Show"),
	TEXT("Draw every area's room boxes on this machine (red Lockdown, green Cleared) and print the status. [Seconds, default 15]"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateStatic(&CatLockdownDebug::Show));
