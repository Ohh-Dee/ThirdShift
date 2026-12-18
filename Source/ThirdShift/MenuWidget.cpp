// Third Shift

#include "MenuWidget.h"
#include "NightProgress.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/EditableTextBox.h"
#include "Components/HorizontalBox.h"
#include "Components/HorizontalBoxSlot.h"
#include "Components/ScrollBox.h"
#include "Components/Slider.h"
#include "Engine/Engine.h"
#include "GameFramework/GameUserSettings.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "ThirdShiftSettings.h"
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

static const FLinearColor Dim(0.55f, 0.66f, 0.60f);
static const FLinearColor Bright(0.95f, 1.0f, 0.96f);
static const FLinearColor Mint(0.80f, 0.95f, 0.84f);
static const FLinearColor Blood(0.80f, 0.06f, 0.03f);

UMenuWidget::UMenuWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	SetIsFocusable(true); // Or the menu would never hear a key.
}

void UMenuWidget::Open()
{
	AddToViewport(100); // Above the HUD.
	TakeFocus();
}

void UMenuWidget::TakeFocus()
{
	APlayerController* Controller = GetOwningPlayer();
	if (!Controller)
	{
		return;
	}
	FInputModeUIOnly Mode;
	Mode.SetWidgetToFocus(TakeWidget());
	Controller->SetInputMode(Mode);
	Controller->SetShowMouseCursor(true);
	// With a controller there is no mouse: the first button is chosen, and the stick moves from one to the next.
	for (const FLitButton& Lit : LitButtons)
	{
		if (Lit.Button.IsValid() && Lit.Button->IsVisible())
		{
			Lit.Button->SetUserFocus(Controller);
			break;
		}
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

void UMenuWidget::OpenSettings()
{
	Settings = CreateWidget<USettingsMenuWidget>(GetOwningPlayer(), USettingsMenuWidget::StaticClass());
	if (!Settings)
	{
		return;
	}
	Settings->Previous = this;
	SetVisibility(ESlateVisibility::Collapsed);
	Settings->AddToViewport(110);
	Settings->TakeFocus();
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

void UMenuWidget::NativeTick(const FGeometry& MyGeometry, float DeltaTime)
{
	Super::NativeTick(MyGeometry, DeltaTime);
	APlayerController* Controller = GetOwningPlayer();
	for (FLitButton& One : LitButtons)
	{
		UButton* Button = One.Button.Get();
		if (!Button || !One.Text.IsValid())
		{
			continue;
		}
		// The mouse and the controller choose the same way: pointing at a word gives it the focus.
		if (Button->IsHovered() && !Button->HasAnyUserFocus() && Controller)
		{
			Button->SetUserFocus(Controller);
		}
		const bool bOn = Button->HasAnyUserFocus() || Button->IsHovered();
		One.Light = FMath::FInterpTo(One.Light, bOn ? 1.f : 0.f, DeltaTime, 14.f);
		One.Text->SetColorAndOpacity(FSlateColor(FMath::Lerp(Dim, Bright, One.Light)));
		One.Text->SetRenderTranslation(FVector2D(14.f * One.Light, 0.f));
		if (One.Mark.IsValid())
		{
			One.Mark->SetRenderOpacity(One.Light);
		}
	}
}

static void AddToColumn(UVerticalBox* Column, UWidget* Widget, float Space)
{
	UVerticalBoxSlot* Slot = Column->AddChildToVerticalBox(Widget);
	Slot->SetHorizontalAlignment(HAlign_Center);
	Slot->SetPadding(FMargin(0.f, 0.f, 0.f, Space));
}

static void SetFont(UTextBlock* Text, float Size, FName Face = TEXT("Regular"), int32 Spacing = 0)
{
	FSlateFontInfo Font = Text->GetFont();
	Font.Size = Size;
	Font.TypefaceFontName = Face;
	Font.LetterSpacing = Spacing;
	Text->SetFont(Font);
}

UTextBlock* UMenuWidget::AddLine(UVerticalBox* Column, FName Name, const FText& Text, float Size)
{
	UTextBlock* Line = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass(), Name);
	// Titles big, bold and spaced out; the small lines plain.
	SetFont(Line, Size, Size >= 40.f ? FName(TEXT("Bold")) : FName(TEXT("Regular")), Size >= 40.f ? 220 : 40);
	Line->SetText(Text);
	Line->SetJustification(ETextJustify::Center);
	Line->SetColorAndOpacity(FSlateColor(Mint));
	Line->SetShadowOffset(FVector2D(2.f, 2.f));
	Line->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.9f));
	AddToColumn(Column, Line, Size * 0.6f);
	return Line;
}

UButton* UMenuWidget::MakeButton(FName Name, const FText& Label, float Size, UTextBlock*& OutText)
{
	UButton* Button = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass(), Name);
	// No box: every part of the button draws nothing. The words themselves light up (see NativeTick).
	FButtonStyle Style = Button->GetStyle();
	FSlateBrush Nothing;
	Nothing.DrawAs = ESlateBrushDrawType::NoDrawType;
	Style.SetNormal(Nothing).SetHovered(Nothing).SetPressed(Nothing).SetDisabled(Nothing);
	Style.SetNormalPadding(FMargin(0.f, 4.f)).SetPressedPadding(FMargin(0.f, 6.f, 0.f, 2.f));
	Button->SetStyle(Style);

	UHorizontalBox* Row = WidgetTree->ConstructWidget<UHorizontalBox>();
	UTextBlock* Mark = WidgetTree->ConstructWidget<UTextBlock>();
	SetFont(Mark, Size * 0.8f, TEXT("Bold"));
	Mark->SetText(INVTEXT("\u00BB "));
	Mark->SetColorAndOpacity(FSlateColor(Blood));
	Mark->SetRenderOpacity(0.f);
	UHorizontalBoxSlot* MarkSlot = Row->AddChildToHorizontalBox(Mark);
	MarkSlot->SetVerticalAlignment(VAlign_Center);

	OutText = WidgetTree->ConstructWidget<UTextBlock>();
	SetFont(OutText, Size, TEXT("Regular"), 120);
	OutText->SetText(Label);
	OutText->SetColorAndOpacity(FSlateColor(Dim));
	OutText->SetShadowOffset(FVector2D(2.f, 2.f));
	OutText->SetShadowColorAndOpacity(FLinearColor(0.f, 0.f, 0.f, 0.9f));
	UHorizontalBoxSlot* TextSlot = Row->AddChildToHorizontalBox(OutText);
	TextSlot->SetVerticalAlignment(VAlign_Center);
	if (UButtonSlot* Inside = Cast<UButtonSlot>(Button->AddChild(Row)))
	{
		Inside->SetHorizontalAlignment(HAlign_Left);	// In the settings the words line up on the left, under each other.
	}

	LitButtons.Add({ Button, OutText, Mark, 0.f });
	return Button;
}

void UMenuWidget::SetButtonText(const UButton* Button, const FText& Text)
{
	for (const FLitButton& Lit : LitButtons)
	{
		if (Lit.Button.Get() == Button && Lit.Text.IsValid())
		{
			Lit.Text->SetText(Text);
		}
	}
}

UButton* UMenuWidget::AddButton(UVerticalBox* Column, FName Name, const FText& Label, float Size)
{
	UTextBlock* Text = nullptr;
	UButton* Button = MakeButton(Name, Label, Size, Text);
	if (UButtonSlot* Inside = Cast<UButtonSlot>(Button->GetContentSlot()))
	{
		Inside->SetHorizontalAlignment(HAlign_Center);
	}
	AddToColumn(Column, Button, Size * 0.35f);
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
	TitleText = AddLine(Column, TEXT("TitleText"), LOCTEXT("Title", "THIRD SHIFT"), 96);
	InfoText = AddLine(Column, TEXT("InfoText"), LOCTEXT("Intro", "Keep the power on. Survive until 6 AM. Follow the red light."), 22);
	const int32 Night = UNightProgress::Load();
	StartButton = AddButton(Column, TEXT("StartButton"), FText::Format(LOCTEXT("Start", "START NIGHT {0}"), Night), 38);
	if (Night > 1)
	{
		// Begin the week again. The guns on the weapon wall stay.
		FirstNightButton = AddButton(Column, TEXT("FirstNightButton"), LOCTEXT("FirstNight", "BACK TO NIGHT 1"), 24);
	}

	SeedBox = WidgetTree->ConstructWidget<UEditableTextBox>(UEditableTextBox::StaticClass(), TEXT("SeedBox"));
	SeedBox->SetHintText(LOCTEXT("SeedHint", "Seed (empty = random)"));
	SeedBox->SetJustification(ETextJustify::Center);
	FSlateFontInfo SeedFont = SeedBox->WidgetStyle.TextStyle.Font;
	SeedFont.Size = 18;
	SeedBox->WidgetStyle.SetFont(SeedFont);
	SeedBox->WidgetStyle.SetBackgroundColor(FLinearColor(0.f, 0.f, 0.f, 0.25f));
	SeedBox->WidgetStyle.SetForegroundColor(FLinearColor(0.80f, 0.95f, 0.84f));
	SeedBox->WidgetStyle.SetFocusedForegroundColor(FLinearColor::White);
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>();
	Box->SetWidthOverride(360.f);
	Box->AddChild(SeedBox);
	AddToColumn(Column, Box, 22.f);

	SettingsButton = AddButton(Column, TEXT("SettingsButton"), LOCTEXT("Settings", "SETTINGS"));
	QuitButton = AddButton(Column, TEXT("QuitButton"), LOCTEXT("Quit", "QUIT"));
}

void UMainMenuWidget::NativeConstruct()
{
	Super::NativeConstruct();
	if (StartButton)
	{
		StartButton->OnClicked.AddUniqueDynamic(this, &UMainMenuWidget::HandleStart);
	}
	if (FirstNightButton)
	{
		FirstNightButton->OnClicked.AddUniqueDynamic(this, &UMainMenuWidget::HandleFirstNight);
	}
	if (QuitButton)
	{
		QuitButton->OnClicked.AddUniqueDynamic(this, &UMainMenuWidget::HandleQuit);
	}
	if (SettingsButton)
	{
		SettingsButton->OnClicked.AddUniqueDynamic(this, &UMenuWidget::OpenSettings);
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

void UMainMenuWidget::HandleFirstNight()
{
	UNightProgress::Store(1);
	SetButtonText(StartButton, FText::Format(LOCTEXT("Start", "START NIGHT {0}"), 1));
	FirstNightButton->SetVisibility(ESlateVisibility::Collapsed);
	TakeFocus();
}

void UMainMenuWidget::HandleQuit()
{
	UKismetSystemLibrary::QuitGame(this, GetOwningPlayer(), EQuitPreference::Quit, false);
}

// --- Pause ---

void UPauseMenuWidget::BuildMenu(UVerticalBox* Column)
{
	TitleText = AddLine(Column, TEXT("TitleText"), LOCTEXT("Paused", "PAUSED"), 72);
	InfoText = AddLine(Column, TEXT("InfoText"), FText::GetEmpty(), 20);
	ResumeButton = AddButton(Column, TEXT("ResumeButton"), LOCTEXT("Resume", "RESUME"));
	SettingsButton = AddButton(Column, TEXT("SettingsButton"), LOCTEXT("Settings", "SETTINGS"));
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
	if (SettingsButton)
	{
		SettingsButton->OnClicked.AddUniqueDynamic(this, &UMenuWidget::OpenSettings);
	}
	if (MainMenuButton)
	{
		MainMenuButton->OnClicked.AddUniqueDynamic(this, &UPauseMenuWidget::HandleMainMenu);
	}
}

FReply UPauseMenuWidget::NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	// The same key that opened the menu closes it.
	if (Event.GetKey() == EKeys::Escape || Event.GetKey() == EKeys::P || Event.GetKey() == EKeys::Gamepad_Special_Right || Event.GetKey() == EKeys::Gamepad_FaceButton_Right)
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
	TitleText = AddLine(Column, TEXT("TitleText"), FText::GetEmpty(), 96);
	ResultText = AddLine(Column, TEXT("ResultText"), FText::GetEmpty(), 44);
	InfoText = AddLine(Column, TEXT("InfoText"), FText::GetEmpty(), 22);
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
		const int32 Night = GameMode ? GameMode->GetNight() : 0;
		if (PlayAgainButton && Night > 0)
		{
			// After a win the save already points at the next night.
			const bool bWeekDone = bWon && Night >= UNightProgress::LastNight;
			SetButtonText(PlayAgainButton, bWeekDone ? LOCTEXT("NewWeek", "A NEW WEEK") : bWon ? FText::Format(LOCTEXT("NextNight", "NIGHT {0}"), Night + 1)
				: FText::Format(LOCTEXT("TryAgain", "TRY NIGHT {0} AGAIN"), Night));
		}
		TitleText->SetColorAndOpacity(FSlateColor(bWon ? FLinearColor(0.80f, 0.95f, 0.84f) : FLinearColor(0.75f, 0.04f, 0.02f)));
	}
	if (ResultText)
	{
		const int32 Night = GameMode ? GameMode->GetNight() : 0;
		ResultText->SetText(!bWon ? FText::GetEmpty() : Night >= UNightProgress::LastNight ? LOCTEXT("WeekWon", "YOU SURVIVED THE WEEK")
			: Night > 0 ? FText::Format(LOCTEXT("NightWon", "NIGHT {0} OF {1} SURVIVED"), Night, UNightProgress::LastNight) : LOCTEXT("YouWon", "YOU WON"));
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

// --- Settings ---

void UKeyLineClick::Clicked()
{
	if (Menu.IsValid())
	{
		Menu->StartListening(Line);
	}
}

USettingsMenuWidget::USettingsMenuWidget(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	Darkness = 0.88f;
	RemapContexts = { TSoftObjectPtr<UInputMappingContext>(FSoftObjectPath(TEXT("/Game/ThirdShift/Input/IMC_GuardMove.IMC_GuardMove"))),
		TSoftObjectPtr<UInputMappingContext>(FSoftObjectPath(TEXT("/Game/ThirdShift/Input/IMC_Guard.IMC_Guard"))) };
}

/** A line of the settings: its name on the left, the thing you change on the right. */
static UHorizontalBox* SettingsRow(UWidgetTree* Tree, UVerticalBox* List, const FText& Label, UWidget* Control)
{
	UHorizontalBox* Row = Tree->ConstructWidget<UHorizontalBox>();
	USizeBox* Left = Tree->ConstructWidget<USizeBox>();
	Left->SetWidthOverride(430.f);
	UTextBlock* Name = Tree->ConstructWidget<UTextBlock>();
	SetFont(Name, 22.f, TEXT("Regular"), 60);
	Name->SetText(Label);
	Name->SetColorAndOpacity(FSlateColor(Mint));
	Left->AddChild(Name);
	UHorizontalBoxSlot* LeftSlot = Row->AddChildToHorizontalBox(Left);
	LeftSlot->SetVerticalAlignment(VAlign_Center);
	USizeBox* Right = Tree->ConstructWidget<USizeBox>();
	Right->SetWidthOverride(430.f);
	Right->AddChild(Control);
	UHorizontalBoxSlot* RightSlot = Row->AddChildToHorizontalBox(Right);
	RightSlot->SetVerticalAlignment(VAlign_Center);
	UVerticalBoxSlot* Slot = List->AddChildToVerticalBox(Row);
	Slot->SetPadding(FMargin(0.f, 6.f));
	return Row;
}

static UTextBlock* Heading(UWidgetTree* Tree, UVerticalBox* List, const FText& Text)
{
	UTextBlock* Line = Tree->ConstructWidget<UTextBlock>();
	SetFont(Line, 26.f, TEXT("Bold"), 200);
	Line->SetText(Text);
	Line->SetColorAndOpacity(FSlateColor(Blood));
	UVerticalBoxSlot* Slot = List->AddChildToVerticalBox(Line);
	Slot->SetPadding(FMargin(0.f, 22.f, 0.f, 8.f));
	return Line;
}

void USettingsMenuWidget::AddSlider(UVerticalBox* List, const FText& Label, float Min, float Max, float Value, TFunction<void(float)> Changed, TFunction<FText(float)> Show)
{
	UHorizontalBox* Control = WidgetTree->ConstructWidget<UHorizontalBox>();
	USizeBox* Wide = WidgetTree->ConstructWidget<USizeBox>();
	Wide->SetWidthOverride(320.f);
	USlider* Slider = WidgetTree->ConstructWidget<USlider>();
	Slider->SetMinValue(Min);
	Slider->SetMaxValue(Max);
	Slider->SetValue(Value);
	Slider->SetStepSize((Max - Min) / 40.f);
	Slider->SetSliderBarColor(FLinearColor(0.25f, 0.32f, 0.28f));
	Slider->SetSliderHandleColor(Bright);
	Slider->OnValueChanged.AddUniqueDynamic(this, &USettingsMenuWidget::HandleSlider);
	Wide->AddChild(Slider);
	Control->AddChildToHorizontalBox(Wide)->SetVerticalAlignment(VAlign_Center);
	UTextBlock* Number = WidgetTree->ConstructWidget<UTextBlock>();
	SetFont(Number, 22.f);
	Number->SetText(Show(Value));
	Number->SetColorAndOpacity(FSlateColor(Bright));
	Control->AddChildToHorizontalBox(Number)->SetPadding(FMargin(20.f, 0.f, 0.f, 0.f));
	SettingsRow(WidgetTree, List, Label, Control);
	Sliders.Add({ Slider, Number, MoveTemp(Changed), MoveTemp(Show) });
}

UTextBlock* USettingsMenuWidget::AddChoice(UVerticalBox* List, const FText& Label, FName Handler)
{
	UTextBlock* Text = nullptr;
	UButton* Button = MakeButton(NAME_None, FText::GetEmpty(), 24.f, Text);
	FScriptDelegate Call;
	Call.BindUFunction(this, Handler);
	Button->OnClicked.Add(Call);
	SettingsRow(WidgetTree, List, Label, Button);
	return Text;
}

/** What a line of keys is called in the menu. */
static FText KeyLineName(const UInputAction* Action, const FKey& Key)
{
	const FString Name = Action ? Action->GetName() : FString();
	if (Name == TEXT("IA_GuardMove"))
	{
		return Key == EKeys::W ? LOCTEXT("Forward", "Walk forward") : Key == EKeys::S ? LOCTEXT("Back", "Walk back")
			: Key == EKeys::A ? LOCTEXT("Left", "Walk left") : LOCTEXT("Right", "Walk right");
	}
	static const TMap<FString, FText> Names = {
		{ TEXT("IA_Sprint"), LOCTEXT("Sprint", "Sprint") }, { TEXT("IA_Aim"), LOCTEXT("Aim", "Aim") }, { TEXT("IA_Fire"), LOCTEXT("Fire", "Shoot") },
		{ TEXT("IA_Reload"), LOCTEXT("Reload", "Reload") }, { TEXT("IA_Interact"), LOCTEXT("Interact", "Use / repair") },
		{ TEXT("IA_Flashlight"), LOCTEXT("Flashlight", "Flashlight") }, { TEXT("IA_SwitchShoulder"), LOCTEXT("Shoulder", "Other shoulder") },
		{ TEXT("IA_GuardJump"), LOCTEXT("Jump", "Jump / vault") }, { TEXT("IA_Weapon1"), LOCTEXT("Weapon1", "Pistol") },
		{ TEXT("IA_Weapon2"), LOCTEXT("Weapon2", "Shotgun") }, { TEXT("IA_Weapon3"), LOCTEXT("Weapon3", "Third weapon") } };
	const FText* Found = Names.Find(Name);
	return Found ? *Found : FText::FromString(Name.Replace(TEXT("IA_"), TEXT("")));
}

void USettingsMenuWidget::BuildMenu(UVerticalBox* Column)
{
	UThirdShiftSettings* Saved = UThirdShiftSettings::Get();
	TitleText = AddLine(Column, TEXT("TitleText"), LOCTEXT("SettingsTitle", "SETTINGS"), 64);

	USizeBox* Window = WidgetTree->ConstructWidget<USizeBox>();
	Window->SetWidthOverride(900.f);
	Window->SetHeightOverride(560.f);
	UScrollBox* Scroll = WidgetTree->ConstructWidget<UScrollBox>();
	Scroll->SetScrollBarVisibility(ESlateVisibility::Collapsed);
	Scroll->SetAnimateWheelScrolling(true);
	Window->AddChild(Scroll);
	UVerticalBox* List = WidgetTree->ConstructWidget<UVerticalBox>();
	Scroll->AddChild(List);
	AddToColumn(Column, Window, 20.f);

	auto Percent = [](float V) { return FText::AsPercent(V); };
	Heading(WidgetTree, List, LOCTEXT("Sound", "SOUND AND VIEW"));
	AddSlider(List, LOCTEXT("Volume", "Volume"), 0.f, 1.f, Saved->Volume, [Saved](float V) { Saved->Volume = V; }, Percent);
	AddSlider(List, LOCTEXT("Look", "Look speed"), 0.2f, 3.f, Saved->LookSensitivity, [Saved](float V) { Saved->LookSensitivity = V; }, Percent);
	AddSlider(List, LOCTEXT("Fov", "Field of view"), 70.f, 110.f, Saved->FieldOfView, [Saved](float V) { Saved->FieldOfView = V; },
		[](float V) { return FText::Format(LOCTEXT("Degrees", "{0}\u00B0"), FText::AsNumber(FMath::RoundToInt32(V))); });
	InvertText = AddChoice(List, LOCTEXT("Invert", "Invert look up and down"), GET_FUNCTION_NAME_CHECKED(USettingsMenuWidget, HandleInvert));
	QualityText = AddChoice(List, LOCTEXT("Quality", "Picture quality"), GET_FUNCTION_NAME_CHECKED(USettingsMenuWidget, HandleQuality));
	WindowText = AddChoice(List, LOCTEXT("Window", "Window"), GET_FUNCTION_NAME_CHECKED(USettingsMenuWidget, HandleWindow));

	Heading(WidgetTree, List, LOCTEXT("Keys", "KEYS  (click one, then press the new key)"));
	for (const TSoftObjectPtr<UInputMappingContext>& Soft : RemapContexts)
	{
		const UInputMappingContext* Context = Soft.LoadSynchronous();
		if (!Context)
		{
			continue;
		}
		for (const FEnhancedActionKeyMapping& Mapping : Context->GetMappings())
		{
			// Controller buttons and the mouse movement stay as they are.
			if (!Mapping.Action || Mapping.Key.IsGamepadKey() || Mapping.Key.IsAxis2D() || Mapping.Key.IsAxis1D())
			{
				continue;
			}
			UTextBlock* Text = nullptr;
			UButton* Button = MakeButton(NAME_None, FText::GetEmpty(), 24.f, Text);
			UKeyLineClick* Click = NewObject<UKeyLineClick>(this);
			Click->Menu = this;
			Click->Line = KeyLines.Num();
			Button->OnClicked.AddUniqueDynamic(Click, &UKeyLineClick::Clicked);
			Clicks.Add(Click);
			SettingsRow(WidgetTree, List, KeyLineName(Mapping.Action, Mapping.Key), Button);
			KeyLines.Add({ Mapping.Action, Mapping.Key, Text });
		}
	}
	UTextBlock* Unused = nullptr;
	UButton* Reset = MakeButton(NAME_None, LOCTEXT("ResetKeys", "RESET KEYS"), 24.f, Unused);
	Reset->OnClicked.AddUniqueDynamic(this, &USettingsMenuWidget::HandleResetKeys);
	List->AddChildToVerticalBox(Reset)->SetPadding(FMargin(0.f, 18.f, 0.f, 0.f));
	UTextBlock* Pad = WidgetTree->ConstructWidget<UTextBlock>();
	SetFont(Pad, 18.f);
	Pad->SetText(LOCTEXT("PadHelp", "Controller: left stick walk, right stick look, LT aim, RT shoot, A jump, X use, B reload,\n"
		"L3 sprint, R3 shoulder, d-pad up flashlight, d-pad left/right weapons, LB/RB cameras, Start pause."));
	Pad->SetColorAndOpacity(FSlateColor(Dim));
	List->AddChildToVerticalBox(Pad)->SetPadding(FMargin(0.f, 22.f, 0.f, 0.f));

	UButton* Back = AddButton(Column, TEXT("BackButton"), LOCTEXT("Back", "BACK"), 34.f);
	Back->OnClicked.AddUniqueDynamic(this, &USettingsMenuWidget::GoBack);
	Refresh();
}

void USettingsMenuWidget::Refresh()
{
	const UThirdShiftSettings* Saved = UThirdShiftSettings::Get();
	if (InvertText.IsValid())
	{
		InvertText->SetText(Saved->bInvertY ? LOCTEXT("On", "ON") : LOCTEXT("Off", "OFF"));
	}
	if (const UGameUserSettings* Screen = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		static const FText Levels[] = { LOCTEXT("Low", "LOW"), LOCTEXT("Medium", "MEDIUM"), LOCTEXT("High", "HIGH"), LOCTEXT("Epic", "EPIC"), LOCTEXT("Cinematic", "CINEMATIC") };
		const int32 Level = Screen->GetOverallScalabilityLevel();
		if (QualityText.IsValid())
		{
			QualityText->SetText(Levels[0].IsEmpty() || Level < 0 || Level > 4 ? LOCTEXT("Custom", "CUSTOM") : Levels[Level]);
		}
		if (WindowText.IsValid())
		{
			const EWindowMode::Type Mode = Screen->GetFullscreenMode();
			WindowText->SetText(Mode == EWindowMode::Fullscreen ? LOCTEXT("Full", "FULLSCREEN") : Mode == EWindowMode::WindowedFullscreen ? LOCTEXT("Borderless", "BORDERLESS") : LOCTEXT("Windowed", "WINDOWED"));
		}
	}
	for (int32 i = 0; i < KeyLines.Num(); ++i)
	{
		if (KeyLines[i].Text.IsValid())
		{
			KeyLines[i].Text->SetText(i == Listening ? LOCTEXT("Press", "PRESS A KEY  (Esc: cancel)")
				: Saved->KeyFor(KeyLines[i].Action, KeyLines[i].Original).GetDisplayName());
		}
	}
}

void USettingsMenuWidget::HandleSlider(float)
{
	// One handler for all sliders: read them all. They are few.
	for (FSliderLine& Line : Sliders)
	{
		if (Line.Slider.IsValid())
		{
			const float Value = Line.Slider->GetValue();
			Line.Changed(Value);
			if (Line.Value.IsValid())
			{
				Line.Value->SetText(Line.Show(Value));
			}
		}
	}
	UThirdShiftSettings::Get()->Apply(this);
}

void USettingsMenuWidget::HandleInvert()
{
	UThirdShiftSettings* Saved = UThirdShiftSettings::Get();
	Saved->bInvertY = !Saved->bInvertY;
	Saved->Apply(this);
	Refresh();
}

void USettingsMenuWidget::HandleQuality()
{
	if (UGameUserSettings* Screen = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		Screen->SetOverallScalabilityLevel((FMath::Max(Screen->GetOverallScalabilityLevel(), 0) + 1) % 4);   // Low, medium, high, epic.
		Screen->ApplySettings(false);
	}
	Refresh();
}

void USettingsMenuWidget::HandleWindow()
{
	if (UGameUserSettings* Screen = GEngine ? GEngine->GetGameUserSettings() : nullptr)
	{
		const EWindowMode::Type Mode = Screen->GetFullscreenMode();
		Screen->SetFullscreenMode(Mode == EWindowMode::Fullscreen ? EWindowMode::WindowedFullscreen : Mode == EWindowMode::WindowedFullscreen ? EWindowMode::Windowed : EWindowMode::Fullscreen);
		Screen->ApplySettings(false);
	}
	Refresh();
}

void USettingsMenuWidget::HandleResetKeys()
{
	UThirdShiftSettings* Saved = UThirdShiftSettings::Get();
	Saved->Keys.Reset();
	Saved->Save();
	Saved->Apply(this);
	Listening = INDEX_NONE;
	Refresh();
}

void USettingsMenuWidget::StartListening(int32 Line)
{
	Listening = Line;
	Refresh();
}

void USettingsMenuWidget::SetKey(const FKey& Key)
{
	UThirdShiftSettings* Saved = UThirdShiftSettings::Get();
	const FKeyLine& Line = KeyLines[Listening];
	const FString Id = UThirdShiftSettings::MappingId(Line.Action, Line.Original);
	if (Key == Line.Original)
	{
		Saved->Keys.Remove(Id);
	}
	else
	{
		Saved->Keys.Add(Id, Key);
	}
	Listening = INDEX_NONE;
	Saved->Save();
	Saved->Apply(this);
	Refresh();
}

FReply USettingsMenuWidget::NativeOnKeyDown(const FGeometry& Geometry, const FKeyEvent& Event)
{
	const FKey Key = Event.GetKey();
	if (Listening != INDEX_NONE)
	{
		if (Key == EKeys::Escape)
		{
			Listening = INDEX_NONE;
			Refresh();
		}
		else if (!Key.IsGamepadKey())
		{
			SetKey(Key);
		}
		return FReply::Handled();
	}
	if (Key == EKeys::Escape || Key == EKeys::Gamepad_FaceButton_Right)
	{
		GoBack();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(Geometry, Event);
}

FReply USettingsMenuWidget::NativeOnMouseButtonDown(const FGeometry& Geometry, const FPointerEvent& Event)
{
	if (Listening != INDEX_NONE)
	{
		SetKey(Event.GetEffectingButton());
		return FReply::Handled();
	}
	return Super::NativeOnMouseButtonDown(Geometry, Event);
}

void USettingsMenuWidget::GoBack()
{
	UThirdShiftSettings::Get()->Save();
	RemoveFromParent();
	if (UMenuWidget* Before = Previous.Get())
	{
		Before->SetVisibility(ESlateVisibility::Visible);
		Before->TakeFocus();
	}
	else if (APlayerController* Controller = GetOwningPlayer())
	{
		Controller->SetInputMode(FInputModeGameOnly());
		Controller->SetShowMouseCursor(false);
	}
}

#undef LOCTEXT_NAMESPACE
