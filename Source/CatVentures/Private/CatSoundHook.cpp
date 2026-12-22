// CatSoundHook.cpp — see the header.

#include "CatSoundHook.h"
#include "CatVenturesLog.h"
#include "Components/AudioComponent.h"
#include "Components/SceneComponent.h"
#include "DrawDebugHelpers.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "HAL/IConsoleManager.h"
#include "Kismet/GameplayStatics.h"

static TAutoConsoleVariable<int32> CVarCatShowHooks(TEXT("cat.Sound.ShowHooks"), 0,
	TEXT("1: write the name of every machinery sound in the world at the moment and place it belongs to, whether or not it has a sound yet."), ECVF_Default);

namespace
{
	void Say(const AActor* Owner, const FVector& Where, const TCHAR* Name, const TCHAR* What)
	{
		UE_LOG(LogCatVentures, Verbose, TEXT("[Sound] %s %s (%s)"), Name, What, *Owner->GetName());
#if ENABLE_DRAW_DEBUG
		if (CVarCatShowHooks.GetValueOnGameThread() != 0)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Sound] %s %s (%s)"), Name, What, *Owner->GetName());
			DrawDebugString(Owner->GetWorld(), Where, FString::Printf(TEXT("%s %s"), Name, What), nullptr, FColor::Yellow, 1.6f, true);
		}
#endif
	}
}

void CatSound::Play(const AActor* Owner, USoundBase* Sound, const FVector& Where, const TCHAR* Name, float Volume)
{
	if (!Owner || Owner->GetNetMode() == NM_DedicatedServer) return;
	Say(Owner, Where, Name, TEXT("plays"));
	if (Sound) UGameplayStatics::PlaySoundAtLocation(Owner, Sound, Where, FMath::Clamp(Volume, 0.05f, 2.0f));
}

void CatSound::Loop(AActor* Owner, USceneComponent* On, USoundBase* Sound, TObjectPtr<UAudioComponent>& Slot, bool bRun, const TCHAR* Name, float FadeSeconds)
{
	if (!Owner || !On || Owner->GetNetMode() == NM_DedicatedServer) return;
	Say(Owner, On->GetComponentLocation(), Name, bRun ? TEXT("starts") : TEXT("stops"));
	if (!Sound) return;
	if (bRun)
	{
		if (!Slot)
		{
			Slot = UGameplayStatics::SpawnSoundAttached(Sound, On, NAME_None, FVector::ZeroVector, EAttachLocation::KeepRelativeOffset, false, 1.0f, 1.0f, 0.0f, nullptr, nullptr, false);
			if (Slot) Slot->FadeIn(FadeSeconds);
		}
		else
		{
			Slot->FadeIn(FadeSeconds);
		}
	}
	else if (Slot)
	{
		Slot->FadeOut(FadeSeconds, 0.0f);
	}
}
