// CatOpeningDirector.cpp — see the header for the model.

#include "CatOpeningDirector.h"
#include "CatBase.h"
#include "CatKennelRelease.h"
#include "CatLockdownArea.h"
#include "CatPropSyncComponent.h"
#include "CatVenturesLog.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerStart.h"
#include "HAL/IConsoleManager.h"

static TAutoConsoleVariable<int32> CVarCatOpeningAuto(TEXT("cat.Opening.Auto"), -1,
	TEXT("1: every session starts with the opening. 0: it starts in the ordinary Lockdown with the kennels open. -1: as the map says (the opening)."), ECVF_Default);

ACatOpeningDirector::ACatOpeningDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

ACatOpeningDirector* ACatOpeningDirector::Find(const UWorld* World)
{
	if (World)
	{
		for (TActorIterator<ACatOpeningDirector> It(World); It; ++It) return *It;
	}
	return nullptr;
}

void ACatOpeningDirector::PostInitializeComponents()
{
	Super::PostInitializeComponents();
	if (!GetWorld() || !GetWorld()->IsGameWorld() || GetNetMode() == NM_Client) return;

	// Before anything has begun play: what the areas and the kennels start as.
	const int32 Auto = CVarCatOpeningAuto.GetValueOnGameThread();
	const bool bPlay = Auto < 0 ? bPlayAtStart : Auto != 0;
	for (ACatLockdownArea* A : Areas)
	{
		if (A) A->StartState = bPlay ? ECatLockdownState::Operational : ECatLockdownState::Lockdown;
	}
	if (Kennels) Kennels->bStartReleased = !bPlay;
	Stage = bPlay ? ECatOpeningStage::Waiting : ECatOpeningStage::Done;
	UE_LOG(LogCatVentures, Log, TEXT("[Opening] %s"), bPlay ? TEXT("the adventure starts with the opening") : TEXT("skipped: the ordinary Lockdown, the kennels open"));
}

bool ACatOpeningDirector::AreCatsStillInKennels() const
{
	return Kennels && !Kennels->IsReleased();
}

APlayerStart* ACatOpeningDirector::FindFreeKennel(const AController* For) const
{
	TArray<APlayerStart*> Starts;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It) Starts.Add(*It);
	Starts.Sort([](const APlayerStart& A, const APlayerStart& B) { return A.GetName() < B.GetName(); });
	for (APlayerStart* S : Starts)
	{
		bool bTaken = false;
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It) && It->GetController() != For && FVector::Dist(It->GetActorLocation(), S->GetActorLocation()) < 90.0f) bTaken = true;
		}
		if (!bTaken) return S;
	}
	return nullptr;
}

void ACatOpeningDirector::Enter(ECatOpeningStage NewStage)
{
	Stage    = NewStage;
	StageAge = 0.0f;
	auto SetAreas = [this](ECatLockdownState S, const TCHAR* Why)
	{
		for (ACatLockdownArea* A : Areas) if (A) A->SetLockdownState(S, Why);
	};
	switch (Stage)
	{
	case ECatOpeningStage::Waiting:
		break;
	case ECatOpeningStage::Ordinary:
		SetAreas(ECatLockdownState::Operational, TEXT("the opening: an ordinary day"));
		break;
	case ECatOpeningStage::PowerCut:
		SetAreas(ECatLockdownState::PowerFailure, TEXT("the opening: the power fails"));
		break;
	case ECatOpeningStage::Emergency:
		SetAreas(ECatLockdownState::Lockdown, TEXT("the opening: the emergency supply takes over"));
		break;
	case ECatOpeningStage::Done:
		if (Kennels) Kennels->Release(TEXT("the opening: the evacuation circuit trips"));
		break;
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Opening] %s"), *Describe());
}

void ACatOpeningDirector::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (GetNetMode() == NM_Client || Stage == ECatOpeningStage::Done) return;

	StageAge += DeltaTime;
	switch (Stage)
	{
	case ECatOpeningStage::Waiting:
		for (TActorIterator<ACatBase> It(GetWorld()); It; ++It)
		{
			if (IsValid(*It) && It->GetController()) { Enter(ECatOpeningStage::Ordinary); break; }
		}
		break;
	case ECatOpeningStage::Ordinary:  if (StageAge >= OrdinarySeconds)  Enter(ECatOpeningStage::PowerCut);  break;
	case ECatOpeningStage::PowerCut:  if (StageAge >= PowerCutSeconds)  Enter(ECatOpeningStage::Emergency); break;
	case ECatOpeningStage::Emergency: if (StageAge >= EmergencySeconds) Enter(ECatOpeningStage::Done);      break;
	default: break;
	}
}

void ACatOpeningDirector::ResetPuzzle()
{
	for (ACatLockdownArea* A : Areas)
	{
		if (A) A->SetLockdownState(ECatLockdownState::Lockdown, TEXT("the puzzle is put back"));
	}
	const int32 N = UCatPropSyncComponent::ReturnAllHome(GetWorld());
	UE_LOG(LogCatVentures, Log, TEXT("[Opening] the puzzle is put back: %d loose prop(s) go home"), N);
}

void ACatOpeningDirector::Skip()
{
	if (Kennels) Kennels->Release(TEXT("the opening is skipped"), /*bAtOnce=*/true);
	for (ACatLockdownArea* A : Areas)
	{
		if (A && A->GetLockdownState() != ECatLockdownState::Cleared) A->SetLockdownState(ECatLockdownState::Lockdown, TEXT("the opening is skipped"));
	}
	Stage    = ECatOpeningStage::Done;
	StageAge = 0.0f;
}

void ACatOpeningDirector::Play()
{
	// The cats first, so that no door shuts on one.
	TArray<ACatBase*> Cats;
	for (TActorIterator<ACatBase> It(GetWorld()); It; ++It) if (IsValid(*It) && It->GetController()) Cats.Add(*It);
	TArray<APlayerStart*> Starts;
	for (TActorIterator<APlayerStart> It(GetWorld()); It; ++It) Starts.Add(*It);
	Starts.Sort([](const APlayerStart& A, const APlayerStart& B) { return A.GetName() < B.GetName(); });
	for (int32 i = 0; i < Cats.Num() && i < Starts.Num(); ++i)
	{
		ACatBase* Cat = Cats[i];
		Cat->ForceReleaseGrab();
		if (UCharacterMovementComponent* CMC = Cat->GetCharacterMovement()) CMC->StopMovementImmediately();
		Cat->TeleportTo(Starts[i]->GetActorLocation(), Starts[i]->GetActorRotation(), false, true);
		if (APlayerController* PC = Cast<APlayerController>(Cat->GetController())) PC->ClientSetRotation(Starts[i]->GetActorRotation(), true);
	}
	if (Kennels) Kennels->ShutAll(TEXT("the opening is played again"), /*bAtOnce=*/true);
	UCatPropSyncComponent::ReturnAllHome(GetWorld());
	Enter(ECatOpeningStage::Ordinary);
}

FString ACatOpeningDirector::Describe() const
{
	const UEnum* E = StaticEnum<ECatOpeningStage>();
	return FString::Printf(TEXT("the opening: %s for %.1f s | %s"), *E->GetNameStringByValue((int64)Stage), StageAge, Kennels ? *Kennels->Describe() : TEXT("no kennels"));
}

namespace CatOpeningDebug
{
	void Run(UWorld* Given, TFunctionRef<void(ACatOpeningDirector*)> Do)
	{
		UWorld* W = CatLockdownDebug::HostWorld(Given);
		ACatOpeningDirector* D = ACatOpeningDirector::Find(W);
		if (D) Do(D);
		CatLockdownDebug::Say(D ? D->Describe() : FString(TEXT("no opening here, or not the host")));
	}
}

static FAutoConsoleCommandWithWorldAndArgs GCatOpeningPlay(TEXT("cat.Opening.Play"), TEXT("Host: play the opening again: the cats back in their kennels, everything as at the start."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { CatOpeningDebug::Run(W, [](ACatOpeningDirector* D) { D->Play(); }); }));
static FAutoConsoleCommandWithWorldAndArgs GCatOpeningSkip(TEXT("cat.Opening.Skip"), TEXT("Host: go straight to the ordinary Lockdown with the kennels open."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { CatOpeningDebug::Run(W, [](ACatOpeningDirector* D) { D->Skip(); }); }));
static FAutoConsoleCommandWithWorldAndArgs GCatOpeningStatus(TEXT("cat.Opening.Status"), TEXT("Where the opening is."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { CatOpeningDebug::Run(W, [](ACatOpeningDirector*) {}); }));
static FAutoConsoleCommandWithWorldAndArgs GCatPuzzleReset(TEXT("cat.Puzzle.Reset"), TEXT("Host: the hatch, the lockdown and every loose prop as at the start. The cats and the kennels stay as they are."),
	FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>&, UWorld* W) { CatOpeningDebug::Run(W, [](ACatOpeningDirector* D) { D->ResetPuzzle(); }); }));
