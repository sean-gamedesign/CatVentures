// CatToyBench.cpp — see the header.

#include "CatToyBench.h"
#include "CatBase.h"
#include "CatImpactResponseComponent.h"
#include "CatPropSyncComponent.h"
#include "CatScaleGate.h"
#include "CatSoundHook.h"
#include "CatTraversalComponent.h"
#include "CatVenturesLog.h"
#include "Components/CapsuleComponent.h"
#include "Components/SceneComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/OverlapResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
	const FLinearColor Yellow(0.85f, 0.50f, 0.03f), Dark(0.05f, 0.055f, 0.065f), Steel(0.32f, 0.35f, 0.38f),
		Orange(0.75f, 0.20f, 0.03f), BrassColor(0.80f, 0.42f, 0.05f), WaterColor(0.02f, 0.30f, 0.60f),
		Red(0.75f, 0.03f, 0.02f), Green(0.03f, 0.60f, 0.10f), Pale(0.60f, 0.60f, 0.56f);
	const FName BallTag(TEXT("Ball"));

	float FeetZ(const ACatBase* Cat)
	{
		return Cat->GetActorLocation().Z - Cat->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	bool OnGround(const ACatBase* Cat)
	{
		return Cat->GetCharacterMovement() && Cat->GetCharacterMovement()->IsMovingOnGround();
	}

	bool Climbing(const ACatBase* Cat)
	{
		const UCatTraversalComponent* T = Cat->FindComponentByClass<UCatTraversalComponent>();
		return T && (T->IsMantling() || T->IsWallAttached() || T->IsWallTransferring());
	}

	float Ease(float A)
	{
		A = FMath::Clamp(A, 0.0f, 1.0f);
		return A * A * (3.0f - 2.0f * A);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToy
// ══════════════════════════════════════════════════════════════════════════

ACatToy::ACatToy()
{
	PrimaryActorTick.bCanEverTick = true;
	bReplicates     = true;
	bAlwaysRelevant = true;
	NetPriority     = 3.0f;
	SetNetUpdateFrequency(60.0f);

	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Torus(TEXT("/Engine/BasicShapes/Torus.Torus"));
	CubeMesh     = Cube.Object;
	CylinderMesh = Cylinder.Object;
	TorusMesh    = Torus.Object;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
}

UStaticMeshComponent* ACatToy::Part(const TCHAR* Name, USceneComponent* Parent, UStaticMesh* Mesh, const FVector& Centre,
	const FVector& Size, const FLinearColor& Color, bool bSolid)
{
	static ConstructorHelpers::FObjectFinder<UMaterialInterface> Basic(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
	UStaticMeshComponent* C = CreateDefaultSubobject<UStaticMeshComponent>(Name);
	C->SetupAttachment(Parent);
	C->SetStaticMesh(Mesh);
	C->SetMaterial(0, Basic.Object);
	C->SetMobility(EComponentMobility::Movable);
	C->SetRelativeLocation(Centre);
	C->SetRelativeScale3D(Size / 100.0f);
	C->SetCanEverAffectNavigation(false);
	if (bSolid)
	{
		C->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		C->SetCollisionResponseToChannel(ECC_Camera, ECR_Ignore);
	}
	else
	{
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
	Parts.Add(C);
	PartColors.Add(Color);
	return C;
}

void ACatToy::Recolor(UStaticMeshComponent* Mesh, const FLinearColor& Color, float Glow)
{
	UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(Mesh->GetMaterial(0));
	if (!M) M = Mesh->CreateDynamicMaterialInstance(0);
	if (M) M->SetVectorParameterValue(TEXT("Color"), Color * (1.0f + Glow));
}

void ACatToy::BeginPlay()
{
	Super::BeginPlay();
	for (int32 i = 0; i < Parts.Num(); ++i)
	{
		if (Parts[i] && PartColors.IsValidIndex(i)) Recolor(Parts[i], PartColors[i]);
	}
}

double ACatToy::ServerNow() const
{
	const UWorld* World = GetWorld();
	const AGameStateBase* GS = World ? World->GetGameState() : nullptr;
	return GS ? GS->GetServerWorldTimeSeconds() : (World ? World->GetTimeSeconds() : 0.0);
}

void ACatToy::FreeProps(TArray<ACatLooseProp*>& Out) const
{
	TSet<const UPrimitiveComponent*> HeldNow;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent()) HeldNow.Add(It->GetGrabbedComponent());
	}
	for (TActorIterator<ACatLooseProp> It(GetWorld()); It; ++It)
	{
		if (!HeldNow.Contains(It->GetBody()) && !UCatPropSyncComponent::IsRecovering(It->GetBody())) Out.Add(*It);
	}
}

float ACatToy::PropMass(const ACatLooseProp* Prop)
{
	// A Geometry Collection reports its asset's mass at every scale.
	const FVector S = Prop->GetBody()->GetComponentScale();
	return FMath::Max(Prop->GetBody()->GetMass() * float(S.X * S.Y * S.Z), 0.1f);
}

void ACatToy::PushProp(const ACatLooseProp* Prop, const FVector& DeltaVelocity)
{
	// AddImpulse, as the swat does: AddImpulseAtLocation leaves an unbroken collection where it is (measured 2026-12-22).
	Prop->GetBody()->WakeAllRigidBodies();
	Prop->GetBody()->AddImpulse(DeltaVelocity * PropMass(Prop), NAME_None, false);
}

void ACatToy::ServerLaunchCat(ACatBase* Cat, const FVector& Velocity)
{
	if (!HasAuthority() || !Cat) return;
	if (!Cat->IsLocallyControlled())
	{
		if (UCharacterMovementComponent* Move = Cat->GetCharacterMovement())
		{
			Move->bIgnoreClientMovementErrorChecksAndCorrection = true;
			Move->bServerAcceptClientAuthoritativePosition      = true;
			// The last throw is the one that counts, whichever toy it came from.
			for (TActorIterator<ACatToy> It(GetWorld()); It; ++It) It->Thrown.RemoveAll([Cat](const FThrown& T) { return T.Cat == Cat; });
			Thrown.Add({ Cat, GetWorld()->GetTimeSeconds(), Velocity, Cat->GetActorLocation() });
		}
	}
	Multicast_LaunchCat(Cat, Velocity);
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV '%s' throws '%s' at %.0f cm/s"), *GetName(), *Cat->GetName(), Velocity.Size());
}

void ACatToy::Multicast_LaunchCat_Implementation(ACatBase* Cat, FVector_NetQuantize10 Velocity)
{
	if (!Cat || Cat->GetLocalRole() == ROLE_SimulatedProxy) return;   // that one follows the server
	if (UCatTraversalComponent* T = Cat->FindComponentByClass<UCatTraversalComponent>()) T->AbortAllTraversal();
	Cat->LaunchCharacter(Velocity, true, true);
}

void ACatToy::EndThrow(ACatBase* Cat) const
{
	UCharacterMovementComponent* Move = Cat ? Cat->GetCharacterMovement() : nullptr;
	if (!Move) return;
	const UCharacterMovementComponent* Def = Cat->GetClass()->GetDefaultObject<ACatBase>()->GetCharacterMovement();
	Move->bIgnoreClientMovementErrorChecksAndCorrection = Def->bIgnoreClientMovementErrorChecksAndCorrection;
	Move->bServerAcceptClientAuthoritativePosition      = Def->bServerAcceptClientAuthoritativePosition;
}

void ACatToy::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Now = GetWorld()->GetTimeSeconds();
	for (int32 i = Thrown.Num() - 1; i >= 0; --i)
	{
		ACatBase* Cat = Thrown[i].Cat.Get();
		const double Age = Now - Thrown[i].Since;
		if (Cat && !Thrown[i].bSeenFalling && Age > 0.02 && Cat->GetCharacterMovement()->IsFalling())
		{
			// The guest is in the air by its own word, but its moves from before the throw took the speed off the server's
			// copy: give it back, or the others see it fall while it rises.
			Thrown[i].bSeenFalling = true;
			Cat->GetCharacterMovement()->Velocity = Thrown[i].Velocity + FVector(0.0f, 0.0f, Cat->GetCharacterMovement()->GetGravityZ() * float(Age));
		}
		if (Cat)
		{
			// Its word is taken, but not for having gone through a wall or the floor (seen once, 2026-12-22: a guest fell
			// out of the world after a throw). Back to where it last was, and the usual checks from there.
			FHitResult Wall;
			FCollisionQueryParams Params;
			Params.AddIgnoredActor(Cat);
			const FVector At = Cat->GetActorLocation();
			if (GetWorld()->LineTraceSingleByObjectType(Wall, Thrown[i].Was, At, FCollisionObjectQueryParams(ECC_WorldStatic), Params))
			{
				UE_LOG(LogCatVentures, Warning, TEXT("[Toy] SRV thrown '%s' said it went through '%s' (%s to %s): put back"),
					*Cat->GetName(), *GetNameSafe(Wall.GetActor()), *Thrown[i].Was.ToCompactString(), *At.ToCompactString());
				Cat->SetActorLocation(Thrown[i].Was, false, nullptr, ETeleportType::TeleportPhysics);
				EndThrow(Cat);
				Thrown.RemoveAt(i);
				continue;
			}
			Thrown[i].Was = At;
		}
		if (!Cat || (Age > 0.8 && OnGround(Cat)) || Age > 4.0)
		{
			EndThrow(Cat);
			Thrown.RemoveAt(i);
		}
	}
}

void ACatToy::EndPlay(const EEndPlayReason::Type Reason)
{
	for (const FThrown& T : Thrown) EndThrow(T.Cat.Get());
	Thrown.Reset();
	Super::EndPlay(Reason);
}

void ACatToy::ResetBay(UWorld* World, FName InBay)
{
	if (!World || World->GetNetMode() == NM_Client) return;
	int32 Toys = 0;
	for (TActorIterator<ACatToy> It(World); It; ++It)
	{
		if (InBay.IsNone() || It->Bay == InBay)
		{
			It->ServerReset();
			It->ForceNetUpdate();
			++Toys;
		}
	}
	const int32 Props = UCatPropSyncComponent::ReturnAllHome(World, InBay);
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV bay '%s' reset: %d toy(s), %d loose prop(s) sent home"), *InBay.ToString(), Toys, Props);
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyMover
// ══════════════════════════════════════════════════════════════════════════

ACatToyMover::ACatToyMover()
{
	// Before the cats: a cat standing on a deck is carried by where the deck is THIS frame.
	PrimaryActorTick.TickGroup = TG_PrePhysics;
}

void ACatToyMover::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyMover, Clock);
}

void ACatToyMover::BeginPlay()
{
	Super::BeginPlay();
	ShownPhase = TruePhase();
	Place(ShownPhase);
}

float ACatToyMover::TruePhase() const
{
	const float P = Clock.bRunning ? Clock.Phase + float(FMath::Max(ServerNow() - Clock.Since, 0.0)) : Clock.Phase;
	return EndPhase() >= 0.0f ? FMath::Min(P, EndPhase()) : P;
}

void ACatToyMover::ServerSet(float Phase, bool bRun, bool bJump)
{
	Clock.Phase    = Phase;
	Clock.Since    = ServerNow();
	Clock.bRunning = bRun;
	if (bJump) ++Clock.Jump;
	ForceNetUpdate();
}

bool ACatToyMover::StandsOn(const ACatBase* Cat, const UStaticMeshComponent* Deck) const
{
	return OnGround(Cat) && Cat->GetMovementBaseObject() == Deck;
}

bool ACatToyMover::ServerMustWait() const
{
	// Look a moment ahead: is a cat in the way (under a deck coming down, in front of one coming sideways), or halfway
	// through a climb onto one? A climb aims at a fixed point, so the deck must not leave it.
	constexpr float Ahead = 0.15f;
	const float P = TruePhase();
	TArray<ACatLooseProp*> Props;
	FreeProps(Props);
	for (int32 i = 0; i < Decks.Num(); ++i)
	{
		const UStaticMeshComponent* Deck = Decks[i];
		const FVector Step = DeckAt(i, P + Ahead) - DeckAt(i, P);
		const FVector Half = Deck->GetRelativeScale3D() * 50.0f;
		const FVector Centre = GetActorTransform().TransformPosition(DeckAt(i, P) + Step);
		const FBox Path = FBox(Centre - Half, Centre + Half);
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			const ACatBase* Cat = *It;
			const FVector C = Cat->GetActorLocation();
			const float R = Cat->GetCapsuleComponent()->GetScaledCapsuleRadius(), H = Cat->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
			if (Climbing(Cat) && FBox(Path.Min - FVector(60.0f), Path.Max + FVector(60.0f)).IsInside(C)) return true;
			if (StandsOn(Cat, Deck) || Step.IsNearlyZero(0.01f)) continue;
			const FBox Body(C - FVector(R, R, H), C + FVector(R, R, H));
			// A cat over the deck is a rider or about to be one; only what is beside or below it is in the way.
			if (Body.Min.Z >= Path.Max.Z - 6.0f - FMath::Abs(Step.Z)) continue;
			if (Path.Intersect(Body)) return true;
		}
		// And a loose thing under a deck coming down: it would be pressed through the floor.
		if (Step.Z < -0.01f)
		{
			for (const ACatLooseProp* P2 : Props)
			{
				const FVector L = P2->GetBodyCentre();
				if (FMath::Abs(L.X - Centre.X) < Half.X && FMath::Abs(L.Y - Centre.Y) < Half.Y && L.Z < Path.Min.Z && L.Z > Path.Min.Z - 32.0f) return true;
			}
		}
	}
	return false;
}

void ACatToyMover::MoveDeck(UStaticMeshComponent* Deck, const FVector& To)
{
	const FVector Before = Deck->GetComponentLocation();
	Deck->SetRelativeLocation(To);
	// A cat that jumps off takes the deck's speed with it.
	Deck->ComponentVelocity = LastDelta > KINDA_SMALL_NUMBER && !bPutThere ? (Deck->GetComponentLocation() - Before) / LastDelta : FVector::ZeroVector;
}

void ACatToyMover::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	LastDelta = DeltaTime;

	if (HasAuthority())
	{
		ServerDecide();
		const bool bEnded = EndPhase() >= 0.0f && TruePhase() >= EndPhase();
		const bool bRun = bWants && !bEnded && !ServerMustWait();
		if (bRun != Clock.bRunning) ServerSet(TruePhase(), bRun, false);
		ShownPhase = TruePhase();
		bPutThere  = Clock.Jump != ShownJump;
		ShownJump  = Clock.Jump;
	}
	else
	{
		// A guest runs its own copy at full rate and leans gently towards the server's clock: the clock as a guest knows
		// it is corrected in small steps, and a cat standing on the deck would feel every one.
		const float True = TruePhase();
		bPutThere = Clock.Jump != ShownJump || FMath::Abs(True - ShownPhase) > 0.6f;
		if (bPutThere)
		{
			ShownPhase = True;
			ShownJump  = Clock.Jump;
		}
		else
		{
			const float Own = Clock.bRunning ? DeltaTime : 0.0f;
			const float Lean = FMath::Clamp((True - ShownPhase - Own) * 3.0f * DeltaTime, -0.35f * DeltaTime, 0.35f * DeltaTime);
			ShownPhase += Own + Lean;
			if (EndPhase() >= 0.0f) ShownPhase = FMath::Min(ShownPhase, EndPhase());
		}
	}
	Place(ShownPhase);
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToySlab
// ══════════════════════════════════════════════════════════════════════════

ACatToySlab::ACatToySlab()
{
	Decks.Add(Part(TEXT("Deck"), Root, CubeMesh, FVector::ZeroVector, DeckSize, Yellow, true));
}

void ACatToySlab::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Decks[0]->SetRelativeScale3D(DeckSize / 100.0f);
	Decks[0]->SetRelativeLocation(DeckAt(0, 0.0f));
}

void ACatToySlab::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		bWants = true;
		ServerSet(0.0f, true, true);
	}
}

void ACatToySlab::ServerReset() { ServerSet(0.0f, true, true); }

FVector ACatToySlab::DeckAt(int32, float Phase) const
{
	const float Leg = TravelSeconds + RestSeconds;
	const float P = FMath::Fmod(FMath::Max(Phase, 0.0f), 2.0f * Leg);
	const float A = P < Leg ? Ease((P - RestSeconds) / TravelSeconds) : 1.0f - Ease((P - Leg - RestSeconds) / TravelSeconds);
	return Travel * A - FVector(0.0f, 0.0f, DeckSize.Z * 0.5f);
}

void ACatToySlab::Place(float Phase) { MoveDeck(Decks[0], DeckAt(0, Phase)); }

FString ACatToySlab::Describe() const
{
	return FString::Printf(TEXT("phase %.2f shown %.2f %s"), TruePhase(), ShownPhase, Clock.bRunning ? TEXT("running") : TEXT("waiting"));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyLift
// ══════════════════════════════════════════════════════════════════════════

ACatToyLift::ACatToyLift()
{
	Basket = Part(TEXT("Basket"), Root, CubeMesh, FVector::ZeroVector, FVector(150.0f, 130.0f, 8.0f), Yellow, true);
	Cradle = Part(TEXT("Cradle"), Root, CubeMesh, FVector::ZeroVector, FVector(240.0f, 150.0f, 8.0f), Orange, true);
	Decks.Add(Basket);
	Decks.Add(Cradle);
	Beam = Part(TEXT("Beam"), Root, CubeMesh, FVector::ZeroVector, FVector(40.0f, 12.0f, 12.0f), Dark, false);
	Lamp = Part(TEXT("Lamp"), Root, CylinderMesh, FVector::ZeroVector, FVector(22.0f, 22.0f, 22.0f), Red, false);
	for (int32 i = 0; i < 2; ++i)
	{
		Ropes.Add(Part(*FString::Printf(TEXT("Rope%d"), i), Root, CylinderMesh, FVector::ZeroVector, FVector(4.0f, 4.0f, 100.0f), Pale, false));
		Pulleys.Add(Part(*FString::Printf(TEXT("Pulley%d"), i), Root, CylinderMesh, FVector::ZeroVector, FVector(46.0f, 46.0f, 10.0f), Dark, false));
		Pulleys[i]->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
	}
}

FVector ACatToyLift::DeckAt(int32 Deck, float Phase) const
{
	const float A = Ease(Phase / FMath::Max(StrokeSeconds, 0.1f));
	const float Down = bNobodyRides ? 14.0f : Stroke;
	const FVector Top = Deck == 0 ? BasketAt - FVector(0.0f, 0.0f, Down * A) : CradleAt + FVector(0.0f, 0.0f, Stroke * A);
	return Top - FVector(0.0f, 0.0f, 4.0f);
}

float ACatToyLift::RopeY(int32 Deck) const
{
	return Decks[Deck]->GetRelativeScale3D().Y * 50.0f - 5.0f;   // at the back edge, out of the cat's way
}

void ACatToyLift::Place(float Phase)
{
	for (int32 i = 0; i < 2; ++i)
	{
		const FVector At = DeckAt(i, Phase);
		MoveDeck(Decks[i], At);
		const float Len = FMath::Max(BeamHeight - At.Z, 1.0f);
		Ropes[i]->SetRelativeLocation(FVector(At.X, At.Y + RopeY(i), At.Z + Len * 0.5f));
		Ropes[i]->SetRelativeScale3D(FVector(0.04f, 0.04f, Len / 100.0f));
	}
}

void ACatToyLift::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Pulleys[0]->SetRelativeLocation(FVector(BasketAt.X, BasketAt.Y + RopeY(0), BeamHeight));
	Pulleys[1]->SetRelativeLocation(FVector(CradleAt.X, CradleAt.Y + RopeY(1), BeamHeight));
	const FVector Across(CradleAt.X - BasketAt.X, CradleAt.Y - BasketAt.Y, 0.0f);
	Beam->SetRelativeLocation(FVector(BasketAt.X, BasketAt.Y, BeamHeight + 14.0f) + Across * 0.5f);
	Beam->SetRelativeRotation(Across.Rotation());
	Beam->SetRelativeScale3D(FVector((Across.Size() + 60.0f) / 100.0f, 0.12f, 0.12f));
	Lamp->SetRelativeLocation(FVector(BasketAt.X, BasketAt.Y, BeamHeight + 32.0f) + Across * 0.5f);
	Place(0.0f);
}

void ACatToyLift::ServerDecide()
{
	Load = 0.0f;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (StandsOn(*It, Basket)) Load += 1.0f;
	}
	TArray<ACatLooseProp*> Props;
	FreeProps(Props);
	const FVector Half = Basket->GetRelativeScale3D() * 50.0f;
	for (const ACatLooseProp* P : Props)
	{
		const FVector L = GetActorTransform().InverseTransformPosition(P->GetBodyCentre()) - Basket->GetRelativeLocation();
		if (FMath::Abs(L.X) < Half.X && FMath::Abs(L.Y) < Half.Y && L.Z > 0.0f && L.Z < 90.0f) Load += P->Weight;
	}
	bEmptied |= Load < 0.05f;   // a rider brought back up by a reset has to get in again
	if (!bWants && bEmptied && Load >= TripLoad)
	{
		bWants = true;   // the brake is off: it finishes whatever the cat does next
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV lift '%s' let go under %.2f cats"), *GetName(), Load);
	}
}

void ACatToyLift::ServerReset()
{
	bWants   = false;
	bEmptied = false;
	ServerSet(0.0f, false, true);
}

void ACatToyLift::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const int8 Want = ShownPhase >= StrokeSeconds - 0.01f ? 1 : 0;
	if (Want != LampShown)
	{
		LampShown = Want;
		Recolor(Lamp, Want ? Green : Red, 1.5f);
	}
}

FString ACatToyLift::Describe() const
{
	return FString::Printf(TEXT("load %.2f, phase %.2f of %.1f shown %.2f, %s"), Load, TruePhase(), StrokeSeconds, ShownPhase,
		Clock.bRunning ? TEXT("moving") : bWants ? TEXT("finished or waiting") : TEXT("braked"));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyStriker — X is along the wall, Y into the wall. The pad, then the pipe, then the lid.
// ══════════════════════════════════════════════════════════════════════════

ACatToyStriker::ACatToyStriker()
{
	Pad = Part(TEXT("Pad"), Root, CubeMesh, FVector(0.0f, 0.0f, PadTop * 0.5f), FVector(240.0f, 150.0f, PadTop), Yellow, true);
	Part(TEXT("Link"), Root, CubeMesh, FVector(185.0f, 40.0f, 3.0f), FVector(170.0f, 14.0f, 6.0f), Dark, true);
	// The gauge: a bare column of water before a plate, so it is seen from the shelves as well as from the front.
	Part(TEXT("PipeBack"), Root, CubeMesh, FVector(270.0f, 78.0f, PipeTop * 0.5f), FVector(60.0f, 6.0f, PipeTop), Dark, true);
	Water = Part(TEXT("Water"), Root, CylinderMesh, FVector(270.0f, 56.0f, 5.0f), FVector(36.0f, 36.0f, 10.0f), WaterColor, false);
	for (int32 i = 0; i < 2; ++i)
	{
		Brass.Add(Part(*FString::Printf(TEXT("Brass%d"), i), Root, CylinderMesh, FVector(270.0f, 52.0f, 0.0f), FVector(66.0f, 66.0f, 7.0f), BrassColor, false));
	}
	Mark = Part(TEXT("Mark"), Root, CylinderMesh, FVector(270.0f, 56.0f, 12.0f), FVector(46.0f, 46.0f, 12.0f), Pale, false);
	Part(TEXT("Link2"), Root, CubeMesh, FVector(350.0f, 40.0f, 3.0f), FVector(110.0f, 14.0f, 6.0f), Dark, true);
	Lid = Part(TEXT("Lid"), Root, CubeMesh, FVector(460.0f, 0.0f, 1.5f), FVector(130.0f, 130.0f, 3.0f), Red, false);   // seen, not felt: nothing dragged onto it can catch on its edge
	Jet = Part(TEXT("Jet"), Root, CylinderMesh, FVector(460.0f, 0.0f, 0.0f), FVector(60.0f, 60.0f, 10.0f), WaterColor, false);
	Jet->SetVisibility(false);
	Lamp = Part(TEXT("Lamp"), Root, CylinderMesh, FVector(270.0f, 60.0f, PipeTop + 14.0f), FVector(30.0f, 30.0f, 22.0f), Red, false);
}

void ACatToyStriker::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyStriker, Strike);
	DOREPLIFETIME(ACatToyStriker, bCaught);
}

void ACatToyStriker::ServerReset()
{
	Strike     = FCatToyStrike();
	bCaught    = false;
	bUnsettled = false;
}

float ACatToyStriker::LidLoad(TArray<ACatBase*>* Cats, TArray<ACatLooseProp*>* Props) const
{
	float Load = 0.0f;
	const auto Over = [this](const FVector& W)
	{
		const FVector L = GetActorTransform().InverseTransformPosition(W) - FVector(460.0f, 0.0f, 0.0f);
		return FMath::Abs(L.X) < 72.0f && FMath::Abs(L.Y) < 72.0f && L.Z > -4.0f && L.Z < 110.0f;
	};
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (!OnGround(*It)) continue;
		FVector Feet = It->GetActorLocation();
		Feet.Z = FeetZ(*It);
		if (Over(Feet)) { Load += 1.0f; if (Cats) Cats->Add(*It); }
	}
	TArray<ACatLooseProp*> Free;
	FreeProps(Free);
	for (ACatLooseProp* P : Free)
	{
		if (Over(P->GetBodyCentre())) { Load += P->Weight; if (Props) Props->Add(P); }
	}
	return Load;
}

void ACatToyStriker::ServerLanded(ACatBase* Cat, float Height)
{
	if (Height < 30.0f) return;   // walking on and off, small hops: it must not make the pad deaf to the real one
	const double Now = ServerNow();
	LastHeight = Height;
	if (bUnsettled && Now - Strike.At <= TogetherSeconds)
	{
		// Together: the better jump counts whole, the other adds its share.
		const float Best = FMath::Max(Strike.Peak, Height), Other = FMath::Min(Strike.Peak, Height);
		Strike.Peak = Best + Other * TogetherShare;
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV striker: '%s' lands with it from %.0f: the water goes to %.0f"), *Cat->GetName(), Height, Strike.Peak);
	}
	else if (!bUnsettled && (Now - Strike.At > 1.1 || Height > Strike.Peak + 20.0f))
	{
		Strike.Peak = Height;
		Strike.At   = Now;
		bUnsettled  = true;
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV striker: '%s' lands from %.0f cm"), *Cat->GetName(), Height);
	}
	else return;
	ForceNetUpdate();
}

void ACatToyStriker::ServerSettle()
{
	bUnsettled = false;
	const TCHAR* What = TEXT("falls short");
	if (Strike.Peak >= BandLow)
	{
		TArray<ACatBase*> Cats;
		TArray<ACatLooseProp*> Props;
		const float Load = LidLoad(&Cats, &Props);
		if (Strike.Peak <= BandHigh)
		{
			bCaught = true;
			What = TEXT("CAUGHT in the brass");
		}
		else if (Load >= LidHoldLoad)
		{
			bCaught = true;
			What = TEXT("CAUGHT: the lid was held down");
		}
		else
		{
			What = TEXT("too much: the lid blows");
			Strike.BlewAt = ServerNow();
			const float Up = LidThrow + FMath::Min(Strike.Peak - BandHigh, 120.0f) * 1.2f;
			for (ACatBase* C : Cats) ServerLaunchCat(C, FVector(0.0f, 0.0f, Up) - GetActorRightVector() * 60.0f);
			for (const ACatLooseProp* P : Props) PushProp(P, FVector(FMath::FRandRange(-60.0f, 60.0f), FMath::FRandRange(-60.0f, 60.0f), Up * 0.65f));
		}
	}
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV striker: %.0f %s"), Strike.Peak, What);
}

float ACatToyStriker::WaterNow() const
{
	const float T = float(ServerNow() - Strike.At);
	const float Peak = FMath::Min(Strike.Peak, PipeTop);
	if (T < 0.0f || T > 2.4f) return 0.0f;
	if (T < RiseTime) return Peak * FMath::Sin(T / RiseTime * HALF_PI);
	return Peak * (1.0f - Ease((T - RiseTime - 0.25f) / 0.9f));
}

void ACatToyStriker::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority())
	{
		const float Floor = GetActorLocation().Z + PadTop;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			ACatBase* Cat = *It;
			FAir& A = Air.FindOrAdd(Cat);
			const float Z = FeetZ(Cat);
			if (Climbing(Cat))
			{
				A.Apex = Z;      // a climb is not a fall
				A.bAir = true;
			}
			else if (!OnGround(Cat))
			{
				A.Apex = A.bAir ? FMath::Max(A.Apex, Z) : Z;
				A.bAir = true;
			}
			else
			{
				if (A.bAir && Cat->GetMovementBaseObject() == Pad) ServerLanded(Cat, FMath::Max(A.Apex - Floor, 0.0f));
				A.bAir = false;
				A.Apex = Z;
			}
		}
		if (bUnsettled && ServerNow() - Strike.At >= RiseTime) ServerSettle();
	}

	// ── What every machine shows ──
	const double Now = ServerNow();
	const float H = FMath::Max(WaterNow(), bCaught ? 0.5f * (BandLow + BandHigh) : 10.0f);
	Water->SetRelativeLocation(FVector(270.0f, 56.0f, H * 0.5f));
	Water->SetRelativeScale3D(FVector(0.36f, 0.36f, H / 100.0f));
	MarkShown = FMath::FInterpTo(MarkShown, FMath::Max(H, 12.0f), DeltaTime, 30.0f);
	Mark->SetRelativeLocation(FVector(270.0f, 56.0f, MarkShown));
	// Two brass rings: the water has to stop between them.
	Brass[0]->SetRelativeLocation(FVector(270.0f, 56.0f, BandLow));
	Brass[1]->SetRelativeLocation(FVector(270.0f, 56.0f, BandHigh));
	const float Press = FMath::Clamp(1.0f - float(Now - Strike.At) / 0.35f, 0.0f, 1.0f) * (Now >= Strike.At ? 1.0f : 0.0f);
	Pad->SetRelativeScale3D(FVector(2.4f, 1.5f, (PadTop - 3.0f * Press) / 100.0f));

	const float B = float(Now - Strike.BlewAt);
	const bool bBlown = B >= 0.0f && B < 1.6f;
	// The lid is hinged at its far edge: up it goes, and slams.
	const float Open = bBlown ? 75.0f * FMath::Min(B / 0.12f, 1.0f) * (1.0f - Ease((B - 0.7f) / 0.6f)) : 0.0f;
	const float Rad = FMath::DegreesToRadians(Open);
	Lid->SetRelativeRotation(FRotator(0.0f, 0.0f, Open));
	Lid->SetRelativeLocation(FVector(460.0f, 65.0f - 65.0f * FMath::Cos(Rad), 1.5f + 65.0f * FMath::Sin(Rad)));
	Jet->SetVisibility(bBlown && B < 1.0f);
	if (bBlown)
	{
		const float J = FMath::Max(260.0f * FMath::Sin(FMath::Clamp(B, 0.0f, 1.0f) * PI), 1.0f);
		Jet->SetRelativeLocation(FVector(460.0f, 0.0f, J * 0.5f));
		Jet->SetRelativeScale3D(FVector(0.6f, 0.6f, J / 100.0f));
	}
	if (int8(bCaught) != LampShown)
	{
		LampShown = bCaught;
		Recolor(Lamp, bCaught ? Green : Red, 1.5f);
	}
}

FString ACatToyStriker::Describe() const
{
	return FString::Printf(TEXT("last fall %.0f, peak %.0f, lid load %.2f, %s"), LastHeight, Strike.Peak, LidLoad(), bCaught ? TEXT("caught") : TEXT("open"));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyTank — X along the shelf, Y towards it. The scoop is at -X, the pedal before it.
// ══════════════════════════════════════════════════════════════════════════

ACatToyTank::ACatToyTank()
{
	constexpr float T = 8.0f;
	Part(TEXT("Floor"), Root, CubeMesh, FVector(0.0f, 0.0f, 2.0f), FVector(2 * HalfX, 2 * HalfY, 4.0f), Dark, true);
	Part(TEXT("Back"), Root, CubeMesh, FVector(0.0f, HalfY + T / 2, WallTop / 2), FVector(2 * HalfX + 2 * T, T, WallTop), Steel, true);
	Part(TEXT("EndL"), Root, CubeMesh, FVector(-HalfX - T / 2, 0.0f, WallTop / 2), FVector(T, 2 * HalfY, WallTop), Steel, true);
	Part(TEXT("EndR"), Root, CubeMesh, FVector(HalfX + T / 2, 0.0f, WallTop / 2), FVector(T, 2 * HalfY, WallTop), Steel, true);
	// The front is glass: posts and a rail are drawn, the pane is only felt.
	UStaticMeshComponent* Pane = Part(TEXT("Front"), Root, CubeMesh, FVector(0.0f, -HalfY - T / 2, WallTop / 2), FVector(2 * HalfX + 2 * T, T, WallTop), Pale, true);
	Pane->SetVisibility(false);
	Part(TEXT("Rail"), Root, CubeMesh, FVector(0.0f, -HalfY - T / 2, WallTop - 3.0f), FVector(2 * HalfX + 2 * T, T, 6.0f), Steel, false);
	Part(TEXT("Sill"), Root, CubeMesh, FVector(0.0f, -HalfY - T / 2, 6.0f), FVector(2 * HalfX + 2 * T, T, 12.0f), Steel, false);
	WaterBox = Part(TEXT("Water"), Root, CubeMesh, FVector(0.0f, 0.0f, 20.0f), FVector(2 * HalfX - 2, 2 * HalfY - 2, 40.0f), WaterColor, false);
	WaterBox->SetCastShadow(false);

	Fork = Part(TEXT("Fork"), Root, CubeMesh, FVector(-HalfX + 34.0f, 0.0f, 10.0f), FVector(60.0f, 90.0f, 6.0f), Yellow, false);
	Pedal = Part(TEXT("Pedal"), Root, CubeMesh, FVector(-HalfX - 20.0f, -HalfY - 90.0f, 4.0f), FVector(140.0f, 110.0f, 8.0f), Yellow, true);

	// The gauge: a pipe mouth that rides the water beside one that does not.
	const float GX = HalfX + 60.0f;
	Part(TEXT("Post"), Root, CubeMesh, FVector(GX, 0.0f, 120.0f), FVector(8.0f, 8.0f, 240.0f), Dark, true);
	Pipe = Part(TEXT("Pipe"), Root, CylinderMesh, FVector(GX - 40.0f, -30.0f, PipeBase), FVector(26.0f, 26.0f, 60.0f), WaterColor, false);
	Pipe->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));
	Mouth = Part(TEXT("Mouth"), Root, CylinderMesh, FVector(GX + 35.0f, -30.0f, PipeBase), FVector(26.0f, 26.0f, 70.0f), BrassColor, false);
	Mouth->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));
	Collar = Part(TEXT("Collar"), Root, CylinderMesh, FVector(GX + 60.0f, -30.0f, PipeBase), FVector(36.0f, 36.0f, 16.0f), Yellow, false);
	Collar->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));
	Lamp = Part(TEXT("Lamp"), Root, CylinderMesh, FVector(GX, 0.0f, 252.0f), FVector(26.0f, 26.0f, 22.0f), Red, false);
}

void ACatToyTank::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyTank, Units);
	DOREPLIFETIME(ACatToyTank, ScoopAt);
	DOREPLIFETIME(ACatToyTank, bJoined);
}

void ACatToyTank::ServerReset()
{
	bJoined = false;
	Held    = 0.0f;
	ScoopAt = -100.0;
}

bool ACatToyTank::Inside(const FVector& World, float Above) const
{
	const FVector L = GetActorTransform().InverseTransformPosition(World);
	return FMath::Abs(L.X) < HalfX && FMath::Abs(L.Y) < HalfY && L.Z > -10.0f && L.Z < WallTop + Above;
}

void ACatToyTank::ServerFloat(float DeltaTime, const TArray<ACatLooseProp*>& InTank)
{
	// Water is a few pushes a frame on the server's copies; everyone else follows those.
	const float Dt = FMath::Min(DeltaTime, 0.05f);
	const float Surface = GetActorLocation().Z + WaterBase + WaterPerUnit * Units;
	const FVector ToScoop = -GetActorForwardVector();
	for (const ACatLooseProp* P : InTank)
	{
		// Its size as first seen: the bounds of a body that has turned over are larger than the body.
		float& R = HalfHeight.FindOrAdd(P, 0.0f);
		if (R <= 0.0f) R = FMath::Max(FMath::Min(P->GetBody()->Bounds.BoxExtent.GetMin() * 1.0f, 40.0f), 5.0f);
		const FVector C = P->GetBodyCentre();
		const float In = FMath::Clamp((Surface - (C.Z - R)) / (2.0f * R), 0.0f, 1.0f);
		if (In <= 0.0f) continue;
		const FVector V = P->GetBody()->GetPhysicsLinearVelocity();
		FVector A(0.0f, 0.0f, 980.0f * 1.7f * In);
		A += -V * (4.0f * In) + ToScoop * (70.0f * In);
		PushProp(P, A * Dt);
	}
}

void ACatToyTank::ServerScoop(const TArray<ACatLooseProp*>& InTank, const TArray<ACatBase*>& CatsIn)
{
	ScoopAt = ServerNow();
	ForceNetUpdate();
	// Whatever is nearest the fork flies. That may be a friend.
	const auto Along = [this](const FVector& W) { return float(GetActorTransform().InverseTransformPosition(W).X); };
	ACatLooseProp* Best = nullptr;
	ACatBase* BestCat = nullptr;
	float BestX = 20.0f;
	for (ACatLooseProp* P : InTank) { const float X = Along(P->GetBodyCentre()); if (X < BestX) { BestX = X; Best = P; } }
	for (ACatBase* C : CatsIn) { const float X = Along(C->GetActorLocation()); if (X < BestX) { BestX = X; BestCat = C; Best = nullptr; } }

	const FVector To = GetActorTransform().TransformPosition(ThrowTo);
	if (BestCat)
	{
		FVector Side = To - BestCat->GetActorLocation();
		Side.Z = 0.0f;
		ServerLaunchCat(BestCat, Side * 0.55f + FVector(0.0f, 0.0f, 850.0f));
	}
	else if (Best)
	{
		const FVector From = Best->GetBodyCentre();
		const FVector Want = (To - From) / ThrowSeconds + FVector(0.0f, 0.0f, 0.5f * 980.0f * ThrowSeconds);
		PushProp(Best, Want - Best->GetBody()->GetPhysicsLinearVelocity());
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV tank: the scoop throws %s"), BestCat ? *BestCat->GetName() : Best ? *Best->GetName() : TEXT("nothing"));
}

void ACatToyTank::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority())
	{
		TArray<ACatLooseProp*> Free, InTank;
		TArray<ACatBase*> CatsIn;
		FreeProps(Free);
		float Sum = 0.0f;
		for (ACatLooseProp* P : Free) if (Inside(P->GetBodyCentre(), 5.0f)) { InTank.Add(P); Sum += P->Weight; }

		bool bPress = false;
		TSet<TWeakObjectPtr<ACatBase>> Now;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			if (Inside(It->GetActorLocation(), 0.0f)) { CatsIn.Add(*It); Sum += 1.0f; }
			if (OnGround(*It) && It->GetMovementBaseObject() == Pedal)
			{
				Now.Add(*It);
				bPress |= !OnPedal.Contains(*It);      // only stepping on counts, not standing
			}
		}
		OnPedal = MoveTemp(Now);
		Units = Sum;
		ServerFloat(DeltaTime, InTank);
		if (bPress && ServerNow() - ScoopAt > 0.6) ServerScoop(InTank, CatsIn);

		const bool bLevel = FMath::Abs(Units - Target) <= Tolerance && ServerNow() - ScoopAt > 0.6;
		Held = bLevel ? Held + FMath::Min(DeltaTime, 0.1f) : 0.0f;
		if (!bJoined && Held >= HoldSeconds)
		{
			bJoined = true;
			ForceNetUpdate();
			UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV tank: the pipes meet at %.2f"), Units);
		}
	}

	// ── What every machine shows ──
	ShownUnits = FMath::FInterpTo(ShownUnits, Units, DeltaTime, 4.0f);
	const float Level = WaterBase + WaterPerUnit * ShownUnits;
	WaterBox->SetRelativeLocation(FVector(0.0f, 0.0f, Level * 0.5f));
	WaterBox->SetRelativeScale3D(FVector((2 * HalfX - 2) / 100.0f, (2 * HalfY - 2) / 100.0f, Level / 100.0f));
	const float Bob = 1.2f * FMath::Sin(float(GetWorld()->GetTimeSeconds()) * 2.3f);
	const float MouthZ = PipeBase + PipePerUnit * Target;
	const float RideZ = bJoined ? MouthZ : PipeBase + PipePerUnit * FMath::Min(ShownUnits, 5.0f) + Bob;
	FVector L = Pipe->GetRelativeLocation();   L.Z = RideZ;  Pipe->SetRelativeLocation(L);
	L = Mouth->GetRelativeLocation();          L.Z = MouthZ; Mouth->SetRelativeLocation(L);
	L = Collar->GetRelativeLocation();         L.Z = MouthZ; L.X = FMath::FInterpTo(L.X, HalfX + (bJoined ? 58.0f : 125.0f), DeltaTime, 9.0f); Collar->SetRelativeLocation(L);

	const float S = float(ServerNow() - ScoopAt);
	const float Swing = S >= 0.0f && S < 0.8f ? FMath::Sin(FMath::Min(S / 0.12f, 1.0f) * HALF_PI) * (1.0f - Ease((S - 0.2f) / 0.6f)) : 0.0f;
	Fork->SetRelativeRotation(FRotator(-65.0f * Swing, 0.0f, 0.0f));
	Fork->SetRelativeLocation(FVector(-HalfX + 34.0f, 0.0f, 10.0f + 40.0f * Swing));
	Pedal->SetRelativeScale3D(FVector(1.4f, 1.1f, (8.0f - 4.0f * Swing) / 100.0f));
	if (int8(bJoined) != LampShown)
	{
		LampShown = bJoined;
		Recolor(Lamp, bJoined ? Green : Red, 1.5f);
	}
}

FString ACatToyTank::Describe() const
{
	return FString::Printf(TEXT("%.2f units of %.1f, %s"), Units, Target, bJoined ? TEXT("joined") : TEXT("open"));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyRing
// ══════════════════════════════════════════════════════════════════════════

ACatToyRing::ACatToyRing()
{
	Hang = CreateDefaultSubobject<USceneComponent>(TEXT("Hang"));
	Hang->SetupAttachment(Root);
	Hang->SetRelativeLocation(FVector(0.0f, 0.0f, RingHeight));
	// A ring of short bars: the shape is certain, whatever the engine's torus is.
	constexpr int32 N = 16;
	for (int32 i = 0; i < N; ++i)
	{
		const float A = 2.0f * PI * i / N;
		UStaticMeshComponent* Bar = Part(*FString::Printf(TEXT("Bar%d"), i), Hang, CubeMesh,
			FVector(0.0f, 66.0f * FMath::Cos(A), 66.0f * FMath::Sin(A)), FVector(9.0f, 27.0f, 9.0f), Yellow, false);
		Bar->SetRelativeRotation(FRotator(0.0f, 0.0f, -(FMath::RadiansToDegrees(A) + 90.0f)));
	}
	Part(TEXT("PostL"), Root, CubeMesh, FVector(12.0f, -100.0f, 170.0f), FVector(12.0f, 12.0f, 340.0f), Dark, true);
	Part(TEXT("PostR"), Root, CubeMesh, FVector(12.0f, 100.0f, 170.0f), FVector(12.0f, 12.0f, 340.0f), Dark, true);
	Part(TEXT("Top"), Root, CubeMesh, FVector(12.0f, 0.0f, 340.0f), FVector(12.0f, 212.0f, 12.0f), Dark, true);
	Gate = Part(TEXT("Gate"), Root, CubeMesh, FVector(20.0f, 210.0f, 75.0f), FVector(10.0f, 180.0f, 150.0f), Orange, false);
	Lamp = Part(TEXT("Lamp"), Root, CylinderMesh, FVector(12.0f, 0.0f, 360.0f), FVector(30.0f, 30.0f, 24.0f), Red, false);
}

void ACatToyRing::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyRing, Hits);
	DOREPLIFETIME(ACatToyRing, HitAt);
}

void ACatToyRing::ServerReset() { Hits = 0; HitAt = -100.0; }

void ACatToyRing::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Since = float(ServerNow() - HitAt);
	if (HasAuthority())
	{
		TArray<ACatLooseProp*> Free;
		FreeProps(Free);
		const FTransform T(GetActorQuat(), RingCentre());
		TMap<TWeakObjectPtr<ACatLooseProp>, FVector> Is;
		for (ACatLooseProp* P : Free)
		{
			if (!P->ActorHasTag(BallTag)) continue;
			const FVector L = T.InverseTransformPosition(P->GetBodyCentre());
			const FVector* W = Was.Find(P);
			Is.Add(P, L);
			// Through the hole between this tick and the last, either way.
			if (W && FVector::DistSquared(*W, L) < FMath::Square(250.0f) && (W->X < 0.0f) != (L.X < 0.0f))
			{
				const float A = W->X / (W->X - L.X);
				const FVector At = FMath::Lerp(*W, L, A);
				if (FVector2D(At.Y, At.Z).Size() <= HoleRadius && Since > 3.0f)
				{
					++Hits;
					HitAt = ServerNow();
					ForceNetUpdate();
					UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV ring: '%s' through the hole, %.0f off its middle (%d)"), *P->GetName(), FVector2D(At.Y, At.Z).Size(), Hits);
				}
			}
		}
		Was = MoveTemp(Is);
	}

	// Hit: the ring drops and swings, then is wound up again. The gate shuts for good.
	float Drop = 0.0f, Swing = 0.0f;
	if (Since >= 0.0f && Since < 3.0f)
	{
		Drop  = 110.0f * FMath::Min(FMath::Square(Since / 0.3f), 1.0f) * (1.0f - Ease((Since - 2.0f) / 0.9f));
		Swing = 40.0f * FMath::Exp(-1.6f * Since) * FMath::Sin(Since * 9.0f);
	}
	Hang->SetRelativeLocation(FVector(0.0f, 0.0f, RingHeight - Drop));
	Hang->SetRelativeRotation(FRotator(Swing, 0.0f, 0.0f));
	GateShown = FMath::FInterpTo(GateShown, Hits > 0 ? 1.0f : 0.0f, DeltaTime, 4.0f);
	Gate->SetRelativeLocation(FVector(20.0f, 210.0f - 210.0f * GateShown, 75.0f));
	if (int8(Hits > 0) != LampShown)
	{
		LampShown = Hits > 0;
		Recolor(Lamp, LampShown ? Green : Red, 1.5f);
	}
}

FString ACatToyRing::Describe() const { return FString::Printf(TEXT("%d hit(s)"), Hits); }

// ══════════════════════════════════════════════════════════════════════════
// ACatToyLauncher — the dish is over the pivot, the barrel points along +X of Turn.
// ══════════════════════════════════════════════════════════════════════════

ACatToyLauncher::ACatToyLauncher()
{
	Part(TEXT("Foot"), Root, CylinderMesh, FVector(0.0f, 0.0f, 2.0f), FVector(130.0f, 130.0f, 4.0f), Dark, true);
	Turn = CreateDefaultSubobject<USceneComponent>(TEXT("Turn"));
	Turn->SetupAttachment(Root);
	Turn->SetRelativeLocation(FVector(0.0f, 0.0f, 4.0f));
	const auto Swattable = [](UStaticMeshComponent* C)
	{
		C->SetCollisionObjectType(ECC_PhysicsBody);    // the swat's sweep looks for this
		return C;
	};
	Part(TEXT("Dish"), Turn, CylinderMesh, FVector(0.0f, 0.0f, 2.0f), FVector(70.0f, 70.0f, 4.0f), Steel, true);
	Swattable(Part(TEXT("Back"), Turn, CubeMesh, FVector(-36.0f, 0.0f, 9.0f), FVector(8.0f, 56.0f, 18.0f), Orange, true));
	Swattable(Part(TEXT("Front"), Turn, CubeMesh, FVector(36.0f, 0.0f, 5.0f), FVector(8.0f, 56.0f, 10.0f), Orange, true));
	for (int32 i = 0; i < 2; ++i)
	{
		const float Y = i ? 30.0f : -30.0f;
		Swattable(Part(*FString::Printf(TEXT("Side%d"), i), Turn, CubeMesh, FVector(0.0f, Y, 6.0f), FVector(64.0f, 6.0f, 12.0f), Orange, true));
		UStaticMeshComponent* Bar = Swattable(Part(*FString::Printf(TEXT("Barrel%d"), i), Turn, CubeMesh, FVector(82.0f, Y, 38.0f), FVector(120.0f, 8.0f, 16.0f), Orange, true));
		Bar->SetRelativeRotation(FRotator(Elevation, 0.0f, 0.0f));
		Swattable(Part(*FString::Printf(TEXT("Leg%d"), i), Turn, CubeMesh, FVector(118.0f, Y, 27.0f), FVector(8.0f, 8.0f, 54.0f), Dark, true));
	}
	Kick = CreateDefaultSubobject<USceneComponent>(TEXT("Kick"));
	Kick->SetupAttachment(Turn);
	Part(TEXT("Kicker"), Kick, CubeMesh, FVector(-28.0f, 0.0f, 14.0f), FVector(6.0f, 40.0f, 20.0f), Yellow, false);
}

void ACatToyLauncher::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyLauncher, Yaw);
	DOREPLIFETIME(ACatToyLauncher, FireAt);
}

void ACatToyLauncher::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority())
	{
		Yaw = StartYaw;
		OnTakePointDamage.AddDynamic(this, &ACatToyLauncher::OnSwatted);
	}
	ShownYaw = Yaw;
}

void ACatToyLauncher::ServerReset()
{
	Yaw    = StartYaw;
	FireAt = -100.0;
	Loaded.Reset();
	LoadedFor = 0.0f;
	InFlight.Reset();
}

FVector ACatToyLauncher::DishAt() const { return Turn->GetComponentLocation(); }

void ACatToyLauncher::OnSwatted(AActor*, float, AController*, FVector HitLocation, UPrimitiveComponent*, FName, FVector, const UDamageType*, AActor* DamageCauser)
{
	if (!DamageCauser) return;
	// It turns away from the cat: struck before the pivot it goes the way the paw pushed, struck behind it the other end does.
	const FVector Axis = GetActorQuat().RotateVector(FRotator(0.0f, Yaw, 0.0f).Vector());
	const FVector ToCat = DamageCauser->GetActorLocation() - DishAt();
	const float Side = float(Axis.X * ToCat.Y - Axis.Y * ToCat.X);
	const bool bAhead = FVector::DotProduct(HitLocation - DishAt(), Axis) > -20.0f;
	const float Way = (Side > 0.0f) == bAhead ? -1.0f : 1.0f;
	Yaw = FMath::Clamp(Yaw + Way * YawStep, -YawLimit, YawLimit);
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV launcher turned to %.0f by '%s'"), Yaw, *DamageCauser->GetName());
}

float ACatToyLauncher::FireSpeed(const FVector& From) const
{
	if (!Ring) return 1100.0f;
	const FVector To = Ring->RingCentre() - From;
	const float D = To.Size2D(), E = FMath::DegreesToRadians(Elevation);
	const float Below = D * FMath::Tan(E) - To.Z;
	return Below > 5.0f ? FMath::Sqrt(980.0f * D * D / (2.0f * FMath::Square(FMath::Cos(E)) * Below)) : 1100.0f;
}

void ACatToyLauncher::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (HasAuthority())
	{
		TArray<ACatLooseProp*> Free;
		FreeProps(Free);
		ACatLooseProp* In = nullptr;
		// Only with a cat beside it: a straight shot comes back off the wall into the dish, and would fire itself for ever.
		// And not while one leans over it: the ball would hit that cat and go anywhere. Step back, and it fires.
		bool bAttended = false, bLeaning = false;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			const float D = FVector::Dist2D(It->GetActorLocation(), DishAt());
			bAttended |= D < 260.0f;
			bLeaning  |= D < 72.0f && FMath::Abs(It->GetActorLocation().Z - DishAt().Z) < 90.0f;
		}
		for (ACatLooseProp* P : Free)
		{
			if (!bAttended || !P->ActorHasTag(BallTag)) continue;
			const FVector L = P->GetBodyCentre() - DishAt();
			if (L.Size2D() < 28.0f && L.Z > 0.0f && L.Z < 24.0f) { In = P; break; }
		}
		if (In != Loaded.Get()) { Loaded = In; LoadedFor = 0.0f; }
		else if (In && ServerNow() - FireAt > 0.8)
		{
			LoadedFor = bLeaning ? 0.0f : LoadedFor + FMath::Min(DeltaTime, 0.1f);
			if (LoadedFor >= LoadSeconds)
			{
				const FVector From = In->GetBodyCentre();
				const FVector Flat = GetActorQuat().RotateVector(FRotator(0.0f, Yaw, 0.0f).Vector());
				const float E = FMath::DegreesToRadians(Elevation), Speed = FireSpeed(From);
				const FVector V = (Flat * FMath::Cos(E) + FVector(0.0f, 0.0f, FMath::Sin(E))) * Speed;
				PushProp(In, V - In->GetBody()->GetPhysicsLinearVelocity());
				FireAt = ServerNow();
				ForceNetUpdate();
				++Shots;
				InFlight.Add({ In, From, FireAt });
				Loaded.Reset();
				LoadedFor = 0.0f;
				UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV launcher fires '%s' at %.0f cm/s, yaw %.0f"), *In->GetName(), Speed, Yaw);
			}
		}

		// A ball in the air that meets a cat knocks it over its own feet.
		for (int32 i = InFlight.Num() - 1; i >= 0; --i)
		{
			FShot& S = InFlight[i];
			ACatLooseProp* Ball = S.Ball.Get();
			const double Age = ServerNow() - S.At;
			// Only while it really flies: not in a mouth, not rolling to rest.
			if (!Ball || Age > 2.0 || !Free.Contains(Ball) || (Age > 0.15 && Ball->GetBody()->GetPhysicsLinearVelocity().Size() < 350.0f)) { InFlight.RemoveAt(i); continue; }
			const FVector At = Ball->GetBodyCentre();
			ACatBase* Struck = nullptr;
			for (TActorIterator<ACatBase> It(GetWorld()); It && Age > 0.12; ++It)
			{
				if (FMath::PointDistToSegment(It->GetActorLocation(), S.Was, At) < 42.0f) { Struck = *It; break; }
			}
			if (Struck)
			{
				const FVector Dir = (At - S.Was).GetSafeNormal2D();
				if (UCatImpactResponseComponent* R = Struck->FindComponentByClass<UCatImpactResponseComponent>()) R->ReportSwatImpact(nullptr, Dir);
				ServerLaunchCat(Struck, Dir * 320.0f + FVector(0.0f, 0.0f, 260.0f));
				InFlight.RemoveAt(i);
				continue;
			}
			S.Was = At;
		}
	}

	// The barrel swings to its new place and rocks.
	float Left = FMath::Min(DeltaTime, 0.1f);
	while (Left > 0.0f)
	{
		const float D = FMath::Min(Left, 1.0f / 120.0f);
		YawVelocity += (400.0f * (Yaw - ShownYaw) - 18.0f * YawVelocity) * D;
		ShownYaw += YawVelocity * D;
		Left -= D;
	}
	Turn->SetRelativeRotation(FRotator(0.0f, ShownYaw, 0.0f));
	const float F = float(ServerNow() - FireAt);
	const float K = F >= 0.0f && F < 0.7f ? FMath::Min(F / 0.05f, 1.0f) * (1.0f - Ease((F - 0.12f) / 0.55f)) : 0.0f;
	Kick->SetRelativeLocation(FVector(40.0f * K, 0.0f, 24.0f * K));
}

FString ACatToyLauncher::Describe() const
{
	return FString::Printf(TEXT("yaw %.0f, %d shot(s), %s"), Yaw, Shots, Loaded.IsValid() ? TEXT("loaded") : TEXT("empty"));
}

// ══════════════════════════════════════════════════════════════════════════
// ACatToyButton
// ══════════════════════════════════════════════════════════════════════════

ACatToyButton::ACatToyButton()
{
	Part(TEXT("Stand"), Root, CylinderMesh, FVector(0.0f, 0.0f, 8.0f), FVector(26.0f, 26.0f, 16.0f), Dark, true);
	Cap = Part(TEXT("Cap"), Root, CylinderMesh, FVector(0.0f, 0.0f, 24.0f), FVector(34.0f, 34.0f, 16.0f), Red, true);
	Cap->SetCollisionObjectType(ECC_PhysicsBody);
	Label = CreateDefaultSubobject<UTextRenderComponent>(TEXT("Label"));
	Label->SetupAttachment(Root);
	Label->SetRelativeLocation(FVector(0.0f, 0.0f, 52.0f));
	Label->SetHorizontalAlignment(EHTA_Center);
	Label->SetWorldSize(20.0f);
	Label->SetTextRenderColor(FColor::White);
}

void ACatToyButton::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyButton, PressedAt);
	DOREPLIFETIME(ACatToyButton, bNewSwat);
}

void ACatToyButton::BeginPlay()
{
	Super::BeginPlay();
	if (HasAuthority()) OnTakePointDamage.AddDynamic(this, &ACatToyButton::OnSwatted);
}

void ACatToyButton::OnSwatted(AActor*, float, AController*, FVector, UPrimitiveComponent*, FName, FVector, const UDamageType*, AActor*)
{
	if (ServerNow() - PressedAt < 0.5) return;
	PressedAt = ServerNow();
	if (Action == ECatToyButton::ResetBay)
	{
		ResetBay(GetWorld(), Bay);
	}
	else if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("cat.Swat.FromProp")))
	{
		V->Set(V->GetInt() ? 0 : 1, ECVF_SetByConsole);
	}
	ForceNetUpdate();
}

void ACatToyButton::EndPlay(const EEndPlayReason::Type Reason)
{
	// The switch is the whole game's, not this map's: leaving puts the new swat back. (A bay reset does not, so the
	// same objects can be tried again the old way.)
	if (HasAuthority() && Action == ECatToyButton::SwatOldNew)
	{
		if (IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("cat.Swat.FromProp"))) V->Set(1, ECVF_SetByConsole);
	}
	Super::EndPlay(Reason);
}

void ACatToyButton::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (HasAuthority() && Action == ECatToyButton::SwatOldNew)
	{
		static const IConsoleVariable* V = IConsoleManager::Get().FindConsoleVariable(TEXT("cat.Swat.FromProp"));
		bNewSwat = !V || V->GetInt() != 0;
	}
	const float P = float(ServerNow() - PressedAt);
	Cap->SetRelativeLocation(FVector(0.0f, 0.0f, 24.0f - (P >= 0.0f && P < 0.3f ? 8.0f * (1.0f - P / 0.3f) : 0.0f)));
	const int8 Want = Action == ECatToyButton::ResetBay ? 2 : bNewSwat ? 1 : 0;
	if (Want != Shown)
	{
		Shown = Want;
		Label->SetText(FText::FromString(Want == 2 ? TEXT("RESET") : Want == 1 ? TEXT("SWAT: NEW") : TEXT("SWAT: OLD")));
		Recolor(Cap, Want == 1 ? Green : Want == 0 ? Yellow : Red);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// Console
// ══════════════════════════════════════════════════════════════════════════

static FAutoConsoleCommandWithWorldAndArgs GCatToyReset(TEXT("cat.Toy.Reset"),
	TEXT("Host: put a toy bay back as it was placed. cat.Toy.Reset <Swat|Slab|Lift|Striker|Tank|Launcher>; no name = all of them."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		ACatToy::ResetBay(World, Args.Num() ? FName(*Args[0]) : NAME_None);
	}));

static FAutoConsoleCommandWithWorldAndArgs GCatToyGo(TEXT("cat.Toy.Go"),
	TEXT("Host: put your cat in front of a toy bay. cat.Toy.Go <Swat|Slab|Lift|Striker|Tank|Launcher>."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* PC = World && World->GetNetMode() != NM_Client ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn() || !Args.Num()) return;
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (It->ActorHasTag(FName(*(TEXT("ToyGo_") + Args[0]))))
			{
				PC->GetPawn()->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
				PC->SetControlRotation(It->GetActorRotation());
				return;
			}
		}
	}));

static FAutoConsoleCommandWithWorldAndArgs GCatToyStatus(TEXT("cat.Toy.Status"), TEXT("What every toy is doing, in the log."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
	{
		for (TActorIterator<ACatToy> It(World); It; ++It)
		{
			const FString D = It->Describe();
			if (!D.IsEmpty()) UE_LOG(LogCatVentures, Display, TEXT("[Toy] %s %s: %s"), It->HasAuthority() ? TEXT("SRV") : TEXT("CLI"), *It->GetName(), *D);
		}
	}));
