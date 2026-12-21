// CatAdventureGameMode.h — the adventure game mode (the Pound over Steam, 2026-12-19).
//
// The pound is an adventure, not a Chaos match: no meter, no score, no objectives checklist, no
// match phases, no scoreboard. This mode is deliberately NOT a child of ACatGameMode, so none of
// that machinery exists here at all (every GetAuthGameMode<ACatGameMode>() caller is null-safe and
// simply skips its attribution bookkeeping). The Chaos match keeps ACatGameMode / GM_CatVentures
// on its own maps, untouched.
//
// What it adds over AGameModeBase:
//  - ARRIVAL: a player who joins while other cats are playing appears beside one of them (the
//    host's by preference) on a spot that passes safe-location checks — same floor, in plain
//    sight of the friend at two heights (so never through a wall, a window or under a part-open
//    gate), on static walkable ground, clear of the Lockdown's scale and gates, and with room for
//    the capsule. If no spot passes, the map's PlayerStart is used.
//  - RECOVERY: a cat that falls out of the playable world (below the map's Prop Recovery height,
//    Project Settings -> Game -> Prop Recovery) is put back on the last static ground it stood on.
//    It is not a teleport anyone can call: it only fires below that height.
//  - The pawn spawn always succeeds (AdjustIfPossibleButAlwaysSpawn), as in ACatGameMode.
// The game state is ACatGameState (it owns the prop sync); its Chaos fields are simply unused.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/GameModeBase.h"
#include "CatAdventureGameMode.generated.h"

class ACatBase;

UCLASS()
class CATVENTURES_API ACatAdventureGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACatAdventureGameMode();

	virtual void Tick(float DeltaSeconds) override;
	virtual void RestartPlayer(AController* NewPlayer) override;

	// ── Arrival ─────────────────────────────────────────────────────────

	/** Nearest and farthest a joining cat may appear from its friend (cm), in three rings. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Adventure|Arrival", meta = (ClampMin = "40.0"))
	float ArrivalMinDistance = 90.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Adventure|Arrival", meta = (ClampMin = "60.0"))
	float ArrivalMaxDistance = 190.0f;

	/** How far the arrival spot's floor may sit above or below the friend's (cm). Keeps arrivals on
	 *  the friend's floor while allowing a step or two. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Adventure|Arrival", meta = (ClampMin = "5.0"))
	float ArrivalSameFloorTolerance = 45.0f;

	/** Keep-out margin around the Lockdown's scale and gates (cm, horizontal). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Adventure|Arrival", meta = (ClampMin = "0.0"))
	float MechanismClearance = 80.0f;

	// ── Recovery ────────────────────────────────────────────────────────

	/** How often each cat's last safe ground is sampled (seconds). */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Adventure|Recovery", meta = (ClampMin = "0.1"))
	float SafeGroundInterval = 0.5f;

protected:
	virtual void BeginPlay() override;
	virtual void PostLogin(APlayerController* NewPlayer) override;
	virtual void Logout(AController* Exiting) override;
	virtual APawn* SpawnDefaultPawnAtTransform_Implementation(AController* NewPlayer, const FTransform& SpawnTransform) override;

private:
	struct FSafeGround
	{
		FVector  Location = FVector::ZeroVector;   // capsule centre
		FRotator Rotation = FRotator::ZeroRotator;
		double   Time = 0.0;
	};

	/** The cat a newcomer should appear beside: the host's, else any other living cat. */
	ACatBase* PickFriendFor(const AController* NewPlayer) const;

	/** A safe spot beside Friend, facing it. False (with the reason) when none passes. */
	bool FindArrivalSpot(const ACatBase* Friend, FTransform& OutTransform, FString& OutWhy) const;

	/** True when Cat stands on static walkable ground away from the puzzle mechanisms. */
	bool IsOnSafeGround(const ACatBase* Cat) const;

	/** True when P lies on or under the Lockdown's scale or a gate (with MechanismClearance). */
	bool IsNearMechanism(const FVector& P) const;

	void SampleSafeGround();
	void RecoverFallenCats();
	void RecoverCat(ACatBase* Cat);

	TMap<TWeakObjectPtr<ACatBase>, FSafeGround> SafeGround;
	TMap<TWeakObjectPtr<ACatBase>, double> LastRecovery;
	double NextSafeGroundSample = 0.0;

	bool  bHasRecoverHeight = false;
	float RecoverBelowZ = -1000.0f;
};
