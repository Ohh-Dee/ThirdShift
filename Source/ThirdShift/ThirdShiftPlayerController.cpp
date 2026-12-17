// Third Shift

#include "ThirdShiftPlayerController.h"
#include "Components/InputComponent.h"
#include "MenuWidget.h"
#include "ThirdShiftGameMode.h"

AThirdShiftPlayerController::AThirdShiftPlayerController()
{
	PauseMenuClass = UPauseMenuWidget::StaticClass();
}

void AThirdShiftPlayerController::SetupInputComponent()
{
	Super::SetupInputComponent();
	// Inside the editor, Escape stops Play. P works in both places.
	InputComponent->BindKey(EKeys::Escape, IE_Pressed, this, &AThirdShiftPlayerController::HandlePauseKey);
	InputComponent->BindKey(EKeys::P, IE_Pressed, this, &AThirdShiftPlayerController::HandlePauseKey);
	InputComponent->BindKey(EKeys::Gamepad_Special_Right, IE_Pressed, this, &AThirdShiftPlayerController::HandlePauseKey);   // Start

}

void AThirdShiftPlayerController::HandlePauseKey()
{
	SetNightPaused(true); // The menu itself listens to the same keys to close again.
}

void AThirdShiftPlayerController::SetNightPaused(bool bPause)
{
	if (!bPause)
	{
		if (PauseMenu)
		{
			PauseMenu->Close();
			PauseMenu = nullptr;
			SetPause(false);
		}
		return;
	}

	const AThirdShiftGameMode* GameMode = GetWorld()->GetAuthGameMode<AThirdShiftGameMode>();
	if (PauseMenu || !PauseMenuClass || !GetLocalPlayer() || (GameMode && GameMode->Result != ENightResult::Playing))
	{
		return;
	}
	SetPause(true);
	PauseMenu = CreateWidget<UPauseMenuWidget>(this, PauseMenuClass);
	PauseMenu->Open();
}
