// CatOpeningDirector.h — the opening of the adventure, as things that happen in the room (2026-12-21).
//
// The players wake in their own closed kennels under the working lights. After a while the power fails: every lamp
// goes at once and there is only daylight. Then the emergency supply takes over, the beacons turn, and the evacuation
// circuit lets every kennel go. Nobody is made to watch: the players can move, look and meow the whole time and leave
// when they like. (Catbound Opening 03's timing; its staff are not built, so the ordinary spell is shorter.)
//
// It lives on the SERVER only and replicates nothing. What everyone sees are the areas' states and the kennel circuit,
// which replicate themselves with the time they changed — so a player who joins at any moment simply gets the
// room as it is, and nobody's opening is ever played again because somebody joined.
//
// Console (host): cat.Opening.Play (again, from the start), cat.Opening.Skip (straight to the ordinary Lockdown, now),
// cat.Opening.Status; cat.Opening.Auto 0 = every session from now on starts in the Lockdown with the kennels open;
// cat.Puzzle.Reset (the hatch, the scale's props and the lockdown, the cats left where they are).

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CatOpeningDirector.generated.h"

class ACatKennelRelease;
class ACatLockdownArea;
class APlayerStart;

UENUM(BlueprintType)
enum class ECatOpeningStage : uint8
{
	Waiting,      // for the first cat
	Ordinary,     // the working lights, the kennels shut
	PowerCut,     // daylight only
	Emergency,    // red light, the kennels still shut
	Done          // the kennels are open: play
};

UCLASS()
class CATVENTURES_API ACatOpeningDirector : public AActor
{
	GENERATED_BODY()

public:
	ACatOpeningDirector();

	virtual void PostInitializeComponents() override;
	virtual void Tick(float DeltaTime) override;

	/** Play the opening when the adventure starts (cat.Opening.Auto overrides it). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Opening")
	bool bPlayAtStart = true;

	/** Seconds under the working lights: long enough to look about, move and meow. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Opening", meta = (ClampMin = "0.0"))
	float OrdinarySeconds = 14.0f;

	/** Seconds of daylight only. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Opening", meta = (ClampMin = "0.0"))
	float PowerCutSeconds = 4.0f;

	/** Seconds of emergency light before the kennels are let go. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Opening", meta = (ClampMin = "0.0"))
	float EmergencySeconds = 8.0f;

	/** The areas that lose power together. */
	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Opening")
	TArray<TObjectPtr<ACatLockdownArea>> Areas;

	UPROPERTY(EditInstanceOnly, BlueprintReadWrite, Category = "Opening")
	TObjectPtr<ACatKennelRelease> Kennels;

	UFUNCTION(BlueprintPure, Category = "Opening")
	ECatOpeningStage GetStage() const { return Stage; }

	/** The kennels are still shut: whoever arrives now gets one of their own. */
	bool AreCatsStillInKennels() const;

	/** A start kennel with nobody in it, or null. */
	APlayerStart* FindFreeKennel(const AController* For) const;

	/** Server: everything back as it was before the opening, the cats in their kennels, and play it again. */
	void Play();

	/** Server: the ordinary Lockdown with the kennels open, now. */
	void Skip();

	/** Server: the hatch, the lockdown and every loose prop as at the start. The cats and the kennels stay. */
	void ResetPuzzle();

	FString Describe() const;

	static ACatOpeningDirector* Find(const UWorld* World);

private:
	void Enter(ECatOpeningStage NewStage);

	ECatOpeningStage Stage = ECatOpeningStage::Waiting;
	float StageAge = 0.0f;
};
