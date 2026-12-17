// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "CameraOverlayWidget.h"
#include "Components/Button.h"
#include "MenuWidget.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "ThirdShiftSettings.h"
#include "Components/ProgressBar.h"
#include "Components/TextBlock.h"
#include "ShiftHUDWidget.h"
#include "ShiftManager.h"
#include "TestWorld.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShiftHUDTest, "ThirdShift.HUD.Widgets", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShiftHUDTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	World.BeginPlay();

	UShiftHUDWidget* HUD = CreateWidget<UShiftHUDWidget>(World.Get(), UShiftHUDWidget::StaticClass());
	const TSharedRef<SWidget> KeepHUD = HUD->TakeWidget(); // Builds it, as showing it on screen would.
	if (!TestNotNull(TEXT("Built-in layout exists"), HUD->PowerBar.Get()))
	{
		return false;
	}
	TestEqual(TEXT("Midnight"), HUD->ClockText->GetText().ToString(), FString(TEXT("12 AM")));

	Manager->Power = 50.f;
	World.Advance(0.1f);
	TestEqual(TEXT("Bar follows the power"), HUD->PowerBar->GetPercent(), 0.5f, 0.01f);
	TestEqual(TEXT("Text follows the power"), HUD->PowerText->GetText().ToString(), FString(TEXT("POWER 50%")));

	Manager->ElapsedTime = 161.f;
	World.Advance(0.1f);
	TestEqual(TEXT("Clock follows the time"), HUD->ClockText->GetText().ToString(), FString(TEXT("2 AM")));

	UCameraOverlayWidget* Overlay = CreateWidget<UCameraOverlayWidget>(World.Get(), UCameraOverlayWidget::StaticClass());
	const TSharedRef<SWidget> KeepOverlay = Overlay->TakeWidget();
	Overlay->SetCameraName(FText::FromString(TEXT("CAM 02")));
	UMainMenuWidget* MainMenu = CreateWidget<UMainMenuWidget>(World.Get(), UMainMenuWidget::StaticClass());
	const TSharedRef<SWidget> KeepMain = MainMenu->TakeWidget();
	TestTrue(TEXT("The main menu has its buttons"), MainMenu->StartButton && MainMenu->SeedBox && MainMenu->QuitButton);

	UPauseMenuWidget* Pause = CreateWidget<UPauseMenuWidget>(World.Get(), UPauseMenuWidget::StaticClass());
	const TSharedRef<SWidget> KeepPause = Pause->TakeWidget();
	TestEqual(TEXT("The pause menu shows the seed"), Pause->InfoText->GetText().ToString(), FString::Printf(TEXT("Seed %d"), Manager->ActiveSeed));
	TestTrue(TEXT("The pause menu has its buttons"), Pause->ResumeButton && Pause->RestartButton && Pause->MainMenuButton);
	TestEqual(TEXT("Camera name"), Overlay->CameraNameText->GetText().ToString(), FString(TEXT("CAM 02")));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSettingsKeysTest, "ThirdShift.UI.SettingsKeys", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSettingsKeysTest::RunTest(const FString&)
{
	UThirdShiftSettings* Settings = NewObject<UThirdShiftSettings>();
	UInputMappingContext* Context = NewObject<UInputMappingContext>();
	UInputAction* Jump = NewObject<UInputAction>(GetTransientPackage(), TEXT("IA_TestJump"));
	Context->MapKey(Jump, EKeys::SpaceBar);
	TestTrue(TEXT("Nothing changed: the original is used"), Settings->WithPlayerKeys(Context) == Context);
	Settings->Keys.Add(UThirdShiftSettings::MappingId(Jump, EKeys::SpaceBar), EKeys::C);
	const UInputMappingContext* Mine = Settings->WithPlayerKeys(Context);
	TestTrue(TEXT("A copy with the new key"), Mine != Context && Mine->GetMappings().Num() == 1 && Mine->GetMappings()[0].Key == EKeys::C);
	TestTrue(TEXT("The original asset stays as it is"), Context->GetMappings()[0].Key == EKeys::SpaceBar);

	FTestWorld World;
	World.BeginPlay();
	USettingsMenuWidget* Menu = CreateWidget<USettingsMenuWidget>(World.Get(), USettingsMenuWidget::StaticClass());
	const TSharedRef<SWidget> Keep = Menu->TakeWidget();
	TestNotNull(TEXT("The settings menu builds"), Menu->TitleText.Get());
	return true;
}

#endif
