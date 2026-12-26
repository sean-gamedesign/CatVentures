// CatFront.cpp — see the header.

#include "CatFront.h"
#include "CatBase.h"
#include "CatBoilerRoom.h"
#include "CatLockdownArea.h"
#include "CatPropSyncComponent.h"
#include "CatScaleGate.h"
#include "CatVenturesLog.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"
#include "UObject/ConstructorHelpers.h"

namespace CatFrontSet
{
	const FLinearColor Yellow(0.85f, 0.50f, 0.03f), Dark(0.05f, 0.055f, 0.065f), Steel(0.32f, 0.35f, 0.38f), Pale(0.62f, 0.62f, 0.58f),
		Red(0.80f, 0.02f, 0.01f), Green(0.03f, 0.75f, 0.12f), Shell(0.22f, 0.24f, 0.26f);
	const FName Bay(TEXT("TheFront")), PieceTag(TEXT("FrontPart"));
	const TCHAR* WingName[5] = { TEXT("Cats"), TEXT("Clinic"), TEXT("Below"), TEXT("Dogs"), TEXT("Part") };

	// The shutters: against the hall's face of the front wall, between the columns.
	constexpr float ShutterX[4] = { -337.5f, -112.5f, 112.5f, 337.5f };
	constexpr float LeafY = -4.0f, LeafThick = 8.0f, LeafWide = 164.0f, LeafTop = 392.0f, HeadZ = 415.0f, SlatStep = 24.0f, SignZ = 118.0f, OpenLift = 372.0f;
	constexpr int32 SlatCount = 16;

	// The treadle, and the drive stand before the middle pier. The shaft lies along X; the gap is in its middle.
	constexpr float TreadY = -400.0f, TreadHX = 165.0f, TreadHY = 45.0f;
	const FVector Saddle(0.0f, -62.0f, 34.0f);
	constexpr float GapHalf = 25.0f, BoxLong = 30.0f, CollarOut = 32.0f, SeatReachX = 56.0f, SeatReachY = 84.0f, SeatReachZ = 80.0f;

	constexpr float StrokeTime = 1.4f, SeatTime = 0.4f, OpenEach = 0.45f, OpenTime = 3.8f;

	float Ease(float A) { A = FMath::Clamp(A, 0.0f, 1.0f); return A * A * (3.0f - 2.0f * A); }
	/** Out, a moment there, and back: 0..1..0 over a stroke. */
	float Stroke(float T) { return T <= 0.0f || T >= StrokeTime ? 0.0f : T < 0.45f ? Ease(T / 0.45f) : T < 0.75f ? 1.0f : Ease((StrokeTime - T) / (StrokeTime - 0.75f)); }
	/** A shutter let go: a shudder, a jerk up, a small bounce. 0..1 */
	float Freed(float T)
	{
		if (T < 0.35f) return 0.04f * FMath::Abs(FMath::Sin(T * 45.0f));
		T -= 0.35f;
		return 1.0f - FMath::Exp(-7.0f * T) * FMath::Cos(9.0f * T);
	}
	float FeetZ(const ACatBase* Cat) { return Cat->GetActorLocation().Z - Cat->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); }
}

// ══════════════════════════════════════════════════════════════════════════
// The signs
// ══════════════════════════════════════════════════════════════════════════

void CatFrontArt::Emblem(UInstancedStaticMeshComponent* Cubes, UInstancedStaticMeshComponent* Discs, UInstancedStaticMeshComponent* Back,
	const FTransform& At, ECatFrontWing Wing, float Size, float Distance)
{
	const auto Put = [&](UInstancedStaticMeshComponent* To, float X, float Y, float SX, float SY, float Turn, float Z = 0.6f, float Thick = 0.8f)
	{
		if (!To) return;
		const FTransform Bit(FRotator(0.0f, Turn, 0.0f), FVector(X * Size, Y * Size, Z), FVector(SX * Size, SY * Size, Thick) * 0.01f);
		const int32 Id = To->AddInstance(Bit * FTransform(At.GetRotation(), At.GetLocation()), /*bWorldSpace=*/false);
		To->SetCustomDataValue(Id, 0, Distance, false);
	};
	Put(Back, 0.0f, 0.0f, 1.12f, 1.12f, 0.0f, 0.2f, 0.4f);
	switch (Wing)
	{
	case ECatFrontWing::Cats:
		Put(Discs, 0.0f, -0.08f, 0.66f, 0.66f, 0.0f);
		for (const float S : { -1.0f, 1.0f }) Put(Cubes, S * 0.20f, 0.22f, 0.25f, 0.25f, 45.0f);
		break;
	case ECatFrontWing::Clinic:
		Put(Cubes, 0.0f, 0.0f, 0.78f, 0.26f, 0.0f);
		Put(Cubes, 0.0f, 0.0f, 0.26f, 0.78f, 0.0f);
		break;
	case ECatFrontWing::Below:
		Put(Discs, 0.0f, -0.12f, 0.60f, 0.60f, 0.0f);
		Put(Cubes, 0.0f, 0.092f, 0.30f, 0.30f, 45.0f);
		break;
	case ECatFrontWing::Dogs:
		Put(Cubes, 0.0f, 0.0f, 0.56f, 0.17f, 0.0f);
		for (const float S : { -1.0f, 1.0f }) for (const float T : { -1.0f, 1.0f }) Put(Discs, S * 0.29f, T * 0.115f, 0.25f, 0.25f, 0.0f);
		break;
	case ECatFrontWing::Part:
		Put(Cubes, 0.0f, 0.0f, 0.56f, 0.24f, 0.0f);
		for (const float S : { -1.0f, 1.0f }) Put(Cubes, S * 0.34f, 0.0f, 0.14f, 0.50f, 0.0f);
		break;
	}
}

namespace
{
	UInstancedStaticMeshComponent* MakeInstances(AActor* Owner, const TCHAR* Name, USceneComponent* Parent, UStaticMesh* Mesh)
	{
		UInstancedStaticMeshComponent* C = Owner->CreateDefaultSubobject<UInstancedStaticMeshComponent>(Name);
		C->SetupAttachment(Parent);
		C->SetStaticMesh(Mesh);
		C->SetMobility(EComponentMobility::Movable);
		C->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		C->SetCanEverAffectNavigation(false);
		C->SetCastShadow(false);
		C->NumCustomDataFloats = 1;
		return C;
	}
	void Light(UInstancedStaticMeshComponent* C, bool bOn)
	{
		if (!C || !C->GetMaterial(0)) return;
		UMaterialInstanceDynamic* M = Cast<UMaterialInstanceDynamic>(C->GetMaterial(0));
		if (!M) M = C->CreateDynamicMaterialInstance(0);
		if (M) M->SetScalarParameterValue(TEXT("Lit"), bOn ? 1.0f : 0.0f);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// The front
// ══════════════════════════════════════════════════════════════════════════

ACatFront::ACatFront()
{
	using namespace CatFrontSet;
	Bay = CatFrontSet::Bay;
	for (double& D : DoneAt) D = -1.0;

	int32 N = 0;
	const auto Name = [&N](const TCHAR* Base) { return FString::Printf(TEXT("%s%d"), Base, N++); };
	const auto Box = [&](const TCHAR* Base, float X0, float X1, float Y0, float Y1, float Z0, float Z1, const FLinearColor& C, bool bSolid)
	{
		return Part(*Name(Base), Root, CubeMesh, FVector(X0 + X1, Y0 + Y1, Z0 + Z1) * 0.5f, FVector(X1 - X0, Y1 - Y0, Z1 - Z0), C, bSolid);
	};
	const auto Rod = [&](USceneComponent* Parent, const FVector& At, float Long, float Wide, const FLinearColor& C, bool bAcross)
	{
		UStaticMeshComponent* R = Part(*Name(TEXT("Rod")), Parent, CylinderMesh, At, FVector(Wide, Wide, Long), C, false);
		if (bAcross) R->SetRelativeRotation(FRotator(90.0f, 0.0f, 0.0f));      // the cylinder's length along X
		return R;
	};

	// ── The shutters ──
	Slats = MakeInstances(this, TEXT("Slats"), Root, CubeMesh);
	for (int32 i = 0; i < 4; ++i)
	{
		const float X = ShutterX[i];
		Box(TEXT("Head"), X - 90.0f, X + 90.0f, -44.0f, 5.0f, 392.0f, 444.0f, Shell, true);
		for (const float S : { -1.0f, 1.0f }) Box(TEXT("Guide"), X + S * 86.0f - 5.0f, X + S * 86.0f + 5.0f, -14.0f, 5.0f, 0.0f, 392.0f, Steel, true);
		Curtain.Add(Part(*Name(TEXT("Curtain")), Root, CubeMesh, FVector(X, LeafY, LeafTop * 0.5f), FVector(LeafWide, LeafThick, LeafTop), Shell, false));
		BottomBar.Add(Part(*Name(TEXT("BottomBar")), Root, CubeMesh, FVector(X, LeafY - 1.0f, 5.0f), FVector(LeafWide, 14.0f, 10.0f), Dark, false));
		Lens.Add(Part(*Name(TEXT("Lens")), Root, CubeMesh, FVector(X + (i == 1 ? -86.0f : 86.0f), -17.0f, 58.0f), FVector(13.0f, 7.0f, 22.0f), Red, false));

		USceneComponent* L = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("Leaf%d"), i));
		L->SetupAttachment(Root);
		L->SetRelativeLocation(FVector(X, LeafY - LeafThick * 0.5f - 2.0f, 0.0f));
		Leaf.Add(L);
		SignCubes.Add(MakeInstances(this, *FString::Printf(TEXT("SignCubes%d"), i), L, CubeMesh));
		SignDiscs.Add(MakeInstances(this, *FString::Printf(TEXT("SignDiscs%d"), i), L, CylinderMesh));
		SignBack.Add(MakeInstances(this, *FString::Printf(TEXT("SignBack%d"), i), L, CubeMesh));

		// What a cat, a paw's catch and anything loose meets: to the floor for as long as the front is shut, whatever the curtain shows.
		UBoxComponent* B = CreateDefaultSubobject<UBoxComponent>(*FString::Printf(TEXT("Block%d"), i));
		B->SetupAttachment(Root);
		B->SetRelativeLocation(FVector(X, -4.0f, LeafTop * 0.5f));
		B->SetBoxExtent(FVector(90.0f, 10.0f, LeafTop * 0.5f));
		B->SetCollisionProfileName(UCollisionProfile::BlockAll_ProfileName);
		B->SetCanEverAffectNavigation(false);
		Block.Add(B);
	}

	// ── The shaft over them, and the riser up the middle pier ──
	LineShaft = CreateDefaultSubobject<USceneComponent>(TEXT("LineShaft"));
	LineShaft->SetupAttachment(Root);
	LineShaft->SetRelativeLocation(FVector(0.0f, -54.0f, HeadZ));
	Rod(LineShaft, FVector::ZeroVector, 880.0f, 9.0f, Steel, true);
	for (const float X : ShutterX) Rod(LineShaft, FVector(X, 0.0f, 0.0f), 26.0f, 24.0f, Yellow, true);
	for (const float X : { -225.0f, 0.0f, 225.0f }) Part(*Name(TEXT("Key")), LineShaft, CubeMesh, FVector(X, 0.0f, 0.0f), FVector(60.0f, 3.0f, 16.0f), Yellow, false);
	Riser = CreateDefaultSubobject<USceneComponent>(TEXT("Riser"));
	Riser->SetupAttachment(Root);
	Riser->SetRelativeLocation(FVector(-GapHalf - BoxLong * 0.5f, -44.0f, 0.0f));
	Rod(Riser, FVector(0.0f, 0.0f, 0.5f * (60.0f + HeadZ)), HeadZ - 60.0f, 9.0f, Steel, false);
	for (const float Z : { 95.0f, 175.0f, 255.0f, 335.0f }) Part(*Name(TEXT("Key")), Riser, CubeMesh, FVector(0.0f, 0.0f, Z), FVector(20.0f, 4.0f, 34.0f), Yellow, false);
	Box(TEXT("Bevel"), -GapHalf - BoxLong * 0.5f - 13.0f, -GapHalf - BoxLong * 0.5f + 13.0f, -66.0f, -30.0f, HeadZ - 14.0f, HeadZ + 14.0f, Dark, false);

	// ── The drive stand: a gearbox, the gap, a gearbox. The piece's shape is painted on the board behind the gap ──
	for (const float S : { -1.0f, 1.0f })
	{
		const float A = S * GapHalf, B = S * (GapHalf + BoxLong);
		Box(TEXT("Gearbox"), FMath::Min(A, B), FMath::Max(A, B), Saddle.Y - 20.0f, Saddle.Y + 20.0f, 0.0f, 60.0f, Shell, true);
		Box(TEXT("Lip"), FMath::Min(A, B) - 1.0f, FMath::Max(A, B) + 1.0f, Saddle.Y - 21.0f, Saddle.Y + 21.0f, 56.0f, 61.0f, Steel, false);
	}
	Box(TEXT("Bed"), -GapHalf, GapHalf, Saddle.Y - 24.0f, Saddle.Y + 20.0f, 0.0f, 8.0f, Dark, true);
	for (const float Y : { -17.0f, 17.0f }) Box(TEXT("Cradle"), -GapHalf, GapHalf, Saddle.Y + Y - 3.0f, Saddle.Y + Y + 3.0f, 8.0f, 16.0f, Dark, false);
	Box(TEXT("Board"), -GapHalf - BoxLong, GapHalf + BoxLong, -30.0f, -26.0f, 0.0f, 158.0f, Pale, true);
	Box(TEXT("GapBack"), -GapHalf, GapHalf, -31.0f, -30.0f, 8.0f, 72.0f, Dark, false);      // what moves in the gap is seen against black
	Box(TEXT("Slot"), -GapHalf - 4.0f, GapHalf + BoxLong - 4.0f, -31.5f, -30.0f, 86.0f, 93.0f, Dark, false);
	Stub = CreateDefaultSubobject<USceneComponent>(TEXT("Stub"));
	Stub->SetupAttachment(Root);
	Stub->SetRelativeLocation(FVector(-GapHalf, Saddle.Y, Saddle.Z));
	Rod(Stub, FVector(1.0f, 0.0f, 0.0f), 8.0f, 28.0f, Yellow, true);
	Part(*Name(TEXT("Claw")), Stub, CubeMesh, FVector(5.0f, 0.0f, 0.0f), FVector(5.0f, 22.0f, 5.0f), Dark, false);
	CollarAt = CreateDefaultSubobject<USceneComponent>(TEXT("CollarAt"));
	CollarAt->SetupAttachment(Root);
	CollarAt->SetRelativeLocation(FVector(GapHalf, Saddle.Y, Saddle.Z));
	CollarLever = CreateDefaultSubobject<USceneComponent>(TEXT("CollarLever"));
	CollarLever->SetupAttachment(Root);
	CollarLever->SetRelativeLocation(FVector(GapHalf + 6.0f, Saddle.Y + 24.0f, Saddle.Z));
	Rod(CollarAt, FVector(12.0f, 0.0f, 0.0f), 44.0f, 11.0f, Steel, true);
	Rod(CollarAt, FVector(-3.0f, 0.0f, 0.0f), 10.0f, 30.0f, Yellow, true);
	Part(*Name(TEXT("Claw")), CollarAt, CubeMesh, FVector(-9.0f, 0.0f, 0.0f), FVector(5.0f, 5.0f, 22.0f), Dark, false);

	// Its shift lever stands up behind the boxes: from the treadle, this is what is seen to cross and to come back.
	Part(*Name(TEXT("Lever")), CollarLever, CubeMesh, FVector(0.0f, 0.0f, 32.0f), FVector(7.0f, 7.0f, 64.0f), Yellow, false);
	Part(*Name(TEXT("LeverHead")), CollarLever, CubeMesh, FVector(0.0f, -2.0f, 56.0f), FVector(20.0f, 12.0f, 20.0f), Yellow, false);

	// The piece once it is home: the same shape as the loose one, turning with the shaft.
	Coupling = CreateDefaultSubobject<USceneComponent>(TEXT("Coupling"));
	Coupling->SetupAttachment(Root);
	Coupling->SetRelativeLocation(Saddle);
	Rod(Coupling, FVector::ZeroVector, 40.0f, 16.0f, Yellow, true);
	for (const float S : { -1.0f, 1.0f }) Rod(Coupling, FVector(S * 18.5f, 0.0f, 0.0f), 7.0f, 28.0f, Yellow, true);
	Part(*Name(TEXT("Key")), Coupling, CubeMesh, FVector::ZeroVector, FVector(26.0f, 4.0f, 21.0f), Dark, false);

	// ── The treadle: a plate that sinks under a cat; what carries the cat is a low slab that never moves ──
	Box(TEXT("TreadBed"), -TreadHX - 8.0f, TreadHX + 8.0f, TreadY - TreadHY - 8.0f, TreadY + TreadHY + 8.0f, 0.0f, 3.0f, Dark, true);
	TreadPlate = Part(TEXT("TreadPlate"), Root, CubeMesh, FVector(0.0f, TreadY, 6.0f), FVector(2.0f * TreadHX, 2.0f * TreadHY, 6.0f), Yellow, false);
	Box(TEXT("RodBed"), 38.0f, 52.0f, TreadY + TreadHY + 8.0f, Saddle.Y - 20.0f, 0.0f, 1.5f, Dark, false);
	PushRod = Part(TEXT("PushRod"), Root, CubeMesh, FVector(45.0f, 0.5f * (TreadY + TreadHY + Saddle.Y - 20.0f), 5.0f),
		FVector(6.0f, Saddle.Y - 20.0f - TreadY - TreadHY, 5.0f), Yellow, false);
}

void ACatFront::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatFront, DoneAt);
	DOREPLIFETIME(ACatFront, Press);
	DOREPLIFETIME(ACatFront, bSeated);
	DOREPLIFETIME(ACatFront, OpenAt);
}

void ACatFront::BuildSigns()
{
	using namespace CatFrontSet;
	// Up a shutter's face: X east, Y up, Z out towards the hall (north).
	const FQuat Upright = FRotationMatrix::MakeFromXY(FVector(1.0f, 0.0f, 0.0f), FVector(0.0f, 0.0f, 1.0f)).ToQuat();
	Slats->ClearInstances();
	if (SteelMaterial) Slats->SetMaterial(0, SteelMaterial);
	for (int32 i = 0; i < 4; ++i)
	{
		for (UInstancedStaticMeshComponent* C : { SignCubes[i].Get(), SignDiscs[i].Get(), SignBack[i].Get() }) C->ClearInstances();
		if (WingMaterials.IsValidIndex(i)) { SignCubes[i]->SetMaterial(0, WingMaterials[i]); SignDiscs[i]->SetMaterial(0, WingMaterials[i]); }
		if (BackMaterial) SignBack[i]->SetMaterial(0, BackMaterial);
		CatFrontArt::Emblem(SignCubes[i], SignDiscs[i], SignBack[i], FTransform(Upright, FVector(0.0f, 0.0f, SignZ)), ECatFrontWing(i), 104.0f, 0.0f);
		// a band of the wing's colour along the foot: what a cat sees first
		const int32 Id = SignCubes[i]->AddInstance(FTransform(FQuat::Identity, FVector(0.0f, -6.5f, 17.0f), FVector(LeafWide, 2.0f, 13.0f) * 0.01f), false);
		SignCubes[i]->SetCustomDataValue(Id, 0, 0.0f, false);
		for (int32 k = 0; k < SlatCount; ++k) Slats->AddInstance(FTransform(FVector(0.0f)), false);
		Lift[i] = -1.0f;
		SetLift(i, 0.0f);
	}
}

void ACatFront::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	BuildSigns();
	Coupling->SetVisibility(false, true);
}

void ACatFront::BeginPlay()
{
	Super::BeginPlay();
	BuildSigns();
	Coupling->SetVisibility(false, true);
	for (TActorIterator<ACatLooseProp> It(GetWorld()); It; ++It) if (It->ActorHasTag(CatFrontSet::PieceTag)) Piece = *It;
	if (Piece) PieceHome = Piece->GetBodyCentre();
	else UE_LOG(LogCatVentures, Warning, TEXT("[Front] no loose prop with the tag FrontPart"));
	if (HasAuthority())
	{
		for (TActorIterator<ACatBoilerRoom> It(GetWorld()); It; ++It) It->OnWaterConnected.AddUniqueDynamic(this, &ACatFront::HandleWater);
	}
}

bool ACatFront::InBoxes(const TArray<FBox>& Boxes, const FVector& P, float Margin)
{
	for (const FBox& B : Boxes)
	{
		if (P.X >= B.Min.X - Margin && P.X <= B.Max.X + Margin && P.Y >= B.Min.Y - Margin && P.Y <= B.Max.Y + Margin) return true;
	}
	return false;
}

// ── The wings ─────────────────────────────────────────────────────────────

void ACatFront::SetWingClear(ECatFrontWing Wing, const FString& Why)
{
	const int32 i = int32(Wing);
	if (!HasAuthority() || i > 3 || DoneAt[i] >= 0.0) return;
	DoneAt[i] = ReadyAt = ServerNow();
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Front] SRV wing %s is clear: %s"), CatFrontSet::WingName[i], *Why);
}

void ACatFront::HandleWater() { SetWingClear(ECatFrontWing::Below, TEXT("the boiler room's water is connected")); }

void ACatFront::ServerSources()
{
	if (!IsWingClear(ECatFrontWing::Cats))
	{
		for (const ACatLockdownArea* A : ACatLockdownArea::FindAreas(GetWorld(), CatsArea))
		{
			if (A->GetLockdownState() == ECatLockdownState::Cleared) SetWingClear(ECatFrontWing::Cats, TEXT("Cat Holding has cleared"));
		}
	}
	if (!IsWingClear(ECatFrontWing::Below))
	{
		for (TActorIterator<ACatBoilerRoom> It(GetWorld()); It; ++It) if (It->IsWaterConnected()) HandleWater();
	}
}

// ── The treadle ───────────────────────────────────────────────────────────

void ACatFront::ServerTreadle()
{
	using namespace CatFrontSet;
	const double Now = ServerNow();
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		const FVector P = Local(Cat->GetActorLocation());
		const bool bOn = FMath::Abs(P.X) <= TreadHX + 6.0f && FMath::Abs(P.Y - TreadY) <= TreadHY + 6.0f
			&& Local(FVector(0.0f, 0.0f, FeetZ(Cat))).Z < 16.0f && Cat->GetCharacterMovement() && Cat->GetCharacterMovement()->IsMovingOnGround();
		FFoot& F = Feet.FindOrAdd(Cat);
		// Each cat's own step: one asleep on the plate does not keep a friend from pressing it. Off for a moment first, or a
		// shuffle at the edge would count.
		if (bOn && !F.bOn && Now - F.OffAt > 0.3) ServerStep(Now);
		if (F.bOn && !bOn) F.OffAt = Now;
		F.bOn = bOn;
	}
	for (auto It = Feet.CreateIterator(); It; ++It) if (!It.Key().IsValid()) It.RemoveCurrent();

	if (PendingStep >= 0.0 && Now - Press.At >= StrokeTime)
	{
		const double Stepped = PendingStep;
		PendingStep = -1.0;
		ServerStep(Stepped);
	}
}

void ACatFront::ServerStep(double SteppedAt)
{
	using namespace CatFrontSet;
	const double Now = ServerNow();
	if (IsOpen()) return;
	if (Now - Press.At < StrokeTime) { PendingStep = SteppedAt; return; }      // it finishes what it is doing first

	bool bAll = bSeated;
	for (const double D : DoneAt) bAll &= D >= 0.0;
	Press.At   = Now;
	// Only a step taken after the last thing fell into place: standing on it, or a step from before, opens nothing.
	Press.Kind = !bSeated ? ECatFrontPress::Gap : bAll && SteppedAt > ReadyAt ? ECatFrontPress::Opens : ECatFrontPress::Turns;
	if (Press.Kind == ECatFrontPress::Opens) OpenAt = Now;
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Front] SRV treadle: %s"), Press.Kind == ECatFrontPress::Gap ? TEXT("the collar crosses the gap and comes back")
		: Press.Kind == ECatFrontPress::Turns ? TEXT("the shaft turns and springs back") : TEXT("THE FRONT OPENS"));
}

// ── The missing piece ─────────────────────────────────────────────────────

void ACatFront::ServerSeat(const TCHAR* Why)
{
	if (bSeated || !Piece) return;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		if (It->IsGrabbing() && It->GetGrabbedComponent() == Piece->GetBody()) It->ForceReleaseGrab();
	}
	Piece->SetActorTickEnabled(false);      // its own tick would make it dynamic when a cat first comes near
	UCatPropSyncComponent::SetDynamicState(Piece->GetBody(), true);
	bSeated = true;
	ReadyAt = ServerNow();
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Front] SRV the piece is home: %s"), Why);
}

void ACatFront::DebugSeat() { if (HasAuthority()) ServerSeat(TEXT("debug")); }

void ACatFront::ServerPart()
{
	using namespace CatFrontSet;
	if (!Piece) return;
	UGeometryCollectionComponent* Body = Piece->GetBody();
	if (bSeated)
	{
		// A guest's release may still arrive, and the prop sync then hands the body back to physics: take it again.
		if (Body->IsSimulatingPhysics()) UCatPropSyncComponent::SetDynamicState(Body, true);
		return;
	}
	if (UCatPropSyncComponent::IsRecovering(Body)) { PartOut = -1.0; PartSeen = GetWorld()->GetTimeSeconds(); return; }

	const FVector World = Piece->GetBodyCentre(), P = Local(World) - Saddle;
	if (FMath::Abs(P.X) < SeatReachX && FMath::Abs(P.Y) < SeatReachY && World.Z - GetActorLocation().Z < SeatReachZ && World.Z > GetActorLocation().Z)
	{
		ServerSeat(TEXT("a cat brought it to the saddle"));
		return;
	}

	// Lost: on the ground out of doors, or left somewhere off its way with nobody near. Never out of a mouth.
	const double Now = GetWorld()->GetTimeSeconds();
	bool bHeld = false, bNear = false;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		bHeld |= It->IsGrabbing() && It->GetGrabbedComponent() == Body;
		bNear |= FVector::Dist(It->GetActorLocation(), World) < 1200.0f;
	}
	const bool bOutdoors = World.Z > -60.0f && World.Z < 300.0f && !InBoxes(Grounds, World, 20.0f);
	const bool bOnItsWay = World.Z > -60.0f && World.Z < 470.0f && InBoxes(PartRooms, World, 20.0f);
	if (bHeld || bNear || bOnItsWay) PartSeen = Now;
	if (!bOutdoors || bHeld) PartOut = -1.0;
	else if (PartOut < 0.0) PartOut = Now;
	if ((PartOut >= 0.0 && Now - PartOut > 1.5) || Now - PartSeen > PartForgottenAfter)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Front] SRV the piece was %s at %s: back to its rack"), PartOut >= 0.0 ? TEXT("out of doors") : TEXT("forgotten"), *World.ToCompactString());
		PartOut  = -1.0;
		PartSeen = Now;
		UCatPropSyncComponent::ReturnAllHome(GetWorld(), CatFrontSet::Bay);
	}
}

void ACatFront::ShowPart()
{
	using namespace CatFrontSet;
	if (Piece && bSeated != bSeatShown)
	{
		bSeatShown = bSeated;
		if (bSeated)
		{
			// From where this machine's copy lies to its seat; the loose one is out of sight and out of reach from here on.
			SeatFrom    = Piece->GetBodyPose().GetRelativeTransform(GetActorTransform());
			SeatShownAt = GetWorld()->GetTimeSeconds();
		}
		Piece->GetBody()->SetVisibility(!bSeated, true);
		Piece->SetActorEnableCollision(!bSeated);
		Coupling->SetVisibility(bSeated, true);
	}
	if (bSeated)
	{
		const float A = Ease(float(GetWorld()->GetTimeSeconds() - SeatShownAt) / SeatTime);
		const FQuat Turned = FRotator(0.0f, 0.0f, Shaft).Quaternion();
		Coupling->SetRelativeLocationAndRotation(FMath::Lerp(SeatFrom.GetLocation(), Saddle, A), FQuat::Slerp(SeatFrom.GetRotation(), Turned, A));
	}
}

// ── Out of doors ──────────────────────────────────────────────────────────

void ACatFront::ServerOutside()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		UCharacterMovementComponent* Move = Cat->GetCharacterMovement();
		if (!Cat->GetController() || !Move || !Move->IsMovingOnGround()) continue;
		const FVector At = Cat->GetActorLocation();
		FGround& G = LastGround.FindOrAdd(Cat);
		if (At.Z < -60.0f || At.Z > 300.0f || InBoxes(Grounds, At, 20.0f))
		{
			G.Since = -1.0;
			const UPrimitiveComponent* Floor = Move->CurrentFloor.HitResult.GetComponent();
			if (Now >= NextGround && Floor && Floor->Mobility == EComponentMobility::Static)
			{
				G.Older  = G.Samples ? G.Spot : At;      // the one before the last: not the very edge it went over
				G.Spot   = At;
				G.Facing = Cat->GetActorRotation();
				++G.Samples;
			}
			continue;
		}
		if (G.Since < 0.0) { G.Since = Now; continue; }
		if (Now - G.Since < 0.6 || !G.Samples) continue;
		Cat->ForceReleaseGrab();
		Move->StopMovementImmediately();
		Cat->TeleportTo(G.Older + FVector(0.0f, 0.0f, 5.0f), G.Facing, false, false);
		Move->SetMovementMode(MOVE_Falling);
		G.Since = -1.0;
		UE_LOG(LogCatVentures, Log, TEXT("[Front] SRV %s got out of doors at %s: back at %s"), *Cat->GetName(), *At.ToCompactString(), *G.Older.ToCompactString());
	}
	if (Now >= NextGround) NextGround = Now + 0.6;
	for (auto It = LastGround.CreateIterator(); It; ++It) if (!It.Key().IsValid()) It.RemoveCurrent();
}

// ── What each machine shows ───────────────────────────────────────────────

bool ACatFront::CanSee(int32 Shutter) const
{
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const APawn* Pawn = PC && PC->IsLocalController() ? PC->GetPawn() : nullptr;
	if (!Pawn || !PC->PlayerCameraManager) return false;
	const FVector P = Local(Pawn->GetActorLocation());
	if (FMath::Abs(P.X) > 760.0f || P.Y < -840.0f || P.Y > 0.0f || P.Z < 0.0f || P.Z > 200.0f) return false;
	const FVector Foot = GetActorTransform().TransformPosition(FVector(CatFrontSet::ShutterX[Shutter], 0.0f, 20.0f));
	const FVector To = (Foot - PC->PlayerCameraManager->GetCameraLocation()).GetSafeNormal();
	return FVector::DotProduct(PC->PlayerCameraManager->GetCameraRotation().Vector(), To) > 0.80f;
}

void ACatFront::SetLift(int32 i, float Height)
{
	using namespace CatFrontSet;
	Height = FMath::Clamp(Height, 0.0f, OpenLift);
	if (FMath::IsNearlyEqual(Height, Lift[i], 0.01f)) return;
	Lift[i] = Height;
	const float X = ShutterX[i], Tall = LeafTop - Height;
	Curtain[i]->SetRelativeLocation(FVector(X, LeafY, Height + Tall * 0.5f));
	Curtain[i]->SetRelativeScale3D(FVector(LeafWide, LeafThick, Tall) * 0.01f);
	BottomBar[i]->SetRelativeLocation(FVector(X, LeafY - 1.0f, Height + 5.0f));
	Leaf[i]->SetRelativeLocation(FVector(X, LeafY - LeafThick * 0.5f - 2.0f, Height));
	Leaf[i]->SetVisibility(Height + SignZ + 60.0f < LeafTop, true);
	// The slats ride up with the curtain and go out of sight into the head.
	for (int32 k = 0; k < SlatCount; ++k)
	{
		const float Z = Height + 34.0f + SlatStep * k;
		const bool bIn = Z < LeafTop - 2.0f;
		Slats->UpdateInstanceTransform(i * SlatCount + k, FTransform(FQuat::Identity, FVector(X, LeafY - LeafThick * 0.5f, bIn ? Z : LeafTop + 10.0f),
			FVector(LeafWide, 2.6f, 3.0f) * 0.01f), false, k == SlatCount - 1, true);
	}
}

void ACatFront::ShowShutters(double Now, float DeltaTime)
{
	using namespace CatFrontSet;
	const double Here = GetWorld()->GetTimeSeconds();
	if (IsOpen() != bOpenShown)
	{
		bOpenShown = IsOpen();
		for (UBoxComponent* B : Block) B->SetCollisionEnabled(bOpenShown ? ECollisionEnabled::NoCollision : ECollisionEnabled::QueryAndPhysics);
	}
	const float Tug = Press.Kind == ECatFrontPress::Turns ? Stroke(float(Now - Press.At)) : 0.0f;
	for (int32 i = 0; i < 4; ++i)
	{
		const bool bDone = DoneAt[i] >= 0.0;
		if (!bDone) bShown[i] = false;
		else if (!bShown[i])
		{
			// Put right before this machine came: as it is. Otherwise it waits until its cat is there to see it.
			const bool bOld = Born >= 0.0 && DoneAt[i] < Born;
			if (bOld || IsOpen() || (Here >= NextShow && CanSee(i)))
			{
				bShown[i]  = true;
				ShownAt[i] = bOld ? -100.0 : Here;
				if (!bOld) NextShow = Here + 1.1;
				UE_LOG(LogCatVentures, Log, TEXT("[Front] %s shutter %s %s"), HasAuthority() ? TEXT("SRV") : TEXT("CLI"), WingName[i], bOld ? TEXT("shown freed at once") : TEXT("lets go, seen"));
			}
		}
		const int8 Want = bShown[i] ? 1 : 0;
		if (Lamp[i] != Want)
		{
			Lamp[i] = Want;
			Recolor(Lens[i], Want ? Green : Red, 2.5f);
			Light(SignCubes[i], bShown[i]);
			Light(SignDiscs[i], bShown[i]);
		}
		float H = bShown[i] ? FreedLift * Freed(float(Here - ShownAt[i])) : 0.0f;
		if (Tug > 0.0f) H += bShown[i] ? 7.0f * Tug : 0.9f * Tug * FMath::Abs(FMath::Sin(float(Now) * 60.0f));      // held fast, it only rattles
		if (IsOpen()) H = FMath::Lerp(H, OpenLift, Ease((float(Now - OpenAt) - 0.5f - OpenEach * i) / OpenTime));
		SetLift(i, H);
	}
}

void ACatFront::ShowDrive(double Now, float DeltaTime)
{
	using namespace CatFrontSet;
	const float T = float(Now - Press.At);
	// The plate sinks while any cat this machine can see stands on it.
	bool bOn = false;
	for (TActorIterator<ACatBase> It(GetWorld()); It && !bOn; ++It)
	{
		const FVector P = Local(It->GetActorLocation());
		bOn = FMath::Abs(P.X) <= TreadHX + 6.0f && FMath::Abs(P.Y - TreadY) <= TreadHY + 6.0f && P.Z < 40.0f;
	}
	Sunk = FMath::FInterpTo(Sunk, bOn ? 1.0f : 0.0f, DeltaTime, 16.0f);
	TreadPlate->SetRelativeLocation(FVector(0.0f, TreadY, 6.0f - 5.0f * Sunk));
	const float Go = Stroke(T);
	PushRod->SetRelativeLocation(FVector(45.0f, 0.5f * (TreadY + TreadHY + Saddle.Y - 20.0f) + 7.0f * Go, 5.0f));

	// With the piece in, the collar stays against it.
	const float Want = bSeated ? 0.12f : Press.Kind == ECatFrontPress::Gap ? Go : 0.0f;
	Collar = bSeated ? FMath::FInterpTo(Collar, Want, DeltaTime, 8.0f) : Want;
	CollarAt->SetRelativeLocation(FVector(GapHalf - CollarOut * Collar, Saddle.Y, Saddle.Z));

	CollarLever->SetRelativeLocation(FVector(GapHalf + 6.0f - CollarOut * Collar, Saddle.Y + 24.0f, Saddle.Z));

	Shaft = IsOpen() ? 720.0f * FMath::Clamp(float(Now - OpenAt) / 2.0f, 0.0f, 2.9f) : Press.Kind == ECatFrontPress::Turns ? 200.0f * Go : 0.0f;
	const FRotator Along(0.0f, 0.0f, Shaft);
	CollarAt->SetRelativeRotation(Along);
	Stub->SetRelativeRotation(Along);
	LineShaft->SetRelativeRotation(Along);
	Riser->SetRelativeRotation(FRotator(0.0f, Shaft, 0.0f));
}

void ACatFront::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const double Now = ServerNow();
	if (HasAuthority())
	{
		ServerTreadle();
		ServerPart();
		ServerOutside();
		if (GetWorld()->GetTimeSeconds() >= NextLook)
		{
			NextLook = GetWorld()->GetTimeSeconds() + 0.25;
			ServerSources();
		}
	}
	if (Born < 0.0 && GetWorld()->GetGameState() && GetWorld()->GetGameState()->HasActorBegunPlay()) Born = HasAuthority() ? 0.0 : Now;
	ShowPart();
	ShowDrive(Now, DeltaTime);
	ShowShutters(Now, DeltaTime);
}

void ACatFront::ServerReset()
{
	for (double& D : DoneAt) D = -1.0;
	Press   = FCatFrontPress();
	OpenAt  = PendingStep = -1.0;
	ReadyAt = ServerNow();
	Feet.Reset();
	if (bSeated)
	{
		bSeated = false;
		ShowPart();      // solid and in sight again before the prop sync sends it home (ResetBay does that next)
	}
}

FString ACatFront::Describe() const
{
	FString Out;
	for (int32 i = 0; i < 4; ++i) Out += FString::Printf(TEXT("%s %s (%.0f cm) | "), CatFrontSet::WingName[i], DoneAt[i] >= 0.0 ? TEXT("CLEAR") : TEXT("shut"), Lift[i]);
	return Out + FString::Printf(TEXT("piece %s at %s | %s"), bSeated ? TEXT("HOME") : TEXT("loose"), Piece ? *Piece->GetBodyCentre().ToCompactString() : TEXT("-"),
		IsOpen() ? TEXT("OPEN") : TEXT("closed"));
}

// ══════════════════════════════════════════════════════════════════════════
// The line
// ══════════════════════════════════════════════════════════════════════════

ACatFrontLine::ACatFrontLine()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.2f;
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);
	Cubes = MakeInstances(this, TEXT("Cubes"), Root, Cube.Object);
	Discs = MakeInstances(this, TEXT("Discs"), Root, Cylinder.Object);
	Back  = MakeInstances(this, TEXT("Back"), Root, Cube.Object);
}

float ACatFrontLine::DistanceAt(const FVector& P) const
{
	float Best = MAX_flt, At = 0.0f, Run = 0.0f;
	for (int32 i = 1; i < Points.Num(); ++i)
	{
		const FVector N = FMath::ClosestPointOnSegment(P, Points[i - 1], Points[i]);
		const float D = FVector::Dist(N, P);
		if (D < Best) { Best = D; At = Run + FVector::Dist(Points[i - 1], N); }
		Run += FVector::Dist(Points[i - 1], Points[i]);
	}
	return At;
}

void ACatFrontLine::Build()
{
	for (UInstancedStaticMeshComponent* C : { Cubes.Get(), Discs.Get(), Back.Get() }) C->ClearInstances();
	if (Paint) { Cubes->SetMaterial(0, Paint); Discs->SetMaterial(0, Paint); }
	if (BackPaint) Back->SetMaterial(0, BackPaint);
	const FTransform ToMe = GetActorTransform().Inverse();

	// Dashes run on round the corners, so the pattern never starts afresh.
	float Run = 0.0f;
	const float Cycle = FMath::Max(Dash + Space, 10.0f);
	for (int32 i = 1; i < Points.Num(); ++i)
	{
		const FVector A = Points[i - 1], Along = Points[i] - A;
		const float Long = Along.Size();
		if (Long < 0.5f) continue;
		const FVector Dir = Along / Long;
		const FQuat Q = FMath::Abs(Dir.Z) > 0.95f ? FRotationMatrix::MakeFromXZ(Dir, Points.IsValidIndex(i + 1) ? (Points[i + 1] - Points[i]).GetSafeNormal() : FVector::ForwardVector).ToQuat()
			: FRotationMatrix::MakeFromXZ(Dir, FVector::UpVector).ToQuat();
		for (float S = 0.0f; S < Long;)
		{
			const float In = FMath::Fmod(Run + S, Cycle);
			const float Next = FMath::Min(Long, S + FMath::Max(In < Dash ? Dash - In : Cycle - In, 0.5f));
			if (In < Dash)
			{
				// Long pieces are cut up, so the running light moves along them.
				const int32 Bits = FMath::Max(1, FMath::CeilToInt((Next - S) / 50.0f));
				for (int32 b = 0; b < Bits; ++b)
				{
					const float S0 = FMath::Lerp(S, Next, float(b) / Bits), S1 = FMath::Lerp(S, Next, float(b + 1) / Bits);
					const float Over = (Space <= 0.0f && S1 >= Long && FMath::Abs(Dir.Z) < 0.5f) ? Width * 0.5f : 0.0f;      // fill the corner
					const FTransform T(Q, A + Dir * (0.5f * (S0 + S1 + Over)), FVector(S1 - S0 + Over, Width, 1.0f) * 0.01f);
					Cubes->SetCustomDataValue(Cubes->AddInstance(T * ToMe, false), 0, Run + S0, false);
				}
			}
			S = Next;
		}
		Run += Long;
	}
	for (const FTransform& S : Signs) CatFrontArt::Emblem(Cubes, Discs, Back, S * ToMe, Wing, float(S.GetScale3D().X) * 100.0f, DistanceAt(S.GetLocation()));
	for (const FTransform& S : Arrows)
	{
		const float Size = float(S.GetScale3D().X) * 100.0f;
		const FTransform At(S.GetRotation(), S.GetLocation());
		for (const float Side : { -1.0f, 1.0f })
		{
			const FTransform Bar(FRotator(0.0f, Side * 45.0f, 0.0f), FVector(-Side * 0.27f * Size, 0.0f, 0.8f), FVector(0.86f * Size, 0.24f * Size, 1.0f) * 0.01f);
			Cubes->SetCustomDataValue(Cubes->AddInstance(Bar * At * ToMe, false), 0, DistanceAt(S.GetLocation()), false);
		}
	}
}

void ACatFrontLine::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	Build();
}

void ACatFrontLine::BeginPlay()
{
	Super::BeginPlay();
	Build();
	Light(Cubes, false);
	Light(Discs, false);
}

void ACatFrontLine::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!Front.IsValid()) for (TActorIterator<ACatFront> It(GetWorld()); It; ++It) Front = *It;
	const bool bWant = Front.IsValid() && Front->IsWingClear(Wing);
	if (bWant != bLit)
	{
		bLit = bWant;
		Light(Cubes, bLit);
		Light(Discs, bLit);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// Debug commands: the host's, for trying one thing by itself. Nothing in play calls them.
// ══════════════════════════════════════════════════════════════════════════

namespace
{
	ACatFront* HostFront(UWorld* World)
	{
		if (World && World->GetNetMode() != NM_Client) for (TActorIterator<ACatFront> It(World); It; ++It) return *It;
		return nullptr;
	}
}

static FAutoConsoleCommandWithWorldAndArgs GCatFrontReset(TEXT("cat.Front.Reset"),
	TEXT("Host: shutters down, the piece back in its cage. Cat Holding and the boiler room are not touched: if they are solved, their shutters come free again."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World) { ACatToy::ResetBay(World, CatFrontSet::Bay); }));

static FAutoConsoleCommandWithWorldAndArgs GCatFrontStatus(TEXT("cat.Front.Status"), TEXT("What the front is doing, in the log."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
	{
		for (TActorIterator<ACatFront> It(World); It; ++It) UE_LOG(LogCatVentures, Display, TEXT("[Front] %s %s"), It->HasAuthority() ? TEXT("SRV") : TEXT("CLI"), *It->Describe());
	}));

#if !UE_BUILD_SHIPPING
static FAutoConsoleCommandWithWorldAndArgs GCatFrontGo(TEXT("cat.Front.Go"), TEXT("Host: put your cat somewhere. cat.Front.Go <hall|cage|stairs|pump>; no word = hall."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* PC = World && World->GetNetMode() != NM_Client ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn()) return;
		const FName Mark(*(TEXT("FrontGo_") + (Args.Num() ? Args[0] : FString(TEXT("hall")))));
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (!It->ActorHasTag(Mark)) continue;
			PC->GetPawn()->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
			PC->SetControlRotation(It->GetActorRotation());
			return;
		}
	}));

static FAutoConsoleCommandWithWorldAndArgs GCatFrontClear(TEXT("cat.Front.Clear"),
	TEXT("Host, development only: say a wing is clear without playing it. cat.Front.Clear <Cats|Clinic|Below|Dogs|Part|All>"),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		ACatFront* Front = HostFront(World);
		if (!Front || !Args.Num()) return;
		const bool bAll = Args[0].Equals(TEXT("All"), ESearchCase::IgnoreCase);
		for (int32 i = 0; i < 5; ++i)
		{
			if (!bAll && !Args[0].Equals(CatFrontSet::WingName[i], ESearchCase::IgnoreCase)) continue;
			if (i < 4) Front->SetWingClear(ECatFrontWing(i), TEXT("debug: cat.Front.Clear"));
			else Front->DebugSeat();
		}
	}));
#endif
