#include "CatMovementComponent.h"

#include "GameFramework/Character.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarCatFeel(
	TEXT("cat.Feel"), 1,
	TEXT("Ground movement feel. 1 = the Cat Feel pass (2026-12-22), 0 = the cat as it was before it."),
	ECVF_Default);

bool CatFeel::IsOn()
{
	return CVarCatFeel.GetValueOnGameThread() != 0;
}

bool UCatMovementComponent::OwnsSteering() const
{
	// A carry switches orient-to-movement off on both machines, so it is the "someone else owns the body" flag.
	return CatFeel::IsOn() && MovementMode == MOVE_Walking && bOrientRotationToMovement
		&& !HasAnimRootMotion() && !CurrentRootMotion.HasOverrideVelocity();
}

float UCatMovementComponent::GetMaxAcceleration() const
{
	const float Base = Super::GetMaxAcceleration();
	if (!OwnsSteering())
	{
		return Base;
	}
	const float Boost = FMath::GetMappedRangeValueClamped(
		FVector2D(0.5f * LaunchBoostEndSpeed, LaunchBoostEndSpeed), FVector2D(LaunchBoost, 1.0f), Velocity.Size2D());
	return Base * FMath::Max(Boost, 1.0f);
}

void UCatMovementComponent::CalcVelocity(float DeltaTime, float Friction, bool bFluid, float BrakingDeceleration)
{
	const float SpeedNow = Velocity.Size2D();
	if (OwnsSteering() && DeltaTime >= MIN_TICK_TIME && SpeedNow > 1.0f && Acceleration.SizeSquared2D() > 1.0f
		&& CharacterOwner && CharacterOwner->GetLocalRole() != ROLE_SimulatedProxy)
	{
		const float TravelYaw = Velocity.ToOrientationRotator().Yaw;
		const float Off = FRotator::NormalizeAxis(Acceleration.ToOrientationRotator().Yaw - TravelYaw);
		if (FMath::Abs(Off) <= SteerMaxAngle)
		{
			// The gaits' own top speeds, not MaxWalkSpeed: a boost or a slope must not move the corners.
			const float Rate = (SpeedNow < 240.0f)
				? FMath::GetMappedRangeValueClamped(FVector2D(60.0f, 240.0f), FVector2D(SteerRateSlow, SteerRateWalk), SpeedNow)
				: FMath::GetMappedRangeValueClamped(FVector2D(240.0f, 390.0f), FVector2D(SteerRateWalk, SteerRateSprint), SpeedNow);
			const float Eased = Off * (1.0f - FMath::Exp(-SteerSettle * DeltaTime));
			const float Step = FMath::Clamp(Eased, -Rate * DeltaTime, Rate * DeltaTime);
			Velocity = Velocity.RotateAngleAxis(Step, FVector::UpVector);
			if (!IsExceedingMaxSpeed(GetMaxSpeed()))
			{
				Friction *= SteerScrub;
			}
		}
	}
	Super::CalcVelocity(DeltaTime, Friction, bFluid, BrakingDeceleration);
}

void UCatMovementComponent::PhysicsRotation(float DeltaTime)
{
	if (!OwnsSteering() || !HasValidData() || (!CharacterOwner->GetController() && !bRunPhysicsWithNoController))
	{
		Super::PhysicsRotation(DeltaTime);
		return;
	}
	if (Acceleration.SizeSquared2D() < UE_KINDA_SMALL_NUMBER)
	{
		return;   // no input: the body stays as it is (the stock rule)
	}

	const float InputYaw = Acceleration.ToOrientationRotator().Yaw;
	float Want = InputYaw;
	if (Velocity.SizeSquared2D() > FMath::Square(40.0f))
	{
		const float TravelYaw = Velocity.ToOrientationRotator().Yaw;
		const float Off = FRotator::NormalizeAxis(InputYaw - TravelYaw);
		if (FMath::Abs(Off) <= SteerMaxAngle)
		{
			Want = TravelYaw + FMath::Clamp(Off * BodyLead, -BodyLeadMax, BodyLeadMax);
		}
	}

	const FRotator Now = UpdatedComponent->GetComponentRotation();
	const float Left = FRotator::NormalizeAxis(Want - Now.Yaw);
	const float Step = FMath::Clamp(Left * (1.0f - FMath::Exp(-BodyFollow * DeltaTime)), -BodyMaxRate * DeltaTime, BodyMaxRate * DeltaTime);
	if (FMath::Abs(Left) > 1e-3f || !FMath::IsNearlyZero(Now.Pitch) || !FMath::IsNearlyZero(Now.Roll))
	{
		MoveUpdatedComponent(FVector::ZeroVector, FRotator(0.0f, Now.Yaw + Step, 0.0f), /*bSweep*/ false);
	}
}
