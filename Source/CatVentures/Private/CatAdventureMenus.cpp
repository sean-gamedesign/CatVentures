// CatAdventureMenus.cpp — the temporary adventure menus. See the header.

#include "CatAdventureMenus.h"
#include "CatGameInstance.h"
#include "CatPlayerController.h"
#include "CatVenturesLog.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/GameStateBase.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"

#define LOCTEXT_NAMESPACE "CatAdventureMenus"

namespace CatMenu
{
	static const FLinearColor Ink(0.92f, 0.90f, 0.86f);
	static const FLinearColor Dim(0.60f, 0.58f, 0.55f);
	static const FLinearColor Note(1.00f, 0.82f, 0.45f);
	static const FLinearColor ButtonTint(0.16f, 0.16f, 0.19f);

	static UTextBlock* Text(UWidgetTree* Tree, const FText& Value, int32 Size, const FLinearColor& Color)
	{
		UTextBlock* T = Tree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
		T->SetText(Value);
		FSlateFontInfo Font = T->GetFont();
		Font.Size = Size;
		T->SetFont(Font);
		T->SetColorAndOpacity(FSlateColor(Color));
		T->SetJustification(ETextJustify::Center);
		T->SetAutoWrapText(true);
		T->SetShadowOffset(FVector2D(1.0f, 1.0f));
		T->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.8f));
		return T;
	}

	static UButton* Button(UWidgetTree* Tree, const FText& Label, int32 Size = 26, bool bWrap = false)
	{
		UButton* B = Tree->ConstructWidget<UButton>(UButton::StaticClass());
		B->SetBackgroundColor(ButtonTint);
		UTextBlock* T = Text(Tree, Label, Size, Ink);
		T->SetAutoWrapText(bWrap);
		if (UButtonSlot* S = Cast<UButtonSlot>(B->AddChild(T)))
		{
			S->SetPadding(FMargin(16.f, 10.f));
			S->SetHorizontalAlignment(HAlign_Center);
		}
		return B;
	}

	/** Canvas → full-screen shade → a centred column; returns the column. */
	static UVerticalBox* Frame(UWidgetTree* Tree, float Shade, float Width)
	{
		UCanvasPanel* Root = Tree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
		Tree->RootWidget = Root;

		UBorder* Bg = Tree->ConstructWidget<UBorder>(UBorder::StaticClass());
		Bg->SetBrushColor(FLinearColor(0.02f, 0.02f, 0.03f, Shade));
		UCanvasPanelSlot* BgSlot = Root->AddChildToCanvas(Bg);
		BgSlot->SetAnchors(FAnchors(0.f, 0.f, 1.f, 1.f));
		BgSlot->SetOffsets(FMargin(0.f));

		USizeBox* Box = Tree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
		Box->SetWidthOverride(Width);
		UCanvasPanelSlot* BoxSlot = Root->AddChildToCanvas(Box);
		BoxSlot->SetAnchors(FAnchors(0.5f, 0.5f));
		BoxSlot->SetAlignment(FVector2D(0.5f, 0.5f));
		BoxSlot->SetAutoSize(true);

		UVerticalBox* Column = Tree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
		Box->SetContent(Column);
		return Column;
	}

	static void Add(UVerticalBox* Column, UWidget* W, float Gap = 6.f)
	{
		UVerticalBoxSlot* S = Column->AddChildToVerticalBox(W);
		S->SetPadding(FMargin(0.f, Gap));
		S->SetHorizontalAlignment(HAlign_Fill);
	}

	static void FocusUI(UUserWidget* Menu, UWidget* Focus)
	{
		if (APlayerController* PC = Menu->GetOwningPlayer())
		{
			FInputModeUIOnly Mode;
			if (Focus) Mode.SetWidgetToFocus(Focus->TakeWidget());
			Mode.SetLockMouseToViewportBehavior(EMouseLockMode::DoNotLock);
			PC->SetInputMode(Mode);
			PC->bShowMouseCursor = true;
		}
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Main menu ────────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatFriendRowHandler::HandleClicked()
{
	if (Menu.IsValid()) Menu->JoinFriend(Index);
}

UCatGameInstance* UCatAdventureMainMenu::GetCatGameInstance() const
{
	return GetWorld() ? Cast<UCatGameInstance>(GetWorld()->GetGameInstance()) : nullptr;
}

void UCatAdventureMainMenu::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace CatMenu;

	UVerticalBox* Column = Frame(WidgetTree, 0.88f, 540.f);
	Add(Column, Text(WidgetTree, LOCTEXT("Title", "CatVentures"), 44, Ink), 2.f);
	Add(Column, Text(WidgetTree, LOCTEXT("Sub", "The Pound — development playtest build"), 16, Dim), 2.f);

	BtnSolo    = Button(WidgetTree, LOCTEXT("Solo", "Play Solo"));
	BtnFriends = Button(WidgetTree, LOCTEXT("Friends", "Play With Friends"));
	BtnJoin    = Button(WidgetTree, LOCTEXT("Join", "Join a Friend"));
	BtnQuit    = Button(WidgetTree, LOCTEXT("Quit", "Quit"));
	Add(Column, BtnSolo, 18.f);
	Add(Column, BtnFriends);
	Add(Column, BtnJoin);

	FriendsBox = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Add(Column, FriendsBox, 2.f);

	TxtStatus = Text(WidgetTree, FText::GetEmpty(), 18, Note);
	Add(Column, TxtStatus, 10.f);
	Add(Column, BtnQuit, 12.f);
	Add(Column, Text(WidgetTree, FText::Format(LOCTEXT("Foot",
		"Play With Friends opens your adventure to your Steam friends (up to {0} cats). They choose Join a Friend, or Join Game on you in Steam."),
		FText::AsNumber(UCatGameInstance::MaxAdventurePlayers)), 14, Dim), 14.f);

	BtnSolo->OnClicked.AddDynamic(this, &UCatAdventureMainMenu::HandleSolo);
	BtnFriends->OnClicked.AddDynamic(this, &UCatAdventureMainMenu::HandleFriends);
	BtnJoin->OnClicked.AddDynamic(this, &UCatAdventureMainMenu::HandleJoin);
	BtnQuit->OnClicked.AddDynamic(this, &UCatAdventureMainMenu::HandleQuit);
}

void UCatAdventureMainMenu::NativeConstruct()
{
	Super::NativeConstruct();
	if (UCatGameInstance* GI = GetCatGameInstance())
	{
		MenuChangedHandle = GI->OnMenuChanged.AddUObject(this, &UCatAdventureMainMenu::Refresh);
		GI->ForgetFriendAdventures();
		GI->CleanUpStaleSession();
	}
	Refresh();
	CatMenu::FocusUI(this, BtnSolo);
}

void UCatAdventureMainMenu::NativeDestruct()
{
	if (UCatGameInstance* GI = GetCatGameInstance())
	{
		GI->OnMenuChanged.Remove(MenuChangedHandle);
	}
	Super::NativeDestruct();
}

void UCatAdventureMainMenu::Refresh()
{
	UCatGameInstance* GI = GetCatGameInstance();
	const bool bBusy = GI && GI->IsMenuBusy();
	if (TxtStatus) TxtStatus->SetText(GI ? GI->GetMenuStatus() : FText::GetEmpty());
	for (UButton* B : { BtnSolo.Get(), BtnFriends.Get(), BtnJoin.Get() })
	{
		if (B) B->SetIsEnabled(!bBusy);
	}

	// The friends list, as of the last search.
	if (!FriendsBox) return;
	FriendsBox->ClearChildren();
	RowHandlers.Reset();
	if (!GI || !GI->HasSearchedForFriends()) return;
	const TArray<FCatFriendAdventure>& Found = GI->GetFriendAdventures();
	for (int32 i = 0; i < Found.Num(); ++i)
	{
		const FCatFriendAdventure& A = Found[i];
		const FText Label = A.MaxSlots > 0
			? FText::Format(LOCTEXT("Row", "Join {0}'s adventure  ({1} of {2} places free)"), FText::FromString(A.HostName), FText::AsNumber(A.OpenSlots), FText::AsNumber(A.MaxSlots))
			: FText::Format(LOCTEXT("RowNoCount", "Join {0}'s adventure"), FText::FromString(A.HostName));
		UButton* Row = CatMenu::Button(WidgetTree, Label, 20, /*bWrap=*/true);
		Row->SetBackgroundColor(FLinearColor(0.10f, 0.20f, 0.16f));
		Row->SetIsEnabled(!bBusy);
		UCatFriendRowHandler* H = NewObject<UCatFriendRowHandler>(this);
		H->Index = i;
		H->Menu = this;
		RowHandlers.Add(H);
		Row->OnClicked.AddDynamic(H, &UCatFriendRowHandler::HandleClicked);
		CatMenu::Add(FriendsBox, Row, 3.f);
	}
}

void UCatAdventureMainMenu::HandleSolo()    { if (UCatGameInstance* GI = GetCatGameInstance()) GI->PlaySolo(); }
void UCatAdventureMainMenu::HandleFriends() { if (UCatGameInstance* GI = GetCatGameInstance()) GI->PlayWithFriends(); }
void UCatAdventureMainMenu::HandleJoin()    { if (UCatGameInstance* GI = GetCatGameInstance()) GI->FindFriendAdventures(); }
void UCatAdventureMainMenu::HandleQuit()    { if (UCatGameInstance* GI = GetCatGameInstance()) GI->QuitToDesktop(); }
void UCatAdventureMainMenu::JoinFriend(int32 Index) { if (UCatGameInstance* GI = GetCatGameInstance()) GI->JoinFriendAdventure(Index); }

// ══════════════════════════════════════════════════════════════════════════
// ── The menu map ─────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

ACatMenuGameMode::ACatMenuGameMode()
{
	DefaultPawnClass      = nullptr;   // nobody plays on the menu
	PlayerControllerClass = ACatMenuPlayerController::StaticClass();
}

void ACatMenuPlayerController::BeginPlay()
{
	Super::BeginPlay();
	if (IsLocalController())
	{
		if (UCatAdventureMainMenu* Menu = CreateWidget<UCatAdventureMainMenu>(this, UCatAdventureMainMenu::StaticClass()))
		{
			Menu->AddToViewport();
		}
	}
}

// ══════════════════════════════════════════════════════════════════════════
// ── Pause menu ───────────────────────────────────────────────────────────
// ══════════════════════════════════════════════════════════════════════════

void UCatAdventurePauseMenu::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	using namespace CatMenu;
	SetIsFocusable(true);   // UPauseMenuWidget closes on Escape, which needs keyboard focus

	UVerticalBox* Column = Frame(WidgetTree, 0.55f, 460.f);
	Add(Column, Text(WidgetTree, LOCTEXT("Paused", "Paused"), 40, Ink), 2.f);
	TxtWho = Text(WidgetTree, FText::GetEmpty(), 16, Dim);
	Add(Column, TxtWho, 2.f);

	BtnResume = Button(WidgetTree, LOCTEXT("Resume", "Resume"));
	UButton* BtnLeave = Button(WidgetTree, LOCTEXT("Leave", "Leave Adventure"));
	UButton* BtnQuit  = Button(WidgetTree, LOCTEXT("QuitGame", "Quit"));
	Add(Column, BtnResume, 16.f);
	Add(Column, BtnLeave);
	Add(Column, BtnQuit);

	BtnResume->OnClicked.AddDynamic(this, &UCatAdventurePauseMenu::HandleResume);
	BtnLeave->OnClicked.AddDynamic(this, &UCatAdventurePauseMenu::HandleLeave);
	BtnQuit->OnClicked.AddDynamic(this, &UCatAdventurePauseMenu::HandleQuit);
}

void UCatAdventurePauseMenu::NativeConstruct()
{
	Super::NativeConstruct();
	// Who is here, refreshed each time the menu opens.
	if (const UWorld* World = GetWorld())
	{
		const AGameStateBase* GS = World->GetGameState();
		const int32 Cats = GS ? GS->PlayerArray.Num() : 1;
		FText Who;
		switch (World->GetNetMode())
		{
		case NM_Standalone:
			Who = LOCTEXT("WhoSolo", "Solo adventure (offline)");
			break;
		case NM_ListenServer:
			Who = Cats > 1
				? FText::Format(LOCTEXT("WhoHostMany", "Your adventure — {0} cats here. Leaving ends it for everyone."), FText::AsNumber(Cats))
				: LOCTEXT("WhoHostOne", "Your adventure — friends can join with Join a Friend.");
			break;
		default:
			Who = FText::Format(LOCTEXT("WhoGuest", "In a friend's adventure — {0} cats here."), FText::AsNumber(Cats));
			break;
		}
		if (TxtWho) TxtWho->SetText(Who);
	}
}

void UCatAdventurePauseMenu::HandleResume()
{
	if (ACatPlayerController* PC = Cast<ACatPlayerController>(GetOwningPlayer()))
	{
		PC->ToggleMenu();
	}
}

void UCatAdventurePauseMenu::HandleLeave()
{
	if (UCatGameInstance* GI = GetWorld() ? Cast<UCatGameInstance>(GetWorld()->GetGameInstance()) : nullptr)
	{
		GI->LeaveToMainMenu();
	}
}

void UCatAdventurePauseMenu::HandleQuit()
{
	if (UCatGameInstance* GI = GetWorld() ? Cast<UCatGameInstance>(GetWorld()->GetGameInstance()) : nullptr)
	{
		GI->QuitToDesktop();
	}
}

#undef LOCTEXT_NAMESPACE
