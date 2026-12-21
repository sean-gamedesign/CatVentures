// CatGameInstance.cpp

#include "CatGameInstance.h"
#include "CatVenturesLog.h"
#include "OnlineSubsystem.h"
#include "OnlineSubsystemNames.h"        // STEAM_SUBSYSTEM
#include "OnlineSessionSettings.h"
#include "Online/OnlineSessionNames.h"   // SEARCH_LOBBIES
#include "Engine/NetDriver.h"
#include "Engine/World.h"                // FWorldDelegates::OnNetDriverCreated
#include "GameFramework/PlayerController.h"
#include "Kismet/KismetSystemLibrary.h"  // QuitGame
#include "Kismet/GameplayStatics.h"      // OpenLevel
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Engine/Engine.h"                     // OnNetworkFailure / OnTravelFailure
#include "Interfaces/OnlineFriendsInterface.h"
#include "Interfaces/OnlinePresenceInterface.h"   // FOnlineUserPresence
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "CatGameInstance"

// ── Session name shared across all methods ────────────────────────────────
static const FName SESSION_NAME = FName("CatVenturesSession");

// ── The adventure (2026-12-19) ────────────────────────────────────────────
static const FName ADVENTURE_LEVEL = FName("Pound_Facility");
// The adventure's own menu map (also GameDefaultMap, so the engine's "back to the menu" after a
// lost connection lands there). Map_Title stays the Chaos front end, untouched.
static const FName ADVENTURE_MENU_LEVEL = FName("Map_PoundMenu");
// Written into an adventure's lobby so Join a Friend can tell it from anything else a friend
// might be hosting (an older build's Chaos match, say).
static const FString ADVENTURE_MODE = TEXT("PoundAdventure");
static constexpr float SESSION_STEP_TIMEOUT = 25.0f;   // s — Steam not answering a host / join
static constexpr float FRIEND_SEARCH_TIMEOUT = 15.0f;  // s

// ── Menu map, travelled to by LeaveToMainMenu ─────────────────────────────
static const FName MAIN_MENU_LEVEL = FName("Map_Title");

// ── Diagnostic helper: stringify the deferred-destroy action ──────────────
static FString PendingActionToString(ECatPendingSessionAction Action)
{
	switch (Action)
	{
	case ECatPendingSessionAction::None:        return TEXT("None");
	case ECatPendingSessionAction::Host:        return TEXT("Host");
	case ECatPendingSessionAction::Join:        return TEXT("Join");
	case ECatPendingSessionAction::LeaveToMenu: return TEXT("LeaveToMenu");
	case ECatPendingSessionAction::Quit:        return TEXT("Quit");
	case ECatPendingSessionAction::Solo:        return TEXT("Solo");
	case ECatPendingSessionAction::Cleanup:     return TEXT("Cleanup");
	default:                                    return TEXT("Unknown");
	}
}

// ── Diagnostic helper: stringify EOnJoinSessionCompleteResult ─────────────
static FString JoinResultToString(EOnJoinSessionCompleteResult::Type Result)
{
	switch (Result)
	{
	case EOnJoinSessionCompleteResult::Success:                       return TEXT("Success");
	case EOnJoinSessionCompleteResult::SessionIsFull:                 return TEXT("SessionIsFull");
	case EOnJoinSessionCompleteResult::SessionDoesNotExist:           return TEXT("SessionDoesNotExist");
	case EOnJoinSessionCompleteResult::CouldNotRetrieveAddress:       return TEXT("CouldNotRetrieveAddress");
	case EOnJoinSessionCompleteResult::AlreadyInSession:              return TEXT("AlreadyInSession");
	case EOnJoinSessionCompleteResult::UnknownError:                  return TEXT("UnknownError");
	default:                                                          return FString::Printf(TEXT("UnknownEnum(%d)"), static_cast<int32>(Result));
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Init ─────────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::Init()
{
	Super::Init();

	// Bind BEFORE the OSS checks below — those early-return, and the driver identity
	// matters most in exactly the cases where the OSS is missing (-nosteam, Steam
	// client down), since that is when the silent IpNetDriver fallback kicks in.
	NetDriverCreatedDelegateHandle = FWorldDelegates::OnNetDriverCreated.AddUObject(
		this, &UCatGameInstance::HandleNetDriverCreated);

	// A host that leaves, a dropped connection, a refused or failed join: the engine sends the
	// player back to the menu map on its own, but said nothing and left our session registered
	// (RV-06). These say why, on the menu, and clean the session up. Bound before the OSS checks
	// so -nosteam (direct-IP) games get the same messages.
	if (GEngine)
	{
		NetworkFailureDelegateHandle = GEngine->OnNetworkFailure().AddUObject(this, &UCatGameInstance::HandleNetworkFailure);
		TravelFailureDelegateHandle  = GEngine->OnTravelFailure().AddUObject(this, &UCatGameInstance::HandleTravelFailure);
	}

	// Packaged builds have no CDO to tick — `-ForceLAN` is how the LAN A/B path gets
	// enabled on the rig. Never clears the flag, so an editor-set true still wins.
	if (FParse::Param(FCommandLine::Get(), TEXT("ForceLAN")))
	{
		bForceLANMatch = true;
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] -ForceLAN on the command line: bForceLANMatch enabled."));
	}

	IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
	if (!OSS)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("UCatGameInstance::Init — No OnlineSubsystem found. "
			"Session features disabled. Is Steam running?"));
		return;
	}

	SessionInterface = OSS->GetSessionInterface();
	if (!SessionInterface.IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("UCatGameInstance::Init — SessionInterface is invalid."));
		return;
	}

	// Pre-bind native delegates — registered/unregistered around each async call.
	CreateSessionCompleteDelegate = FOnCreateSessionCompleteDelegate::CreateUObject(
		this, &UCatGameInstance::HandleCreateSessionComplete);
	DestroySessionCompleteDelegate = FOnDestroySessionCompleteDelegate::CreateUObject(
		this, &UCatGameInstance::HandleDestroySessionComplete);
	FindSessionsCompleteDelegate = FOnFindSessionsCompleteDelegate::CreateUObject(
		this, &UCatGameInstance::HandleFindSessionsComplete);
	JoinSessionCompleteDelegate = FOnJoinSessionCompleteDelegate::CreateUObject(
		this, &UCatGameInstance::HandleJoinSessionComplete);

	// Persistent delegate — fired by OSS Steam when the user clicks "Join Game" in the overlay.
	// Registered once; never removed (matches UE5 convention for this callback).
	SessionUserInviteAcceptedDelegate = FOnSessionUserInviteAcceptedDelegate::CreateUObject(
		this, &UCatGameInstance::HandleSessionUserInviteAccepted);
	SessionInterface->AddOnSessionUserInviteAcceptedDelegate_Handle(SessionUserInviteAcceptedDelegate);

	UE_LOG(LogCatVentures, Log, TEXT("UCatGameInstance::Init — OSS: %s. SessionInterface ready."),
		*OSS->GetSubsystemName().ToString());
}

void UCatGameInstance::Shutdown()
{
	FWorldDelegates::OnNetDriverCreated.Remove(NetDriverCreatedDelegateHandle);
	NetDriverCreatedDelegateHandle.Reset();

	if (GEngine)
	{
		GEngine->OnNetworkFailure().Remove(NetworkFailureDelegateHandle);
		GEngine->OnTravelFailure().Remove(TravelFailureDelegateHandle);
	}
	if (SessionInterface.IsValid() && FindFriendSessionCompleteDelegateHandle.IsValid())
	{
		SessionInterface->ClearOnFindFriendSessionCompleteDelegate_Handle(0, FindFriendSessionCompleteDelegateHandle);
	}

	Super::Shutdown();
}

// ══════════════════════════════════════════════════════════════════════════
// ── Diagnostics ──────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::HandleNetDriverCreated(UWorld* World, UNetDriver* NetDriver)
{
	if (!NetDriver)
	{
		return;
	}

	// Def=GameNetDriver Class=SteamSocketsNetDriver is the healthy Steam-transport
	// line. Class=IpNetDriver on a Steam build means the configured driver failed to
	// load or reported IsAvailable()==false and the engine quietly fell back — the
	// exact state that made every lobby join fail in ~3 ms with no explanation.
	UE_LOG(LogCatVentures, Log, TEXT("[Net] NetDriver created  Def=%s  Class=%s  Obj=%s"),
		*NetDriver->GetNetDriverDefinition().ToString(),
		*NetDriver->GetClass()->GetName(),
		*NetDriver->GetName());
}

void UCatGameInstance::WarnIfNotSteam(const TCHAR* Context, bool bIsLAN) const
{
	if (bIsLAN)
	{
		return;   // LAN never needed Steam.
	}

	IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
	const FName ActiveName = OSS ? OSS->GetSubsystemName() : FName(TEXT("<none>"));

	if (ActiveName != STEAM_SUBSYSTEM)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] %s requested a non-LAN session but the active OSS is '%s', not STEAM. ")
			TEXT("Steam init failed (client not running, or -nosteam) and we fell through to the NULL subsystem — ")
			TEXT("discovery across machines will not work."), Context, *ActiveName.ToString());
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Host ─────────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::HostSession(int32 MaxPlayers, bool bIsLAN)
{
	if (bForceLANMatch && !bIsLAN)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] DEBUG: bForceLANMatch is TRUE. Overriding Host request to LAN."));
		bIsLAN = true;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Session] HostSession start  MaxPlayers=%d  LAN=%d"), MaxPlayers, bIsLAN ? 1 : 0);
	WarnIfNotSteam(TEXT("HostSession"), bIsLAN);

	if (!SessionInterface.IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] HostSession — SessionInterface invalid."));
		FinishHost(false);
		return;
	}

	// DestroySession is ASYNC: creating a new session under the same name before
	// the destroy completes fails with "session already exists" (the re-host-after-
	// match bug). Defer the create into HandleDestroySessionComplete.
	if (SessionInterface->GetNamedSession(SESSION_NAME))
	{
		PendingHostMaxPlayers = MaxPlayers;
		bPendingHostIsLAN     = bIsLAN;
		PendingSessionAction  = ECatPendingSessionAction::Host;

		DestroySessionCompleteDelegateHandle =
			SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);

		UE_LOG(LogCatVentures, Log, TEXT("[Session] HostSession — existing session found, destroying first."));
		if (!SessionInterface->DestroySession(SESSION_NAME))
		{
			SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
			PendingSessionAction = ECatPendingSessionAction::None;
			UE_LOG(LogCatVentures, Warning, TEXT("[Session] HostSession — DestroySession call failed immediately."));
			FinishHost(false);
		}
		return;
	}

	CreateSessionInternal(MaxPlayers, bIsLAN);
}

void UCatGameInstance::HandleDestroySessionComplete(FName SessionName, bool bWasSuccessful)
{
	SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);

	// Consume the action BEFORE dispatching. Every branch below can re-enter the
	// session system (a join issues JoinSession, a host issues CreateSession), and
	// a stale action left set here would misroute the NEXT destroy that completes.
	const ECatPendingSessionAction Action = PendingSessionAction;
	PendingSessionAction = ECatPendingSessionAction::None;

	UE_LOG(LogCatVentures, Log, TEXT("[Session] HandleDestroySessionComplete  Session=%s  Success=%d  Action=%s"),
		*SessionName.ToString(), bWasSuccessful ? 1 : 0, *PendingActionToString(Action));

	switch (Action)
	{
	case ECatPendingSessionAction::Quit:
		// Deliberately ignores bWasSuccessful: the player asked to leave, so a failed
		// teardown must not strand them in the menu. Worst case is a stale lobby that
		// Steam times out on its own.
		if (!bWasSuccessful)
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Session] Session teardown failed on quit — quitting anyway; the lobby may linger until Steam expires it."));
		}
		ExecuteQuit();
		return;

	case ECatPendingSessionAction::LeaveToMenu:
		// Same reasoning as Quit — travel regardless. A player stuck on a scoreboard
		// is a worse outcome than a lobby Steam will expire on its own.
		if (!bWasSuccessful)
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Session] Session teardown failed on leave — travelling to the menu anyway; the next Host/Join will retry the destroy."));
		}
		TravelToMainMenu();
		return;

	case ECatPendingSessionAction::Join:
		// Unlike Quit/Leave this one MUST honour the result: joining with the old
		// session still registered is exactly the failure this destroy exists to
		// prevent, so proceeding anyway would just reproduce it.
		if (!bWasSuccessful)
		{
			UE_LOG(LogCatVentures, Warning, TEXT("[Session] Session teardown failed before join — aborting; JoinSession would fail with UnknownError."));
			FinishJoin(false, FString());
			return;
		}
		JoinSessionInternal(PendingJoinResult);
		return;

	case ECatPendingSessionAction::Host:
		if (!bWasSuccessful)
		{
			FinishHost(false);
			return;
		}
		CreateSessionInternal(PendingHostMaxPlayers, bPendingHostIsLAN);
		return;

	case ECatPendingSessionAction::Solo:
		// Like Leave: the player asked for an offline game, so go regardless. An offline game
		// with a stale lobby behind it is still an offline game; the next host retries the destroy.
		TravelToAdventure(false);
		return;

	case ECatPendingSessionAction::Cleanup:
		return;

	default:
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] HandleDestroySessionComplete fired with no pending action — ignoring."));
		return;
	}
}

void UCatGameInstance::CreateSessionInternal(int32 MaxPlayers, bool bIsLAN)
{
	FOnlineSessionSettings Settings;
	Settings.NumPublicConnections  = MaxPlayers;
	Settings.bIsLANMatch           = bIsLAN;
	Settings.bUsesPresence         = true;   // Required for Steam lobby P2P discovery
	Settings.bShouldAdvertise      = true;
	Settings.bUseLobbiesIfAvailable = true;  // Steam lobbies, not dedicated game servers
	Settings.bAllowJoinInProgress  = true;
	Settings.bAllowInvites          = true;
	Settings.bAllowJoinViaPresence  = true;   // enables overlay "Join Game" button
	// FRIENDS-ONLY (2026-12-19). OSS Steam's BuildLobbyType makes a k_ELobbyTypeFriendsOnly lobby
	// from this flag: it never appears in a public lobby search; friends find it through their
	// friends list (FindFriendAdventures, Steam's "Join Game") or an invite. Until this date every
	// session was a PUBLIC lobby anyone running a build of the app could find. There is no public
	// path left at all — public matchmaking is a later, opt-in feature.
	Settings.bAllowJoinViaPresenceFriendsOnly = !bIsLAN;
	if (bTravelAfterHost)
	{
		Settings.Set(SETTING_GAMEMODE, ADVENTURE_MODE, EOnlineDataAdvertisementType::ViaOnlineService);
	}

	const ULocalPlayer* LocalPlayer = GetFirstGamePlayer();
	if (!LocalPlayer || !LocalPlayer->GetPreferredUniqueNetId().IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] CreateSessionInternal — no local player / net id."));
		FinishHost(false);
		return;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Session] CreateSession  MaxPlayers=%d  LAN=%d  FriendsOnly=%d  Mode=%s"),
		MaxPlayers, bIsLAN ? 1 : 0, Settings.bAllowJoinViaPresenceFriendsOnly ? 1 : 0, bTravelAfterHost ? *ADVENTURE_MODE : TEXT("-"));

	CreateSessionCompleteDelegateHandle =
		SessionInterface->AddOnCreateSessionCompleteDelegate_Handle(CreateSessionCompleteDelegate);

	if (!SessionInterface->CreateSession(*LocalPlayer->GetPreferredUniqueNetId(), SESSION_NAME, Settings))
	{
		SessionInterface->ClearOnCreateSessionCompleteDelegate_Handle(CreateSessionCompleteDelegateHandle);
		UE_LOG(LogCatVentures, Warning, TEXT("HostSession — CreateSession call failed immediately."));
		FinishHost(false);
	}
}

void UCatGameInstance::HandleCreateSessionComplete(FName SessionName, bool bWasSuccessful)
{
	SessionInterface->ClearOnCreateSessionCompleteDelegate_Handle(CreateSessionCompleteDelegateHandle);

	UE_LOG(LogCatVentures, Log, TEXT("[Session] HandleCreateSessionComplete  Session=%s  Success=%d"),
		*SessionName.ToString(), bWasSuccessful ? 1 : 0);

	FinishHost(bWasSuccessful);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Find ─────────────────────────────════════════════════════════════════
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::FindSessions(int32 MaxResults, bool bIsLAN)
{
	if (bForceLANMatch && !bIsLAN)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] DEBUG: bForceLANMatch is TRUE. Overriding Find request to LAN."));
		bIsLAN = true;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Session] FindSessions start  MaxResults=%d  LAN=%d"), MaxResults, bIsLAN ? 1 : 0);
	WarnIfNotSteam(TEXT("FindSessions"), bIsLAN);

	if (!SessionInterface.IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] FindSessions — SessionInterface invalid."));
		if (bLanAdventureSearch) { bLanAdventureSearch = false; FinishFriendSearch(); return; }
		OnFindSessionsComplete.Broadcast(false);
		return;
	}

	SessionSearch = MakeShared<FOnlineSessionSearch>();
	SessionSearch->MaxSearchResults = MaxResults;
	SessionSearch->bIsLanQuery      = bIsLAN;
	// SEARCH_LOBBIES ("LOBBYSEARCH") is the key OSS Steam checks in UE 5.7 to route
	// FindSessions to RequestLobbyList (the lobby path our sessions live on).
	// The old SEARCH_PRESENCE key was removed from the engine — without SEARCH_LOBBIES
	// the search silently falls through to the internet *server* query and finds nothing.
	SessionSearch->QuerySettings.Set(SEARCH_LOBBIES, true, EOnlineComparisonOp::Equals);

	const ULocalPlayer* LocalPlayer = GetFirstGamePlayer();
	if (!LocalPlayer || !LocalPlayer->GetPreferredUniqueNetId().IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] FindSessions — no local player / net id."));
		if (bLanAdventureSearch) { bLanAdventureSearch = false; FinishFriendSearch(); return; }
		OnFindSessionsComplete.Broadcast(false);
		return;
	}

	FindSessionsCompleteDelegateHandle =
		SessionInterface->AddOnFindSessionsCompleteDelegate_Handle(FindSessionsCompleteDelegate);

	if (!SessionInterface->FindSessions(*LocalPlayer->GetPreferredUniqueNetId(), SessionSearch.ToSharedRef()))
	{
		SessionInterface->ClearOnFindSessionsCompleteDelegate_Handle(FindSessionsCompleteDelegateHandle);
		UE_LOG(LogCatVentures, Warning, TEXT("FindSessions — FindSessions call failed immediately."));
		if (bLanAdventureSearch) { bLanAdventureSearch = false; FinishFriendSearch(); return; }
		OnFindSessionsComplete.Broadcast(false);
	}
}

void UCatGameInstance::HandleFindSessionsComplete(bool bWasSuccessful)
{
	SessionInterface->ClearOnFindSessionsCompleteDelegate_Handle(FindSessionsCompleteDelegateHandle);

	const int32 NumResults = SessionSearch.IsValid() ? SessionSearch->SearchResults.Num() : 0;
	UE_LOG(LogCatVentures, Log, TEXT("[Session] HandleFindSessionsComplete  Success=%d  Results=%d"),
		bWasSuccessful ? 1 : 0, NumResults);

	// -ForceLAN debug path of Join a Friend: the LAN results are the "friends".
	if (bLanAdventureSearch)
	{
		bLanAdventureSearch = false;
		if (SessionSearch.IsValid())
		{
			for (const FOnlineSessionSearchResult& R : SessionSearch->SearchResults)
			{
				FCatFriendAdventure A;
				A.HostName  = R.Session.OwningUserName;
				A.OpenSlots = R.Session.NumOpenPublicConnections;
				A.MaxSlots  = R.Session.SessionSettings.NumPublicConnections;
				A.Result    = R;
				FriendAdventures.Add(A);
			}
		}
		FinishFriendSearch();
		return;
	}

	// Treat "succeeded but found 0 sessions" as a failed search so Blueprint
	// can show a "no sessions found" message without extra null checks.
	const bool bFoundAny = bWasSuccessful && NumResults > 0;
	OnFindSessionsComplete.Broadcast(bFoundAny);
}

TArray<FBlueprintSessionResult> UCatGameInstance::GetFoundSessions() const
{
	TArray<FBlueprintSessionResult> Results;
	if (!SessionSearch.IsValid()) return Results;

	for (const FOnlineSessionSearchResult& SearchResult : SessionSearch->SearchResults)
	{
		FBlueprintSessionResult BPResult;
		BPResult.OnlineResult = SearchResult;
		Results.Add(BPResult);
	}
	return Results;
}

// ══════════════════════════════════════════════════════════════════════════
// ── Join ─────────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::JoinFoundSession(const FBlueprintSessionResult& SessionResult)
{
	const FString OwningName = SessionResult.OnlineResult.Session.OwningUserName;
	UE_LOG(LogCatVentures, Log, TEXT("[Session] JoinFoundSession start  OwningUser=%s  Ping=%dms"),
		*OwningName, SessionResult.OnlineResult.PingInMs);

	if (!SessionInterface.IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] JoinFoundSession — SessionInterface invalid."));
		FinishJoin(false, FString());
		return;
	}

	const ULocalPlayer* LocalPlayer = GetFirstGamePlayer();
	if (!LocalPlayer || !LocalPlayer->GetPreferredUniqueNetId().IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] JoinFoundSession — no local player / net id."));
		FinishJoin(false, FString());
		return;
	}

	// Exactly the async trap HostSession has guarded since the re-host-after-match
	// bug: JoinSession under a name that still holds a live session fails
	// SYNCHRONOUSLY with UnknownError. Hosting handled it, joining did not — so a
	// player who had hosted (or joined) once could never join again without
	// restarting the game, because nothing on the way back to the menu tore the
	// session down. Defer the join into HandleDestroySessionComplete.
	if (SessionInterface->GetNamedSession(SESSION_NAME))
	{
		PendingJoinResult    = SessionResult.OnlineResult;
		PendingSessionAction = ECatPendingSessionAction::Join;

		DestroySessionCompleteDelegateHandle =
			SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);

		UE_LOG(LogCatVentures, Log, TEXT("[Session] JoinFoundSession — existing session found, destroying first."));
		if (!SessionInterface->DestroySession(SESSION_NAME))
		{
			SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
			PendingSessionAction = ECatPendingSessionAction::None;
			UE_LOG(LogCatVentures, Warning, TEXT("[Session] JoinFoundSession — DestroySession call failed immediately."));
			FinishJoin(false, FString());
		}
		return;
	}

	JoinSessionInternal(SessionResult.OnlineResult);
}

void UCatGameInstance::JoinSessionInternal(const FOnlineSessionSearchResult& SearchResult)
{
	const ULocalPlayer* LocalPlayer = GetFirstGamePlayer();
	if (!LocalPlayer || !LocalPlayer->GetPreferredUniqueNetId().IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] JoinSessionInternal — no local player / net id."));
		FinishJoin(false, FString());
		return;
	}

	JoinSessionCompleteDelegateHandle =
		SessionInterface->AddOnJoinSessionCompleteDelegate_Handle(JoinSessionCompleteDelegate);

	if (!SessionInterface->JoinSession(*LocalPlayer->GetPreferredUniqueNetId(), SESSION_NAME, SearchResult))
	{
		SessionInterface->ClearOnJoinSessionCompleteDelegate_Handle(JoinSessionCompleteDelegateHandle);
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] JoinSessionInternal — JoinSession call failed immediately."));
		FinishJoin(false, FString());
	}
}

void UCatGameInstance::HandleJoinSessionComplete(FName SessionName, EOnJoinSessionCompleteResult::Type Result)
{
	SessionInterface->ClearOnJoinSessionCompleteDelegate_Handle(JoinSessionCompleteDelegateHandle);

	UE_LOG(LogCatVentures, Log, TEXT("[Session] HandleJoinSessionComplete entry  Session=%s  Result=%s"),
		*SessionName.ToString(), *JoinResultToString(Result));

	if (Result != EOnJoinSessionCompleteResult::Success)
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] Join FAILED at OSS layer  Result=%s"),
			*JoinResultToString(Result));
		FinishJoin(false, FString());
		return;
	}

	// Resolve the Steam P2P connect string — passed to ClientTravel below.
	FString ConnectString;
	if (!SessionInterface->GetResolvedConnectString(SessionName, ConnectString))
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] GetResolvedConnectString FAILED  Session=%s"),
			*SessionName.ToString());
		FinishJoin(false, FString());
		return;
	}

	UE_LOG(LogCatVentures, Log, TEXT("[Session] ResolvedConnectString=%s"), *ConnectString);

	// Track whether ClientTravel actually fired. Broadcasting "true" without a real
	// travel is the bug that produced the ghost "JOIN TRUE" symptom — the BP printed
	// success even though nothing happened on the wire.
	APlayerController* PC = GetFirstLocalPlayerController();
	const bool bDidTravel = (PC != nullptr);

	if (bDidTravel)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Session] About to ClientTravel  PC=%s  URL=%s"),
			*PC->GetName(), *ConnectString);
		PC->ClientTravel(ConnectString, ETravelType::TRAVEL_Absolute);
		UE_LOG(LogCatVentures, Log, TEXT("[Session] ClientTravel issued — engine now in PendingNetGame state"));
	}
	else
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] No local PlayerController; ClientTravel SKIPPED. ")
			TEXT("Reporting failure to BP so the UI does not falsely show success."));
	}

	FinishJoin(bDidTravel, ConnectString);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Leave ────────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::LeaveToMainMenu()
{
	SetMenuStatus(FText::GetEmpty(), false);   // a chosen leave needs no explanation on the menu
	bTravelAfterHost = false;
	bJoinFromMenu = false;
	bLeavingByChoice = true;

	if (SessionInterface.IsValid() && SessionInterface->GetNamedSession(SESSION_NAME))
	{
		PendingSessionAction = ECatPendingSessionAction::LeaveToMenu;

		DestroySessionCompleteDelegateHandle =
			SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);

		UE_LOG(LogCatVentures, Log, TEXT("[Session] LeaveToMainMenu — live session found, destroying before travel."));
		if (SessionInterface->DestroySession(SESSION_NAME))
		{
			return;   // TravelToMainMenu runs from HandleDestroySessionComplete.
		}

		SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
		PendingSessionAction = ECatPendingSessionAction::None;
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] LeaveToMainMenu — DestroySession call failed immediately; travelling anyway."));
	}

	TravelToMainMenu();
}

void UCatGameInstance::TravelToMainMenu()
{
	// Absolute travel with NO options. The `?listen` the host's old ServerTravel
	// carried is what made the menu return fail: the new net driver tried to bind
	// P2P vport 7777 while the outgoing driver still held it, so the listen failed
	// and the machine fell through to Map_Title?closed. A menu is never a server.
	// Leaving the adventure returns to the adventure's menu; leaving anything else (the Chaos
	// match's scoreboard) returns to Map_Title as before.
	const UWorld* World = GetWorld();
	const bool bFromAdventure = World && World->GetMapName().EndsWith(ADVENTURE_LEVEL.ToString());
	const FName Menu = bFromAdventure ? ADVENTURE_MENU_LEVEL : MAIN_MENU_LEVEL;
	UE_LOG(LogCatVentures, Log, TEXT("[Session] Travelling to the main menu (%s)."), *Menu.ToString());
	UGameplayStatics::OpenLevel(this, Menu, /*bAbsolute=*/true);
}

// ══════════════════════════════════════════════════════════════════════════
// ── Quit ─────────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::QuitToDesktop()
{
	// Teardown lives here because SESSION_NAME lives here. The engine's Destroy
	// Session Blueprint proxy operates on NAME_GameSession, so wiring the menu
	// button to it would report success while destroying nothing.
	if (SessionInterface.IsValid() && SessionInterface->GetNamedSession(SESSION_NAME))
	{
		PendingSessionAction = ECatPendingSessionAction::Quit;

		DestroySessionCompleteDelegateHandle =
			SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);

		UE_LOG(LogCatVentures, Log, TEXT("[Session] QuitToDesktop — live session found, destroying before quit."));
		if (SessionInterface->DestroySession(SESSION_NAME))
		{
			return;   // ExecuteQuit runs from HandleDestroySessionComplete.
		}

		SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
		PendingSessionAction = ECatPendingSessionAction::None;
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] QuitToDesktop — DestroySession call failed immediately; quitting anyway."));
	}

	ExecuteQuit();
}

void UCatGameInstance::ExecuteQuit()
{
	UE_LOG(LogCatVentures, Log, TEXT("[Session] Quitting to desktop."));
	UKismetSystemLibrary::QuitGame(this, GetFirstLocalPlayerController(GetWorld()), EQuitPreference::Quit, false);
}

void UCatGameInstance::HandleSessionUserInviteAccepted(
	const bool bWasSuccessful,
	const int32 ControllerId,
	FUniqueNetIdPtr UserId,
	const FOnlineSessionSearchResult& InviteResult)
{
	UE_LOG(LogCatVentures, Log, TEXT("[Session] OVERLAY invite accepted  Success=%d  ControllerId=%d"),
		bWasSuccessful ? 1 : 0, ControllerId);
	if (!bWasSuccessful) return;

	// Steam's "Join Game" on a friend and an accepted invite both land here. Treat it like a
	// Join a Friend click, so a failure is explained on the menu.
	bJoinFromMenu   = true;
	JoiningHostName = InviteResult.Session.OwningUserName;
	SetMenuStatus(FText::Format(LOCTEXT("JoiningInvite", "Joining {0}'s adventure…"), FText::FromString(JoiningHostName)), true);
	GetTimerManager().SetTimer(SessionStepTimeout, this, &UCatGameInstance::HandleSessionStepTimeout, SESSION_STEP_TIMEOUT, false);

	FBlueprintSessionResult BPResult;
	BPResult.OnlineResult = InviteResult;
	UE_LOG(LogCatVentures, Log, TEXT("[Session] OVERLAY invite -> JoinFoundSession"));
	JoinFoundSession(BPResult);
}

// ══════════════════════════════════════════════════════════════════════════
// ── The adventure (the Pound over Steam, 2026-12-19) ─────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatGameInstance::SetMenuStatus(const FText& Status, bool bBusy)
{
	if (bBusy)
	{
		bLeavingByChoice = false;   // a new host / join / search has begun
	}
	MenuStatus = Status;
	bMenuBusy  = bBusy;
	if (!bBusy)
	{
		GetTimerManager().ClearTimer(SessionStepTimeout);
	}
	OnMenuChanged.Broadcast();
}

bool UCatGameInstance::IsOnlineReady(FText& OutWhy) const
{
	if (!SessionInterface.IsValid())
	{
		OutWhy = LOCTEXT("NoOnline", "Playing with friends needs Steam. Start Steam, then restart CatVentures.");
		return false;
	}
	if (bForceLANMatch)
	{
		return true;   // debug: -ForceLAN hosts / finds on the local network instead
	}
	IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
	if (!OSS || OSS->GetSubsystemName() != STEAM_SUBSYSTEM)
	{
		// Never quietly host something else instead (a NULL-subsystem session would be LAN-only
		// and invisible to friends anyway).
		OutWhy = LOCTEXT("NoSteam", "Playing with friends needs Steam. Start Steam, then restart CatVentures.");
		return false;
	}
	return true;
}

void UCatGameInstance::TravelToAdventure(bool bWithFriends)
{
	SetMenuStatus(FText::GetEmpty(), false);
	bTravelAfterHost = false;
	bLeavingByChoice = false;
	const FString Options = bWithFriends ? FString::Printf(TEXT("listen?MaxPlayers=%d"), MaxAdventurePlayers) : FString();
	UE_LOG(LogCatVentures, Log, TEXT("[Session] Opening the adventure %s (%s)"),
		*ADVENTURE_LEVEL.ToString(), bWithFriends ? *FString::Printf(TEXT("friends can join, up to %d cats"), MaxAdventurePlayers) : TEXT("offline, solo"));
	UGameplayStatics::OpenLevel(this, ADVENTURE_LEVEL, /*bAbsolute=*/true, Options);
}

void UCatGameInstance::PlaySolo()
{
	if (bMenuBusy) return;
	bTravelAfterHost = false;
	bJoinFromMenu = false;

	// Offline means no lobby at all: tear down anything still registered first.
	if (SessionInterface.IsValid() && SessionInterface->GetNamedSession(SESSION_NAME))
	{
		PendingSessionAction = ECatPendingSessionAction::Solo;
		DestroySessionCompleteDelegateHandle =
			SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);
		UE_LOG(LogCatVentures, Log, TEXT("[Session] PlaySolo — live session found, destroying before the offline game."));
		SetMenuStatus(LOCTEXT("Starting", "Starting…"), true);
		if (SessionInterface->DestroySession(SESSION_NAME))
		{
			return;
		}
		SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
		PendingSessionAction = ECatPendingSessionAction::None;
	}
	TravelToAdventure(false);
}

void UCatGameInstance::PlayWithFriends()
{
	if (bMenuBusy) return;
	FText Why;
	if (!IsOnlineReady(Why))
	{
		SetMenuStatus(Why, false);
		return;
	}
	bJoinFromMenu    = false;
	bTravelAfterHost = true;
	SetMenuStatus(LOCTEXT("Hosting", "Opening your adventure to friends…"), true);
	GetTimerManager().SetTimer(SessionStepTimeout, this, &UCatGameInstance::HandleSessionStepTimeout, SESSION_STEP_TIMEOUT, false);
	HostSession(MaxAdventurePlayers, bForceLANMatch);
}

void UCatGameInstance::FinishHost(bool bWasSuccessful)
{
	if (bTravelAfterHost)
	{
		if (bWasSuccessful)
		{
			TravelToAdventure(true);
		}
		else
		{
			bTravelAfterHost = false;
			SetMenuStatus(LOCTEXT("HostFailed", "Couldn't open an adventure for friends. Check that Steam is running and signed in, then try again."), false);
		}
	}
	OnHostSessionResult.Broadcast(bWasSuccessful);
}

void UCatGameInstance::FinishJoin(bool bWasSuccessful, const FString& ConnectString)
{
	if (bJoinFromMenu)
	{
		if (bWasSuccessful)
		{
			// Travelling. Any failure from here on (refused, timed out, the host gone) arrives
			// through HandleNetworkFailure / HandleTravelFailure.
			GetTimerManager().ClearTimer(SessionStepTimeout);
		}
		else
		{
			bJoinFromMenu = false;
			SetMenuStatus(FText::Format(LOCTEXT("JoinFailed", "Couldn't join {0}'s adventure. It may have ended or be full — try Join a Friend again."),
				FText::FromString(JoiningHostName.IsEmpty() ? TEXT("your friend") : JoiningHostName)), false);
		}
	}
	OnJoinSessionResult.Broadcast(bWasSuccessful, ConnectString);
}

void UCatGameInstance::HandleSessionStepTimeout()
{
	UE_LOG(LogCatVentures, Warning, TEXT("[Session] A host / join step got no answer in %.0f s — giving up (travel-after-host=%d, join=%d)."),
		SESSION_STEP_TIMEOUT, bTravelAfterHost ? 1 : 0, bJoinFromMenu ? 1 : 0);
	bTravelAfterHost = false;
	bJoinFromMenu    = false;
	SetMenuStatus(LOCTEXT("StepTimeout", "Steam didn't answer in time. Check your connection and try again."), false);
	DestroySessionAfterFailure();
}

void UCatGameInstance::CleanUpStaleSession()
{
	if (bMenuBusy || PendingSessionAction != ECatPendingSessionAction::None || !SessionInterface.IsValid()) return;
	if (SessionInterface->GetNamedSession(SESSION_NAME))
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Session] The menu found a session still registered — destroying it."));
		DestroySessionAfterFailure();
	}
}

void UCatGameInstance::DestroySessionAfterFailure()
{
	if (!SessionInterface.IsValid() || PendingSessionAction != ECatPendingSessionAction::None) return;
	if (!SessionInterface->GetNamedSession(SESSION_NAME)) return;

	PendingSessionAction = ECatPendingSessionAction::Cleanup;
	DestroySessionCompleteDelegateHandle =
		SessionInterface->AddOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegate);
	if (!SessionInterface->DestroySession(SESSION_NAME))
	{
		SessionInterface->ClearOnDestroySessionCompleteDelegate_Handle(DestroySessionCompleteDelegateHandle);
		PendingSessionAction = ECatPendingSessionAction::None;
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] Stale session teardown failed immediately; the next Host/Join will retry it."));
	}
}

// ── Join a Friend ─────────────────────────────────────────────────────────

void UCatGameInstance::FindFriendAdventures()
{
	if (bMenuBusy || bFriendSearchActive) return;
	FText Why;
	if (!IsOnlineReady(Why))
	{
		SetMenuStatus(Why, false);
		return;
	}

	FriendAdventures.Reset();
	FriendsToSearch.Reset();
	bHasFriendResults   = false;
	bFriendSearchActive = true;
	SetMenuStatus(LOCTEXT("Searching", "Looking for friends' adventures…"), true);
	GetTimerManager().SetTimer(FriendSearchTimeout, this, &UCatGameInstance::FinishFriendSearch, FRIEND_SEARCH_TIMEOUT, false);

	if (bForceLANMatch)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Session] Join a Friend — -ForceLAN: searching the local network instead of the friends list."));
		bLanAdventureSearch = true;
		FindSessions(20, true);
		return;
	}

	IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
	IOnlineFriendsPtr Friends = OSS ? OSS->GetFriendsInterface() : nullptr;
	if (!Friends.IsValid())
	{
		UE_LOG(LogCatVentures, Warning, TEXT("[Session] Join a Friend — no friends interface."));
		FinishFriendSearch();
		return;
	}
	// The in-game list: friends online and running this app.
	Friends->ReadFriendsList(0, EFriendsLists::ToString(EFriendsLists::InGamePlayers),
		FOnReadFriendsListComplete::CreateUObject(this, &UCatGameInstance::HandleReadFriendsListComplete));
}

void UCatGameInstance::HandleReadFriendsListComplete(int32 LocalUserNum, bool bWasSuccessful, const FString& ListName, const FString& ErrorStr)
{
	if (!bFriendSearchActive) return;

	IOnlineSubsystem* OSS = IOnlineSubsystem::Get();
	IOnlineFriendsPtr Friends = OSS ? OSS->GetFriendsInterface() : nullptr;
	TArray<TSharedRef<FOnlineFriend>> List;
	if (bWasSuccessful && Friends.IsValid())
	{
		Friends->GetFriendsList(LocalUserNum, ListName, List);
	}

	int32 InGame = 0;
	for (const TSharedRef<FOnlineFriend>& F : List)
	{
		const FOnlineUserPresence& P = F->GetPresence();
		if (!P.bIsPlayingThisGame) continue;
		++InGame;
		// SessionId is the Steam lobby the friend is in: none means a solo game (nothing to join).
		if (!P.SessionId.IsValid() || !P.SessionId->IsValid()) continue;
		FriendsToSearch.Add({ F->GetUserId(), F->GetDisplayName() });
	}
	UE_LOG(LogCatVentures, Log, TEXT("[Session] Join a Friend — friends list read (ok=%d%s): %d friend(s) running CatVentures, %d in a lobby"),
		bWasSuccessful ? 1 : 0, ErrorStr.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(", %s"), *ErrorStr), InGame, FriendsToSearch.Num());

	if (!FindFriendSessionCompleteDelegateHandle.IsValid() && SessionInterface.IsValid())
	{
		FindFriendSessionCompleteDelegateHandle = SessionInterface->AddOnFindFriendSessionCompleteDelegate_Handle(0,
			FOnFindFriendSessionCompleteDelegate::CreateUObject(this, &UCatGameInstance::HandleFindFriendSessionComplete));
	}
	SearchNextFriend();
}

void UCatGameInstance::SearchNextFriend()
{
	if (!bFriendSearchActive) return;
	if (FriendsToSearch.Num() == 0 || !SessionInterface.IsValid())
	{
		FinishFriendSearch();
		return;
	}
	const FPendingFriend Next = FriendsToSearch[0];
	FriendsToSearch.RemoveAt(0);
	CurrentFriendName = Next.Name;
	// OSS Steam runs one friend search at a time; the completion (even a synchronous failure)
	// always arrives in HandleFindFriendSessionComplete, which moves on a tick later.
	SessionInterface->FindFriendSession(0, *Next.Id);
}

void UCatGameInstance::HandleFindFriendSessionComplete(int32 LocalUserNum, bool bWasSuccessful, const TArray<FOnlineSessionSearchResult>& Results)
{
	if (!bFriendSearchActive) return;

	for (const FOnlineSessionSearchResult& R : Results)
	{
		if (!R.IsValid()) continue;
		FString Mode;
		const bool bTagged = R.Session.SessionSettings.Get(SETTING_GAMEMODE, Mode);
		if (bTagged && Mode != ADVENTURE_MODE)
		{
			UE_LOG(LogCatVentures, Log, TEXT("[Session] Join a Friend — %s is hosting something else (%s); not listed"), *CurrentFriendName, *Mode);
			continue;
		}
		FCatFriendAdventure A;
		A.HostName  = CurrentFriendName.IsEmpty() ? R.Session.OwningUserName : CurrentFriendName;
		A.OpenSlots = R.Session.NumOpenPublicConnections;
		A.MaxSlots  = R.Session.SessionSettings.NumPublicConnections;
		A.Result    = R;
		FriendAdventures.Add(A);
		UE_LOG(LogCatVentures, Log, TEXT("[Session] Join a Friend — %s is hosting an adventure (%d of %d places free%s)"),
			*A.HostName, A.OpenSlots, A.MaxSlots, bTagged ? TEXT("") : TEXT(", untagged lobby"));
	}
	GetTimerManager().SetTimerForNextTick(this, &UCatGameInstance::SearchNextFriend);
}

void UCatGameInstance::FinishFriendSearch()
{
	if (!bFriendSearchActive) return;
	bFriendSearchActive = false;
	bHasFriendResults   = true;
	FriendsToSearch.Reset();
	GetTimerManager().ClearTimer(FriendSearchTimeout);

	UE_LOG(LogCatVentures, Log, TEXT("[Session] Join a Friend — %d adventure(s) found"), FriendAdventures.Num());
	SetMenuStatus(FriendAdventures.Num() > 0
		? LOCTEXT("FoundSome", "Choose a friend's adventure to join.")
		: LOCTEXT("FoundNone", "No friends are hosting an adventure right now. Ask a friend to choose Play With Friends, then try again."),
		false);
}

void UCatGameInstance::JoinFriendAdventure(int32 Index)
{
	if (bMenuBusy || !FriendAdventures.IsValidIndex(Index)) return;
	const FCatFriendAdventure A = FriendAdventures[Index];
	bTravelAfterHost = false;
	bJoinFromMenu    = true;
	JoiningHostName  = A.HostName;
	SetMenuStatus(FText::Format(LOCTEXT("Joining", "Joining {0}'s adventure…"), FText::FromString(A.HostName)), true);
	GetTimerManager().SetTimer(SessionStepTimeout, this, &UCatGameInstance::HandleSessionStepTimeout, SESSION_STEP_TIMEOUT, false);

	FBlueprintSessionResult BPResult;
	BPResult.OnlineResult = A.Result;
	JoinFoundSession(BPResult);
}

// ── When it goes wrong ────────────────────────────────────────────────────

void UCatGameInstance::HandleNetworkFailure(UWorld* World, UNetDriver* NetDriver, ENetworkFailure::Type FailureType, const FString& ErrorString)
{
	if (World && World->GetGameInstance() != this) return;
	const FName DriverName = NetDriver ? NetDriver->NetDriverName : NAME_None;
	if (NetDriver && DriverName != NAME_GameNetDriver && DriverName != NAME_PendingNetDriver) return;   // a beacon, a demo — not ours

	const bool bServer  = NetDriver && NetDriver->IsServer();
	const bool bPending = DriverName == NAME_PendingNetDriver;
	UE_LOG(LogCatVentures, Warning, TEXT("[Session] Network failure  Type=%s  Driver=%s  Server=%d  Error='%s'"),
		ENetworkFailure::ToString(FailureType), *DriverName.ToString(), bServer ? 1 : 0, *ErrorString);

	if (bLeavingByChoice && !bPending)
	{
		UE_LOG(LogCatVentures, Log, TEXT("[Session] (this player chose to leave — no message)"));
		DestroySessionAfterFailure();
		return;
	}

	FText Message;
	if (bServer)
	{
		Message = LOCTEXT("ListenFailed", "Your adventure couldn't be opened to friends. Try Play With Friends again.");
	}
	else
	{
		const FText Host = FText::FromString(JoiningHostName.IsEmpty() ? TEXT("your friend") : JoiningHostName);
		switch (FailureType)
		{
		case ENetworkFailure::ConnectionLost:
		case ENetworkFailure::FailureReceived:
			Message = bPending
				? FText::Format(LOCTEXT("Refused", "Couldn't join {0}'s adventure{1}"), Host,
					ErrorString.IsEmpty() ? FText::FromString(TEXT(".")) : FText::FromString(FString::Printf(TEXT(": %s"), *ErrorString)))
				: LOCTEXT("HostLeft", "The adventure has ended — the host left or the connection dropped.");
			break;
		case ENetworkFailure::ConnectionTimeout:
			Message = bPending
				? FText::Format(LOCTEXT("JoinTimeout", "Couldn't reach {0}'s adventure (no answer)."), Host)
				: LOCTEXT("Timeout", "Lost the connection to the host.");
			break;
		case ENetworkFailure::OutdatedClient:
		case ENetworkFailure::OutdatedServer:
			Message = LOCTEXT("Outdated", "Couldn't join: you and your friend are running different builds of CatVentures.");
			break;
		default:
			Message = FText::Format(LOCTEXT("JoinFailedNet", "Couldn't join {0}'s adventure."), Host);
			break;
		}
	}

	bTravelAfterHost = false;
	bJoinFromMenu    = false;
	SetMenuStatus(Message, false);
	DestroySessionAfterFailure();
	// The engine itself now returns this machine to the menu map (Map_Title?closed).
}

void UCatGameInstance::HandleTravelFailure(UWorld* World, ETravelFailure::Type FailureType, const FString& ErrorString)
{
	if (World && World->GetGameInstance() != this) return;
	UE_LOG(LogCatVentures, Warning, TEXT("[Session] Travel failure  Type=%s  Error='%s'"), ETravelFailure::ToString(FailureType), *ErrorString);

	const FText Host = FText::FromString(JoiningHostName.IsEmpty() ? TEXT("your friend") : JoiningHostName);
	bTravelAfterHost = false;
	bJoinFromMenu    = false;
	SetMenuStatus(FText::Format(LOCTEXT("TravelFailed", "Couldn't join {0}'s adventure."), Host), false);
	DestroySessionAfterFailure();
}

// ── Console commands ──────────────────────────────────────────────────────

void UCatGameInstance::CatPlaySolo()          { UE_LOG(LogCatVentures, Log, TEXT("[Session] console: CatPlaySolo")); PlaySolo(); }
void UCatGameInstance::CatPlayWithFriends()   { UE_LOG(LogCatVentures, Log, TEXT("[Session] console: CatPlayWithFriends")); PlayWithFriends(); }
void UCatGameInstance::CatFindFriends()       { UE_LOG(LogCatVentures, Log, TEXT("[Session] console: CatFindFriends")); FindFriendAdventures(); }
void UCatGameInstance::CatJoinFriend(int32 Index) { UE_LOG(LogCatVentures, Log, TEXT("[Session] console: CatJoinFriend %d"), Index); JoinFriendAdventure(Index); }
void UCatGameInstance::CatLeave()             { UE_LOG(LogCatVentures, Log, TEXT("[Session] console: CatLeave")); LeaveToMainMenu(); }

#undef LOCTEXT_NAMESPACE
