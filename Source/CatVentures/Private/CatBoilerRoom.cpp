// CatBoilerRoom.cpp — see the header. The water, the socket and the pump follow CatToyFlume.cpp (Toy Bench, bay 8).

#include "CatBoilerRoom.h"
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
#include "GameFramework/PlayerController.h"
#include "GeometryCollection/GeometryCollectionComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Net/UnrealNetwork.h"

namespace CatBoiler
{
	const FLinearColor Yellow(0.85f, 0.50f, 0.03f), Dark(0.05f, 0.055f, 0.065f), Steel(0.32f, 0.35f, 0.38f), Water(0.02f, 0.30f, 0.60f),
		Red(0.75f, 0.03f, 0.02f), Green(0.03f, 0.60f, 0.10f), Pale(0.75f, 0.75f, 0.70f), Foam(0.40f, 0.72f, 1.0f), Copper(0.42f, 0.13f, 0.04f),
		Conduit(0.02f, 0.10f, 0.45f), Rope(0.42f, 0.33f, 0.20f);
	const FName Bay(TEXT("BoilerRoom")), BarrelTag(TEXT("BoilerBarrel")), ChockTag(TEXT("BoilerChock")), GoTag(TEXT("BoilerGo"));
	const FVector Up(0.0f, 0.0f, 1.0f);

	// The channel, the tank, the pump and the gauge: bay 8's.
	constexpr float ChanX = 379.0f, ChanHalf = 42.0f, ChanStart = -190.0f, BendAt = 280.0f, ChanFloor = 84.0f, ChanWater = 108.0f, ChanRim = 134.0f;
	constexpr float TankX = 60.0f, TankY = 344.0f, TankHX = 110.0f, TankHY = 79.0f, TankRim = 140.0f;
	constexpr float PadX = -30.0f, PadY = 35.0f, PadHX = 110.0f, PadHY = 115.0f, PadTop = 4.0f;
	constexpr float GaugeX = -178.0f, GaugeY = 50.0f, GaugeYaw = 80.0f;
	constexpr float LipRest = 20.0f, LipHeld = 32.0f, LipLow = 72.0f, LipStrong = 106.0f, BellTall = 30.0f;
	constexpr float RiseTime = 0.35f, HangTime = 0.55f, VentTime = 1.20f, SinkTime = 0.70f;
	constexpr int32 JetParts = 8, Streaks = 20, SplashDrops = 7, MaxRibs = 16, SprayDrops = 34, HoseParts = 8, BeadCount = 9;

	// The deck, the rack, the trolley's lane, the sling and its basket.
	constexpr float DeckTop = 155.0f, DeckX0 = 90.0f, DeckX1 = 331.0f, DeckY0 = -75.0f, DeckY1 = 256.0f, StepTop = 118.0f;
	constexpr float SillTop = 136.0f, LaneY = 205.0f, LaneX0 = 150.0f, LaneX1 = 283.0f, BedTop = 178.0f;
	constexpr float SlingX = 225.0f, SlingY = 379.0f, SlingUp = 300.0f, SlingDown = 126.0f, Ceil = 436.0f;
	constexpr float BasketX = 296.0f, BasketY = 142.0f, BasketTop = 300.0f, BasketRise = 88.0f, BasketHalf = 27.0f;
	const FVector2D BrakeAt(135.0f, 118.0f), PaddleAt(20.0f, 206.0f);
	constexpr float BrakeHX = 34.0f, BrakeHY = 26.0f, PedalHalf = 36.0f;
	const FVector CranePost(200.0f, 297.0f, 172.0f);
	constexpr int32 Spots = 5;
	const FVector2D SpotXY[Spots] = { { 298, 118 }, { 298, 66 }, { 298, 14 }, { 298, -38 }, { 240, -45 } };

	// The main: from the socket by a hose to an elbow, into the drum on the east wall, down to the outlet and its basin.
	const FVector Elbow(-222.0f, 10.0f, 268.0f), DrumIn(-335.0f, 10.0f, 300.0f), DrumMid(-383.0f, 20.0f, 305.0f), Spout(-411.0f, 150.0f, 128.0f);
	constexpr float DrumLong = 320.0f, DrumWide = 98.0f, GlassLow = 140.0f, GlassTall = 90.0f, BasinTop = 24.0f;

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

FVector ACatBoilerRoom::BellAt(float InUnits)
{
	using namespace CatBoiler;
	// The bent track, in the gauge's space: aside, over the pipe and low, over the pipe and high, off the other side.
	static const FVector At[7] = { { 120, 0, 40 }, { 84, 0, 48 }, { 48, 0, 56 }, { 0, 0, 66 }, { 0, 0, 96 }, { -46, 0, 104 }, { -80, 0, 110 } };
	const float U = FMath::Clamp(InUnits, 0.0f, 6.0f);
	const int32 I = FMath::Min(FMath::FloorToInt(U), 5);
	return FMath::Lerp(At[I], At[I + 1], U - I);
}

float ACatBoilerRoom::ChannelLength()
{
	using namespace CatBoiler;
	return (BendAt - ChanStart) + (ChanX - BendAt) * HALF_PI + (BendAt - (TankX + TankHX));
}

FVector ACatBoilerRoom::Along(float D, float* OutYaw)
{
	using namespace CatBoiler;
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

bool ACatBoilerRoom::InChannel(const FVector& L, FVector& OutFlow, FVector& OutAside)
{
	using namespace CatBoiler;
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

bool ACatBoilerRoom::InTank(const FVector& World) const
{
	using namespace CatBoiler;
	const FVector L = Local(World);
	return FMath::Abs(L.X - TankX) < TankHX && FMath::Abs(L.Y - TankY) < TankHY && L.Z > -10.0f && L.Z < ChanFloor + 6.0f;
}

ACatBoilerRoom::ACatBoilerRoom()
{
	using namespace CatBoiler;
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
		Foam.Add(Part(*Name(TEXT("Foam")), Root, CubeMesh, FVector(ChanX, 0.0f, ChanWater), FVector(26.0f, 4.0f, 1.0f), CatBoiler::Foam, false));
		Foam[i]->SetCastShadow(false);
	}

	// ── The rack: two barrels on a sloped board under a mesh cage, held by the chock on the sill in front of them ──
	const FVector Low = SlotAt(0, 0.0f) + FVector(0.0f, 24.0f, -6.0f), High = SlotAt(1, 0.0f) + FVector(0.0f, -26.0f, 0.0f);
	UStaticMeshComponent* Board = Part(*Name(TEXT("RackBoard")), Root, CubeMesh, (Low + High) * 0.5f - Up * 1.0f, FVector(80.0f, (High - Low).Size(), 5.0f), Dark, false);
	Board->SetRelativeRotation(FRotator(0.0f, 0.0f, FMath::RadiansToDegrees(FMath::Atan2(High.Z - Low.Z, Low.Y - High.Y))));
	Box(TEXT("RackSill"), In - T, Out + T, -230.0f, -196.0f, 128.0f, SillTop, Dark, true);
	UStaticMeshComponent* Cage = Box(TEXT("Cage"), In - 4.0f, Out + 4.0f, -356.0f, -230.0f, 126.0f, 206.0f, Pale, true);
	Cage->SetVisibility(false);
	Cage->SetCollisionResponseToChannel(ECC_Destructible, ECR_Ignore);
	for (const float X : { In - 4.0f, Out - 2.0f }) for (const float Y : { -356.0f, -236.0f }) Box(TEXT("RackPost"), X, X + 6.0f, Y, Y + 6.0f, 0.0f, 206.0f, Dark, false);
	for (const float X : { In - 4.0f, Out - 2.0f }) for (const float Z : { 164.0f, 201.0f }) Box(TEXT("RackBar"), X + 1.0f, X + 5.0f, -356.0f, -230.0f, Z, Z + 4.0f, Steel, false);
	for (int32 i = 0; i < 6; ++i) Box(TEXT("RackTop"), In - 4.0f, Out + 4.0f, -354.0f + 24.0f * i, -351.0f + 24.0f * i, 202.0f, 206.0f, Steel, false);

	// ── The trolley: a caged cradle on two rails. The bar in the floor of the deck is its brake. ──
	for (const float Y : { LaneY - 24.0f, LaneY + 24.0f }) Box(TEXT("Rail"), LaneX0 - 42.0f, DeckX1 - 2.0f, Y - 2.0f, Y + 2.0f, DeckTop, DeckTop + 3.0f, Steel, false);
	Cart = CreateDefaultSubobject<USceneComponent>(TEXT("Cart"));
	Cart->SetupAttachment(Root);
	Cart->SetRelativeLocation(FVector(LaneX0, LaneY, DeckTop + 14.0f));
	UStaticMeshComponent* CartBody = Part(TEXT("CartBody"), Cart, CubeMesh, FVector(0.0f, 0.0f, 27.0f), FVector(70.0f, 66.0f, 78.0f), Pale, true);
	CartBody->SetVisibility(false);
	CartBody->SetCollisionResponseToChannel(ECC_Destructible, ECR_Ignore);
	Part(TEXT("CartBed"), Cart, CubeMesh, FVector(0.0f, 0.0f, 6.0f), FVector(70.0f, 60.0f, 6.0f), Yellow, false);
	for (const float X : { -34.0f, 34.0f }) for (const float Y : { -29.0f, 29.0f }) Part(*Name(TEXT("CartPost")), Cart, CubeMesh, FVector(X, Y, 36.0f), FVector(4.0f, 4.0f, 58.0f), Yellow, false);
	for (const float Y : { -29.0f, 29.0f }) for (const float Z : { 34.0f, 64.0f }) Part(*Name(TEXT("CartBar")), Cart, CubeMesh, FVector(0.0f, Y, Z), FVector(70.0f, 3.0f, 3.0f), Yellow, false);
	Part(TEXT("CartBack"), Cart, CubeMesh, FVector(-34.0f, 0.0f, 48.0f), FVector(3.0f, 60.0f, 4.0f), Yellow, false);
	for (const float X : { -22.0f, 22.0f }) for (const float Y : { -24.0f, 24.0f })
		Part(*Name(TEXT("CartWheel")), Cart, CylinderMesh, FVector(X, Y, -4.0f), FVector(15.0f, 15.0f, 5.0f), Dark, false)->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
	Part(TEXT("Flap"), Cart, CubeMesh, FVector(36.0f, 0.0f, 24.0f), FVector(3.0f, 58.0f, 34.0f), Red, false);
	Box(TEXT("BrakeBed"), BrakeAt.X - BrakeHX - 4.0f, BrakeAt.X + BrakeHX + 4.0f, BrakeAt.Y - BrakeHY - 4.0f, BrakeAt.Y + BrakeHY + 4.0f, DeckTop, DeckTop + 2.0f, Dark, false);
	Part(TEXT("Brake"), Root, CubeMesh, FVector(BrakeAt.X, BrakeAt.Y, DeckTop + 5.0f), FVector(2.0f * BrakeHX, 2.0f * BrakeHY, 9.0f), Red, false);
	Box(TEXT("BrakeLink"), BrakeAt.X - 3.0f, BrakeAt.X + 3.0f, BrakeAt.Y + BrakeHY, LaneY - 26.0f, DeckTop, DeckTop + 5.0f, Conduit, false);
	Part(TEXT("Shoe1"), Root, CubeMesh, FVector(BrakeAt.X, LaneY - 34.0f, DeckTop + 9.0f), FVector(26.0f, 8.0f, 18.0f), Red, false);

	// ── The sling over the channel and the basket that balances it, on one rope over two sheaves ──
	for (int32 i = 0; i < 8; ++i) Ropes.Add(Part(*Name(TEXT("Rope")), Root, CylinderMesh, FVector::ZeroVector, FVector(3.0f), Rope, false));
	for (int32 i = 0; i < 8; ++i) Ropes[i]->SetCastShadow(false);
	for (const FVector2D At : { FVector2D(SlingX, SlingY), FVector2D(BasketX, BasketY) })
	{
		Part(*Name(TEXT("Sheave")), Root, CylinderMesh, FVector(At.X, At.Y, Ceil - 14.0f), FVector(24.0f, 24.0f, 6.0f), Copper, false)->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
		Box(TEXT("SheaveHang"), At.X - 4.0f, At.X + 4.0f, At.Y - 5.0f, At.Y + 5.0f, Ceil - 16.0f, 450.0f, Dark, false);
	}
	Part(TEXT("SlingPan"), Root, CylinderMesh, FVector(SlingX, SlingY, SlingUp - 24.0f), FVector(46.0f, 46.0f, 4.0f), Yellow, false);
	Part(TEXT("SlingRing"), Root, CylinderMesh, FVector(SlingX, SlingY, SlingUp + 34.0f), FVector(12.0f, 12.0f, 5.0f), Yellow, false);
	Basket = CreateDefaultSubobject<USceneComponent>(TEXT("Basket"));
	Basket->SetupAttachment(Root);
	Basket->SetRelativeLocation(FVector(BasketX, BasketY, BasketTop));
	Part(TEXT("BasketDish"), Basket, CubeMesh, FVector(0.0f, 0.0f, -3.0f), FVector(2.0f * BasketHalf, 2.0f * BasketHalf, 6.0f), Yellow, true);
	for (const float X : { -BasketHalf, BasketHalf }) Part(*Name(TEXT("BasketRod")), Basket, CubeMesh, FVector(0.0f, X, 32.0f), FVector(4.0f, 4.0f, 66.0f), Yellow, false);
	Part(TEXT("BasketYoke"), Basket, CubeMesh, FVector(0.0f, 0.0f, 64.0f), FVector(5.0f, 2.0f * BasketHalf + 4.0f, 5.0f), Yellow, false);

	// ── The crane's pedal, joined to it by a blue line along the floor ──
	Part(TEXT("Paddle"), Root, CubeMesh, FVector(PaddleAt.X, PaddleAt.Y, 4.0f), FVector(2.0f * PedalHalf, 2.0f * PedalHalf, 8.0f), Yellow, false);
	Box(TEXT("PaddleBed"), PaddleAt.X - 40.0f, PaddleAt.X + 40.0f, PaddleAt.Y - 40.0f, PaddleAt.Y + 40.0f, 0.0f, 2.0f, Dark, true);
	Box(TEXT("Line"), PaddleAt.X + 40.0f, CranePost.X + 3.0f, PaddleAt.Y - 3.0f, PaddleAt.Y + 3.0f, 0.0f, 6.0f, Conduit, false);
	Box(TEXT("Line"), CranePost.X - 3.0f, CranePost.X + 3.0f, PaddleAt.Y - 3.0f, CranePost.Y, 0.0f, 6.0f, Conduit, false);
	Box(TEXT("CranePost"), CranePost.X - 6.0f, CranePost.X + 6.0f, CranePost.Y - 6.0f, CranePost.Y + 6.0f, 0.0f, CranePost.Z, Dark, true);
	Part(TEXT("CraneArm"), Root, CylinderMesh, CranePost, FVector(8.0f), Yellow, false);
	Part(TEXT("CraneHook"), Root, CylinderMesh, CranePost, FVector(30.0f, 30.0f, 6.0f), Yellow, false);

	// ── The tank ──
	const float TX0 = TankX - TankHX, TX1 = Mouth0, TY0 = TankY - TankHY, TY1 = TankY + TankHY;
	Box(TEXT("TankFloor"), TX0, TX1, TY0, TY1, 0.0f, 4.0f, Dark, true);
	Glass(TX0 - T, TX1 + T, TY0 - T, TY0, 0.0f, TankRim);
	Glass(TX0 - T, TX0, TY0, TY1, 0.0f, TankRim);
	Glass(TX1, TX1 + T, TY0, In, 0.0f, TankRim);
	Box(TEXT("TankWall"), TX1, TX1 + T, In - T, TY1, 0.0f, ChanFloor, Steel, true);
	Box(TEXT("TankWall"), TX0 - T, TX1, TY1, TY1 + T, 0.0f, TankRim, Steel, true);
	Part(TEXT("Water"), Root, CubeMesh, FVector(TankX, TankY, 7.0f), FVector(2 * TankHX - 2, 2 * TankHY - 2, 14.0f), Water, false);
	Part(TEXT("Fall"), Root, CubeMesh, FVector(TX1 - 4.0f, ChanX, 60.0f), FVector(7.0f, 74.0f, 90.0f), CatBoiler::Foam, false);
	// One line on the glass for each unit; the two that matter are long.
	for (int32 u = 1; u <= 6; ++u)
	{
		const float Z = WaterAt(u), Long = u == 3 || u == 4 ? 44.0f : 18.0f;
		Box(TEXT("Tick"), TX0 + 6.0f, TX0 + 6.0f + Long, TY0 - T - 1.5f, TY0 - T, Z - 1.2f, Z + 1.2f, Pale, false);
	}

	// ── The pump: the yellow plate sinks under a cat; what carries the cat is a low slab that never moves ──
	Part(TEXT("Plate"), Root, CubeMesh, FVector(PadX, PadY, PadTop * 0.5f), FVector(2 * PadHX, 2 * PadHY, PadTop), Dark, true);
	Part(TEXT("Pad"), Root, CubeMesh, FVector(PadX, PadY, 6.0f), FVector(2 * PadHX - 8, 2 * PadHY - 8, 12.0f), Yellow, false);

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
	Part(TEXT("Riser"), Gauge, CylinderMesh, FVector(0.0f, 0.0f, 15.0f), FVector(20.0f, 20.0f, 26.0f), Water, false);
	Part(TEXT("Pipe"), Gauge, CylinderMesh, FVector(0.0f, 0.0f, LipRest), FVector(26.0f, 26.0f, 5.0f), Pale, false);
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
	Part(TEXT("Shoe"), Gauge, CubeMesh, BellAt(0.0f) + Behind, FVector(18.0f, 22.0f, 14.0f), Dark, false);
	Part(TEXT("Mouth"), Gauge, CylinderMesh, BellAt(0.0f), FVector(38.0f, 38.0f, BellTall), Copper, false);
	Part(TEXT("Throat"), Gauge, CylinderMesh, BellAt(0.0f), FVector(30.0f, 30.0f, 2.0f), Dark, false);
	Part(TEXT("Collar"), Gauge, CylinderMesh, BellAt(0.0f), FVector(48.0f, 48.0f, 11.0f), Steel, false);
	Part(TEXT("Lamp"), Gauge, CylinderMesh, BellAt(0.0f), FVector(18.0f, 18.0f, 12.0f), Red, false);

	Part(TEXT("Float"), Root, CylinderMesh, FVector(-22.0f, 292.0f, 14.0f), FVector(44.0f, 44.0f, 16.0f), Pale, false);
	Part(TEXT("Sleeve"), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), Dark, false);
	Part(TEXT("Ram"), Root, CylinderMesh, FVector::ZeroVector, FVector(5.0f), Pale, false);

	for (int32 i = 0; i < JetParts; ++i)
	{
		Jet.Add(Part(*Name(TEXT("Jet")), Root, CylinderMesh, FVector::ZeroVector, FVector(12.0f), CatBoiler::Foam, false));
		Jet[i]->SetVisibility(false);
	}
	Part(TEXT("Puddle"), Root, CylinderMesh, FVector::ZeroVector, FVector(10.0f, 10.0f, 1.5f), CatBoiler::Foam, false);
	for (int32 i = 0; i < SplashSets * SplashDrops; ++i)
	{
		Drops.Add(Part(*Name(TEXT("Drop")), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), CatBoiler::Foam, false));
		Drops[i]->SetVisibility(false);
	}
	for (int32 i = 0; i < MaxRibs; ++i)
	{
		Ribs.Add(Part(*Name(TEXT("Rib")), Root, CylinderMesh, FVector::ZeroVector, FVector(9.0f), Pale, false));
		Ribs[i]->SetVisibility(false);
	}

	// ── What the pump is for: the main. Hose, elbow, the header drum on the east wall with its sight glass, the outlet, its basin ──
	for (int32 i = 0; i < SprayDrops; ++i)
	{
		Spray.Add(Part(*Name(TEXT("Spray")), Root, CylinderMesh, FVector::ZeroVector, FVector(8.0f), CatBoiler::Foam, false));
		Spray[i]->SetVisibility(false);
		Spray[i]->SetCastShadow(false);
	}
	Part(TEXT("Plume"), Root, CylinderMesh, FVector::ZeroVector, FVector(12.0f), CatBoiler::Foam, false);
	for (int32 i = 0; i < HoseParts; ++i) Hose.Add(Part(*Name(TEXT("Hose")), Root, CylinderMesh, FVector::ZeroVector, FVector(15.0f), Copper, false));
	for (int32 i = 0; i < BeadCount; ++i)
	{
		Beads.Add(Part(*Name(TEXT("Bead")), Root, CylinderMesh, FVector::ZeroVector, FVector(18.0f), CatBoiler::Foam, false));
		Beads[i]->SetVisibility(false);
	}
	Lay(Part(TEXT("MainPipe"), Root, CylinderMesh, FVector::ZeroVector, FVector(18.0f), Copper, false), Elbow, DrumIn, 18.0f);
	Part(TEXT("ElbowBand"), Root, CylinderMesh, Elbow, FVector(28.0f, 28.0f, 14.0f), Dark, false);
	Box(TEXT("ElbowHang"), Elbow.X - 2.0f, Elbow.X + 2.0f, Elbow.Y - 2.0f, Elbow.Y + 2.0f, Elbow.Z, 450.0f, Dark, false);
	Part(TEXT("Drum"), Root, CylinderMesh, DrumMid, FVector(DrumWide, DrumWide, DrumLong), Steel, false)->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
	for (const float Y : { -120.0f, -30.0f, 60.0f })
	{
		Part(*Name(TEXT("DrumBand")), Root, CylinderMesh, FVector(DrumMid.X, DrumMid.Y + Y, DrumMid.Z), FVector(DrumWide + 6.0f, DrumWide + 6.0f, 8.0f), Dark, false)->SetRelativeRotation(FRotator(0.0f, 0.0f, 90.0f));
		Box(TEXT("DrumHang"), DrumMid.X - 3.0f, DrumMid.X + 3.0f, DrumMid.Y + Y - 3.0f, DrumMid.Y + Y + 3.0f, DrumMid.Z, 450.0f, Dark, false);
	}
	const FVector GlassAt(-414.0f, 98.0f, 0.0f);
	for (const float Z : { GlassLow - 4.0f, GlassLow + GlassTall }) Part(*Name(TEXT("GlassCap")), Root, CylinderMesh, FVector(GlassAt.X, GlassAt.Y, Z + 2.0f), FVector(26.0f, 26.0f, 8.0f), Copper, false);
	for (const float Y : { -11.0f, 11.0f }) Part(*Name(TEXT("GlassRod")), Root, CubeMesh, FVector(GlassAt.X, GlassAt.Y + Y, GlassLow + 0.5f * GlassTall), FVector(3.0f, 3.0f, GlassTall), Steel, false);
	Part(TEXT("GlassBack"), Root, CubeMesh, FVector(GlassAt.X - 9.0f, GlassAt.Y, GlassLow + 0.5f * GlassTall), FVector(2.0f, 22.0f, GlassTall), Pale, false);
	Part(TEXT("GlassFill"), Root, CylinderMesh, FVector(GlassAt.X, GlassAt.Y, GlassLow + 2.0f), FVector(16.0f, 16.0f, 4.0f), Water, false);
	Part(TEXT("MainLamp"), Root, CylinderMesh, FVector(GlassAt.X, GlassAt.Y, GlassLow + GlassTall + 14.0f), FVector(20.0f, 20.0f, 14.0f), Red, false);
	Lay(Part(TEXT("Outlet"), Root, CylinderMesh, FVector::ZeroVector, FVector(16.0f), Copper, false), FVector(Spout.X, Spout.Y, DrumMid.Z - 20.0f), Spout, 16.0f);
	Part(TEXT("OutletLip"), Root, CylinderMesh, Spout, FVector(24.0f, 24.0f, 8.0f), Dark, false);
	Part(TEXT("Wheel"), Root, CubeMesh, FVector(Spout.X + 15.0f, Spout.Y, 196.0f), FVector(4.0f, 44.0f, 8.0f), Copper, false);
	Part(TEXT("Wheel2"), Root, CubeMesh, FVector(Spout.X + 15.0f, Spout.Y, 196.0f), FVector(4.0f, 8.0f, 44.0f), Copper, false);
	Part(TEXT("Pour"), Root, CylinderMesh, FVector(Spout.X, Spout.Y, 70.0f), FVector(12.0f, 12.0f, 100.0f), CatBoiler::Foam, false);
	Box(TEXT("Basin"), -434.0f, -388.0f, Spout.Y - 42.0f, Spout.Y + 42.0f, 0.0f, 4.0f, Dark, true);
	Box(TEXT("Basin"), -392.0f, -388.0f, Spout.Y - 42.0f, Spout.Y + 42.0f, 0.0f, BasinTop, Steel, true);
	for (const float Y : { -42.0f, 38.0f }) Box(TEXT("Basin"), -434.0f, -388.0f, Spout.Y + Y, Spout.Y + Y + 4.0f, 0.0f, BasinTop, Steel, true);
	Part(TEXT("BasinWater"), Root, CubeMesh, FVector(-413.0f, Spout.Y, 5.0f), FVector(41.0f, 76.0f, 2.0f), Water, false);
}

FVector ACatBoilerRoom::SlotAt(int32 Slot, float Radius) { using namespace CatBoiler; return FVector(ChanX, -252.0f - 48.0f * Slot, 142.0f + 9.0f * Slot + Radius); }
FVector ACatBoilerRoom::SpotAt(int32 Spot, float Radius) { using namespace CatBoiler; return FVector(SpotXY[Spot], DeckTop + Radius + 0.5f); }
FVector ACatBoilerRoom::TrolleyAt(float Pos) const { using namespace CatBoiler; return FVector(FMath::Lerp(LaneX0, LaneX1, Pos), LaneY, DeckTop + 14.0f); }
FVector ACatBoilerRoom::SlingAt(float InDrop, float Radius) const { using namespace CatBoiler; return FVector(SlingX, SlingY, FMath::Lerp(SlingUp, SlingDown, InDrop) - 20.0f + Radius); }

float ACatBoilerRoom::RadiusOf(const ACatLooseProp* Thing) const
{
	using namespace CatBoiler;
	const int32 Id = Barrels.IndexOfByKey(Thing);
	return Known.IsValidIndex(Id) ? Known[Id].Radius : 14.0f;
}

/** Where the machine wants what it holds, this frame. */
FVector ACatBoilerRoom::HoldAt(const FHold& H) const
{
	using namespace CatBoiler;
	const float R = RadiusOf(H.Thing.Get());
	return H.Goal == EGoal::Trolley ? TrolleyAt(Trolley) + Up * (BedTop - DeckTop - 14.0f + R)
		: H.Goal == EGoal::Sling ? SlingAt(Drop, R) : H.To;
}

bool ACatBoilerRoom::AnyoneOn(const FVector2D& At, float HX, float HY, float Floor) const
{
	using namespace CatBoiler;
	// Each machine looks at the cats it sees: nothing to send, and a guest's own paws press at once.
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		const FVector L = Local(It->GetActorLocation());
		const float Z = FeetZ(*It) - GetActorLocation().Z - Floor;
		if (FMath::Abs(L.X - At.X) < HX && FMath::Abs(L.Y - At.Y) < HY && Z > -8.0f && Z < 11.0f) return true;
	}
	return false;
}

bool ACatBoilerRoom::ClearAt(const FVector& At, float Room, const ACatLooseProp* Except) const
{
	using namespace CatBoiler;
	for (const ACatLooseProp* B : Barrels) if (B && B != Except && FVector::Dist(Local(B->GetBodyCentre()), At) < Room) return false;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (FVector::Dist(Local(It->GetActorLocation()), At) < Room + 6.0f) return false;
	return true;
}

void ACatBoilerRoom::GetLifetimeReplicatedProps(TArray<FLifetimeProperty>& OutLifetimeProps) const
{
	using namespace CatBoiler;
	Super::GetLifetimeReplicatedProps(OutLifetimeProps);
	DOREPLIFETIME(ACatBoilerRoom, Stroke);
	DOREPLIFETIME(ACatBoilerRoom, Lift);
	DOREPLIFETIME(ACatBoilerRoom, HopAt);
	DOREPLIFETIME(ACatBoilerRoom, HopFall);
	DOREPLIFETIME(ACatBoilerRoom, Units);
	DOREPLIFETIME(ACatBoilerRoom, bCaught);
	DOREPLIFETIME(ACatBoilerRoom, Trolley);
	DOREPLIFETIME(ACatBoilerRoom, Drop);
}

void ACatBoilerRoom::OnRep_Caught() { if (bCaught) Connected(); else bTold = false; }

void ACatBoilerRoom::Connected()
{
	using namespace CatBoiler;
	if (bTold) return;
	bTold = true;
	OnWaterConnected.Broadcast();
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] %s the water is connected"), HasAuthority() ? TEXT("SRV") : TEXT("CLI"));
}

// ══════════════════════════════════════════════════════════════════════════
// What the machine has in hand (server)
// ══════════════════════════════════════════════════════════════════════════

void ACatBoilerRoom::FindBarrels()
{
	using namespace CatBoiler;
	Barrels.Reset();
	Known.Reset();
	for (TActorIterator<ACatLooseProp> It(GetWorld()); It; ++It)
	{
		if (It->ActorHasTag(BarrelTag)) Barrels.Add(*It);
		if (It->ActorHasTag(ChockTag)) { Chock = *It; ChockSeat = Local(It->GetBodyCentre()); }
	}
	Barrels.Sort([](const ACatLooseProp& A, const ACatLooseProp& B) { return A.GetName() < B.GetName(); });
	static const FName Places[] = { TEXT("BoilerRack0"), TEXT("BoilerRack1"), TEXT("BoilerTrolley"), TEXT("BoilerSling"), TEXT("BoilerBasket") };
	for (const ACatLooseProp* B : Barrels)
	{
		FKnown& K = Known.AddDefaulted_GetRef();
		K.Upright = GetActorQuat().Inverse() * B->GetBodyPose().GetRotation();
		K.Radius  = B->GetActorScale3D().Z * 50.0f;      // the engine's cylinder: as wide as it is tall, 100 cm
		for (int8 i = 0; i < 5; ++i) if (B->ActorHasTag(Places[i])) K.Place = i;
		// Red, as little else here is: they are followed by eye against yellow plant and blue water.
		if (UMaterialInstanceDynamic* M = UMaterialInstanceDynamic::Create(B->GetBody()->GetMaterial(0), this))
		{
			M->SetVectorParameterValue(TEXT("BaseColor"), FLinearColor(0.70f, 0.06f, 0.012f));
			B->GetBody()->SetMaterial(0, M);
		}
	}
}

const ACatBoilerRoom::FHold* ACatBoilerRoom::HoldOf(const ACatLooseProp* Thing) const
{
	using namespace CatBoiler;
	return Holds.FindByPredicate([Thing](const FHold& H) { return H.Thing.Get() == Thing; });
}

ACatBoilerRoom::FHold* ACatBoilerRoom::HoldOf(const ACatLooseProp* Thing)
{
	using namespace CatBoiler;
	return Holds.FindByPredicate([Thing](const FHold& H) { return H.Thing.Get() == Thing; });
}

void ACatBoilerRoom::ServerTake(ACatLooseProp* Thing, EGoal Goal, int32 Slot, const FVector& To, float Seconds, float Arc, float Delay)
{
	using namespace CatBoiler;
	FHold* H = HoldOf(Thing);
	if (!H)
	{
		H = &Holds.AddDefaulted_GetRef();
		H->Thing = Thing;
		H->Frame = GFrameCounter;
		H->Since = GetWorld()->GetTimeSeconds();
		// Its own tick would make it dynamic the first time a cat comes near; it is woken here instead. Awake first: a body
		// asleep takes the switch to kinematic without reporting it (CatPropSyncComponent.cpp, ReturnAllHome).
		Thing->SetActorTickEnabled(false);
		UCatPropSyncComponent::SetDynamicState(Thing->GetBody(), false);
	}
	else if (H->Stage == 2)
	{
		H->From     = Local(Thing->GetBodyCentre());
		H->TurnFrom = GetActorQuat().Inverse() * Thing->GetBodyPose().GetRotation();
		H->T0       = GetWorld()->GetTimeSeconds() + Delay;
	}
	H->Goal    = Goal;
	H->Slot    = Slot;
	H->To      = To;
	H->Seconds = Seconds;
	H->Arc     = Arc;
	H->Delay   = Delay;
	H->bDone   = false;
	// Never solid on the way: a body placed frame by frame THROUGH a loose one overran the solver's contact list and took the
	// editor down within seconds, each time somewhere else (2026-12-23: the rack's barrel through the chock in its lane).
	Thing->SetActorEnableCollision(false);
}

void ACatBoilerRoom::Place(FHold& H, const FVector& Centre, const FQuat& Turn)
{
	using namespace CatBoiler;
	// From the offset taken once, while nothing moved it: reading the root back every frame runs away (the prop sync's note
	// on placing a follower, 2026-12-19).
	UGeometryCollectionComponent* Body = H.Thing->GetBody();
	const FQuat Q = GetActorQuat() * Turn;
	const FVector C = GetActorTransform().TransformPosition(Centre) - Q.RotateVector(H.CentreInRoot);
	const FTransform Now = Body->GetComponentTransform();
	FTransform Comp = H.RootInComp.Inverse() * FTransform(Q, C, H.RootInComp.GetScale3D() * Now.GetScale3D());
	Comp.SetScale3D(Now.GetScale3D());
	Body->SetWorldTransform(Comp, false, nullptr, ETeleportType::TeleportPhysics);
}

void ACatBoilerRoom::ServerCarry()
{
	using namespace CatBoiler;
	const double Now = GetWorld()->GetTimeSeconds();
	TSet<const UPrimitiveComponent*> InMouths;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (It->IsGrabbing() && It->GetGrabbedComponent()) InMouths.Add(It->GetGrabbedComponent());

	for (int32 i = Holds.Num() - 1; i >= 0; --i)
	{
		FHold& H = Holds[i];
		ACatLooseProp* B = H.Thing.Get();
		if (!B) { Holds.RemoveAt(i); continue; }
		UGeometryCollectionComponent* Body = B->GetBody();
		const int32 Id = Barrels.IndexOfByKey(B);
		const auto LetGo = [&]()
		{
			B->SetActorEnableCollision(true);
			UCatPropSyncComponent::SetDynamicState(Body, false);
			Holds.RemoveAt(i);
		};
		if (InMouths.Contains(Body))
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV a cat pulls '%s' out of the machine"), *B->GetName());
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
					UE_LOG(LogCatVentures, Warning, TEXT("[Boiler] SRV '%s' does not hold still - let go"), *B->GetName());
					LetGo();
				}
				else if (GFrameCounter > H.Frame + 15)
				{
					// Now and then a body at rest in the water does not take the switch: wake it and ask again.
					UCatPropSyncComponent::SetDynamicState(Body, false);
					H.Stage = 0;
					H.Frame = GFrameCounter;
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
		const FQuat Upright = Known.IsValidIndex(Id) ? Known[Id].Upright : H.TurnFrom;
		if (H.bDone)
		{
			if (H.Goal == EGoal::Trolley || H.Goal == EGoal::Sling) Place(H, HoldAt(H), Upright);      // it goes where its carrier goes
			// Put down only when the last placement has landed.
			else if (H.Goal != EGoal::Rack && GFrameCounter >= H.Frame + 5)
			{
				// Solid again only where it touches nothing loose; after a while anyway, from rest.
				bool bClear = true;
				const FVector C = B->GetBodyCentre();
				const float R = RadiusOf(B);
				for (TActorIterator<ACatLooseProp> It(GetWorld()); It && bClear; ++It) bClear = *It == B || FVector::Dist(It->GetBodyCentre(), C) > R + FMath::Min(RadiusOf(*It) * 1.2f, 30.0f);
				if (bClear || Now - H.T0 > H.Seconds + 1.5) LetGo();
			}
			continue;
		}
		if (Now < H.T0) continue;
		const float U = H.Seconds > 0.01f ? FMath::Clamp(float(Now - H.T0) / H.Seconds, 0.0f, 1.0f) : 1.0f;
		const float E = H.Goal == EGoal::Water ? U : Ease(U);
		Place(H, FMath::Lerp(H.From, HoldAt(H), E) + Up * (H.Arc * 4.0f * E * (1.0f - E)), FQuat::Slerp(H.TurnFrom, Upright, FMath::Min(E * 1.6f, 1.0f)));
		if (U >= 1.0f) { H.bDone = true; H.Frame = GFrameCounter; }
	}
}

int32 ACatBoilerRoom::FreeSpot(const ACatLooseProp* For) const
{
	using namespace CatBoiler;
	const float R = RadiusOf(For);
	for (int32 k = 0; k < Spots; ++k)
	{
		const FVector At = SpotAt(k, R);
		bool bTaken = Holds.ContainsByPredicate([&](const FHold& H) { return H.Goal == EGoal::Deck && H.Slot == k && H.Thing.Get() != For; });
		for (int32 i = 0; i < Barrels.Num() && !bTaken; ++i)
		{
			if (!Barrels[i] || Barrels[i] == For) continue;
			const FVector L = Local(Barrels[i]->GetBodyCentre());
			bTaken = L.Z > DeckTop && L.Z < DeckTop + 90.0f && FVector::Dist2D(L, At) < R + Known[i].Radius + 1.0f;
		}
		for (TActorIterator<ACatBase> It(GetWorld()); It && !bTaken; ++It) bTaken = FVector::Dist(Local(It->GetActorLocation()), At) < R + 26.0f;
		if (!bTaken) return k;
	}
	return INDEX_NONE;
}

/** The rack: while the chock is off its seat, whatever is at the front rolls, one at a time and never on to something. */
void ACatBoilerRoom::ServerRack()
{
	using namespace CatBoiler;
	const double Now = GetWorld()->GetTimeSeconds();
	const bool bOut = Chock && !UCatPropSyncComponent::IsRecovering(Chock->GetBody()) && FVector::Dist(Local(Chock->GetBodyCentre()), ChockSeat) > 13.0f;
	if (bOut != bChockOut)
	{
		bChockOut = bOut;
		RackLetGo = Now - 1.4;      // a moment to see that it is out
		bChockGoing |= bOut;
		UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the chock is %s, %s off its seat"), bOut ? TEXT("out") : TEXT("back"), *(Local(Chock->GetBodyCentre()) - ChockSeat).ToCompactString());
	}
	// Once knocked loose it leaves: out of the lane ahead of what rolls down it, into the water. Its speed is SET, not added
	// to: a swat from the deck's side drives it back at the rack about as fast as the push drives it on, and it hopped and
	// fell on its own sill again, 3 times in 7, with the rack still shut (2026-12-23). If it does land there, once more.
	if (bChockGoing && Chock)
	{
		const FVector L = Local(Chock->GetBodyCentre());
		if (UCatPropSyncComponent::IsRecovering(Chock->GetBody()) || FMath::Abs(L.X - ChanX) > 50.0f || L.Y > ChockSeat.Y + 30.0f || L.Y < ChockSeat.Y - 40.0f || L.Z < ChockSeat.Z - 14.0f)
		{
			bChockGoing = false;
		}
		else if (Now - ChockPushed > 0.7)
		{
			bool bHeld = false;
			for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) bHeld |= It->IsGrabbing() && It->GetGrabbedComponent() == Chock->GetBody();
			if (!bHeld)
			{
				ChockPushed = Now;
				const FVector Want = GetActorTransform().TransformVectorNoScale(FVector((ChanX - L.X) * 1.5f, 190.0f, 130.0f));
				PushProp(Chock, Want - Chock->GetBody()->GetPhysicsLinearVelocity());
			}
		}
	}
	if (!bOut || Now - RackLetGo < 1.9) return;
	FHold* Front = nullptr;
	for (FHold& H : Holds) if (H.Goal == EGoal::Rack && H.bDone && H.Slot == 0) Front = &H;
	const FVector Entry(ChanX, -154.0f, ChanWater);
	if (!Front || !ClearAt(Entry, 52.0f, Front->Thing.Get())) return;
	RackLetGo = Now;
	ACatLooseProp* B = Front->Thing.Get();
	ServerTake(B, EGoal::Water, 0, Entry + Up * (RadiusOf(B) * 0.4f), 0.75f, 10.0f, 0.0f);
	for (FHold& H : Holds)
	{
		if (H.Goal != EGoal::Rack || H.Slot == 0 || !H.Thing.IsValid()) continue;
		ServerTake(H.Thing.Get(), EGoal::Rack, H.Slot - 1, SlotAt(H.Slot - 1, RadiusOf(H.Thing.Get())), 0.6f, 0.0f, 0.5f);
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the rack lets go of '%s'"), *B->GetName());
}

void ACatBoilerRoom::ServerTrolley(float DeltaTime)
{
	using namespace CatBoiler;
	const bool bBrake = AnyoneOn(BrakeAt, BrakeHX + 6.0f, BrakeHY + 6.0f, DeckTop);
	if (bBrake != bBrakeWas) UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the trolley's brake is %s at %.2f"), bBrake ? TEXT("off") : TEXT("on"), Trolley);
	bBrakeWas = bBrake;
	FHold* Load = nullptr;
	for (FHold& H : Holds) if (H.Goal == EGoal::Trolley && H.bDone) Load = &H;
	if (!Load) return;
	if (bBrake && Trolley < 1.0f)
	{
		// It waits for a cat that is in its way.
		const float Nose = TrolleyAt(Trolley).X + 35.0f;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			const FVector L = Local(It->GetActorLocation());
			if (FMath::Abs(L.Y - LaneY) < 48.0f && L.X > Nose - 10.0f && L.X < Nose + 34.0f && L.Z > DeckTop - 20.0f && L.Z < DeckTop + 70.0f) return;
		}
		Trolley = FMath::Min(Trolley + DeltaTime * TrolleySpeed / (LaneX1 - LaneX0), 1.0f);
	}
	const FVector Entry(ChanX, LaneY, ChanWater);
	if (Trolley < 1.0f || !ClearAt(Entry, 56.0f, Load->Thing.Get())) return;
	ACatLooseProp* B = Load->Thing.Get();
	ServerTake(B, EGoal::Water, 0, Entry + Up * (RadiusOf(B) * 0.4f), 0.75f, 16.0f, 0.25f);
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the trolley tips '%s' in"), *B->GetName());
}

void ACatBoilerRoom::ServerSling(float DeltaTime)
{
	using namespace CatBoiler;
	const double Now = GetWorld()->GetTimeSeconds();
	if (bStockDue || Now < StockAt + 1.5) return;
	FHold* Load = nullptr;
	for (FHold& H : Holds) if (H.Goal == EGoal::Sling && H.bDone) Load = &H;

	// Anything as heavy as the barrel on the hook keeps it up: the barrel in the basket, or a cat.
	const float Dish = BasketTop + BasketRise * Drop;
	float Sum = 0.0f;
	const auto Over = [Dish](const FVector& L) { return FMath::Abs(L.X - BasketX) < BasketHalf + 4.0f && FMath::Abs(L.Y - BasketY) < BasketHalf + 4.0f && L.Z > Dish - 4.0f && L.Z < Dish + 70.0f; };
	for (const ACatLooseProp* T : Free) if (Over(Local(T->GetBodyCentre()))) Sum += T->Weight;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (Over(Local(It->GetActorLocation()))) Sum += 1.0f;
	for (const ACatLooseProp* B : Barrels) if (B && UCatPropSyncComponent::IsRecovering(B->GetBody())) return;

	float Want = 0.0f;
	if (Load) { Want = Sum > 0.8f ? 0.0f : 1.0f; SlingEmpty = Now; }
	else if (Now - SlingEmpty < 1.2) Want = Drop;
	const FVector Entry(SlingX, SlingY, ChanWater);
	if (Load && Want > Drop && Drop > 0.55f && !ClearAt(Entry, 48.0f, Load->Thing.Get())) return;      // it hangs over what is there until that has gone by
	Drop = FMath::FInterpConstantTo(Drop, Want, DeltaTime, 1.0f / SlingTime);
	if (!Load || Drop < 1.0f) return;
	ACatLooseProp* B = Load->Thing.Get();
	ServerTake(B, EGoal::Water, 0, HoldAt(*Load), 0.0f, 0.0f, 0.0f);
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the sling puts '%s' in the water"), *B->GetName());
}

void ACatBoilerRoom::ServerLift()
{
	using namespace CatBoiler;
	// Barrels first; then anything else a cat has thrown in.
	ACatLooseProp* Best = nullptr;
	float BestD = 1e6f;
	for (ACatLooseProp* T : Free)
	{
		if (!InTank(T->GetBodyCentre())) continue;
		const float D = FVector::Dist2D(Local(T->GetBodyCentre()), FVector(TankX + TankHX, TankY - 30.0f, 0.0f)) + (Barrels.Contains(T) ? 0.0f : 1000.0f);
		if (D < BestD) { BestD = D; Best = T; }
	}
	const int32 Spot = Best ? FreeSpot(Best) : INDEX_NONE;
	if (Spot == INDEX_NONE)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the crane's pedal is pressed, %s"), Best ? TEXT("but the deck has no room") : TEXT("and nothing is in the tank"));
		return;
	}
	ServerTake(Best, EGoal::Deck, Spot, SpotAt(Spot, RadiusOf(Best)), 1.6f, 80.0f, 0.0f);
	Lift.Thing = Best;
	Lift.At    = ServerNow();
	ForceNetUpdate();
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV the crane lifts '%s' (%.1f) to place %d on the deck"), *Best->GetName(), Best->Weight, Spot);
}

void ACatBoilerRoom::ServerWater(float DeltaTime)
{
	using namespace CatBoiler;
	// As the bench's tanks do it: a few pushes a frame on the server's copies.
	const float Dt = FMath::Min(DeltaTime, 0.05f);
	for (const ACatLooseProp* B : Free)
	{
		const FVector L = Local(B->GetBodyCentre());
		FVector Stream, Aside, A = FVector::ZeroVector;
		const bool bChannel = InChannel(L, Stream, Aside);
		if (!bChannel && !InTank(B->GetBodyCentre())) continue;
		const FVector V = GetActorTransform().InverseTransformVectorNoScale(B->GetBody()->GetPhysicsLinearVelocity());
		const float R = RadiusOf(B);
		if (bChannel)
		{
			const float Deep = FMath::Clamp((ChanWater - (L.Z - R)) / (2.0f * R), 0.0f, 1.0f);
			if (Deep <= 0.0f) continue;
			// Carried along, drawn to the middle of the channel, and floating high enough not to touch its floor.
			const FVector Want = Stream * Current - Aside * 2.2f;
			A = (Want - FVector(V.X, V.Y, 0.0f)) * (3.5f * FMath::Min(Deep * 2.0f, 1.0f));
			A.Z = 980.0f * 2.6f * Deep - V.Z * 5.0f * Deep;
		}
		else
		{
			const float Deep = FMath::Clamp((WaterAt(Units) - (L.Z - R)) / (2.0f * R), 0.0f, 1.0f);
			if (Deep <= 0.0f) continue;
			// A slow drift from the fall's side to the far one keeps the place under the fall free.
			A = (FVector(L.X > TankX ? -26.0f : 0.0f, L.Y > TankY ? -14.0f : 0.0f, 0.0f) - FVector(V.X, V.Y, 0.0f)) * (3.0f * Deep);
			A.Z = 980.0f * 1.7f * Deep - V.Z * 4.0f * Deep;
		}
		PushProp(B, GetActorTransform().TransformVectorNoScale(A) * Dt);
	}
}

void ACatBoilerRoom::ServerStrays(float DeltaTime)
{
	using namespace CatBoiler;
	const float Dt = FMath::Min(DeltaTime, 0.1f);
	for (int32 i = 0; i < Barrels.Num(); ++i)
	{
		ACatLooseProp* B = Barrels[i];
		FKnown& K = Known[i];
		if (!B || HoldOf(B) || UCatPropSyncComponent::IsRecovering(B->GetBody()) || bStockDue) { K.Idle = K.Stuck = 0.0f; continue; }
		const FVector C = B->GetBodyCentre(), L = Local(C);
		const float Speed = B->GetBody()->GetPhysicsLinearVelocity().Size();
		float Nearest = 1e6f;
		bool bHeld = false;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			Nearest = FMath::Min(Nearest, float(FVector::Dist(It->GetActorLocation(), C)));
			bHeld |= It->IsGrabbing() && It->GetGrabbedComponent() == B->GetBody();
		}
		if (bHeld) { K.Idle = K.Stuck = 0.0f; continue; }
		FVector Stream, Aside;
		bool bAway = false;
		const bool bUpThere = L.Z > DeckTop && L.X > DeckX0 && L.X < 435.0f && L.Y > DeckY0 && L.Y < DeckY1;      // on the deck, the gantry or in the basket: in reach
		if (InTank(C)) K.Idle = K.Stuck = 0.0f;
		else if (InChannel(L, Stream, Aside))
		{
			K.Idle = 0.0f;
			// A cat standing in the water may dam it; nothing else may.
			K.Stuck = Speed < 12.0f && Nearest > 90.0f ? K.Stuck + Dt : 0.0f;
			if (K.Stuck > 2.0f && FMath::Fmod(K.Stuck, 1.0f) < Dt) PushProp(B, GetActorTransform().TransformVectorNoScale(Stream * 90.0f - Aside * 4.0f + Up * 120.0f));
			bAway = K.Stuck > 8.0f;
		}
		else if (bUpThere) K.Idle = K.Stuck = 0.0f;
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
		UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV '%s' lay at %s and goes to place %d on the deck"), *B->GetName(), *L.ToCompactString(), Spot);
		ServerTake(B, EGoal::Deck, Spot, SpotAt(Spot, K.Radius), 0.0f, 0.0f, 0.0f);
		K.Idle = K.Stuck = 0.0f;
	}
}

// ══════════════════════════════════════════════════════════════════════════
// The pump (server)
// ══════════════════════════════════════════════════════════════════════════

void ACatBoilerRoom::ServerLanded(ACatBase* Cat, float Height)
{
	using namespace CatBoiler;
	if (Height < DryFall) return;
	const double Now = ServerNow();
	// Water for every jump, whatever else is going on.
	if (Now - HopAt > 0.1 || Height > HopFall) { HopAt = Now; HopFall = Height; }
	ForceNetUpdate();
	if (bCaught)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV '%s' lands from %.0f: a surge through the main"), *Cat->GetName(), Height);
		return;
	}
	if (bPeakDue)
	{
		if (Height <= Stroke.Fall) return;      // two at once: the better jump counts, they do not add up
	}
	else
	{
		Stroke.From = Lip;
		Stroke.At   = Now;
	}
	// Home only on to a socket that stands still where the water holds it: never one that is passing through.
	const bool bStill = FMath::Abs(ShownUnits - FMath::Clamp(Units, 0.0f, 6.0f)) < 0.1f;
	const bool bLow = bStill && Good(Units, 3.0f), bHigh = bStill && Good(Units, 4.0f);
	Stroke.Fall  = Height;
	Stroke.Units = Units;
	Stroke.Result = Height < LowFall ? ECatBoilerStroke::Short
		: Height < StrongFall ? (bLow ? ECatBoilerStroke::Caught : ECatBoilerStroke::Short)
		: bHigh ? ECatBoilerStroke::Caught : bLow ? ECatBoilerStroke::Blown : ECatBoilerStroke::Over;
	bPeakDue = true;
	static const TCHAR* const Said[] = { TEXT("nothing"), TEXT("falls short"), TEXT("CAUGHT"), TEXT("goes past and sprays"), TEXT("too strong: blows out of the socket") };
	UE_LOG(LogCatVentures, Log, TEXT("[Boiler] SRV '%s' lands from %.0f, %.2f in the tank, socket at %.2f: %s"), *Cat->GetName(), Height, Units, ShownUnits, Said[int32(Stroke.Result)]);
}

void ACatBoilerRoom::ServerLandings()
{
	using namespace CatBoiler;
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
			if (A.bAir && Cat->GetMovementBaseObject() == P(TEXT("Plate"))) ServerLanded(Cat, FMath::Max(A.Apex - Floor, 0.0f));
			A.bAir = false;
			A.Apex = Z;
		}
	}
	if (bPeakDue && ServerNow() - Stroke.At >= RiseTime)
	{
		bPeakDue = false;
		if (Stroke.Result == ECatBoilerStroke::Caught && FMath::Abs(Units - Stroke.Units) > UnitSlack) Stroke.Result = ECatBoilerStroke::Over;      // the water moved under it
		bCaught = Stroke.Result == ECatBoilerStroke::Caught;
		if (bCaught) Connected();
		ForceNetUpdate();
	}
}

void ACatBoilerRoom::ServerReset()
{
	using namespace CatBoiler;
	Stroke   = FCatBoilerStroke();
	Lift     = FCatBoilerLift();
	HopAt    = -100.0;
	HopFall  = 0.0f;
	bCaught  = bPeakDue = bTold = bChockOut = bChockGoing = false;
	Trolley  = Drop = 0.0f;
	RackLetGo = SlingEmpty = ChockPushed = -100.0;
	for (ACatLooseProp* B : Barrels) if (B && HoldOf(B)) B->SetActorEnableCollision(true);
	Holds.Reset();
	for (FKnown& K : Known) K.Idle = K.Stuck = 0.0f;
	bStockDue = true;
	StockAt   = GetWorld()->GetTimeSeconds() + 0.3;
	LastNear  = GetWorld()->GetTimeSeconds();
}

// ══════════════════════════════════════════════════════════════════════════
// Every frame
// ══════════════════════════════════════════════════════════════════════════

void ACatBoilerRoom::Tick(float DeltaTime)
{
	using namespace CatBoiler;
	Super::Tick(DeltaTime);
	const double Now = GetWorld()->GetTimeSeconds();
	if (Born < 0.0)
	{
		Born = Now;
		TArray<UStaticMeshComponent*> All;
		GetComponents(All);
		for (UStaticMeshComponent* C : All) Named.Add(C->GetFName(), C);
		for (const TCHAR* N : { TEXT("Water"), TEXT("Fall"), TEXT("Pour"), TEXT("Plume"), TEXT("BasinWater"), TEXT("Puddle") }) P(N)->SetCastShadow(false);
		FindBarrels();
		StockAt = LastNear = Now + 1.2;
	}

	if (HasAuthority())
	{
		if (bStockDue && Now > StockAt)
		{
			// The machine takes its stock as it comes home.
			bStockDue = false;
			for (int32 i = 0; i < Barrels.Num(); ++i)
			{
				const int8 At = Known[i].Place;
				if (!Barrels[i] || At < 0 || At > 3 || HoldOf(Barrels[i])) continue;
				if (UCatPropSyncComponent::IsRecovering(Barrels[i]->GetBody())) { bStockDue = true; continue; }
				ServerTake(Barrels[i], At < 2 ? EGoal::Rack : At == 2 ? EGoal::Trolley : EGoal::Sling, At < 2 ? At : 0, SlotAt(At < 2 ? At : 0, Known[i].Radius), 0.3f, 0.0f, 0.0f);
			}
		}
		ServerCarry();

		// Nobody near and nothing to finish: the rest of the building does not pay for this room.
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			const FVector L = Local(It->GetActorLocation());
			if (L.Size2D() < 1500.0f && FMath::Abs(L.Z) < 700.0f) LastNear = Now;
		}
		if (Now - LastNear < 15.0)
		{
			TArray<ACatLooseProp*> All;
			FreeProps(All);
			Free.Reset();
			for (ACatLooseProp* T : All)
			{
				const FVector L = Local(T->GetBodyCentre());
				if (FMath::Abs(L.X) < 450.0f && FMath::Abs(L.Y) < 450.0f && L.Z > -30.0f && L.Z < 460.0f && !HoldOf(T)) Free.Add(T);
			}
			float Sum = 0.0f;
			for (const ACatLooseProp* T : Free) if (InTank(T->GetBodyCentre())) Sum += T->Weight;
			for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (InTank(It->GetActorLocation())) Sum += 1.0f;
			Units = Sum;
			ServerWater(DeltaTime);
			ServerRack();
			ServerTrolley(DeltaTime);
			ServerSling(DeltaTime);
			ServerStrays(DeltaTime);

			// Only stepping on counts, not standing; with two on it, only the first.
			const bool bPaddle = AnyoneOn(PaddleAt, PedalHalf + 4.0f, PedalHalf + 4.0f, 0.0f);
			if (bPaddle && !bPaddleWas && ServerNow() - Lift.At > 2.0) ServerLift();
			bPaddleWas = bPaddle;
			ServerLandings();
			Free.Reset();
		}
	}

	// ── What every machine works out for itself ──
	const bool bHeld = bCaught || Stroke.Result == ECatBoilerStroke::Caught;
	const float Want = FMath::Clamp(bHeld ? Stroke.Units : Units, 0.0f, 6.0f);
	// A machine that joins shows everything where it is. What the server says may come a moment after the actor.
	if (!HasAuthority() && Now - Born < 1.0)
	{
		ShownUnits = Want; ShownLevel = WaterAt(Units); CollarShown = bCaught ? 1.0f : 0.0f;
		ShownTrolley = Trolley; ShownTip = Trolley >= 1.0f ? 1.0f : 0.0f; ShownDrop = Drop; Filled = Flow = CollarShown;
	}
	ShownUnits = FMath::FInterpConstantTo(ShownUnits, Want, DeltaTime, 1.0f / FMath::Max(UnitTime, 0.1f));
	ShownLevel = FMath::FInterpTo(ShownLevel, WaterAt(Units), DeltaTime, 4.0f);
	Lip = FMath::FInterpTo(Lip, LipNow(), DeltaTime, 30.0f);
	ShowStock(DeltaTime);
	Filled = FMath::FInterpConstantTo(Filled, bCaught ? 1.0f : 0.0f, DeltaTime, bCaught ? 0.55f : 3.0f);
	Flow   = FMath::FInterpConstantTo(Flow, Filled >= 1.0f ? 1.0f : 0.0f, DeltaTime, 2.5f);

	// Nobody at this screen can see it: nothing is drawn. What carries a cat (the trolley, the basket, the plate) moved above.
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (PC && PC->GetPawn())
	{
		const FVector L = Local(PC->GetPawn()->GetActorLocation());
		if (Now - Born > 3.0 && (L.Size2D() > 2600.0f || FMath::Abs(L.Z) > 440.0f)) return;
	}

	const float Since = float(ServerNow() - Stroke.At);
	Kick = Stroke.Result == ECatBoilerStroke::Blown && Since > RiseTime * 0.8f && Since < 2.5f
		? 13.0f * FMath::Exp(-2.2f * (Since - RiseTime * 0.8f)) * FMath::Abs(FMath::Cos((Since - RiseTime * 0.8f) * 11.0f)) : 0.0f;
	const FVector Bell = BellAt(ShownUnits) + Up * Kick, Behind(0.0f, 27.0f, BellTall * 0.5f);
	P(TEXT("Mouth"))->SetRelativeLocation(Bell + Up * (BellTall * 0.5f));
	P(TEXT("Throat"))->SetRelativeLocation(Bell - Up * 0.4f);
	P(TEXT("Shoe"))->SetRelativeLocation(Bell + Behind);
	P(TEXT("Lamp"))->SetRelativeLocation(Bell + FVector(-24.0f, 12.0f, BellTall - 2.0f));
	CollarShown = FMath::FInterpTo(CollarShown, bCaught ? 1.0f : 0.0f, DeltaTime, 10.0f);
	P(TEXT("Collar"))->SetRelativeLocation(Bell + Up * FMath::Lerp(BellTall - 8.0f, -1.0f, CollarShown));

	const float Bob = 0.8f * FMath::Sin(float(Now) * 2.3f);
	const FVector FloatTop(-22.0f, 292.0f, ShownLevel + 11.0f + Bob);
	P(TEXT("Float"))->SetRelativeLocation(FloatTop - Up * 6.0f);
	const FTransform GaugeAt = Gauge->GetRelativeTransform();
	const FVector Pin = GaugeAt.TransformPosition(Bell + Behind);
	const FVector Bracket(-22.0f, 262.0f, TankRim + 8.0f + 0.5f * (ShownLevel - 14.0f));      // over the glass, then across
	Lay(P(TEXT("Sleeve")), FloatTop, Bracket, 6.0f);
	Lay(P(TEXT("Ram")), Bracket, Pin, 5.0f);

	const auto Sink = [DeltaTime](float& Shown, bool bOn) { Shown = FMath::FInterpTo(Shown, bOn ? 1.0f : 0.0f, DeltaTime, bOn ? 22.0f : 8.0f); return Shown; };
	const float PadZ = FMath::Lerp(12.0f, 5.0f, Sink(Pressed, AnyoneOn(FVector2D(PadX, PadY), PadHX + 2.0f, PadHY + 2.0f, 0.0f)));
	P(TEXT("Pad"))->SetRelativeLocation(FVector(PadX, PadY, PadZ * 0.5f));
	P(TEXT("Pad"))->SetRelativeScale3D(FVector(2 * PadHX - 8, 2 * PadHY - 8, PadZ) / 100.0f);
	const float Z2 = FMath::Lerp(9.0f, 3.0f, Sink(PaddleShown, AnyoneOn(PaddleAt, PedalHalf + 4.0f, PedalHalf + 4.0f, 0.0f)));
	P(TEXT("Paddle"))->SetRelativeLocation(FVector(PaddleAt, Z2 * 0.5f));
	P(TEXT("Paddle"))->SetRelativeScale3D(FVector(2 * PedalHalf, 2 * PedalHalf, Z2) / 100.0f);

	P(TEXT("Riser"))->SetRelativeLocation(Up * (0.5f * (Lip + 2.0f)));
	P(TEXT("Riser"))->SetRelativeScale3D(FVector(0.20f, 0.20f, (Lip - 2.0f) / 100.0f));
	P(TEXT("Pipe"))->SetRelativeLocation(Up * (Lip - 1.0f));
	if (int8(bCaught) != LampShown)
	{
		LampShown = bCaught;
		for (const TCHAR* N : { TEXT("Lamp"), TEXT("MainLamp") }) Recolor(P(N), bCaught ? Green : Red, 1.5f);
		Recolor(P(TEXT("Collar")), bCaught ? Green : Steel, bCaught ? 1.0f : 0.0f);
	}
	// The hose hangs between the socket and the elbow of the main.
	const FVector H0 = GaugeAt.TransformPosition(Bell + Up * BellTall), H3 = Elbow, H1 = H0 + Up * 55.0f, H2 = Elbow - Up * 45.0f;
	const auto Bow = [&](float U) { const float V = 1.0f - U; return H0 * (V * V * V) + H1 * (3 * V * V * U) + H2 * (3 * V * U * U) + H3 * (U * U * U); };
	for (int32 i = 0; i < Hose.Num(); ++i) Lay(Hose[i], Bow(float(i) / HoseParts), Bow(float(i + 1) / HoseParts), 15.0f);
	// Water on its way shows as rings that run along it.
	for (int32 i = 0; i < Beads.Num(); ++i)
	{
		const float U = FMath::Frac(float(ServerNow() * 0.9) + float(i) / Beads.Num());
		const bool bOn = bCaught && (Filled >= 1.0f || U < Filled * 1.5f);
		Beads[i]->SetVisibility(bOn);
		if (!bOn) continue;
		const auto Way = [&](float T) { return T < 0.62f ? Bow(T / 0.62f) : FMath::Lerp(Elbow, DrumIn, (T - 0.62f) / 0.38f); };
		Lay(Beads[i], Way(U), Way(FMath::Min(U + 0.045f, 1.0f)), 21.0f);
	}
	ShowSpray();
	ShowMain(DeltaTime);
	ShowWater(DeltaTime);
	ShowBarrels();
	ShowCrane();
}

/** The trolley, the sling, the basket: on every machine, collision included. */
void ACatBoilerRoom::ShowStock(float DeltaTime)
{
	using namespace CatBoiler;
	ShownTrolley = HasAuthority() ? Trolley : FMath::FInterpTo(ShownTrolley, Trolley, DeltaTime, 14.0f);
	ShownDrop    = HasAuthority() ? Drop : FMath::FInterpTo(ShownDrop, Drop, DeltaTime, 14.0f);
	ShownTip     = FMath::FInterpTo(ShownTip, Trolley >= 1.0f ? 1.0f : 0.0f, DeltaTime, 7.0f);
	const FVector At = TrolleyAt(ShownTrolley);
	const FRotator Tip(-34.0f * ShownTip, 0.0f, 0.0f);
	if (!Cart->GetRelativeLocation().Equals(At, 0.01f) || !Cart->GetRelativeRotation().Equals(Tip, 0.05f)) Cart->SetRelativeLocationAndRotation(At, Tip);
	const bool bBrake = AnyoneOn(BrakeAt, BrakeHX + 6.0f, BrakeHY + 6.0f, DeckTop);
	const float Was = BrakeShown;
	BrakeShown = FMath::FInterpTo(BrakeShown, bBrake ? 1.0f : 0.0f, DeltaTime, bBrake ? 22.0f : 8.0f);
	if (FMath::Abs(Was - BrakeShown) > 1e-4f || Born + 0.1 > GetWorld()->GetTimeSeconds())
	{
		P(TEXT("Brake"))->SetRelativeLocation(FVector(BrakeAt.X, BrakeAt.Y, DeckTop + FMath::Lerp(5.0f, 0.0f, BrakeShown)));
		P(TEXT("Shoe1"))->SetRelativeLocation(FVector(BrakeAt.X, LaneY - FMath::Lerp(34.0f, 46.0f, BrakeShown), DeckTop + 9.0f));
		P(TEXT("Flap"))->SetRelativeRotation(FRotator(80.0f * ShownTip, 0.0f, 0.0f));
	}
	if (ShownTip > 0.001f) P(TEXT("Flap"))->SetRelativeLocationAndRotation(FVector(36.0f + 14.0f * ShownTip, 0.0f, FMath::Lerp(24.0f, 6.0f, ShownTip)), FRotator(-85.0f * ShownTip, 0.0f, 0.0f));
	else P(TEXT("Flap"))->SetRelativeLocationAndRotation(FVector(36.0f, 0.0f, 24.0f), FRotator::ZeroRotator);

	const FVector Dish(BasketX, BasketY, BasketTop + BasketRise * ShownDrop);
	if (!Basket->GetRelativeLocation().Equals(Dish, 0.01f)) Basket->SetRelativeLocation(Dish);
	const float Z = FMath::Lerp(SlingUp, SlingDown, ShownDrop);
	P(TEXT("SlingPan"))->SetRelativeLocation(FVector(SlingX, SlingY, Z - 23.0f));
	P(TEXT("SlingRing"))->SetRelativeLocation(FVector(SlingX, SlingY, Z + 44.0f));
	const FVector Ring(SlingX, SlingY, Z + 46.0f), Wheel(SlingX, SlingY, Ceil - 14.0f), Wheel2(BasketX, BasketY, Ceil - 14.0f);
	Lay(Ropes[0], Ring, Wheel, 3.5f);
	Lay(Ropes[1], Wheel, Wheel2, 3.5f);
	Lay(Ropes[2], Wheel2 + FVector(0.0f, -6.0f, 0.0f), Dish + FVector(0.0f, -6.0f, 64.0f), 3.5f);
	Lay(Ropes[3], Wheel2 + FVector(0.0f, 6.0f, 0.0f), Dish + FVector(0.0f, 6.0f, 64.0f), 3.5f);
	for (int32 i = 0; i < 4; ++i)
	{
		const float A = HALF_PI * i + 0.78f;
		Lay(Ropes[4 + i], Ring, FVector(SlingX + 23.0f * FMath::Cos(A), SlingY + 23.0f * FMath::Sin(A), Z - 22.0f), 2.5f);
	}
}

float ACatBoilerRoom::LipPeak() const
{
	using namespace CatBoiler;
	switch (Stroke.Result)
	{
	case ECatBoilerStroke::Caught: return BellAt(Stroke.Units).Z + 10.0f;
	case ECatBoilerStroke::Blown:  return BellAt(Stroke.Units).Z + 6.0f;
	case ECatBoilerStroke::Over:   return LipStrong;
	default: return Stroke.Fall < LowFall ? FMath::Min(LipHeld + 0.14f * Stroke.Fall, 54.0f) : LipLow;
	}
}

float ACatBoilerRoom::LipNow() const
{
	using namespace CatBoiler;
	const float Rest = FMath::Lerp(LipRest, LipHeld, Pressed);
	const float T = float(ServerNow() - Stroke.At);
	const float Hang = Stroke.Result == ECatBoilerStroke::Over ? VentTime : HangTime;
	if (Stroke.Result != ECatBoilerStroke::None && T >= 0.0f && T < RiseTime) return FMath::Lerp(Stroke.From, LipPeak(), FMath::Sin(T / RiseTime * HALF_PI));
	if (bCaught || Stroke.Result == ECatBoilerStroke::Caught) return LipPeak();
	if (Stroke.Result == ECatBoilerStroke::None || T < 0.0f || T > RiseTime + Hang + SinkTime) return Rest;
	return FMath::Lerp(LipPeak(), Rest, Ease((T - RiseTime - Hang) / SinkTime));
}

/** Water out of the open pipe, as much as the landing was hard. Overshoot and a blown joint add their arches. */
void ACatBoilerRoom::ShowSpray()
{
	using namespace CatBoiler;
	const FTransform GaugeAt = Gauge->GetRelativeTransform();
	const bool bHeld = bCaught || Stroke.Result == ECatBoilerStroke::Caught;
	const float S = FMath::Clamp((HopFall - 10.0f) / 380.0f, 0.06f, 1.0f);
	const float Age = float(ServerNow() - HopAt) - (bHeld && bCaught ? 0.35f : 0.12f);
	const float Lasts = 0.40f + 0.85f * S, Life = 1.1f;
	const bool bOn = HopAt > 0.0 && Age >= 0.0f && Age < Lasts + Life;
	// Home in its socket the pipe is shut: the push comes out of the outlet instead.
	const bool bOut = bHeld && Age > (bCaught && HopAt > Stroke.At + 0.01 ? -1.0f : 0.35f);
	const FVector From = bOut ? Spout : FVector(GaugeX, GaugeY, Lip + 1.0f);
	const FVector Bell = BellAt(ShownUnits);
	float High = 16.0f + 88.0f * S;
	const bool bUnder = !bOut && Bell.Size2D() < 24.0f && Bell.Z > Lip;
	if (bUnder) High = FMath::Clamp(Bell.Z - Lip, 5.0f, High);      // against the underside of the socket, and out to the sides
	if (bOut) High = 4.0f;
	const float Out = (bUnder ? 95.0f : bOut ? 30.0f : 34.0f) * (0.6f + 0.9f * S), G = 620.0f, Floor = bOut ? 8.0f : 2.0f;
	UStaticMeshComponent* Plume = P(TEXT("Plume"));
	const bool bPlume = bOn && Age < Lasts && !bOut;
	Plume->SetVisibility(bPlume);
	if (bPlume)
	{
		const float Rise = FMath::Min(Age / 0.12f, 1.0f) * FMath::Min((Lasts - Age) / 0.25f, 1.0f);
		Lay(Plume, From, From + Up * FMath::Max(High * 0.85f * Rise, 1.0f), (8.0f + 12.0f * S) * (0.93f + 0.07f * FMath::Sin(Age * 50.0f)));
	}
	for (int32 i = 0; i < Spray.Num(); ++i)
	{
		const float Tau = Age - Lasts * i / Spray.Num();
		bool bDrop = bOn && Tau > 0.0f && Tau < Life;
		if (bDrop)
		{
			const float A = i * 2.399963f, Vz = FMath::Sqrt(2.0f * G * High) * (0.82f + 0.18f * FMath::Frac(i * 0.618f)), Vh = Out * (0.45f + 0.55f * FMath::Frac(i * 0.377f));
			const FVector V(FMath::Cos(A) * Vh, FMath::Sin(A) * Vh, Vz - G * Tau);
			const FVector At = From + FVector(V.X * Tau, V.Y * Tau, Vz * Tau - 0.5f * G * Tau * Tau);
			bDrop = At.Z > Floor;
			if (bDrop) Lay(Spray[i], At, At + V.GetSafeNormal() * (9.0f + 9.0f * S), 5.0f + 6.0f * S);
		}
		Spray[i]->SetVisibility(bDrop);
	}
	UStaticMeshComponent* Puddle = P(TEXT("Puddle"));
	const bool bPuddle = bOn && !bOut && Age > 0.3f;
	const float PuddleSize = (0.45f + 0.9f * S) * Ease((Age - 0.3f) / 0.5f) * (1.0f - 0.85f * Ease((Age - Lasts - 0.3f) / 0.8f));
	Puddle->SetVisibility(bPuddle && PuddleSize > 0.02f);
	if (bPuddle) { Puddle->SetRelativeLocation(FVector(GaugeX, GaugeY, 1.2f)); Puddle->SetRelativeScale3D(FVector(PuddleSize, PuddleSize, 0.02f)); }

	// The arches.
	const float Arc = float(ServerNow() - Stroke.At) - 0.7f * RiseTime;
	const bool bBlown = Stroke.Result == ECatBoilerStroke::Blown;
	const bool bArch = (bBlown || Stroke.Result == ECatBoilerStroke::Over) && Arc >= 0.0f && Arc < VentTime + 0.35f;
	for (UStaticMeshComponent* J : Jet) J->SetVisibility(bArch);
	if (!bArch) { JetSplash = 0.0f; return; }
	const FVector Src(GaugeX, GaugeY, bBlown ? BellAt(Stroke.Units).Z - 2.0f : LipStrong);
	const FVector To[2] = { GaugeAt.TransformPosition(FVector(-98.0f, -14.0f, 2.0f)), GaugeAt.TransformPosition(FVector(98.0f, -14.0f, 2.0f)) };
	const float Tall = bBlown ? 16.0f : 38.0f;
	const float Head = FMath::Clamp(Arc / 0.25f, 0.02f, 1.0f), Tail = FMath::Min(FMath::Clamp((Arc - VentTime) / 0.35f, 0.0f, 0.98f), Head);
	const int32 Each = bBlown ? JetParts / 2 : JetParts;
	for (int32 i = 0; i < JetParts; ++i)
	{
		const FVector& End = To[i / Each];
		const auto Arch = [&](float U) { return FMath::Lerp(Src, End, U) + Up * (4.0f * Tall * U * (1.0f - U)); };
		const float A = FMath::Lerp(Tail, Head, float(i % Each) / Each), B = FMath::Lerp(Tail, Head, float(i % Each + 1) / Each);
		Lay(Jet[i], Arch(A), Arch(B), 11.0f + 9.0f * B + 2.0f * FMath::Sin(Arc * 40.0f + i));
	}
	if (Arc > 0.25f && Arc < VentTime && Arc > JetSplash)
	{
		Splash(To[0], 0.8f);
		if (bBlown) Splash(To[1], 0.8f);
		JetSplash = Arc + 0.45f;
	}
}

/** The drum's sight glass fills, then the outlet runs. A jump on the pump makes it surge. */
void ACatBoilerRoom::ShowMain(float DeltaTime)
{
	using namespace CatBoiler;
	UStaticMeshComponent* Fill = P(TEXT("GlassFill"));
	const float Hop = float(ServerNow() - HopAt) - 0.2f;
	const float Surge = bCaught && Hop > 0.0f && Hop < 2.0f ? FMath::Clamp(HopFall / 300.0f, 0.15f, 1.0f) * FMath::Min(Hop / 0.12f, 1.0f) * FMath::Exp(-1.8f * Hop) : 0.0f;
	const float Tall = FMath::Max(Filled * (0.82f + 0.14f * Surge) * GlassTall, 2.0f);
	Fill->SetRelativeLocation(FVector(Fill->GetRelativeLocation().X, Fill->GetRelativeLocation().Y, GlassLow + 0.5f * Tall));
	Fill->SetRelativeScale3D(FVector(0.16f, 0.16f, Tall / 100.0f));
	UStaticMeshComponent* Pour = P(TEXT("Pour"));
	Pour->SetVisibility(Flow > 0.02f);
	const float T = float(ServerNow());
	const float Wide = (11.0f + 13.0f * Surge) * (1.0f + 0.06f * FMath::Sin(T * 31.0f));
	const float Bottom = FMath::Lerp(Spout.Z, 8.0f, Flow);
	Lay(Pour, FVector(Spout.X, Spout.Y, Bottom), Spout, Wide);
	P(TEXT("BasinWater"))->SetRelativeLocation(FVector(-413.0f, Spout.Y, 4.0f + 7.0f * Flow));
	P(TEXT("BasinWater"))->SetVisibility(Flow > 0.02f);
	WheelTurn = FMath::Fmod(WheelTurn + (220.0f * Flow + 900.0f * Surge) * DeltaTime, 360.0f);
	for (const TCHAR* N : { TEXT("Wheel"), TEXT("Wheel2") }) P(N)->SetRelativeRotation(FRotator(0.0f, 0.0f, WheelTurn));
	if (Flow > 0.9f && T > HopSplash)
	{
		Splash(FVector(Spout.X + 4.0f, Spout.Y, 12.0f), 0.35f + 0.9f * Surge);
		HopSplash = T + (Surge > 0.2f ? 0.3f : 0.6f);
	}
}

void ACatBoilerRoom::Splash(const FVector& At, float Size)
{
	using namespace CatBoiler;
	Splashes[NextSplash] = { At, ServerNow(), Size };
	NextSplash = (NextSplash + 1) % SplashSets;
}

void ACatBoilerRoom::ShowWater(float DeltaTime)
{
	using namespace CatBoiler;
	P(TEXT("Water"))->SetRelativeLocation(FVector(TankX, TankY, ShownLevel * 0.5f));
	P(TEXT("Water"))->SetRelativeScale3D(FVector(2 * TankHX - 2, 2 * TankHY - 2, ShownLevel) / 100.0f);
	const float Now = float(ServerNow());
	const float Height = ChanWater - ShownLevel;
	P(TEXT("Fall"))->SetRelativeLocation(FVector(TankX + TankHX - 4.0f, ChanX, ShownLevel + 0.5f * Height));
	P(TEXT("Fall"))->SetRelativeScale3D(FVector(6.0f + FMath::Sin(Now * 23.0f), 74.0f + 2.0f * FMath::Sin(Now * 17.0f), Height) / 100.0f);

	// Streaks on the surface go where the water goes, at its speed.
	const float Length = ChannelLength();
	for (int32 i = 0; i < Foam.Num(); ++i)
	{
		const double S = FMath::Fmod(ServerNow() * Current + i * (Length / Foam.Num()), double(Length));
		float Yaw = 0.0f;
		const FVector At = Along(float(S), &Yaw);
		const FVector Side = FRotator(0.0f, Yaw + 90.0f, 0.0f).Vector();
		Foam[i]->SetRelativeLocationAndRotation(At + Side * (float((i * 37) % 61) - 30.0f) + Up * 0.6f, FRotator(0.0f, Yaw, 0.0f));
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
				+ Up * (FMath::Max(260.0f * T - 420.0f * T * T, 0.0f) * Splashes[s].Size));
			D->SetRelativeScale3D(FVector(0.13f * Splashes[s].Size * (1.0f - 0.8f * T)));
		}
	}
}

void ACatBoilerRoom::ShowBarrels()
{
	using namespace CatBoiler;
	int32 Next = 0;
	for (int32 i = 0; i < Barrels.Num(); ++i)
	{
		const ACatLooseProp* B = Barrels[i];
		if (!B || B->IsHidden()) continue;
		const FTransform Pose = B->GetBodyPose();
		const FVector C = B->GetBodyCentre(), L = Local(C);
		const float R = Known[i].Radius;

		// One raised rib for each unit.
		const FVector Axis = (Pose.GetRotation() * (GetActorQuat() * Known[i].Upright).Inverse()).RotateVector(Up);
		const int32 Count = FMath::Max(FMath::RoundToInt(B->Weight), 1);
		for (int32 k = 0; k < Count && Next < Ribs.Num(); ++k, ++Next)
		{
			Ribs[Next]->SetVisibility(true);
			Ribs[Next]->SetWorldLocationAndRotation(C + Axis * ((k - 0.5f * (Count - 1)) * R * 0.8f), FRotationMatrix::MakeFromZ(Axis).ToQuat());
			Ribs[Next]->SetWorldScale3D(FVector(2.0f * R + 4.0f, 2.0f * R + 4.0f, 5.5f) / 100.0f);
		}

		FVector Flows, Aside;
		const bool bTank = InTank(C);
		const float Surface = bTank ? ShownLevel : ChanWater;
		const bool bWet = (bTank || InChannel(L, Flows, Aside)) && L.Z - R < Surface - 3.0f;
		if (bWet && !Known[i].bWet) Splash(FVector(L.X, L.Y, Surface), 0.9f + 0.25f * Count);
		Known[i].bWet = bWet;
	}
	for (; Next < Ribs.Num(); ++Next) Ribs[Next]->SetVisibility(false);
}

void ACatBoilerRoom::ShowCrane()
{
	using namespace CatBoiler;
	// Folded over the tank until it has something; then the hook is on it.
	const float T = float(ServerNow() - Lift.At);
	FVector Hook(118.0f, 316.0f, 176.0f);
	if (Lift.Thing && T >= 0.0f && T < 2.2f)
	{
		const FVector On = Local(Lift.Thing->GetBodyCentre()) + Up * (RadiusOf(Lift.Thing) + 3.0f);
		Hook = FMath::Lerp(On, Hook, Ease((T - 1.85f) / 0.35f));
	}
	P(TEXT("CraneHook"))->SetRelativeLocation(Hook);
	Lay(P(TEXT("CraneArm")), CranePost, Hook, 8.0f);
}

FString ACatBoilerRoom::Describe() const
{
	using namespace CatBoiler;
	return FString::Printf(TEXT("%.2f in the tank, socket at %.2f, last fall %.0f, result %d, %s, lip %.0f, trolley %.2f, sling %.2f, main %.2f, %d in hand, hop %.0f"), Units, ShownUnits,
		Stroke.Fall, int32(Stroke.Result), bCaught ? TEXT("caught") : TEXT("open"), Lip, Trolley, Drop, Flow, Holds.Num(), HopFall);
}

// ══════════════════════════════════════════════════════════════════════════
// Console, for testing. Nothing in play calls these.
// ══════════════════════════════════════════════════════════════════════════

static FAutoConsoleCommandWithWorldAndArgs GCatBoilerReset(TEXT("cat.Boiler.Reset"),
	TEXT("Host: put the boiler room back as it was placed. Nothing outside it is touched."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World) { ACatToy::ResetBay(World, CatBoiler::Bay); }));

static FAutoConsoleCommandWithWorldAndArgs GCatBoilerGo(TEXT("cat.Boiler.Go"),
	TEXT("Host: put your cat at one of the boiler room's doors. cat.Boiler.Go [south|east]; no word = south."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& Args, UWorld* World)
	{
		APlayerController* PC = World && World->GetNetMode() != NM_Client ? World->GetFirstPlayerController() : nullptr;
		if (!PC || !PC->GetPawn()) return;
		const FName Door(*(TEXT("BoilerGo_") + (Args.Num() ? Args[0] : FString(TEXT("south")))));
		for (TActorIterator<AActor> It(World); It; ++It)
		{
			if (!It->ActorHasTag(Door)) continue;
			PC->GetPawn()->TeleportTo(It->GetActorLocation(), It->GetActorRotation());
			PC->SetControlRotation(It->GetActorRotation());
			return;
		}
	}));

static FAutoConsoleCommandWithWorldAndArgs GCatBoilerStatus(TEXT("cat.Boiler.Status"), TEXT("What the boiler room is doing, in the log."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* World)
	{
		for (TActorIterator<ACatBoilerRoom> It(World); It; ++It) UE_LOG(LogCatVentures, Display, TEXT("[Boiler] %s %s"), It->HasAuthority() ? TEXT("SRV") : TEXT("CLI"), *It->Describe());
	}));
