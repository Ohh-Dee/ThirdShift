// Third Shift

#include "MenuWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/EditableTextBox.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "Kismet/KismetSystemLibrary.h"
#include "MainMenuGameMode.h"
#include "ShiftManager.h"
#include "ThirdShiftGameMode.h"
#include "ThirdShiftPlayerController.h"

#define LOCTEXT_NAMESPACE "Menus"

// --- Shared ---

UMenuWidget::UMenuWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	SetIsFocusable(true); // Or the menu would never hear a key.
}

void UMenuWidget::Open()
{
	AddToViewport(100); // Above the HUD.
	if (APlayerController* Controller = GetOwningPlayer())
	{
		FInputModeUIOnly Mode;
		Mode.SetWidgetToFocus(TakeWidget());
		Controller->SetInputMode(Mode);
		Controller->SetShowMouseCursor(true);
	}
}

void UMenuWidget::Close()
{
	RemoveFromParent();
	if (APlayerController* Controller = GetOwningPlayer())
	{
		Controller->SetInputMode(FInputModeGameOnly());
		Controller->SetShowMouseCursor(false);
	}
}

TSharedRef<SWidget> UMenuWidget::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		UBorder* Screen = WidgetTree->ConstructWidget<UBorder>();
		Screen->SetBrushColor(FLinearColor(0.f, 0.f, 0.f, Darkness));
		Screen->SetHorizontalAlignment(HAlign_Center);
		Screen->SetVerticalAlignment(VAlign_Center);
		WidgetTree->RootWidget = Screen;

		UVerticalBox* Column = WidgetTree->ConstructWidget<UVerticalBox>();
		Screen->SetContent(Column);
		BuildMenu(Column);
	}
	return Super::RebuildWidget();
}

static void AddToColumn(UVerticalBox* Column, UWidget* Widget, float Space)
{
	UVerticalBoxSlot* Slot = Column->AddChildToVerticalBox(Widget);
	Slot->SetHorizontalAlignment(HAlign_Center);
	Slot->SetPadding(FMargin(0.f, 0.f, 0.f, Space));
}

UTextBlock* UMenuWidget::AddLine(UVerticalBox* Column, FName Name, const FText& Text, float Size)
{
	UTextBlock* Line = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
	FSlateFontInfo Font = Line->GetFont();
	Font.Size = Size;
	Line->SetFont(Font);
	Line->SetText(Text);
	Line->SetJustification(ETextJustify::Center);
	Line->SetColorAndOpacity(FSlateColor(FLinearColor(0.80f, 0.95f, 0.84f)));
	AddToColumn(Column, Line, Size * 0.6f);
	return Line;
}

UButton* UMenuWidget::AddButton(UVerticalBox* Column, FName Name, const FText& Label)
{
	UButton* Button = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
	Button->SetBackgroundColor(FLinearColor(0.10f, 0.22f, 0.15f));

	UTextBlock* Text = WidgetTree->ConstructWidget<UTextBlock>();
	FSlateFontInfo Font = Text->GetFont();
	Font.Size = 18;
	Text->SetFont(Font);
	Text->SetText(Label);
	Text->SetJustification(ETextJustify::Center);
	Button->AddChild(Text);

	// The size box makes all buttons equally wide.
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>();
	Box->SetWidthOverride(320.f);
	Box->SetHeightOverride(48.f);
	Box->AddChild(Button);
	AddToColumn(Column, Box, 12.f);
	return Button;
}

static FText SeedLine(const UObject* Context)
{
	const AShiftManager* Manager = AShiftManager::GetShiftManager(Context);
	// Without grouping, so it does not say "551,994".
	return Manager ? FText::Format(LOCTEXT("Seed", "Seed {0}"), FText::AsNumber(Manager->ActiveSeed, &FNumberFormattingOptions::DefaultNoGrouping())) : FText::GetEmpty();
}

// --- Main menu ---

UMainMenuWidget::UMainMenuWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	Darkness = 0.35f; // The room behind it stays visible.
}

void UMainMenuWidget::BuildMenu(UVerticalBox* Column)
{
	TitleText = AddLine(Column, TEXT("TitleText"), LOCTEXT("Title", "THIRD SHIFT"), 64);
	InfoText = AddLine(Column, TEXT("InfoText"), LOCTEXT("Intro", "Keep the power on. Survive until 6 AM. Follow the red light."), 16);
	StartButton = AddButton(Column, TEXT("StartButton"), LOCTEXT("Start", "START SHIFT"));

	SeedBox = WidgetTree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(), TEXT("SeedBox"));
	SeedBox->SetHintText(LOCTEXT("SeedHint", "Seed (empty = random)"));
	SeedBox->SetJustification(ETextJustify::Center);
	FSlateFontInfo SeedFont = SeedBox->WidgetStyle.TextStyle.Font;
	SeedFont.Size = 13;
	SeedBox->WidgetStyle.SetFont(SeedFont);
	SeedBox->WidgetStyle.SetBackgroundColor(FLinearColor(0.02f, 0.04f, 0.03f));
	SeedBox->WidgetStyle.SetForegroundColor(FLinearColor(0.80f, 0.95f, 0.84f));
	SeedBox->WidgetStyle.SetFocusedForegroundColor(FLinearColor::White);
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>();
	Box->SetWidthOverride(320.f);
	Box->AddChild(SeedBox);
	AddToColumn(Column, Box, 12.f);

	QuitButton = AddButton(Column, TEXT("QuitButton"), LOCTEXT("Quit", "QUIT"));
}

void UMainMenuWidget::NativeConstruct()
{
	Super::NativeConstruct();
	if (StartButton)
	{
		StartButton->OnClicked.AddUniqueDynamic(this, &UMainMenuWidget::HandleStart);
	}
	if (QuitButton)
	{
		QuitButton->OnClicked.AddUniqueDynamic(this, &UMainMenuWidget::HandleQuit);
	}
}

void UMainMenuWidget::HandleStart()
{
	if (AMainMenuGameMode* GameMode = GetWorld()->GetAuthGameMode<AMainMenuGameMode>())
	{
		// Anything that is not a number becomes 0, and 0 means a random night.
		GameMode->StartNight(SeedBox ? FCString::Atoi(*SeedBox->GetText().ToString()) : 0);
	}
}

void UMainMenuWidget::HandleQuit()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}

// --- Pause ---

void UPauseMenuWidget::BuildMenu(UVerticalBox* Column)
{
	TitleText = AddLine(Column, TEXT("TitleText"), LOCTEXT("Paused", "PAUSED"), 40);
	InfoText = AddLine(Column, TEXT("InfoText"), FText::GetEmpty(), 16);
	ResumeButton = AddButton(Column, TEXT("ResumeButton"), LOCTEXT("Resume", "RESUME"));
	RestartButton = AddButton(Column, TEXT("RestartButton"), LOCTEXT("Restart", "NEW NIGHT"));
	MainMenuButton = AddButton(Column, TEXT("MainMenuButton"), LOCTEXT("MainMenu", "MAIN MENU"));
}

void UPauseMenuWidget::NativeConstruct()
{
	Super::NativeConstruct();
	if (InfoText)
	{
		InfoText->SetText(SeedLine(this));
	}
	if (ResumeButton)
	{
		ResumeButton->OnClicked.AddUniqueDynamic(this, &UPauseMenuWidget::HandleResume);
	}
	if (RestartButton)
	{
		RestartButton->OnClicked.AddUniqueDynamic(this, &UPauseMenuWidget::HandleRestart);
	}
	if (MainMenuButton)
	{
		MainMenuButton->OnClicked.AddUniqueDynamic(this, &UPauseMenuWidget::HandleMainMenu);
	}
}

FReply UPauseMenuWidget::NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	// The same key that opened the menu closes it.
	if (Event.GetKey() == EKeys::Escape || Event.GetKey() == EKeys::P)
	{
		HandleResume();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(Geometry, Event);
}

void UPauseMenuWidget::HandleResume()
{
	if (AThirdShiftPlayerController* Controller = GetOwningPlayer<AThirdShiftPlayerController>())
	{
		Controller->SetNightPaused(false);
	}
}

void UPauseMenuWidget::HandleRestart()
{
	if (AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>())
	{
		GameMode->RestartNight(false);
	}
}

void UPauseMenuWidget::HandleMainMenu()
{
	if (AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>())
	{
		GameMode->OpenMainMenu();
	}
}

// --- Win and lose ---

UEndScreenWidget::UEndScreenWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	Darkness = 1.f; // Black: behind it is a dark screen anyway, after a fade or a death.
}

void UEndScreenWidget::NativeTick(const FGeometry& MyGeometry, float DeltaTime)
{
	Super::NativeTick(MyGeometry, DeltaTime);
	Age += DeltaTime;
	// Title first, then the result, then the rest.
	const float Steps[] = { 0.f, 1.2f, 2.2f };
	UWidget* Parts[][4] = { { TitleText, nullptr, nullptr, nullptr }, { ResultText, nullptr, nullptr, nullptr }, { InfoText, PlayAgainButton, SameNightButton, MainMenuButton } };
	for (int32 Step = 0; Step < 3; ++Step)
	{
		for (UWidget* Part : Parts[Step])
		{
			if (Part)
			{
				Part->SetRenderOpacity(FMath::Clamp((Age - Steps[Step]) / 0.8f, 0.f, 1.f));
			}
		}
	}
}

void UEndScreenWidget::BuildMenu(UVerticalBox* Column)
{
	TitleText = AddLine(Column, TEXT("TitleText"), FText::GetEmpty(), 72);
	ResultText = AddLine(Column, TEXT("ResultText"), FText::GetEmpty(), 34);
	InfoText = AddLine(Column, TEXT("InfoText"), FText::GetEmpty(), 18);
	PlayAgainButton = AddButton(Column, TEXT("PlayAgainButton"), LOCTEXT("PlayAgain", "NEW NIGHT"));
	SameNightButton = AddButton(Column, TEXT("SameNightButton"), LOCTEXT("SameNight", "SAME NIGHT AGAIN"));
	MainMenuButton = AddButton(Column, TEXT("MainMenuButton"), LOCTEXT("MainMenu", "MAIN MENU"));
}

void UEndScreenWidget::NativeConstruct()
{
	Super::NativeConstruct();

	const AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>();
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	const bool bWon = GameMode && GameMode->Result == ENightResult::Won;
	if (TitleText)
	{
		TitleText->SetText(bWon ? LOCTEXT("Won", "6 AM") : LOCTEXT("Lost", "YOU DIED"));
		TitleText->SetColorAndOpacity(FSlateColor(bWon ? FLinearColor(0.80f, 0.95f, 0.84f) : FLinearColor(0.75f, 0.04f, 0.02f)));
	}
	if (ResultText)
	{
		ResultText->SetText(bWon ? LOCTEXT("YouWon", "YOU WON") : FText::GetEmpty());
		ResultText->SetColorAndOpacity(FSlateColor(FLinearColor(0.95f, 0.85f, 0.55f)));
	}
	if (InfoText && Manager)
	{
		const FText What = !bWon ? FText::Format(LOCTEXT("LostInfo", "Your shift ended at {0}."), Manager->GetClockText())
			: Manager->bPowerOut ? LOCTEXT("WonDark", "You survived the shift, in the dark.")
			: LOCTEXT("WonInfo", "You survived the shift. The lights are still on.");
		InfoText->SetText(FText::Format(INVTEXT("{0}\n{1}"), What, SeedLine(this)));
	}
	if (PlayAgainButton)
	{
		PlayAgainButton->OnClicked.AddUniqueDynamic(this, &UEndScreenWidget::HandlePlayAgain);
	}
	if (SameNightButton)
	{
		SameNightButton->OnClicked.AddUniqueDynamic(this, &UEndScreenWidget::HandleSameNight);
	}
	if (MainMenuButton)
	{
		MainMenuButton->OnClicked.AddUniqueDynamic(this, &UEndScreenWidget::HandleMainMenu);
	}
}

void UEndScreenWidget::HandlePlayAgain()
{
	if (AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>())
	{
		GameMode->RestartNight(false);
	}
}

void UEndScreenWidget::HandleSameNight()
{
	if (AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>())
	{
		GameMode->RestartNight(true);
	}
}

void UEndScreenWidget::HandleMainMenu()
{
	if (AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>())
	{
		GameMode->OpenMainMenu();
	}
}

#undef LOCTEXT_NAMESPACE
