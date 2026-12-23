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

static TAutoConsoleVariable<int32> CVarCatGait(
	TEXT("cat.Gait"), 1,
	TEXT("Walk, trot and gallop. 1 = the cat's own clips (2026-12-23), 0 = the pack's clips as in 8194afc. Needs cat.Feel 1. Looks only."),
	ECVF_Default);

bool CatFeel::IsGaitOn()
{
	return IsOn() && CVarCatGait.GetValueOnGameThread() != 0;
}

bool UCatMovementComponent::OwnsSteering() const
{
	// A carry switches orient-to-movement off on both machines, so it is the "someone else owns the body" flag.
	return CatFeel::IsOn() && MovementMode == MOVE_Walking && bOrientRotationToMovement
		&& !HasAnimRootMotion() && !CurrentRootMotion.HasOverrideVelocity();
}

float UCatMovementComponent::SteerAngle(bool& bOutRunRound) const
{
	const float Off = FRotator::NormalizeAxis(Acceleration.ToOrientationRotator().Yaw - Velocity.ToOrientationRotator().Yaw);
	bOutRunRound = false;
	if (FMath::Abs(Off) <= SteerMaxAngle)
	{
		return Off;
	}
	if (FMath::Abs(Off) < 180.0f - ReverseTie)
	{
		bOutRunRound = CanRunRound(Off);   // the player's side or none: blocked, the cat brakes in a straight line
		return Off;
	}
	const float Right = Off > 0.0f ? Off : Off + 360.0f;
	bOutRunRound = CanRunRound(Right);
	if (!bOutRunRound && CanRunRound(Right - 360.0f))
	{
		bOutRunRound = true;
		return Right - 360.0f;
	}
	return Right;
}

float UCatMovementComponent::SteerRate(float AtSpeed) const
{
	// The gaits' own top speeds, not MaxWalkSpeed: a boost or a slope must not move the corners.
	return AtSpeed < 240.0f
		? FMath::GetMappedRangeValueClamped(FVector2D(60.0f, 240.0f), FVector2D(SteerRateSlow, SteerRateWalk), AtSpeed)
		: FMath::GetMappedRangeValueClamped(FVector2D(240.0f, 390.0f), FVector2D(SteerRateWalk, SteerRateSprint), AtSpeed);
}

bool UCatMovementComponent::CanRunRound(float Off) const
{
	float Pace = Velocity.Size2D();
	if (Pace < 60.0f || !UpdatedComponent || !GetWorld() || !CharacterOwner)
	{
		return false;
	}
	const float Turn = FMath::Sign(Off);
	const float Half = CharacterOwner->GetSimpleCollisionHalfHeight();
	const FVector Ahead = Velocity.GetSafeNormal2D();
	const FVector Outward = FVector(-Ahead.Y, Ahead.X, 0.0f) * Turn * 6.0f;    // floor to spare on the outside
	// The body without its lowest step: what the cat would simply walk up is not in the way.
	const float Body = 0.5f * (2.0f * Half - MaxStepHeight);
	const FVector Lift(0.0f, 0.0f, Half - Body);
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(FMath::Min(CharacterOwner->GetSimpleCollisionRadius() - 1.0f, Body), Body);
	const ECollisionChannel Channel = UpdatedComponent->GetCollisionObjectType();
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CatRunRound), false, CharacterOwner);
	FCollisionResponseParams Response;
	InitCollisionParams(Params, Response);

	// The same laws CalcVelocity runs, a frame at a time, looked at every third one, until the turn is as good as done.
	constexpr float Dt = 1.0f / 60.0f;
	FVector Dir = Ahead;
	FVector At = UpdatedComponent->GetComponentLocation();
	FVector From = At;
	float Left = FMath::Abs(Off);
	const auto IsClear = [&]()
	{
		FHitResult Floor;
		const FVector Over = At + Outward;
		if (!GetWorld()->LineTraceSingleByChannel(Floor, Over, Over - FVector(0.0f, 0.0f, Half + MaxStepHeight + 5.0f), Channel, Params, Response)
			|| !IsWalkable(Floor))
		{
			return false;
		}
		At.Z = Floor.ImpactPoint.Z + Half + 2.0f;       // up and down a slope with it
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, From + Lift, At + Lift, FQuat::Identity, Channel, Shape, Params, Response)
			&& (Hit.bStartPenetrating || !IsWalkable(Hit)))
		{
			return false;
		}
		From = At;
		return true;
	};
	for (int32 i = 1; i <= 30 && Left > 25.0f; ++i)
	{
		float Step;
		if (Left > SteerMaxAngle)
		{
			Pace = FMath::FInterpConstantTo(Pace, FMath::Min(ReverseSpeed, Pace), Dt, ReverseBrake);
			Step = ReverseRate * Dt;
		}
		else
		{
			Step = FMath::Min(SteerRate(Pace) * Dt, Left * (1.0f - FMath::Exp(-SteerSettle * Dt)));
		}
		Left -= Step;
		Dir = Dir.RotateAngleAxis(Turn * Step, FVector::UpVector);
		At += Dir * Pace * Dt;
		if ((i % 3 == 0 || Left <= 25.0f) && !IsClear())
		{
			return false;
		}
	}
	// The arc sets the cat down to one side of the way it came, so the first of the way back is looked at too: something
	// it has just run past may be standing there.
	const FVector Back = Acceleration.GetSafeNormal2D() * 15.0f;
	for (int32 i = 0; i < 3; ++i)
	{
		At += Back;
		if (!IsClear())
		{
			return false;
		}
	}
	return true;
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
		bool bRunRound = false;
		const float Off = SteerAngle(bRunRound);
		if (bRunRound)
		{
			// A reversal: brake into it and keep running round. No dead stop, no turning on the spot.
			const float NewSpeed = FMath::FInterpConstantTo(SpeedNow, FMath::Min(ReverseSpeed, SpeedNow), DeltaTime, ReverseBrake);
			Velocity = (Velocity * (NewSpeed / SpeedNow)).RotateAngleAxis(FMath::Sign(Off) * ReverseRate * DeltaTime, FVector::UpVector);
			return;
		}
		if (FMath::Abs(Off) <= SteerMaxAngle)
		{
			const float Rate = SteerRate(SpeedNow);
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
		bool bRunRound = false;
		const float Off = SteerAngle(bRunRound);
		if (bRunRound || FMath::Abs(Off) <= SteerMaxAngle)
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

float UCatMovementComponent::GetFeelMoveTime() const
{
	if (!CharacterOwner)
	{
		return 0.0f;
	}
	if (CharacterOwner->GetLocalRole() == ROLE_AutonomousProxy)
	{
		return HasPredictionData_Client() ? GetPredictionData_Client_Character()->CurrentTimeStamp : 0.0f;
	}
	return (CharacterOwner->GetRemoteRole() == ROLE_AutonomousProxy && HasPredictionData_Server())
		? GetPredictionData_Server_Character()->CurrentClientTimeStamp : 0.0f;
}

bool UCatMovementComponent::ClientUpdatePositionAfterServerUpdate()
{
	const FNetworkPredictionData_Client_Character* Data = HasPredictionData_Client() ? GetPredictionData_Client_Character() : nullptr;
	if (Data && Data->bUpdatePosition && UpdatedComponent)
	{
		++FeelCorrections;
		FeelLastCorrection = Data->LastAckedMove.IsValid()
			? FVector::Dist(Data->LastAckedMove->SavedLocation, UpdatedComponent->GetComponentLocation()) : 0.0f;
	}
	return Super::ClientUpdatePositionAfterServerUpdate();
}
