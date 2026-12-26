// CatToyFlume.cpp — see the header.

#include "CatToyFlume.h"
#include "CatBase.h"
#include "CatPropSyncComponent.h"
#include "CatScaleGate.h"
#include "CatTraversalComponent.h"
#include "CatVenturesLog.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

static TAutoConsoleVariable<int32> CVarFlumeOrder(TEXT("cat.Toy.FlumeOrder"), -1,
	TEXT("Host: the broad barrel's place in the flume's queue at the next reset. 0 first, 1 second, 2 last; -1 = the next of the three each time."));

namespace CatFlume
{
	const FLinearColor Yellow(0.85f, 0.50f, 0.03f), Dark(0.05f, 0.055f, 0.065f), Steel(0.32f, 0.35f, 0.38f), Water(0.02f, 0.30f, 0.60f),
		Red(0.75f, 0.03f, 0.02f), Green(0.03f, 0.60f, 0.10f), Pale(0.75f, 0.75f, 0.70f), Foam(0.40f, 0.72f, 1.0f), Copper(0.42f, 0.13f, 0.04f),
		Conduit(0.02f, 0.10f, 0.45f);
	const FName BarrelTag(TEXT("FlumeBarrel")), RackTag(TEXT("FlumeRack"));
	const FVector Up(0.0f, 0.0f, 1.0f);
	const FVector2D PedalAt(272.0f, -265.0f), PaddleAt(100.0f, 205.0f);
	constexpr float PedalHalf = 36.0f;
	const FVector CranePost(200.0f, 297.0f, 172.0f);

	float FeetZ(const ACatBase* Cat) { return Cat->GetActorLocation().Z - Cat->GetCapsuleComponent()->GetScaledCapsuleHalfHeight(); }
	bool  OnGround(const ACatBase* Cat) { return Cat->GetCharacterMovement() && Cat->GetCharacterMovement()->IsMovingOnGround(); }
	bool  Climbing(const ACatBase* Cat)
	{
		const UCatTraversalComponent* T = Cat->FindComponentByClass<UCatTraversalComponent>();
		return T && (T->IsMantling() || T->IsWallAttached() || T->IsWallTransferring());
	}
	float Ease(float A) { A = FMath::Clamp(A, 0.0f, 1.0f); return A * A * (3.0f - 2.0f * A); }

	/** Lay a part from one point to another. */
	void Lay(UStaticMeshComponent* C, const FVector& A, const FVector& B, float Thick)
	{
		const FVector D = B - A;
		C->SetRelativeLocationAndRotation((A + B) * 0.5f, FRotationMatrix::MakeFromZ(D.GetSafeNormal(KINDA_SMALL_NUMBER, FVector::UpVector)).Rotator());
		C->SetRelativeScale3D(FVector(Thick, Thick, FMath::Max(float(D.Size()), 0.5f)) / 100.0f);
	}
}

// ══════════════════════════════════════════════════════════════════════════
// Shapes
// ══════════════════════════════════════════════════════════════════════════

FVector ACatToyFlume::BellAt(float InUnits)
{
	// The bent track, in the gauge's space: aside, over the pipe and low, over the pipe and high, off the other side.
	static const FVector At[7] = { { 120, 0, 40 }, { 84, 0, 48 }, { 48, 0, 56 }, { 0, 0, 66 }, { 0, 0, 96 }, { -46, 0, 104 }, { -80, 0, 110 } };
	const float U = FMath::Clamp(InUnits, 0.0f, 6.0f);
	const int32 I = FMath::Min(FMath::FloorToInt(U), 5);
	return FMath::Lerp(At[I], At[I + 1], U - I);
}

float ACatToyFlume::ChannelLength()
{
	return (BendAt - ChanStart) + (ChanX - BendAt) * HALF_PI + (BendAt - (TankX + TankHX));
}

FVector ACatToyFlume::Along(float D, float* OutYaw)
{
	const float L1 = BendAt - ChanStart, R = ChanX - BendAt, L2 = R * HALF_PI;
	if (D < L1) { if (OutYaw) *OutYaw = 90.0f; return FVector(ChanX, ChanStart + D, ChanWater); }
	if (D < L1 + L2)
	{
		const float A = (D - L1) / R;
		if (OutYaw) *OutYaw = 90.0f + FMath::RadiansToDegrees(A);
		return FVector(BendAt + R * FMath::Cos(A), BendAt + R * FMath::Sin(A), ChanWater);
	}
	if (OutYaw) *OutYaw = 180.0f;
	return FVector(BendAt - (D - L1 - L2), ChanX, ChanWater);
}

bool ACatToyFlume::InChannel(const FVector& L, FVector& OutFlow, FVector& OutAside)
{
	if (L.Z < ChanFloor - 6.0f || L.Z > ChanRim + 40.0f) return false;
	if (L.Y < BendAt)
	{
		OutFlow  = FVector(0.0f, 1.0f, 0.0f);
		OutAside = FVector(L.X - ChanX, 0.0f, 0.0f);
		return L.Y > ChanStart - 4.0f && FMath::Abs(OutAside.X) < ChanHalf + 2.0f;
	}
	if (L.X < BendAt)
	{
		OutFlow  = FVector(-1.0f, 0.0f, 0.0f);
		OutAside = FVector(0.0f, L.Y - ChanX, 0.0f);
		return L.X > TankX + TankHX - 8.0f && FMath::Abs(OutAside.Y) < ChanHalf + 2.0f;
	}
	const FVector R(L.X - BendAt, L.Y - BendAt, 0.0f);
	const FVector N = R.GetSafeNormal(KINDA_SMALL_NUMBER, FVector(1.0f, 0.0f, 0.0f));
	OutFlow  = FVector(-N.Y, N.X, 0.0f);
	OutAside = N * (R.Size() - (ChanX - BendAt));
	return OutAside.Size() < ChanHalf + 6.0f;
}

bool ACatToyFlume::InTank(const FVector& World) const
{
	const FVector L = Local(World);
	return FMath::Abs(L.X - TankX) < TankHX && FMath::Abs(L.Y - TankY) < TankHY && L.Z > -10.0f && L.Z < ChanFloor + 6.0f;
}

bool ACatToyFlume::AnyoneOn(float X, float Y, float HX, float HY) const
{
	// Each machine looks at the cats it sees: nothing to send, and a guest's own paws press at once.
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		const FVector L = Local(It->GetActorLocation());
		if (FMath::Abs(L.X - X) < HX && FMath::Abs(L.Y - Y) < HY && CatFlume::FeetZ(*It) - GetActorLocation().Z < PadTop + 6.0f) return true;
	}
	return false;
}

ACatToyFlume::ACatToyFlume()
{
	using namespace CatFlume;
	int32 N = 0;
	const auto Name = [&N](const TCHAR* Base) { return FString::Printf(TEXT("%s_%d"), Base, N++); };
	const auto Box = [&](const TCHAR* Base, float X0, float X1, float Y0, float Y1, float Z0, float Z1, const FLinearColor& C, bool bSolid)
	{
		return Part(*Name(Base), Root, CubeMesh, FVector(X0 + X1, Y0 + Y1, Z0 + Z1) * 0.5f, FVector(X1 - X0, Y1 - Y0, Z1 - Z0), C, bSolid);
	};
	// Glass: the pane is only felt, a rail and a sill are drawn.
	const auto Glass = [&](float X0, float X1, float Y0, float Y1, float Z0, float Z1)
	{
		Box(TEXT("Pane"), X0, X1, Y0, Y1, Z0, Z1, Pale, true)->SetVisibility(false);
		Box(TEXT("Rail"), X0, X1, Y0, Y1, Z1 - 4.0f, Z1, Steel, false);
		Box(TEXT("Sill"), X0, X1, Y0, Y1, Z0, Z0 + 5.0f, Steel, false);
	};
	constexpr float T = 6.0f, In = ChanX - ChanHalf, Out = ChanX + ChanHalf, Mouth0 = TankX + TankHX, Under = ChanFloor - 10.0f;

	// ── The channel: along the west wall, round the bend, along the north wall to the tank ──
	Box(TEXT("ChanFloor"), In - T, Out + T, ChanStart - T, BendAt, Under, ChanFloor, Dark, true);
	Box(TEXT("ChanFloor"), BendAt, Out + T, BendAt, Out + T, Under, ChanFloor, Dark, true);
	Box(TEXT("ChanFloor"), Mouth0, BendAt, In - T, Out + T, Under, ChanFloor, Dark, true);
	Glass(In - T, In, ChanStart - T, BendAt, ChanFloor - 6.0f, ChanRim);
	Glass(Mouth0, BendAt, In - T, In, ChanFloor - 6.0f, ChanRim);
	Box(TEXT("ChanWall"), Out, Out + T, ChanStart - T, BendAt, ChanFloor, ChanRim, Steel, true);
	Box(TEXT("ChanWall"), Mouth0, BendAt, Out, Out + T, ChanFloor, ChanRim, Steel, true);
	Box(TEXT("ChanWall"), In, Out, ChanStart - T, ChanStart, ChanFloor, ChanRim, Steel, true);
	for (const float Y : { -150.0f, 60.0f, 250.0f }) Box(TEXT("ChanLeg"), In, In + 8.0f, Y, Y + 8.0f, 0.0f, Under, Dark, false);
	Box(TEXT("ChanLeg"), Mouth0 + 60.0f, Mouth0 + 68.0f, In, In + 8.0f, 0.0f, Under, Dark, false);
	const auto Bend = [&](const TCHAR* Base, float R, float Wide, float Z0, float Z1, int32 Count, const FLinearColor& C, bool bSolid, bool bSeen)
	{
		for (int32 i = 0; i < Count; ++i)
		{
			const float A = HALF_PI * (i + 0.5f) / Count;
			UStaticMeshComponent* P = Part(*Name(Base), Root, CubeMesh, FVector(BendAt + R * FMath::Cos(A), BendAt + R * FMath::Sin(A), 0.5f * (Z0 + Z1)),
				FVector(Wide, 2.0f * (R + 0.5f * Wide) * FMath::Tan(HALF_PI * 0.5f / Count) + 1.0f, Z1 - Z0), C, bSolid);
			P->SetRelativeRotation(FRotator(0.0f, FMath::RadiansToDegrees(A), 0.0f));
			P->SetVisibility(bSeen);
		}
	};
	const float R = ChanX - BendAt;
	Bend(TEXT("BendOut"), R + ChanHalf + 3.0f, T, ChanFloor, ChanRim, 6, Steel, true, true);
	Bend(TEXT("BendIn"), R - ChanHalf - 3.0f, T, ChanFloor - 6.0f, ChanRim, 4, Pale, true, false);
	Bend(TEXT("BendRail"), R - ChanHalf - 3.0f, T, ChanRim - 4.0f, ChanRim, 4, Steel, false, true);
	Box(TEXT("ChanWater"), In, Out, ChanStart, BendAt, ChanFloor, ChanWater, Water, false)->SetCastShadow(false);
	Box(TEXT("ChanWater"), Mouth0, BendAt, In, Out, ChanFloor, ChanWater, Water, false)->SetCastShadow(false);
	Bend(TEXT("ChanWaterBend"), R, 2.0f * ChanHalf, ChanFloor, ChanWater, 6, Water, false, true);
	for (int32 i = 0; i < Streaks; ++i)
	{
		Foam.Add(Part(*Name(TEXT("Foam")), Root, CubeMesh, FVector(ChanX, 0.0f, ChanWater), FVector(26.0f, 4.0f, 1.0f), CatFlume::Foam, false));
		Foam[i]->SetCastShadow(false);
	}

	// ── The rack: a sloped board under a mesh cage. The cage is felt, its bars are drawn. ──
	const FVector Low = SlotAt(0, 0.0f) + FVector(0.0f, 30.0f, -10.0f), High = SlotAt(2, 0.0f) + FVector(0.0f, -30.0f, 0.0f);
	UStaticMeshComponent* Board = Part(*Name(TEXT("RackBoard")), Root, CubeMesh, (Low + High) * 0.5f - Up * 1.0f, FVector(80.0f, (High - Low).Size(), 5.0f), Dark, false);
	Board->SetRelativeRotation(FRotator(0.0f, 0.0f, FMath::RadiansToDegrees(FMath::Atan2(High.Z - Low.Z, Low.Y - High.Y))));
	UStaticMeshComponent* Cage = Box(TEXT("Cage"), In - 4.0f, Out + 4.0f, -412.0f, -222.0f, 126.0f, 216.0f, Pale, true);
	Cage->SetVisibility(false);
	Cage->SetCollisionResponseToChannel(ECC_Destructible, ECR_Ignore);      // the map stands the queue inside it; a cat's paws stop at it
	for (const float X : { In - 4.0f, Out - 2.0f }) for (const float Y : { -412.0f, -228.0f }) Box(TEXT("RackPost"), X, X + 6.0f, Y, Y + 6.0f, 0.0f, 216.0f, Dark, false);
	for (const float X : { In - 4.0f, Out - 2.0f }) for (const float Z : { 168.0f, 211.0f }) Box(TEXT("RackBar"), X + 1.0f, X + 5.0f, -412.0f, -222.0f, Z, Z + 5.0f, Steel, false);
	for (int32 i = 0; i < 9; ++i) Box(TEXT("RackTop"), In - 4.0f, Out + 4.0f, -410.0f + 23.0f * i, -406.0f + 23.0f * i, 212.0f, 216.0f, Steel, false);
	Gate = Part(TEXT("Gate"), Root, CubeMesh, FVector(ChanX, -220.0f, 160.0f), FVector(84.0f, 5.0f, 12.0f), Yellow, false);

	// ── The two pedals, each joined to what it works by a blue line along the floor ──
	Pedal = Part(TEXT("Pedal"), Root, CubeMesh, FVector(PedalAt.X, PedalAt.Y, 4.0f), FVector(2.0f * PedalHalf, 2.0f * PedalHalf, 8.0f), Yellow, false);
	Box(TEXT("PedalBed"), PedalAt.X - 40.0f, PedalAt.X + 40.0f, PedalAt.Y - 40.0f, PedalAt.Y + 40.0f, 0.0f, 2.0f, Dark, true);
	Box(TEXT("Line"), PedalAt.X + 40.0f, In, PedalAt.Y - 3.0f, PedalAt.Y + 3.0f, 0.0f, 6.0f, Conduit, false);
	Box(TEXT("Line"), In - 6.0f, In, PedalAt.Y - 3.0f, PedalAt.Y + 3.0f, 0.0f, 150.0f, Conduit, false);
	Paddle = Part(TEXT("Paddle"), Root, CubeMesh, FVector(PaddleAt.X, PaddleAt.Y, 4.0f), FVector(2.0f * PedalHalf, 2.0f * PedalHalf, 8.0f), Yellow, false);
	Box(TEXT("PaddleBed"), PaddleAt.X - 40.0f, PaddleAt.X + 40.0f, PaddleAt.Y - 40.0f, PaddleAt.Y + 40.0f, 0.0f, 2.0f, Dark, true);
	Box(TEXT("Line"), PaddleAt.X + 40.0f, CranePost.X + 3.0f, PaddleAt.Y - 3.0f, PaddleAt.Y + 3.0f, 0.0f, 6.0f, Conduit, false);
	Box(TEXT("Line"), CranePost.X - 3.0f, CranePost.X + 3.0f, PaddleAt.Y - 3.0f, CranePost.Y, 0.0f, 6.0f, Conduit, false);
	Box(TEXT("CranePost"), CranePost.X - 6.0f, CranePost.X + 6.0f, CranePost.Y - 6.0f, CranePost.Y + 6.0f, 0.0f, CranePost.Z, Dark, true);
	CraneArm = Part(TEXT("CraneArm"), Root, CylinderMesh, CranePost, FVector(8.0f), Yellow, false);
	CraneHook = Part(TEXT("CraneHook"), Root, CylinderMesh, CranePost, FVector(30.0f, 30.0f, 6.0f), Yellow, false);

	// ── The tank ──
	const float TX0 = TankX - TankHX, TX1 = Mouth0, TY0 = TankY - TankHY, TY1 = TankY + TankHY;
	Box(TEXT("TankFloor"), TX0, TX1, TY0, TY1, 0.0f, 4.0f, Dark, true);
	Glass(TX0 - T, TX1 + T, TY0 - T, TY0, 0.0f, TankRim);
	Glass(TX0 - T, TX0, TY0, TY1, 0.0f, TankRim);
	Glass(TX1, TX1 + T, TY0, In, 0.0f, TankRim);
	Box(TEXT("TankWall"), TX1, TX1 + T, In - T, TY1, 0.0f, ChanFloor, Steel, true);
	Box(TEXT("TankWall"), TX0 - T, TX1, TY1, TY1 + T, 0.0f, TankRim, Steel, true);
	TankWater = Part(TEXT("Water"), Root, CubeMesh, FVector(TankX, TankY, 7.0f), FVector(2 * TankHX - 2, 2 * TankHY - 2, 14.0f), Water, false);
	TankWater->SetCastShadow(false);
	Fall = Part(TEXT("Fall"), Root, CubeMesh, FVector(TX1 - 4.0f, ChanX, 60.0f), FVector(7.0f, 74.0f, 90.0f), CatFlume::Foam, false);
	Fall->SetCastShadow(false);
	// One line on the glass for each unit; the two that matter are long.
	for (int32 u = 1; u <= 6; ++u)
	{
		const float Z = WaterAt(u), Long = u == 3 || u == 4 ? 44.0f : 18.0f;
		Box(TEXT("Tick"), TX0 + 6.0f, TX0 + 6.0f + Long, TY0 - T - 1.5f, TY0 - T, Z - 1.2f, Z + 1.2f, Pale, false);
	}

	// ── The pump: the yellow plate sinks under a cat; what carries the cat is a low slab that never moves ──
	Plate = Part(TEXT("Plate"), Root, CubeMesh, FVector(PadX, PadY, PadTop * 0.5f), FVector(2 * PadHX, 2 * PadHY, PadTop), Dark, true);
	Pad = Part(TEXT("Pad"), Root, CubeMesh, FVector(PadX, PadY, 6.0f), FVector(2 * PadHX - 8, 2 * PadHY - 8, 12.0f), Yellow, false);

	// The machine guard: to the ceiling, felt but clear, so that a cat at full tilt comes down on the pump and not past it.
	UStaticMeshComponent* Guard = Box(TEXT("Guard"), -146.0f, -142.0f, PadY - PadHY, PadY + PadHY, 0.0f, 448.0f, Pale, true);
	Guard->SetVisibility(false);
	Guard->SetCollisionResponseToChannel(ECC_Visibility, ECR_Ignore);      // what the wall verbs look for: claws find no hold here
	for (const float Y : { PadY - PadHY, PadY + PadHY - 5.0f }) Box(TEXT("GuardPost"), -147.0f, -142.0f, Y, Y + 5.0f, 0.0f, 448.0f, Steel, false);
	for (const float Z : { 14.0f, 330.0f }) Box(TEXT("GuardRail"), -146.0f, -143.0f, PadY - PadHY, PadY + PadHY, Z, Z + 4.0f, Steel, false);

	// ── The gauge, straight ahead of the jump from the bench. Nothing here is solid. ──
	Gauge = CreateDefaultSubobject<USceneComponent>(TEXT("Gauge"));
	Gauge->SetupAttachment(Root);
	Gauge->SetRelativeLocationAndRotation(FVector(GaugeX, GaugeY, 0.0f), FRotator(0.0f, GaugeYaw, 0.0f));
	Part(TEXT("Foot"), Gauge, CylinderMesh, FVector(0.0f, 0.0f, 10.0f), FVector(34.0f, 34.0f, 20.0f), Dark, false);
	Riser = Part(TEXT("Riser"), Gauge, CylinderMesh, FVector(0.0f, 0.0f, 15.0f), FVector(20.0f, 20.0f, 26.0f), Water, false);
	Pipe = Part(TEXT("Pipe"), Gauge, CylinderMesh, FVector(0.0f, 0.0f, LipRest), FVector(26.0f, 26.0f, 5.0f), Pale, false);
	const FVector Behind(0.0f, 27.0f, BellTall * 0.5f);
	const auto Track = [&](float A, float B)
	{
		UStaticMeshComponent* C = Part(*Name(TEXT("Track")), Gauge, CubeMesh, FVector::ZeroVector, FVector(6.0f), Steel, false);
		Lay(C, BellAt(A) + Behind, BellAt(B) + Behind, 6.0f);
	};
	Track(0.0f, 3.0f); Track(3.0f, 4.0f); Track(4.0f, 6.0f);
	for (const float U : { 0.0f, 3.0f, 6.0f })
	{
		const FVector P = BellAt(U) + Behind;
		Part(*Name(TEXT("TrackLeg")), Gauge, CubeMesh, FVector(P.X, P.Y + 5.0f, 0.5f * P.Z), FVector(6.0f, 6.0f, P.Z), Dark, false);
	}
	// The same raised ribs as on the barrels, counted beside each place on the track.
	for (int32 u = 1; u <= 5; ++u)
	{
		const bool bGood = u == 3 || u == 4;
		const FVector B = BellAt(u) + (bGood ? FVector(-33.0f, 20.0f, 4.0f) : u == 5 ? FVector(-4.0f, 20.0f, 44.0f) : FVector(0.0f, 20.0f, -34.0f));
		for (int32 k = 0; k < u; ++k) Part(*Name(TEXT("Mark")), Gauge, CubeMesh, B + Up * (6.5f * k), FVector(bGood ? 24.0f : 16.0f, 4.0f, 3.5f), Pale, false);
	}
	Shoe = Part(TEXT("Shoe"), Gauge, CubeMesh, BellAt(0.0f) + Behind, FVector(18.0f, 22.0f, 14.0f), Dark, false);
	Mouth = Part(TEXT("Mouth"), Gauge, CylinderMesh, BellAt(0.0f), FVector(38.0f, 38.0f, BellTall), Copper, false);
	Throat = Part(TEXT("Throat"), Gauge, CylinderMesh, BellAt(0.0f), FVector(30.0f, 30.0f, 2.0f), Dark, false);
	Collar = Part(TEXT("Collar"), Gauge, CylinderMesh, BellAt(0.0f), FVector(48.0f, 48.0f, 11.0f), Steel, false);
	Lamp = Part(TEXT("Lamp"), Gauge, CylinderMesh, BellAt(0.0f), FVector(18.0f, 18.0f, 12.0f), Red, false);
	Wheel = Part(TEXT("Wheel"), Gauge, CubeMesh, FVector(-62.0f, 10.0f, 46.0f), FVector(36.0f, 4.0f, 8.0f), Copper, false);
	Wheel2 = Part(TEXT("Wheel2"), Gauge, CubeMesh, FVector(-62.0f, 10.0f, 46.0f), FVector(8.0f, 4.0f, 36.0f), Copper, false);
	Part(TEXT("Axle"), Gauge, CubeMesh, FVector(-62.0f, 22.0f, 24.0f), FVector(5.0f, 5.0f, 48.0f), Dark, false);

	FloatBall = Part(TEXT("Float"), Root, CylinderMesh, FVector(-22.0f, 292.0f, 14.0f), FVector(44.0f, 44.0f, 16.0f), Pale, false);
	Sleeve = Part(TEXT("Sleeve"), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), Dark, false);
	Ram = Part(TEXT("Ram"), Root, CylinderMesh, FVector::ZeroVector, FVector(5.0f), Pale, false);

	for (int32 i = 0; i < JetParts; ++i)
	{
		Jet.Add(Part(*Name(TEXT("Jet")), Root, CylinderMesh, FVector::ZeroVector, FVector(12.0f), CatFlume::Foam, false));
		Jet[i]->SetVisibility(false);
	}
	Puddle = Part(TEXT("Puddle"), Root, CylinderMesh, FVector::ZeroVector, FVector(10.0f, 10.0f, 1.5f), CatFlume::Foam, false);
	Puddle->SetVisibility(false);
	for (int32 i = 0; i < SplashSets * SplashDrops; ++i)
	{
		Drops.Add(Part(*Name(TEXT("Drop")), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), CatFlume::Foam, false));
		Drops[i]->SetVisibility(false);
	}
	for (int32 i = 0; i < MaxRibs; ++i)
	{
		Ribs.Add(Part(*Name(TEXT("Rib")), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), Pale, false));
		Ribs[i]->SetVisibility(false);
	}
}

void ACatToyFlume::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatToyFlume, Stroke);
	DOREPLIFETIME(ACatToyFlume, Lift);
	DOREPLIFETIME(ACatToyFlume, Units);
	DOREPLIFETIME(ACatToyFlume, bCaught);
	DOREPLIFETIME(ACatToyFlume, ReleaseAt);
	DOREPLIFETIME(ACatToyFlume, Order);
}

// ══════════════════════════════════════════════════════════════════════════
// The barrels in the machine's hand (server)
// ══════════════════════════════════════════════════════════════════════════

void ACatToyFlume::FindBarrels()
{
	Barrels.Reset();
	Known.Reset();
	for (TActorIterator<ACatLooseProp> It(GetWorld()); It; ++It) if (It->ActorHasTag(CatFlume::BarrelTag)) Barrels.Add(*It);
	Barrels.Sort([](const ACatLooseProp& A, const ACatLooseProp& B) { return A.GetName() < B.GetName(); });
	for (const ACatLooseProp* B : Barrels)
	{
		FKnown& K = Known.AddDefaulted_GetRef();
		K.Upright = B->GetBodyPose().GetRotation();
		K.Radius  = B->GetActorScale3D().Z * 50.0f;      // the engine's cylinder: as wide as it is tall, 100 cm
		K.bRack   = B->ActorHasTag(CatFlume::RackTag);
		// Red, as nothing else here is: they are followed by eye against yellow plant and blue water.
		if (UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(B->GetBody()->GetMaterial(0), this))
		{
			M->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(0.70f, 0.06f, 0.012f));
			B->GetBody()->SetMaterial(0, M);
		}
	}
}

ACatToyFlume::FHold* ACatToyFlume::HoldOf(const ACatLooseProp* Barrel)
{
	return Holds.FindByPredicate([Barrel](const FHold& H) { return H.Barrel.Get() == Barrel; });
}

void ACatToyFlume::ServerTake(ACatLooseProp* Barrel, EGoal Goal, int32 Slot, const FVector& To, float Seconds, float Arc, float Delay, bool bUnfelt)
{
	FHold* H = HoldOf(Barrel);
	if (!H)
	{
		H = &Holds.AddDefaulted_GetRef();
		H->Barrel = Barrel;
		H->Frame  = GFrameCounter;
		H->Since  = GetWorld()->GetTimeSeconds();
		// Its own tick would make it dynamic the first time a cat comes near; it is woken here instead. Awake first: a body
		// asleep takes the switch to kinematic without reporting it (CatPropSyncComponent.cpp, ReturnAllHome).
		Barrel->SetActorTickEnabled(false);
		UCatPropSyncComponent::SetDynamicState(Barrel->GetBody(), false);
	}
	else if (H->Stage == 2)
	{
		H->From     = Local(Barrel->GetBodyCentre());
		H->TurnFrom = GetActorQuat().Inverse() * Barrel->GetBodyPose().GetRotation();
		H->T0       = GetWorld()->GetTimeSeconds() + Delay;
	}
	H->Goal    = Goal;
	H->Slot    = Slot;
	H->To      = To;
	H->Seconds = Seconds;
	H->Arc     = Arc;
	H->Delay   = Delay;
	H->bDone   = false;
	H->bUnfelt = bUnfelt;
	if (bUnfelt) Barrel->SetActorEnableCollision(false);
}

void ACatToyFlume::Place(FHold& H, const FVector& Centre, const FQuat& Turn)
{
	// From the offset taken once, while nothing moved it: reading the root back every frame runs away (the prop sync's note
	// on placing a follower, 2026-12-19).
	UGeometryCollectionComponent* Body = H.Barrel->GetBody();
	const FQuat Q = GetActorQuat() * Turn;
	const FVector C = GetActorTransform().TransformPosition(Centre) - Q.RotateVector(H.CentreInRoot);
	const FTransform Now = Body->GetComponentTransform();
	FTransform Comp = H.RootInComp.Inverse() * FTransform(Q, C, H.RootInComp.GetScale3D() * Now.GetScale3D());
	Comp.SetScale3D(Now.GetScale3D());
	Body->SetWorldTransform(Comp, false, nullptr, ETeleportType::TeleportPhysics);
}

void ACatToyFlume::ServerCarry()
{
	const double Now = GetWorld()->GetTimeSeconds();
	TSet<const UPrimitiveComponent*> InMouths;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (It->IsGrabbing() && It->GetGrabbedComponent()) InMouths.Add(It->GetGrabbedComponent());

	for (int32 i = Holds.Num() - 1; i >= 0; --i)
	{
		FHold& H = Holds[i];
		ACatLooseProp* B = H.Barrel.Get();
		if (!B) { Holds.RemoveAt(i); continue; }
		UGeometryCollectionComponent* Body = B->GetBody();
		const int32 Id = Barrels.IndexOfByKey(B);
		const auto LetGo = [&]()
		{
			if (H.bUnfelt) B->SetActorEnableCollision(true);
			UCatPropSyncComponent::SetDynamicState(Body, false);
			Holds.RemoveAt(i);
		};
		if (InMouths.Contains(Body))
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: a cat pulls '%s' out of the machine"), *B->GetName());
			LetGo();
			continue;
		}
		if (H.Stage == 0)
		{
			if (GFrameCounter <= H.Frame) continue;
			UCatPropSyncComponent::SetDynamicState(Body, true);
			H.Stage = 1;
			H.Frame = GFrameCounter;
			continue;
		}
		if (H.Stage == 1)
		{
			if (GFrameCounter < H.Frame + 3) continue;
			if (Body->IsSimulatingPhysics() || Body->GetPhysicsLinearVelocity().SizeSquared() > 1.0f)
			{
				if (Now - H.Since > 1.5)
				{
					UE_LOG(LogCatVentures, Warning, TEXT("[Toy] SRV flume: '%s' does not hold still - let go"), *B->GetName());
					LetGo();
				}
				continue;
			}
			const FTransform Pose = B->GetBodyPose();
			H.RootInComp   = Pose.GetRelativeTransform(Body->GetComponentTransform());
			H.CentreInRoot = Pose.InverseTransformPositionNoScale(B->GetBodyCentre());
			H.From     = Local(B->GetBodyCentre());
			H.TurnFrom = GetActorQuat().Inverse() * Pose.GetRotation();
			H.T0       = Now + H.Delay;
			H.Stage    = 2;
			H.Frame    = GFrameCounter;
		}
		if (H.bDone)
		{
			// Put down only when the last placement has landed.
			if (H.Goal != EGoal::Rack && GFrameCounter >= H.Frame + (H.bUnfelt ? 5 : 2)) LetGo();
			continue;
		}
		if (Now < H.T0) continue;
		const float U = H.Seconds > 0.01f ? FMath::Clamp(float(Now - H.T0) / H.Seconds, 0.0f, 1.0f) : 1.0f;
		const float E = H.Goal == EGoal::Water ? U : CatFlume::Ease(U);
		const FQuat Upright = Known.IsValidIndex(Id) ? Known[Id].Upright : FQuat::Identity;
		Place(H, FMath::Lerp(H.From, H.To, E) + CatFlume::Up * (H.Arc * 4.0f * E * (1.0f - E)), FQuat::Slerp(H.TurnFrom, Upright, FMath::Min(E * 1.6f, 1.0f)));
		if (U >= 1.0f) { H.bDone = true; H.Frame = GFrameCounter; }
	}
}

int32 ACatToyFlume::FreeSpot(const ACatLooseProp* For)
{
	const float R = For->GetActorScale3D().Z * 50.0f;
	for (int32 k = 0; k < ShelfSpots; ++k)
	{
		const FVector At = SpotAt(k, R);
		bool bTaken = Holds.ContainsByPredicate([&](const FHold& H) { return H.Goal == EGoal::Shelf && H.Slot == k && H.Barrel.Get() != For; });
		for (int32 i = 0; i < Barrels.Num() && !bTaken; ++i)
		{
			if (!Barrels[i] || Barrels[i] == For) continue;
			const FVector L = Local(Barrels[i]->GetBodyCentre());
			bTaken = L.Z > ShelfTop && L.Z < ShelfTop + 90.0f && FVector::Dist2D(L, At) < R + Known[i].Radius + 2.0f;
		}
		for (TActorIterator<ACatBase> It(GetWorld()); It && !bTaken; ++It) bTaken = FVector::Dist(Local(It->GetActorLocation()), At) < R + 26.0f;
		if (!bTaken) return k;
	}
	return INDEX_NONE;
}

void ACatToyFlume::ServerRelease()
{
	FHold* Front = nullptr;
	for (FHold& H : Holds) if (H.Goal == EGoal::Rack && H.bDone && H.Slot == 0) Front = &H;
	// One at a time, and never on to something: the next press asks again.
	const FVector Entry(ChanX, -160.0f, ChanWater);
	bool bClear = true;
	for (const ACatLooseProp* B : Barrels) if (B && (!Front || B != Front->Barrel.Get())) bClear &= FVector::Dist(Local(B->GetBodyCentre()), Entry) > 52.0f;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) bClear &= FVector::Dist(Local(It->GetActorLocation()), Entry) > 58.0f;
	if (!Front || !bClear)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: the pedal is pressed, %s"), Front ? TEXT("but the channel is not clear") : TEXT("and no barrel is waiting"));
		return;
	}
	ACatLooseProp* B = Front->Barrel.Get();
	const float R = B->GetActorScale3D().Z * 50.0f;
	ReleaseAt = ServerNow();
	ServerTake(B, EGoal::Water, 0, FVector(ChanX, -160.0f, ChanWater + R * 0.4f), 0.55f, 6.0f, 0.1f, false);
	for (FHold& H : Holds)
	{
		if (H.Goal != EGoal::Rack || H.Slot == 0 || !H.Barrel.IsValid()) continue;
		ServerTake(H.Barrel.Get(), EGoal::Rack, H.Slot - 1, SlotAt(H.Slot - 1, H.Barrel->GetActorScale3D().Z * 50.0f), 0.45f, 0.0f, 0.55f, false);
	}
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: the rack lets go of '%s' (%.0f)"), *B->GetName(), B->Weight);
}

void ACatToyFlume::ServerLift()
{
	ACatLooseProp* Best = nullptr;
	float BestD = 1e6f;
	for (ACatLooseProp* B : Barrels)
	{
		if (!B || HoldOf(B) || !InTank(B->GetBodyCentre()) || UCatPropSyncComponent::IsRecovering(B->GetBody())) continue;
		const float D = FVector::Dist2D(Local(B->GetBodyCentre()), FVector(TankX + TankHX, TankY - 30.0f, 0.0f));
		if (D < BestD) { BestD = D; Best = B; }
	}
	const int32 Spot = Best ? FreeSpot(Best) : INDEX_NONE;
	if (Spot == INDEX_NONE)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: the crane's pedal is pressed, %s"), Best ? TEXT("but the shelf has no room") : TEXT("and nothing is in the tank"));
		return;
	}
	ServerTake(Best, EGoal::Shelf, Spot, SpotAt(Spot, Best->GetActorScale3D().Z * 50.0f), 1.5f, 75.0f, 0.0f, false);
	Lift.Barrel = Best;
	Lift.At     = ServerNow();
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: the crane lifts '%s' (%.0f) to place %d on the shelf"), *Best->GetName(), Best->Weight, Spot);
}

void ACatToyFlume::ServerWater(float DeltaTime, const TSet<const ACatLooseProp*>& Free)
{
	// As the bench's tanks do it: a few pushes a frame on the server's copies.
	const float Dt = FMath::Min(DeltaTime, 0.05f);
	for (int32 i = 0; i < Barrels.Num(); ++i)
	{
		const ACatLooseProp* B = Barrels[i];
		if (!B || !Free.Contains(B)) continue;
		const FVector L = Local(B->GetBodyCentre());
		const FVector V = GetActorTransform().InverseTransformVectorNoScale(B->GetBody()->GetPhysicsLinearVelocity());
		const float R = Known[i].Radius;
		FVector Flow, Aside, A = FVector::ZeroVector;
		if (InChannel(L, Flow, Aside))
		{
			const float Deep = FMath::Clamp((ChanWater - (L.Z - R)) / (2.0f * R), 0.0f, 1.0f);
			if (Deep <= 0.0f) continue;
			// Carried along, drawn to the middle of the channel, and floating high enough not to touch its floor.
			const FVector Want = Flow * Current - Aside * 2.2f;
			A = (Want - FVector(V.X, V.Y, 0.0f)) * (3.5f * FMath::Min(Deep * 2.0f, 1.0f));
			A.Z = 980.0f * 2.6f * Deep - V.Z * 5.0f * Deep;
		}
		else if (InTank(B->GetBodyCentre()))
		{
			const float Deep = FMath::Clamp((WaterAt(Units) - (L.Z - R)) / (2.0f * R), 0.0f, 1.0f);
			if (Deep <= 0.0f) continue;
			// A slow drift from the fall's side to the far one keeps the place under the fall free.
			A = (FVector(L.X > TankX ? -26.0f : 0.0f, L.Y > TankY ? -14.0f : 0.0f, 0.0f) - FVector(V.X, V.Y, 0.0f)) * (3.0f * Deep);
			A.Z = 980.0f * 1.7f * Deep - V.Z * 4.0f * Deep;
		}
		else continue;
		PushProp(B, GetActorTransform().TransformVectorNoScale(A) * Dt);
	}
}

void ACatToyFlume::ServerStrays(float DeltaTime, const TSet<const ACatLooseProp*>& Free)
{
	const float Dt = FMath::Min(DeltaTime, 0.1f);
	for (int32 i = 0; i < Barrels.Num(); ++i)
	{
		ACatLooseProp* B = Barrels[i];
		FKnown& K = Known[i];
		if (!B || !Free.Contains(B)) { K.Idle = K.Stuck = 0.0f; continue; }
		const FVector C = B->GetBodyCentre(), L = Local(C);
		const float Speed = B->GetBody()->GetPhysicsLinearVelocity().Size();
		float Nearest = 1e6f;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) Nearest = FMath::Min(Nearest, float(FVector::Dist(It->GetActorLocation(), C)));
		FVector Flow, Aside;
		bool bAway = false;
		if (InTank(C)) K.Idle = K.Stuck = 0.0f;
		else if (InChannel(L, Flow, Aside))
		{
			K.Idle = 0.0f;
			// A cat standing in the water may dam it; nothing else may.
			K.Stuck = Speed < 12.0f && Nearest > 90.0f ? K.Stuck + Dt : 0.0f;
			if (K.Stuck > 2.0f && FMath::Fmod(K.Stuck, 1.0f) < Dt) PushProp(B, GetActorTransform().TransformVectorNoScale(Flow * 90.0f - Aside * 4.0f + CatFlume::Up * 120.0f));
			bAway = K.Stuck > 8.0f;
		}
		else if (L.X > 200.0f && L.X < ChanX - ChanHalf && L.Y > -5.0f && L.Y < 270.0f && L.Z > ShelfTop && L.Z < ShelfTop + 60.0f) K.Idle = K.Stuck = 0.0f;      // on the shelf
		else
		{
			// Lying where a cat could not put it back. Moving beside a cat it is being played with.
			K.Stuck = 0.0f;
			K.Idle  = Nearest < 150.0f && Speed > 20.0f ? 0.0f : K.Idle + Dt;
			bAway   = K.Idle > (Nearest < 150.0f ? 15.0f : 5.0f);
		}
		if (!bAway) continue;
		const int32 Spot = FreeSpot(B);
		if (Spot == INDEX_NONE) continue;
		UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: '%s' lay at %s and goes back to place %d on the shelf"), *B->GetName(), *L.ToCompactString(), Spot);
		ServerTake(B, EGoal::Shelf, Spot, SpotAt(Spot, K.Radius), 0.0f, 0.0f, 0.0f, true);
		K.Idle = K.Stuck = 0.0f;
	}
}

// ══════════════════════════════════════════════════════════════════════════
// The pump (server)
// ══════════════════════════════════════════════════════════════════════════

void ACatToyFlume::ServerLanded(ACatBase* Cat, float Height)
{
	if (Height < 30.0f || bCaught) return;
	const double Now = ServerNow();
	if (bPeakDue)
	{
		if (Height <= Stroke.Fall) return;      // two at once: the better jump counts, they do not add up
	}
	else
	{
		if (Now - Stroke.At < RiseTime + (Stroke.Result == ECatFlumeStroke::Over || Stroke.Result == ECatFlumeStroke::Blown ? VentTime : HangTime)) return;
		Stroke.From = Lip;
		Stroke.At   = Now;
	}
	// Home only on to a socket that stands still where the water holds it: never one that is passing through.
	const bool bStill = FMath::Abs(ShownUnits - Units) < 0.1f;
	const bool bLow = bStill && FMath::Abs(Units - 3.0f) < 0.05f, bHigh = bStill && FMath::Abs(Units - 4.0f) < 0.05f;
	Stroke.Fall  = Height;
	Stroke.Units = Units;
	Stroke.Result = Height < LowFall ? ECatFlumeStroke::Short
		: Height < StrongFall ? (bLow ? ECatFlumeStroke::Caught : ECatFlumeStroke::Short)
		: bHigh ? ECatFlumeStroke::Caught : bLow ? ECatFlumeStroke::Blown : ECatFlumeStroke::Over;
	bPeakDue = true;
	ForceNetUpdate();
	static const TCHAR* const Said[] = { TEXT("nothing"), TEXT("falls short"), TEXT("CAUGHT"), TEXT("goes past and sprays"), TEXT("too strong: blows out of the socket") };
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: '%s' lands from %.0f, %.2f in the tank, socket at %.2f: %s"), *Cat->GetName(), Height, Units, ShownUnits, Said[int32(Stroke.Result)]);
}

void ACatToyFlume::ServerLandings()
{
	const float Floor = GetActorLocation().Z + PadTop;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		FAir& A = Air.FindOrAdd(Cat);
		const float Z = CatFlume::FeetZ(Cat);
		if (CatFlume::Climbing(Cat))
		{
			A.Apex = Z;      // a climb is not a fall
			A.bAir = true;
		}
		else if (!CatFlume::OnGround(Cat))
		{
			A.Apex = A.bAir ? FMath::Max(A.Apex, Z) : Z;
			A.bAir = true;
		}
		else
		{
			if (A.bAir && Cat->GetMovementBaseObject() == Plate) ServerLanded(Cat, FMath::Max(A.Apex - Floor, 0.0f));
			A.bAir = false;
			A.Apex = Z;
		}
	}
	if (bPeakDue && ServerNow() - Stroke.At >= RiseTime)
	{
		bPeakDue = false;
		if (Stroke.Result == ECatFlumeStroke::Caught && FMath::Abs(Units - Stroke.Units) > 0.05f) Stroke.Result = ECatFlumeStroke::Over;      // the water moved under it
		bCaught = Stroke.Result == ECatFlumeStroke::Caught;
		ForceNetUpdate();
	}
}

void ACatToyFlume::ServerReset()
{
	Stroke    = FCatFlumeStroke();
	Lift      = FCatFlumeLift();
	bCaught   = false;
	bPeakDue  = false;
	ReleaseAt = -100.0;
	for (const FHold& H : Holds) if (H.bUnfelt && H.Barrel.IsValid()) H.Barrel->SetActorEnableCollision(true);
	Holds.Reset();
	for (FKnown& K : Known) K.Idle = K.Stuck = 0.0f;
	const int32 Asked = CVarFlumeOrder.GetValueOnGameThread();
	++Resets;
	Order    = uint8(Asked >= 0 ? FMath::Min(Asked, 2) : (2 + Resets) % 3);
	bRackDue = true;
	RackAt   = GetWorld()->GetTimeSeconds() + 0.3;
	UE_LOG(LogCatVentures, Log, TEXT("[Toy] SRV flume: the queue is %s"), Order == 0 ? TEXT("2, 1, 1") : Order == 1 ? TEXT("1, 2, 1") : TEXT("1, 1, 2"));
}

// ══════════════════════════════════════════════════════════════════════════
// Every frame
// ══════════════════════════════════════════════════════════════════════════

void ACatToyFlume::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (Born < 0.0)
	{
		Born = GetWorld()->GetTimeSeconds();
		FindBarrels();
		if (HasAuthority()) { Order = 2; RackAt = Born + 1.2; }
	}

	if (HasAuthority())
	{
		if (bRackDue && GetWorld()->GetTimeSeconds() > RackAt)
		{
			// The rack takes its three as they come home: the broad one to its place in this queue, the small ones to the others.
			bRackDue = false;
			int32 Next = 0;
			for (int32 i = 0; i < Barrels.Num(); ++i)
			{
				if (!Known[i].bRack || !Barrels[i]) continue;
				int32 Slot = Order;
				if (Barrels[i]->Weight < 1.5f) { if (Next == Order) ++Next; Slot = Next++; }
				if (HoldOf(Barrels[i])) continue;
				if (UCatPropSyncComponent::IsRecovering(Barrels[i]->GetBody())) { bRackDue = true; continue; }
				ServerTake(Barrels[i], EGoal::Rack, Slot, SlotAt(Slot, Known[i].Radius), 0.35f, 0.0f, 0.0f, false);
			}
		}
		ServerCarry();

		TArray<ACatLooseProp*> All;
		FreeProps(All);
		TSet<const ACatLooseProp*> Free;
		for (const ACatLooseProp* P : All) if (P->ActorHasTag(CatFlume::BarrelTag) && !HoldOf(P)) Free.Add(P);
		float Sum = 0.0f;
		for (const ACatLooseProp* P : Free) if (InTank(P->GetBodyCentre())) Sum += P->Weight;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (InTank(It->GetActorLocation())) Sum += 1.0f;
		Units = Sum;
		ServerWater(DeltaTime, Free);
		ServerStrays(DeltaTime, Free);

		// Only stepping on counts, not standing; with two on it, only the first.
		const bool bPedal = AnyoneOn(CatFlume::PedalAt.X, CatFlume::PedalAt.Y, CatFlume::PedalHalf + 4.0f, CatFlume::PedalHalf + 4.0f);
		const bool bPaddle = AnyoneOn(CatFlume::PaddleAt.X, CatFlume::PaddleAt.Y, CatFlume::PedalHalf + 4.0f, CatFlume::PedalHalf + 4.0f);
		if (bPedal && !bPedalWas && ServerNow() - ReleaseAt > 1.2) ServerRelease();
		if (bPaddle && !bPaddleWas && ServerNow() - Lift.At > 1.9) ServerLift();
		bPedalWas  = bPedal;
		bPaddleWas = bPaddle;
		ServerLandings();
	}

	// ── What every machine works out for itself ──
	const bool bHeld = bCaught || Stroke.Result == ECatFlumeStroke::Caught;
	const float Want = FMath::Clamp(bHeld ? Stroke.Units : Units, 0.0f, 6.0f);
	// A machine that joins shows the socket and the water where they are. What the server says may come a moment after the actor.
	if (!HasAuthority() && GetWorld()->GetTimeSeconds() - Born < 1.0) { ShownUnits = Want; ShownLevel = WaterAt(Units); CollarShown = bCaught ? 1.0f : 0.0f; }
	ShownUnits = FMath::FInterpConstantTo(ShownUnits, Want, DeltaTime, 1.0f / FMath::Max(UnitTime, 0.1f));
	ShownLevel = FMath::FInterpTo(ShownLevel, WaterAt(Units), DeltaTime, 4.0f);

	const float Since = float(ServerNow() - Stroke.At);
	Kick = Stroke.Result == ECatFlumeStroke::Blown && Since > RiseTime * 0.8f && Since < 2.5f
		? 13.0f * FMath::Exp(-2.2f * (Since - RiseTime * 0.8f)) * FMath::Abs(FMath::Cos((Since - RiseTime * 0.8f) * 11.0f)) : 0.0f;
	const FVector Bell = BellAt(ShownUnits) + CatFlume::Up * Kick, Behind(0.0f, 27.0f, BellTall * 0.5f);
	Mouth->SetRelativeLocation(Bell + CatFlume::Up * (BellTall * 0.5f));
	Throat->SetRelativeLocation(Bell - CatFlume::Up * 0.4f);
	Shoe->SetRelativeLocation(Bell + Behind);
	Lamp->SetRelativeLocation(Bell + CatFlume::Up * (BellTall + 6.0f));
	CollarShown = FMath::FInterpTo(CollarShown, bCaught ? 1.0f : 0.0f, DeltaTime, 10.0f);
	Collar->SetRelativeLocation(Bell + CatFlume::Up * FMath::Lerp(BellTall - 8.0f, -1.0f, CollarShown));

	const float Bob = 0.8f * FMath::Sin(float(GetWorld()->GetTimeSeconds()) * 2.3f);
	const FVector FloatTop(-22.0f, 292.0f, ShownLevel + 11.0f + Bob);
	FloatBall->SetRelativeLocation(FloatTop - CatFlume::Up * 6.0f);
	const FVector Pin = Gauge->GetRelativeTransform().TransformPosition(Bell + Behind);
	const FVector Bracket(-22.0f, 262.0f, TankRim + 8.0f + 0.5f * (ShownLevel - 14.0f));      // over the glass, then across
	CatFlume::Lay(Sleeve, FloatTop, Bracket, 6.0f);
	CatFlume::Lay(Ram, Bracket, Pin, 5.0f);

	const auto Sink = [DeltaTime](float& Shown, bool bOn) { Shown = FMath::FInterpTo(Shown, bOn ? 1.0f : 0.0f, DeltaTime, bOn ? 22.0f : 8.0f); return Shown; };
	const float PadZ = FMath::Lerp(12.0f, 5.0f, Sink(Pressed, AnyoneOn(PadX, PadY, PadHX + 2.0f, PadHY + 2.0f)));
	Pad->SetRelativeLocation(FVector(PadX, PadY, PadZ * 0.5f));
	Pad->SetRelativeScale3D(FVector(2 * PadHX - 8, 2 * PadHY - 8, PadZ) / 100.0f);
	const float Z1 = FMath::Lerp(9.0f, 3.0f, Sink(PedalShown, AnyoneOn(CatFlume::PedalAt.X, CatFlume::PedalAt.Y, CatFlume::PedalHalf + 4.0f, CatFlume::PedalHalf + 4.0f)));
	Pedal->SetRelativeLocation(FVector(CatFlume::PedalAt, Z1 * 0.5f));
	Pedal->SetRelativeScale3D(FVector(2 * CatFlume::PedalHalf, 2 * CatFlume::PedalHalf, Z1) / 100.0f);
	const float Z2 = FMath::Lerp(9.0f, 3.0f, Sink(PaddleShown, AnyoneOn(CatFlume::PaddleAt.X, CatFlume::PaddleAt.Y, CatFlume::PedalHalf + 4.0f, CatFlume::PedalHalf + 4.0f)));
	Paddle->SetRelativeLocation(FVector(CatFlume::PaddleAt, Z2 * 0.5f));
	Paddle->SetRelativeScale3D(FVector(2 * CatFlume::PedalHalf, 2 * CatFlume::PedalHalf, Z2) / 100.0f);
	const float G = float(ServerNow() - ReleaseAt);
	const float Open = G >= 0.0f && G < 1.1f ? FMath::Min(G / 0.12f, 1.0f) * (1.0f - CatFlume::Ease((G - 0.65f) / 0.35f)) : 0.0f;
	Gate->SetRelativeLocation(FVector(ChanX, -220.0f, 160.0f + 46.0f * Open));

	Lip = FMath::FInterpTo(Lip, LipNow(), DeltaTime, 30.0f);
	Riser->SetRelativeLocation(CatFlume::Up * (0.5f * (Lip + 2.0f)));
	Riser->SetRelativeScale3D(FVector(0.20f, 0.20f, (Lip - 2.0f) / 100.0f));
	Pipe->SetRelativeLocation(CatFlume::Up * (Lip - 1.0f));
	if (bCaught) WheelTurn = FMath::Fmod(WheelTurn + 220.0f * DeltaTime, 360.0f);
	Wheel->SetRelativeRotation(FRotator(WheelTurn, 0.0f, 0.0f));
	Wheel2->SetRelativeRotation(FRotator(WheelTurn, 0.0f, 0.0f));
	if (int8(bCaught) != LampShown)
	{
		LampShown = bCaught;
		Recolor(Lamp, bCaught ? CatFlume::Green : CatFlume::Red, 1.5f);
		Recolor(Collar, bCaught ? CatFlume::Green : CatFlume::Steel, bCaught ? 1.0f : 0.0f);
	}
	ShowJets();
	ShowWater(DeltaTime);
	ShowBarrels(DeltaTime);
	ShowCrane();
}

float ACatToyFlume::LipPeak() const
{
	switch (Stroke.Result)
	{
	case ECatFlumeStroke::Caught: return BellAt(Stroke.Units).Z + 10.0f;
	case ECatFlumeStroke::Blown:  return BellAt(Stroke.Units).Z + 6.0f;
	case ECatFlumeStroke::Over:   return LipStrong;
	default: return Stroke.Fall < LowFall ? FMath::Min(LipHeld + 0.14f * Stroke.Fall, 54.0f) : LipLow;
	}
}

float ACatToyFlume::LipNow() const
{
	const float Rest = FMath::Lerp(LipRest, LipHeld, Pressed);
	const float T = float(ServerNow() - Stroke.At);
	const float Hang = Stroke.Result == ECatFlumeStroke::Over ? VentTime : HangTime;
	if (Stroke.Result != ECatFlumeStroke::None && T >= 0.0f && T < RiseTime) return FMath::Lerp(Stroke.From, LipPeak(), FMath::Sin(T / RiseTime * HALF_PI));
	if (bCaught || Stroke.Result == ECatFlumeStroke::Caught) return LipPeak();
	if (Stroke.Result == ECatFlumeStroke::None || T < 0.0f || T > RiseTime + Hang + SinkTime) return Rest;
	return FMath::Lerp(LipPeak(), Rest, CatFlume::Ease((T - RiseTime - Hang) / SinkTime));
}

void ACatToyFlume::ShowJets()
{
	const float Age = float(ServerNow() - Stroke.At) - 0.7f * RiseTime;
	const bool bBlown = Stroke.Result == ECatFlumeStroke::Blown;
	const bool bOn = (bBlown || Stroke.Result == ECatFlumeStroke::Over) && Age >= 0.0f && Age < VentTime + 0.35f;
	for (UStaticMeshComponent* J : Jet) J->SetVisibility(bOn);
	Puddle->SetVisibility(bOn && Age > 0.25f);
	if (!bOn) { JetSplash = 0.0f; return; }
	// Past the socket: one arch out of the open pipe. Blown: out of both sides of the joint.
	const FVector From(GaugeX, GaugeY, bBlown ? BellAt(Stroke.Units).Z - 2.0f : LipStrong);
	const FTransform At = Gauge->GetRelativeTransform();
	const FVector To[2] = { At.TransformPosition(FVector(-98.0f, -14.0f, 2.0f)), At.TransformPosition(FVector(98.0f, -14.0f, 2.0f)) };
	const float High = bBlown ? 16.0f : 38.0f;
	const float Head = FMath::Clamp(Age / 0.25f, 0.02f, 1.0f), Tail = FMath::Min(FMath::Clamp((Age - VentTime) / 0.35f, 0.0f, 0.98f), Head);
	const int32 Each = bBlown ? JetParts / 2 : JetParts;
	for (int32 i = 0; i < JetParts; ++i)
	{
		const FVector& End = To[i / Each];
		const auto Arch = [&](float U) { return FMath::Lerp(From, End, U) + CatFlume::Up * (4.0f * High * U * (1.0f - U)); };
		const float A = FMath::Lerp(Tail, Head, float(i % Each) / Each), B = FMath::Lerp(Tail, Head, float(i % Each + 1) / Each);
		CatFlume::Lay(Jet[i], Arch(A), Arch(B), 11.0f + 9.0f * B + 2.0f * FMath::Sin(Age * 40.0f + i));
	}
	const float Wide = 0.95f * FMath::Clamp((Age - 0.25f) / 0.4f, 0.05f, 1.0f) * (1.0f - 0.9f * Tail);
	Puddle->SetRelativeLocation(To[0]);
	Puddle->SetRelativeScale3D(FVector(Wide, Wide, 0.02f));
	if (Age > 0.25f && Age < VentTime && Age > JetSplash)
	{
		Splash(To[0], 0.8f);
		if (bBlown) Splash(To[1], 0.8f);
		JetSplash = Age + 0.45f;
	}
}

void ACatToyFlume::Splash(const FVector& At, float Size)
{
	Splashes[NextSplash] = { At, ServerNow(), Size };
	NextSplash = (NextSplash + 1) % SplashSets;
}

void ACatToyFlume::ShowWater(float DeltaTime)
{
	TankWater->SetRelativeLocation(FVector(TankX, TankY, ShownLevel * 0.5f));
	TankWater->SetRelativeScale3D(FVector(2 * TankHX - 2, 2 * TankHY - 2, ShownLevel) / 100.0f);
	const float Now = float(ServerNow());
	const float Drop = ChanWater - ShownLevel;
	Fall->SetRelativeLocation(FVector(TankX + TankHX - 4.0f, ChanX, ShownLevel + 0.5f * Drop));
	Fall->SetRelativeScale3D(FVector(6.0f + FMath::Sin(Now * 23.0f), 74.0f + 2.0f * FMath::Sin(Now * 17.0f), Drop) / 100.0f);

	// Streaks on the surface go where the water goes, at its speed.
	const float Length = ChannelLength();
	for (int32 i = 0; i < Foam.Num(); ++i)
	{
		const double S = FMath::Fmod(ServerNow() * Current + i * (Length / Foam.Num()), double(Length));
		float Yaw = 0.0f;
		const FVector P = Along(float(S), &Yaw);
		const FVector Side = FRotator(0.0f, Yaw + 90.0f, 0.0f).Vector();
		Foam[i]->SetRelativeLocationAndRotation(P + Side * (float((i * 37) % 61) - 30.0f) + CatFlume::Up * 0.6f, FRotator(0.0f, Yaw, 0.0f));
	}

	for (int32 s = 0; s < SplashSets; ++s)
	{
		const float T = float(ServerNow() - Splashes[s].T0);
		const bool bOn = T >= 0.0f && T < 0.65f;
		for (int32 i = 0; i < SplashDrops; ++i)
		{
			UStaticMeshComponent* D = Drops[s * SplashDrops + i];
			D->SetVisibility(bOn);
			if (!bOn) continue;
			const float A = 2.0f * PI * i / SplashDrops + s;
			D->SetRelativeLocation(Splashes[s].At + FVector(FMath::Cos(A), FMath::Sin(A), 0.0f) * ((10.0f + 70.0f * T) * Splashes[s].Size)
				+ CatFlume::Up * (FMath::Max(260.0f * T - 420.0f * T * T, 0.0f) * Splashes[s].Size));
			D->SetRelativeScale3D(FVector(0.13f * Splashes[s].Size * (1.0f - 0.8f * T)));
		}
	}
}

void ACatToyFlume::ShowBarrels(float DeltaTime)
{
	int32 Next = 0;
	for (int32 i = 0; i < Barrels.Num(); ++i)
	{
		const ACatLooseProp* B = Barrels[i];
		if (!B || B->IsHidden()) continue;
		const FTransform Pose = B->GetBodyPose();
		const FVector C = B->GetBodyCentre(), L = Local(C);
		const float R = Known[i].Radius;

		// One raised rib for each unit.
		const FVector Axis = (Pose.GetRotation() * Known[i].Upright.Inverse()).RotateVector(CatFlume::Up);
		const int32 Count = FMath::Max(FMath::RoundToInt(B->Weight), 1);
		for (int32 k = 0; k < Count && Next < Ribs.Num(); ++k, ++Next)
		{
			Ribs[Next]->SetVisibility(true);
			Ribs[Next]->SetWorldLocationAndRotation(C + Axis * ((k - 0.5f * (Count - 1)) * R * 0.8f), FRotationMatrix::MakeFromZ(Axis).ToQuat());
			Ribs[Next]->SetWorldScale3D(FVector(2.0f * R + 4.0f, 2.0f * R + 4.0f, 5.5f) / 100.0f);
		}

		FVector Flow, Aside;
		const bool bTank = InTank(C);
		const float Surface = bTank ? ShownLevel : ChanWater;
		const bool bWet = (bTank || InChannel(L, Flow, Aside)) && L.Z - R < Surface - 3.0f;
		if (bWet && !Known[i].bWet) Splash(FVector(L.X, L.Y, Surface), 0.9f + 0.25f * Count);
		Known[i].bWet = bWet;
	}
	for (; Next < Ribs.Num(); ++Next) Ribs[Next]->SetVisibility(false);
}

void ACatToyFlume::ShowCrane()
{
	// Folded over the tank until it has a barrel; then the hook is on it.
	const float T = float(ServerNow() - Lift.At);
	FVector Hook(118.0f, 316.0f, 176.0f);
	if (Lift.Barrel && T >= 0.0f && T < 2.1f)
	{
		const FVector On = Local(Lift.Barrel->GetBodyCentre()) + CatFlume::Up * (Lift.Barrel->GetActorScale3D().Z * 50.0f + 3.0f);
		Hook = FMath::Lerp(On, Hook, CatFlume::Ease((T - 1.75f) / 0.35f));
	}
	CraneHook->SetRelativeLocation(Hook);
	CatFlume::Lay(CraneArm, CatFlume::CranePost, Hook, 8.0f);
}

FString ACatToyFlume::Describe() const
{
	return FString::Printf(TEXT("%.2f in the tank, socket at %.2f, last fall %.0f, result %d, %s, lip %.0f, pad %.2f down, order %d, %d in hand"), Units, ShownUnits,
		Stroke.Fall, int32(Stroke.Result), bCaught ? TEXT("caught") : TEXT("open"), Lip, Pressed, Order, Holds.Num());
}
