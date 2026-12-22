// CatGrabHighlightComponent.cpp — see the header for the model.

#include "CatGrabHighlightComponent.h"
#include "CatBase.h"
#include "Camera/CameraComponent.h"
#include "Components/PrimitiveComponent.h"
#include "HAL/IConsoleManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

static TAutoConsoleVariable<int32> CVarCatGrabHighlight(
	TEXT("cat.Grab.Highlight"), 1,
	TEXT("1: a warm line on the upper edges of the object the cat would grab, on its own player's screen. 0: none."),
	ECVF_Default);

UCatGrabHighlightComponent::UCatGrabHighlightComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickGroup    = TG_PostUpdateWork;   // after the cat, the props and the camera have moved

	static ConstructorHelpers::FObjectFinderOptional<UMaterialInterface> Mat(TEXT("/Game/Materials/PP_GrabHighlight.PP_GrabHighlight"));
	HighlightMaterial = Mat.Get();
}

void UCatGrabHighlightComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	SetLit(nullptr);
	Super::EndPlay(EndPlayReason);
}

void UCatGrabHighlightComponent::SetLit(UPrimitiveComponent* Comp)
{
	if (UPrimitiveComponent* Was = Lit.Get())
	{
		if (Was == Comp) return;
		Was->SetRenderCustomDepth(false);
	}
	Lit = Comp;
	if (Comp) Comp->SetRenderCustomDepth(true);
}

void UCatGrabHighlightComponent::UpdateTarget(float DeltaTime)
{
	const ACatBase* Cat = Cast<ACatBase>(GetOwner());
	if (!Cat || Cat->IsGrabbing())
	{
		Target = nullptr;
		Rival  = nullptr;
		return;
	}

	UPrimitiveComponent* Best = Cat->FindGrabTarget();
	UPrimitiveComponent* Held = Target.Get();
	if (Best == Held)
	{
		Rival = nullptr;
		return;
	}
	// Another one is better. Stay with the old one a moment, but only while it could really still be taken.
	if (Best && Held && Cat->FindGrabTarget(Held) == Held)
	{
		if (Rival.Get() != Best)
		{
			Rival     = Best;
			RivalTime = 0.0f;
		}
		RivalTime += DeltaTime;
		if (RivalTime < SettleTime) return;
	}
	Target = Best;
	Rival  = nullptr;
}

void UCatGrabHighlightComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	ACatBase* Cat = Cast<ACatBase>(GetOwner());
	const bool bMine = Cat && Cat->IsLocallyControlled() && Cat->IsPlayerControlled();
	if (!bMine)
	{
		Target = nullptr;
		if (Lit.IsValid() || Amount > 0.0f) { SetLit(nullptr); Amount = 0.0f; }
		return;
	}

	UpdateTarget(DeltaTime);

	UPrimitiveComponent* Want = CVarCatGrabHighlight.GetValueOnGameThread() != 0 ? Target.Get() : nullptr;
	if (Lit.Get() == Want && Want)
	{
		Amount = FMath::Min(1.0f, Amount + DeltaTime / FMath::Max(FadeTime, 0.01f));
	}
	else
	{
		Amount -= DeltaTime / FMath::Max(Want ? SwitchFadeTime : FadeTime, 0.01f);
		if (Amount <= 0.0f || !Lit.IsValid())
		{
			Amount = 0.0f;
			SetLit(Want);
		}
	}
	Show(Cat);
}

void UCatGrabHighlightComponent::Show(ACatBase* Cat)
{
	UCameraComponent* Camera = Cat->GetFollowCamera();
	if (!Camera || !HighlightMaterial) return;

	const UPrimitiveComponent* On = Lit.Get();
	const bool bShow = On && Amount > 0.0f;
	if (bShow)
	{
		if (!Drawn)
		{
			Drawn = UMaterialInstanceDynamic::Create(HighlightMaterial, this);
		}
		const FBoxSphereBounds& B = On->Bounds;
		Drawn->SetScalarParameterValue(TEXT("TopZ"),   B.Origin.Z + B.BoxExtent.Z);
		Drawn->SetScalarParameterValue(TEXT("Height"), FMath::Max(2.0f * B.BoxExtent.Z, 1.0f));
		Drawn->SetScalarParameterValue(TEXT("Amount"), FMath::SmoothStep(0.0f, 1.0f, Amount));
	}
	if (bShow != bInView)
	{
		bInView = bShow;
		// A weight of zero takes the pass out of the frame altogether.
		Camera->PostProcessSettings.AddBlendable(Drawn.Get(), bShow ? 1.0f : 0.0f);
	}
}
