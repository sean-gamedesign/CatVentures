// CatAdventureMenus.h — the TEMPORARY menus of the Pound over Steam milestone (2026-12-19).
//
// Functional placeholders only: the finished front end is a separate creative track (Sean and
// Codex). Both widgets build their own widget tree in code — there is no widget asset to keep in
// step — and every action goes through UCatGameInstance, the single owner of session state.
//
//  UCatAdventureMainMenu  — Play Solo / Play With Friends / Join a Friend / Quit, a status line
//                           that also says why the last adventure ended, and the friends list.
//  UCatAdventurePauseMenu — Resume / Leave Adventure / Quit (Escape closes it: UPauseMenuWidget).

#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "PauseMenuWidget.h"
#include "CatAdventureMenus.generated.h"

class UButton;
class UTextBlock;
class UVerticalBox;
class UPanelWidget;
class UCatGameInstance;
class UCatAdventureMainMenu;

/** One row of the friends list: remembers which adventure its button joins. */
UCLASS()
class CATVENTURES_API UCatFriendRowHandler : public UObject
{
	GENERATED_BODY()

public:
	int32 Index = INDEX_NONE;
	TWeakObjectPtr<UCatAdventureMainMenu> Menu;

	UFUNCTION()
	void HandleClicked();
};

UCLASS()
class CATVENTURES_API UCatAdventureMainMenu : public UUserWidget
{
	GENERATED_BODY()

public:
	void JoinFriend(int32 Index);

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeConstruct() override;
	virtual void NativeDestruct() override;

private:
	UFUNCTION() void HandleSolo();
	UFUNCTION() void HandleFriends();
	UFUNCTION() void HandleJoin();
	UFUNCTION() void HandleQuit();

	void Refresh();
	UCatGameInstance* GetCatGameInstance() const;

	UPROPERTY() TObjectPtr<UButton> BtnSolo;
	UPROPERTY() TObjectPtr<UButton> BtnFriends;
	UPROPERTY() TObjectPtr<UButton> BtnJoin;
	UPROPERTY() TObjectPtr<UButton> BtnQuit;
	UPROPERTY() TObjectPtr<UTextBlock> TxtStatus;
	UPROPERTY() TObjectPtr<UVerticalBox> FriendsBox;
	UPROPERTY() TArray<TObjectPtr<UCatFriendRowHandler>> RowHandlers;

	FDelegateHandle MenuChangedHandle;
};

/** The adventure's menu map (Map_PoundMenu) runs this: no pawn, just the main menu. The Chaos
 *  front end (Map_Title, its level Blueprint and WBP_MainMenu) is left exactly as it was. */
UCLASS()
class CATVENTURES_API ACatMenuGameMode : public AGameModeBase
{
	GENERATED_BODY()

public:
	ACatMenuGameMode();
};

UCLASS()
class CATVENTURES_API ACatMenuPlayerController : public APlayerController
{
	GENERATED_BODY()

protected:
	virtual void BeginPlay() override;
};

UCLASS()
class CATVENTURES_API UCatAdventurePauseMenu : public UPauseMenuWidget
{
	GENERATED_BODY()

protected:
	virtual void NativeOnInitialized() override;
	virtual void NativeConstruct() override;

private:
	UFUNCTION() void HandleResume();
	UFUNCTION() void HandleLeave();
	UFUNCTION() void HandleQuit();

	UPROPERTY() TObjectPtr<UButton> BtnResume;
	UPROPERTY() TObjectPtr<UTextBlock> TxtWho;
};
