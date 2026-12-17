// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "CameraOverlayWidget.h"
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
	TestEqual(TEXT("Camera name"), Overlay->CameraNameText->GetText().ToString(), FString(TEXT("CAM 02")));
	return true;
}

#endif
