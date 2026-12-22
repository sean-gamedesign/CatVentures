// CatSoundHook.h — one place every sound of the pound's machinery goes through (2026-12-21).
//
// The sounds do not exist yet: each owner has empty slots, and calls these at the moment the sound belongs to. With no
// sound assigned nothing plays, but the moment is still logged (Verbose), and cat.Sound.ShowHooks 1 writes the name
// in the world where it would be heard — so the timing can be judged before there is any audio. The list of what
// each one should sound like is in Docs/pound-environment.md §13.

#pragma once

#include "CoreMinimal.h"

class AActor;
class UAudioComponent;
class USceneComponent;
class USoundBase;

namespace CatSound
{
	/** A one-shot at a place. */
	CATVENTURES_API void Play(const AActor* Owner, USoundBase* Sound, const FVector& Where, const TCHAR* Name, float Volume = 1.0f);

	/** A loop that starts or stops now. Call it on the change only. Slot is the owner's (a UPROPERTY). */
	CATVENTURES_API void Loop(AActor* Owner, USceneComponent* On, USoundBase* Sound, TObjectPtr<UAudioComponent>& Slot, bool bRun, const TCHAR* Name, float FadeSeconds = 0.3f);
}
