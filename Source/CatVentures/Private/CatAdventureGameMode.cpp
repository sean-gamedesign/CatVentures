// CatAdventureGameMode.cpp — see the header for what this mode is and is not.

#include "CatAdventureGameMode.h"
#include "CatVenturesLog.h"
#include "CatBase.h"
#include "CatGameState.h"
#include "CatOpeningDirector.h"
#include "CatPlayerState.h"
#include "CatPropSyncComponent.h"     // UCatPropRecoverySettings
#include "CatScaleGate.h"             // ACatScalePlate, ACatSashGate
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "GameFramework/PlayerState.h"
#include "Engine/World.h"
#include "EngineUtils.h"

namespace CatAdventure
{
	static FString CatName(const AActor* A)
	{
		if (!A) return TEXT("<none>");
		if (const APawn* P = Cast<APawn>(A))
		{
			if (const APlayerState* PS = P->GetPlayerState()) return FString::Printf(TEXT("%s (%s)"), *PS->GetPlayerName(), *A->GetName());
		}
		return A->GetName();
	}
}

ACatAdventureGameMode::ACatAdventureGameMode()
{
	GameStateClass   = ACatGameState::StaticClass();    // owns the prop sync
	PlayerStateClass = ACatPlayerState::StaticClass();
	// DefaultPawnClass and PlayerControllerClass are set on GM_PoundAdventure (Blueprint assets).

	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f;
}

void ACatAdventureGameMode::BeginPlay()
{
	Super::BeginPlay();
	bHasRecoverHeight = UCatPropRecoverySettings::FindRecoverBelowZ(GetWorld(), RecoverBelowZ);
	UE_LOG(LogCatVentures, Log, TEXT("[Adventure] Adventure mode on %s — no match, no score, no objectives. Cat recovery %s."),
		*GetWorld()->GetMapName(),
		bHasRecoverHeight ? *FString::Printf(TEXT("below z %.0f"), RecoverBelowZ) : TEXT("OFF (map not listed in Prop Recovery)"));
}

void ACatAdventureGameMode::PostLogin(APlayerController* NewPlayer)
{
	Super::PostLogin(NewPlayer);
	UE_LOG(LogCatVentures, Log, TEXT("[Adventure] %s joined — %d player(s) now"),
		NewPlayer && NewPlayer->PlayerState ? *NewPlayer->PlayerState->GetPlayerName() : TEXT("<someone>"), GetNumPlayers());
}

void ACatAdventureGameMode::Logout(AController* Exiting)
{
	// By now the leaving cat is gone: APlayerController::Destroyed destroys the pawn first, and
	// ACatBase::EndPlay has already let go of anything it held, on the server.
	UE_LOG(LogCatVentures, Log, TEXT("[Adventure] %s left — %d player(s) remain"),
		Exiting && Exiting->PlayerState ? *Exiting->PlayerState->GetPlayerName() : TEXT("<someone>"), FMath::Max(0, GetNumPlayers() - 1));
	Super::Logout(Exiting);
}

APawn* ACatAdventureGameMode::SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& SpawnTransform)
{
	// As ACatGameMode: never let a spawn fail on encroachment (the "join → black screen" symptom).
	FActorSpawnParameters SpawnInfo;
	SpawnInfo.Instigator = GetInstigator();
	SpawnInfo.ObjectFlags |= RF_Transient;
	SpawnInfo.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;

	UClass* PawnClass = GetDefaultPawnClassForController(NewPlayer);
	APawn* ResultPawn = GetWorld()->SpawnActor<APawn>(PawnClass, SpawnTransform, SpawnInfo);
	if (!ResultPawn)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Adventure] SpawnActor returned null. PawnClass=%s"), PawnClass ? *PawnClass->GetName() : TEXT("<null>"));
	}
	return ResultPawn;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Arrival ──────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatAdventureGameMode::RestartPlayer(AController* NewPlayer)
{
	if (!NewPlayer || NewPlayer->IsPendingKillPending()) return;

	// While the kennels are shut everyone begins in one of their own, whenever they arrive: beside a friend there is no
	// room, and outside there would be nobody to be let out (2026-12-21).
	ACatOpeningDirector* Opening = ACatOpeningDirector::Find(GetWorld());
	if (Opening && Opening->AreCatsStillInKennels())
	{
		if (APlayerStart* Kennel = Opening->FindFreeKennel(NewPlayer))
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Arrival] %s wakes in a kennel of its own (%s)"),
				NewPlayer->PlayerState ? *NewPlayer->PlayerState->GetPlayerName() : TEXT("<newcomer>"), *Kennel->GetName());
			RestartPlayerAtPlayerStart(NewPlayer, Kennel);
			return;
		}
	}

	if (ACatBase* Friend = PickFriendFor(NewPlayer))
	{
		FTransform Spot;
		FString Why;
		if (FindArrivalSpot(Friend, Spot, Why))
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Arrival] %s arrives %.0f cm from %s (%s)"),
				NewPlayer->PlayerState ? *NewPlayer->PlayerState->GetPlayerName() : TEXT("<newcomer>"),
				FVector::Dist2D(Spot.GetLocation(), Friend->GetActorLocation()), *CatAdventure::CatName(Friend), *Why);
			RestartPlayerAtTransform(NewPlayer, Spot);
			return;
		}
		UE_LOG(LogCatVentures, Log, TEXT("[Arrival] no safe spot beside %s (%s) — using a PlayerStart"), *CatAdventure::CatName(Friend), *Why);
	}

	if (APlayerStart* Kennel = Opening ? Opening->FindFreeKennel(NewPlayer) : nullptr)
	{
		RestartPlayerAtPlayerStart(NewPlayer, Kennel);     // an empty one, not whichever comes up
		return;
	}
	Super::RestartPlayer(NewPlayer);
}

ACatBase* ACatAdventureGameMode::PickFriendFor(const AController* NewPlayer) const
{
	ACatBase* Any = nullptr;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		if (!IsValid(Cat) || Cat->IsPendingKillPending()) continue;
		AController* C = Cat->GetController();
		if (!C || C == NewPlayer) continue;
		if (C->IsLocalController()) return Cat;     // the host's cat first
		if (!Any) Any = Cat;
	}
	return Any;
}

bool ACatAdventureGameMode::IsNearMechanism(const FVector& P) const
{
	auto Inside = [&](const AActor* A) -> bool
	{
		const FBox B = A->GetComponentsBoundingBox(/*bNonColliding=*/true);
		if (!B.IsValid) return false;
		return P.X >= B.Min.X - MechanismClearance && P.X <= B.Max.X + MechanismClearance
			&& P.Y >= B.Min.Y - MechanismClearance && P.Y <= B.Max.Y + MechanismClearance
			&& P.Z >= B.Min.Z - 250.0f && P.Z <= B.Max.Z + 60.0f;   // the floor under a raised gate counts
	};
	for (TActorIterator<ACatScalePlate> It(GetWorld()); It; ++It) { if (Inside(*It)) return true; }
	for (TActorIterator<ACatSashGate>  It(GetWorld()); It; ++It) { if (Inside(*It)) return true; }
	return false;
}

bool ACatAdventureGameMode::IsOnSafeGround(const ACatBase* Cat) const
{
	const UCharacterMovementComponent* CMC = Cat ? Cat->GetCharacterMovement() : nullptr;
	if (!CMC || !CMC->IsMovingOnGround() || !CMC->CurrentFloor.IsWalkableFloor()) return false;
	const UPrimitiveComponent* Floor = CMC->CurrentFloor.HitResult.GetComponent();
	if (!Floor || Floor->Mobility != EComponentMobility::Static) return false;   // not a prop, not the scale deck
	if (bHasRecoverHeight && Cat->GetActorLocation().Z < RecoverBelowZ + 100.0f) return false;
	return !IsNearMechanism(Cat->GetActorLocation());
}

bool ACatAdventureGameMode::FindArrivalSpot(const ACatBase* Friend, FTransform& OutTransform, FString& OutWhy) const
{
	UWorld* World = GetWorld();
	const UCapsuleComponent* Cap = Friend->GetCapsuleComponent();
	const UCharacterMovementComponent* CMC = Friend->GetCharacterMovement();
	if (!World || !Cap || !CMC) { OutWhy = TEXT("no capsule"); return false; }
	const float R  = Cap->GetScaledCapsuleRadius();
	const float HH = Cap->GetScaledCapsuleHalfHeight();

	// Where the friend stands now, or the last static ground it stood on.
	FVector Centre;
	FRotator Facing = Friend->GetActorRotation();
	if (IsOnSafeGround(Friend))
	{
		Centre = Friend->GetActorLocation();
	}
	else if (const FSafeGround* S = SafeGround.Find(Friend))
	{
		Centre = S->Location;
		Facing = S->Rotation;
	}
	else
	{
		OutWhy = TEXT("the friend is not on safe ground and has no recent safe ground");
		return false;
	}
	const FVector Feet = Centre - FVector(0, 0, HH);

	// Every cat is ignored by the sight and floor traces; the room check below includes them.
	FCollisionQueryParams Ignore(SCENE_QUERY_STAT(CatArrival), false);
	for (TActorIterator<ACatBase> It(World); It; ++It) Ignore.AddIgnoredActor(*It);
	const FCollisionQueryParams Room(SCENE_QUERY_STAT(CatArrivalRoom), false);
	const float WalkableZ = CMC->GetWalkableFloorZ();

	// Behind the friend first, then its sides, then in front.
	static const float Angles[] = { 180.f, 150.f, 210.f, 120.f, 240.f, 90.f, 270.f, 60.f, 300.f, 30.f, 330.f, 0.f };
	int32 Wall = 0, NoFloor = 0, Mechanism = 0, NoRoom = 0, Tried = 0;
	for (int32 Ring = 0; Ring < 3; ++Ring)
	{
		const float Dist = FMath::Lerp(ArrivalMinDistance, ArrivalMaxDistance, Ring / 2.0f);
		for (float A : Angles)
		{
			++Tried;
			const FVector Dir = FRotator(0.f, Facing.Yaw + A, 0.f).Vector();
			const FVector P = Feet + Dir * Dist;

			// 1. In plain sight of the friend at two heights: through no wall or window, and not
			//    through the gap under a part-open gate.
			bool bBlocked = false;
			for (float H : { HH, 2.0f * HH + 30.0f })
			{
				FHitResult Hit;
				if (World->SweepSingleByChannel(Hit, Feet + FVector(0, 0, H), P + FVector(0, 0, H), FQuat::Identity,
						ECC_Pawn, FCollisionShape::MakeSphere(8.0f), Ignore))
				{
					bBlocked = true;
					break;
				}
			}
			if (bBlocked) { ++Wall; continue; }

			// 2. Static walkable ground on the friend's floor.
			FHitResult Ground;
			if (!World->LineTraceSingleByChannel(Ground, P + FVector(0, 0, HH), P - FVector(0, 0, ArrivalSameFloorTolerance + 20.0f), ECC_Pawn, Ignore)
				|| Ground.ImpactNormal.Z < WalkableZ
				|| !Ground.GetComponent() || Ground.GetComponent()->Mobility != EComponentMobility::Static
				|| FMath::Abs(Ground.ImpactPoint.Z - Feet.Z) > ArrivalSameFloorTolerance)
			{
				++NoFloor;
				continue;
			}
			const FVector SpotFeet(P.X, P.Y, Ground.ImpactPoint.Z);

			// 3. Not on or under a puzzle mechanism.
			if (IsNearMechanism(SpotFeet)) { ++Mechanism; continue; }

			// 4. Room for the capsule (props, furniture and other cats included).
			const FVector Spot = SpotFeet + FVector(0, 0, HH + 3.0f);
			if (World->OverlapBlockingTestByChannel(Spot, FQuat::Identity, ECC_Pawn, FCollisionShape::MakeCapsule(R + 4.0f, HH + 2.0f), Room))
			{
				++NoRoom;
				continue;
			}

			const FRotator Face(0.f, (Centre - Spot).Rotation().Yaw, 0.f);
			OutTransform = FTransform(Face, Spot);
			OutWhy = FString::Printf(TEXT("candidate %d of %d"), Tried, 3 * (int32)UE_ARRAY_COUNT(Angles));
			return true;
		}
	}
	OutWhy = FString::Printf(TEXT("%d candidates: %d behind a wall, %d without ground on that floor, %d at a mechanism, %d without room"),
		Tried, Wall, NoFloor, Mechanism, NoRoom);
	return false;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Recovery ─────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void ACatAdventureGameMode::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	const double Now = GetWorld()->GetTimeSeconds();
	if (Now >= NextSafeGroundSample)
	{
		NextSafeGroundSample = Now + SafeGroundInterval;
		SampleSafeGround();
	}
	if (bHasRecoverHeight)
	{
		RecoverFallenCats();
	}
}

void ACatAdventureGameMode::SampleSafeGround()
{
	const double Now = GetWorld()->GetTimeSeconds();
	for (auto It = SafeGround.CreateIterator(); It; ++It)
	{
		if (!It.Key().IsValid()) It.RemoveCurrent();
	}
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		if (IsValid(Cat) && Cat->GetController() && IsOnSafeGround(Cat))
		{
			FSafeGround& S = SafeGround.FindOrAdd(Cat);
			S.Location = Cat->GetActorLocation();
			S.Rotation = FRotator(0.f, Cat->GetActorRotation().Yaw, 0.f);
			S.Time = Now;
		}
	}
}

void ACatAdventureGameMode::RecoverFallenCats()
{
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
	{
		ACatBase* Cat = *It;
		if (IsValid(Cat) && !Cat->IsPendingKillPending() && Cat->GetActorLocation().Z < RecoverBelowZ)
		{
			RecoverCat(Cat);
		}
	}
}

void ACatAdventureGameMode::RecoverCat(ACatBase* Cat)
{
	const double Now = GetWorld()->GetTimeSeconds();
	const double* Last = LastRecovery.Find(Cat);
	const bool bJustRecovered = Last && (Now - *Last) < 5.0;   // its last safe ground let it fall again
	LastRecovery.Add(Cat, Now);

	FTransform To;
	FString Where;
	const FSafeGround* S = SafeGround.Find(Cat);
	if (S && !bJustRecovered)
	{
		To = FTransform(S->Rotation, S->Location + FVector(0, 0, 5.0f));
		Where = FString::Printf(TEXT("its last safe ground (%.1f s ago)"), Now - S->Time);
	}
	else
	{
		FString Why;
		ACatBase* Friend = PickFriendFor(Cat->GetController());
		if (Friend && FindArrivalSpot(Friend, To, Why))
		{
			Where = FString::Printf(TEXT("beside %s"), *CatAdventure::CatName(Friend));
		}
		else if (AActor* Start = FindPlayerStart(Cat->GetController()))
		{
			To = Start->GetActorTransform();
			Where = FString::Printf(TEXT("%s"), *Start->GetName());
		}
		else
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Recovery] %s fell out of the world and there is nowhere to put it"), *CatAdventure::CatName(Cat));
			return;
		}
	}

	const FVector From = Cat->GetActorLocation();
	Cat->ForceReleaseGrab();
	if (UCharacterMovementComponent* CMC = Cat->GetCharacterMovement())
	{
		CMC->StopMovementImmediately();
	}
	Cat->TeleportTo(To.GetLocation(), To.Rotator(), /*bIsATest=*/false, /*bNoCheck=*/false);
	if (UCharacterMovementComponent* CMC = Cat->GetCharacterMovement())
	{
		CMC->SetMovementMode(MOVE_Falling);
	}
	SafeGround.Remove(Cat);   // re-sampled once it stands again
	UE_LOG(LogCatVentures, Log, TEXT("[Recovery] %s fell out of the world at z %.0f — put back at %s"),
		*CatAdventure::CatName(Cat), From.Z, *Where);
}
