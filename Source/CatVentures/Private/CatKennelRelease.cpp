// CatKennelRelease.cpp — see the header for the model.

#include "CatKennelRelease.h"
#include "CatSoundHook.h"
#include "CatVenturesLog.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/GameStateBase.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

namespace
{
	// Older than this when a machine first hears of it: the doors are shown where they end, not swung.
	constexpr float LateReleaseSeconds = 4.0f;
	constexpr float ClosingSpeed       = 140.0f;   // deg/s, reset only
	const FLinearColor HeldRed(1.0f, 0.055f, 0.035f), FreeGreen(0.07f, 1.0f, 0.18f);
}

// ══════════════════════════════════════════════════════════════════════════
// The door
// ══════════════════════════════════════════════════════════════════════════

ACatKennelDoor::ACatKennelDoor()
{
	PrimaryActorTick.bCanEverTick          = true;
	PrimaryActorTick.bStartWithTickEnabled = false;   // only while it swings

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Static);
	SetRootComponent(Root);

	Leaf = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Leaf"));
	Leaf->SetupAttachment(Root);
	Leaf->SetMobility(EComponentMobility::Movable);
	Leaf->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Leaf->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);   // you can see through bars
	Leaf->SetCanEverAffectNavigation(false);
	Leaf->CanCharacterStepUpOn = ECB_No;

	Strike = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Strike"));
	Strike->SetupAttachment(Root);
	Strike->SetMobility(EComponentMobility::Static);
	Strike->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Strike->SetCanEverAffectNavigation(false);
}

void ACatKennelDoor::BeginPlay()
{
	Super::BeginPlay();
	const int32 Slot = Strike->GetStaticMesh() ? Strike->GetMaterialIndex(LensSlot) : INDEX_NONE;
	if (Slot != INDEX_NONE) Lens = Strike->CreateDynamicMaterialInstance(Slot);
	ShowLens();
}

void ACatKennelDoor::ShowLens()
{
	if (!Lens) return;
	const bool bFree = bReleased && SwingTime >= 0.0f;
	Lens->SetVectorParameterValue(TEXT("Tint"), bFree ? FreeGreen : HeldRed);
	Lens->SetScalarParameterValue(TEXT("Glow"), bPowered ? LensGlow : 0.03f);
}

void ACatKennelDoor::SetPowered(bool bOn)
{
	bPowered = bOn;
	ShowLens();
}

float ACatKennelDoor::SwingAt(float T) const
{
	if (T <= 0.0f) return 0.0f;
	// A damped spring let go from rest: it starts gently, passes its place a little and comes back.
	const float Z = FMath::Clamp(SwingDamping, 0.3f, 0.99f);
	const float W = SwingRate * FMath::Sqrt(1.0f - Z * Z);
	return OpenAngle * (1.0f - FMath::Exp(-Z * SwingRate * T) * (FMath::Cos(W * T) + (Z * SwingRate / W) * FMath::Sin(W * T)));
}

void ACatKennelDoor::SetAngle(float NewAngle)
{
	Angle = NewAngle;
	Leaf->SetRelativeRotation(FRotator(0.0f, -NewAngle, 0.0f));
}

void ACatKennelDoor::SetReleased(bool bNewReleased, float Age, bool bInstant)
{
	bReleased = bNewReleased;
	bWaiting  = false;
	WaitingFor.Reset();
	if (bInstant)
	{
		SwingTime = bReleased ? 100.0f : -1.0f;
		bStruck   = bReleased;
		SetAngle(bReleased ? OpenAngle : 0.0f);
		SetActorTickEnabled(false);
	}
	else
	{
		SwingTime = bReleased ? Age - ReleaseDelay : -1.0f;
		bStruck   = false;
		if (!bReleased) CatSound::Play(this, LockSound, GetActorLocation(), TEXT("KennelLock"));
		SetActorTickEnabled(true);
	}
	ShowLens();
}

bool ACatKennelDoor::IsCatInTheWay(float From, float To)
{
	const UStaticMesh* Mesh = Leaf->GetStaticMesh();
	if (!Mesh || !GetWorld()) return false;
	const FBox Box = Mesh->GetBoundingBox();
	const FVector Half = (Box.GetExtent() + FVector(-1.0f, 1.0f, -1.0f)).ComponentMax(FVector(1.0f));
	auto CatsAt = [&](float Deg)
	{
		TSet<const AActor*> Out;
		const FTransform At = FTransform(FRotator(0.0f, -Deg, 0.0f)) * GetActorTransform();
		TArray<FOverlapResult> Hits;
		GetWorld()->OverlapMultiByObjectType(Hits, At.TransformPosition(Box.GetCenter()), At.GetRotation(), FCollisionObjectQueryParams(ECC_Pawn), FCollisionShape::MakeBox(Half));
		for (const FOverlapResult& H : Hits) if (H.GetActor()) Out.Add(H.GetActor());
		return Out;
	};
	const TSet<const AActor*> Next = CatsAt(To);
	for (auto It = WaitingFor.CreateIterator(); It; ++It)
	{
		if (!It->IsValid() || !Next.Contains(It->Get())) It.RemoveCurrent();
	}
	if (!Next.Num()) return false;
	// One that touches the leaf where it is now — leaning on the bars from inside — is not in its way, unless
	// the door was already waiting for it: with uneven frames it creeps the last degree until the two touch.
	for (const AActor* Cat : Next.Difference(CatsAt(From))) WaitingFor.Add(Cat);
	return WaitingFor.Num() > 0;
}

void ACatKennelDoor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (bReleased)
	{
		if (SwingTime < 0.0f)
		{
			SwingTime += DeltaTime;
			return;
		}
		if (!bStruck)
		{
			bStruck = true;
			ShowLens();
			CatSound::Play(this, StrikeSound, Strike->Bounds.Origin, TEXT("KennelStrike"));
			CatSound::Play(this, SwingSound, Leaf->Bounds.Origin, TEXT("KennelSwing"));
		}
		const float NextTime = SwingTime + FMath::Min(DeltaTime, 0.05f);
		const float Next     = SwingAt(NextTime);
		bWaiting = Next > Angle && IsCatInTheWay(Angle, FMath::Min(Next + 1.5f, OpenAngle + 4.0f));
		if (bWaiting) return;                              // time stands still for it: it goes on when the cat has moved
		SwingTime = NextTime;
		SetAngle(Next);
		if (SwingTime * SwingRate * SwingDamping > 6.0f)
		{
			SetAngle(OpenAngle);
			CatSound::Play(this, SettleSound, Leaf->Bounds.Origin, TEXT("KennelSettle"), 0.6f);
			SetActorTickEnabled(false);
		}
	}
	else
	{
		const float Next = FMath::Max(0.0f, Angle - ClosingSpeed * DeltaTime);
		bWaiting = IsCatInTheWay(Angle, FMath::Max(0.0f, Next - 1.5f));
		if (bWaiting) return;
		SetAngle(Next);
		if (Angle <= 0.0f) SetActorTickEnabled(false);
	}
}

bool ACatKennelDoor::IsInside(const FVector& Point) const
{
	return FBox(InteriorMin, InteriorMax).IsInsideOrOn(GetActorTransform().InverseTransformPosition(Point));
}

bool ACatKennelDoor::CrossesClosedDoor(const UWorld* World, const FVector& From, const FVector& To)
{
	for (TActorIterator<ACatKennelDoor> It(World); It; ++It)
	{
		// "Shut" is what blocks a cat: a door a few degrees open still does.
		if (It->Angle < 25.0f && It->IsInside(From) != It->IsInside(To)) return true;
	}
	return false;
}

// ══════════════════════════════════════════════════════════════════════════
// The circuit
// ══════════════════════════════════════════════════════════════════════════

ACatKennelRelease::ACatKennelRelease()
{
	PrimaryActorTick.bCanEverTick = false;
	bReplicates     = true;
	bAlwaysRelevant = true;
	NetPriority     = 3.0f;
	SetNetUpdateFrequency(2.0f);   // it changes once; a change forces an update

	USceneComponent* SceneRoot = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SceneRoot->SetMobility(EComponentMobility::Static);
	SetRootComponent(SceneRoot);
}

void ACatKennelRelease::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatKennelRelease, ReleaseTime);
}

float ACatKennelRelease::ServerNow() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GS = World ? World->GetGameState() : nullptr;
	return GS ? (float)GS->GetServerWorldTimeSeconds() : World ? World->GetTimeSeconds() : 0.0f;
}

ACatKennelRelease* ACatKennelRelease::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<ACatKennelRelease> It(World); It; ++It) return *It;
	}
	return nullptr;
}

void ACatKennelRelease::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority() && bStartReleased) ReleaseTime = 0.001f;   // long ago
	Show(/*bAtOnce=*/true);
}

void ACatKennelRelease::OnRep_ReleaseTime()
{
	if (HasActorBegunPlay()) Show(/*bAtOnce=*/false);
}

void ACatKennelRelease::Show(bool bAtOnce)
{
	const float Age = IsReleased() ? FMath::Max(0.0f, ServerNow() - ReleaseTime) : 0.0f;
	const bool bLate = bAtOnce || (IsReleased() && Age >= LateReleaseSeconds);
	if (!bLate && IsReleased()) CatSound::Play(this, TripSound, GetActorLocation(), TEXT("EvacuationTrip"));
	for (ACatKennelDoor* D : Doors)
	{
		if (D) D->SetReleased(IsReleased(), Age, bLate);
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Kennels] %s %d door(s) %s%s"), HasAuthority() ? TEXT("SRV") : TEXT("CLI"), Doors.Num(),
		IsReleased() ? TEXT("released") : TEXT("held shut"), bLate ? TEXT(", shown at once") : TEXT(""));
}

void ACatKennelRelease::Release(const FString& Why, bool bAtOnce)
{
	if (!HasAuthority() || IsReleased()) return;
	ReleaseTime = bAtOnce ? 0.001f : FMath::Max(ServerNow(), 0.001f);
	UE_LOG(LogCatVentures, Log, TEXT("[Kennels] SRV the evacuation circuit trips: %s"), *Why);
	ForceNetUpdate();
	Show(bAtOnce);
}

void ACatKennelRelease::ShutAll(const FString& Why, bool bAtOnce)
{
	if (!HasAuthority()) return;
	ReleaseTime = 0.0f;
	UE_LOG(LogCatVentures, Log, TEXT("[Kennels] SRV every door shut again: %s"), *Why);
	ForceNetUpdate();
	Show(bAtOnce);
}

FString ACatKennelRelease::Describe() const
{
	int32 Open = 0, Moving = 0, Waiting = 0;
	for (const ACatKennelDoor* D : Doors)
	{
		if (!D) continue;
		Open    += FMath::IsNearlyEqual(D->GetAngle(), D->OpenAngle, 0.5f) ? 1 : 0;
		Moving  += D->IsActorTickEnabled() ? 1 : 0;
		Waiting += D->IsWaiting() ? 1 : 0;
	}
	return FString::Printf(TEXT("kennels %s: %d door(s), %d open, %d moving, %d waiting for a cat"), IsReleased() ? TEXT("RELEASED") : TEXT("held"), Doors.Num(), Open, Moving, Waiting);
}

namespace CatKennelDebug
{
	ACatKennelRelease* HostCircuit(UWorld* Given)
	{
		if (Given && Given->IsGameWorld() && Given->GetNetMode() != NM_Client) return ACatKennelRelease::Find(Given);
#if WITH_EDITOR
		if (GEngine)
		{
			for (const FWorldContext& Ctx : GEngine->GetWorldContexts())
			{
				UWorld* W = Ctx.World();
				if (W && W->IsGameWorld() && W->GetNetMode() != NM_Client && ACatKennelRelease::Find(W)) return ACatKennelRelease::Find(W);
			}
		}
#endif
		return nullptr;
	}

	void Say(const ACatKennelRelease* C)
	{
		const FString Msg = C ? C->Describe() : FString(TEXT("no kennel circuit here, or not the host"));
		UE_LOG(LogCatVentures, Log, TEXT("[Kennels] %s"), *Msg);
#if !UE_BUILD_SHIPPING
		if (GEngine) GEngine->AddOnScreenDebugMessage(-1, 5.0f, FColor::Yellow, Msg);
#endif
	}
}

static FAutoConsoleCommandWithWorldAndArgs GCatKennelsRelease(TEXT("cat.Kennels.Release"), TEXT("Host: trip the evacuation circuit: every connected kennel door opens. The lockdown stays as it is."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { ACatKennelRelease* C = CatKennelDebug::HostCircuit(W); if (C) C->Release(TEXT("debug: cat.Kennels.Release")); CatKennelDebug::Say(C); }));
static FAutoConsoleCommandWithWorldAndArgs GCatKennelsReset(TEXT("cat.Kennels.Reset"), TEXT("Host: shut every connected kennel door. A door waits for a cat in its way."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { ACatKennelRelease* C = CatKennelDebug::HostCircuit(W); if (C) C->ShutAll(TEXT("debug: cat.Kennels.Reset")); CatKennelDebug::Say(C); }));
static FAutoConsoleCommandWithWorldAndArgs GCatKennelsStatus(TEXT("cat.Kennels.Status"), TEXT("The kennel doors: held or released, open, moving, waiting for a cat."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { CatKennelDebug::Say(CatKennelDebug::HostCircuit(W)); }));
