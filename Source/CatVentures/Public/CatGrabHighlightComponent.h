// CatGrabHighlightComponent.h — shows the player which object the cat would grab (2026-12-21).
//
// The look is Art Direction Bible 04's, approved by Sean 2026-12-21: a narrow, warm line on the target's upper
// edges, before the button is pressed; one object only; no outline, no pulse. Docs/catbase.md owns it.
//
// It never decides anything of its own. The target is ACatBase::FindBodyGrab's — the function the server grabs
// with — run each frame on the owning player's machine, and the grab request names the object that is lit
// (ACatBase::TriggerGrab), so what is lit is what the server is asked for.
//
// How it draws: the target alone writes custom depth, and a post-process material on the cat's own camera
// (PP_GrabHighlight, made by Tools/Pound/unreal/pound_highlight.py) finds its upper edges from that. With no
// target the pass is not run. Local to each player: nothing is replicated, and other cats never see it.
//
// Console: cat.Grab.Highlight 0/1.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CatGrabHighlightComponent.generated.h"

class ACatBase;
class UMaterialInstanceDynamic;
class UMaterialInterface;
class UPrimitiveComponent;

UCLASS(ClassGroup = (CatVentures))
class CATVENTURES_API UCatGrabHighlightComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCatGrabHighlightComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** The post-process material that draws the line. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grab Highlight")
	TObjectPtr<UMaterialInterface> HighlightMaterial;

	/** Seconds the line takes to come up on a target, and to go when nothing is in reach. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grab Highlight", meta = (ClampMin = "0.01"))
	float FadeTime = 0.12f;

	/** Seconds the old target takes to go when another one takes its place: quicker, so the line is never far
	 *  behind the cat. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grab Highlight", meta = (ClampMin = "0.01"))
	float SwitchFadeTime = 0.06f;

	/** A new target must be the better one for this long before the line leaves an object that could still be
	 *  taken. It stops the line hopping between two boxes at equal distance; the grab asks for the lit one. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Grab Highlight", meta = (ClampMin = "0.0", ClampMax = "0.3"))
	float SettleTime = 0.08f;

	/** The object a grab pressed now should ask for: the lit one, or the one about to be. Null = nothing in reach. */
	UFUNCTION(BlueprintPure, Category = "Grab Highlight")
	UPrimitiveComponent* GetTarget() const { return Target.Get(); }

	/** What carries the line on this screen, and how strongly (0..1). For the tests. */
	UFUNCTION(BlueprintPure, Category = "Grab Highlight")
	UPrimitiveComponent* GetLit() const { return Lit.Get(); }

	UFUNCTION(BlueprintPure, Category = "Grab Highlight")
	float GetAmount() const { return Amount; }

	/** Work the target out now (the grab press does, so that it never asks for a frame-old answer). */
	void UpdateTarget(float DeltaTime);

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	void SetLit(UPrimitiveComponent* Comp);
	void Show(ACatBase* Cat);

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> Drawn;

	TWeakObjectPtr<UPrimitiveComponent> Target;    // what a grab would ask for
	TWeakObjectPtr<UPrimitiveComponent> Rival;     // a better one, not yet for SettleTime
	TWeakObjectPtr<UPrimitiveComponent> Lit;       // what carries the line (fading out while Target is another)
	float RivalTime = 0.0f;
	float Amount    = 0.0f;
	bool  bInView   = false;
};
