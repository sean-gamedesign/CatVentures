// Cat Feel (2026-12-22): how a walking cat steers.
//
// The stock component swings travel onto the input with friction while the body turns after it at one fixed rate, so the
// cat slides sideways through every corner. This one turns TRAVEL at a chosen rate and points the BODY where the cat is
// going, a little into the turn. Both laws read only velocity, input and time: client and server work out the same move,
// and nothing new is replicated.
//
// Console: cat.Feel 1 (default) = this; cat.Feel 0 = the cat exactly as it was. On the ground only; jumps are untouched.

#pragma once

#include "CoreMinimal.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "CatMovementComponent.generated.h"

namespace CatFeel
{
	/** Is the new feel switched on? (cat.Feel) */
	CATVENTURES_API bool IsOn();
}

UCLASS()
class CATVENTURES_API UCatMovementComponent : public UCharacterMovementComponent
{
	GENERATED_BODY()

public:
	/** How fast travel swings round in a turn, deg/s: at a crawl, at the walk speed, at the sprint speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "30.0"))
	float SteerRateSlow = 600.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "30.0"))
	float SteerRateWalk = 400.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "30.0"))
	float SteerRateSprint = 290.0f;

	/** The turn eases out over the last degrees: rate = remaining angle x this. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "1.0"))
	float SteerSettle = 12.0f;

	/** Beyond this angle between travel and input it is a reversal, which the plant-and-turn owns. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "0.0", ClampMax = "180.0"))
	float SteerMaxAngle = 109.0f;

	/** Share of the ordinary ground friction left on in a turn: what a corner costs in speed. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float SteerScrub = 0.35f;

	/** The body points into the turn, ahead of travel: share of the remaining angle, and its limit in degrees. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "0.0", ClampMax = "1.0"))
	float BodyLead = 0.3f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "0.0", ClampMax = "60.0"))
	float BodyLeadMax = 18.0f;

	/** How closely the body follows that direction (1/s), and its fastest turn (deg/s). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "1.0"))
	float BodyFollow = 16.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "30.0"))
	float BodyMaxRate = 480.0f;

	/** Extra push off from a standstill, gone by this speed: a tap is a step, a press is a start. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "1.0"))
	float LaunchBoost = 2.0f;
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Cat Feel", meta = (ClampMin = "1.0"))
	float LaunchBoostEndSpeed = 200.0f;

	virtual void CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration) override;
	virtual void PhysicsRotation(float DeltaTime) override;
	virtual float GetMaxAcceleration() const override;

private:
	/** The new steering applies: switched on, walking, and nothing else (a carry, a takeover) owns the body. */
	bool OwnsSteering() const;
};
