// Third Shift

#include "ThirdShiftGameMode.h"
#include "NightProgress.h"
#include "GuardCharacter.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "MenuWidget.h"
#include "ShiftManager.h"
#include "ThirdShift.h"
#include "ThirdShiftPlayerController.h"
#include "TimerManager.h"

AThirdShiftGameMode::AThirdShiftGameMode()
{
	DefaultPawnClass = AGuardCharacter::StaticClass();
	PlayerControllerClass = AThirdShiftPlayerController::StaticClass();
	EndScreenClass = UEndScreenWidget::StaticClass();
}

void AThirdShiftGameMode::BeginPlay()
{
	Super::BeginPlay();

	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->OnShiftWon.AddDynamic(this, &AThirdShiftGameMode::HandleShiftWon);
	}
	else
	{
		UE_LOG(LogThirdShift, Warning, TEXT("This level has no shift manager, so the night never ends."));
	}
}

void AThirdShiftGameMode::SetPlayerDefaults(APawn* PlayerPawn)
{
	Super::SetPlayerDefaults(PlayerPawn);

	// Runs each time the player gets a body.
	if (AGuardCharacter* Guard = Cast<AGuardCharacter>(PlayerPawn))
	{
		Guard->OnDied.AddUniqueDynamic(this, &AThirdShiftGameMode::HandleGuardDied);
	}
}

void AThirdShiftGameMode::HandleShiftWon()
{
	EndNight(ENightResult::Won);
}

void AThirdShiftGameMode::HandleGuardDied()
{
	EndNight(ENightResult::Lost);
}

void AThirdShiftGameMode::EndNight(ENightResult NewResult)
{
	if (Result != ENightResult::Playing)
	{
		return; // Dying one second after 6 AM is still a win.
	}
	Result = NewResult;

	if (AShiftManager* Manager = AShiftManager::GetShiftManager(this))
	{
		Manager->EndShift(); // Stops the clock, so a dead guard cannot win.
	}
	UE_LOG(LogThirdShift, Display, TEXT("Night ended: %s"), Result == ENightResult::Won ? TEXT("WON") : TEXT("LOST"));
	if (Result == ENightResult::Won && GetNight() > 0)
	{
		// On to the next night. After the last one, the week starts again.
		UNightProgress::Store(GetNight() >= UNightProgress::LastNight ? 1 : GetNight() + 1);
	}
	OnNightEnded.Broadcast(Result);

	float Delay = EndScreenDelay;
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	if (Result == ENightResult::Won)
	{
		// Nobody should die behind the win screen. The world fades to black, a moment of silence, and only then the words.
		if (Player)
		{
			Player->SetCanBeDamaged(false);
			if (Controller)
			{
				Player->DisableInput(Controller);
			}
		}
		if (Controller && Controller->PlayerCameraManager)
		{
			Controller->PlayerCameraManager->StartCameraFade(0.f, 1.f, WinFadeTime, FLinearColor::Black, true, true);
		}
		Delay = WinFadeTime + WinBlackTime;
	}
	else if (const AGuardCharacter* Guard = Cast<AGuardCharacter>(Player))
	{
		Delay += Guard->GetJumpScareLength(); // Let the close-up of the killer finish first.
	}
	FTimerHandle Timer;
	GetWorldTimerManager().SetTimer(Timer, this, &AThirdShiftGameMode::ShowEndScreen, Delay, false);
}

void AThirdShiftGameMode::ShowEndScreen()
{
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (EndScreenClass && Controller && Controller->GetLocalPlayer())
	{
		EndScreen = CreateWidget<UEndScreenWidget>(Controller, EndScreenClass);
		EndScreen->Open();
	}
}

void AThirdShiftGameMode::GiveControlsBack() const
{
	// The next level does not change this by itself, and the guard needs the mouse.
	if (APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		Controller->SetInputMode(FInputModeGameOnly());
		Controller->SetShowMouseCursor(false);
	}
}

void AThirdShiftGameMode::RestartNight(bool bSameSeed)
{
	GiveControlsBack();
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	// "Options" travel along to the next level. The shift manager reads the seed from there.
	FString Options = bSameSeed && Manager ? FString::Printf(TEXT("Seed=%d?"), Manager->ActiveSeed) : FString();
	// Same seed = the same night again. Otherwise the night the save says: the next one after a win, this one after dying.
	Options += FString::Printf(TEXT("Night=%d"), bSameSeed && Manager ? Manager->Night : UNightProgress::Load());
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)), true, Options);
}

int32 AThirdShiftGameMode::GetNight() const
{
	const AShiftManager* Manager = AShiftManager::GetShiftManager(this);
	return Manager ? Manager->Night : 0;
}

void AThirdShiftGameMode::OpenMainMenu()
{
	if (MainMenuLevel.IsNull())
	{
		UE_LOG(LogThirdShift, Warning, TEXT("There is no main menu. Set Main Menu Level in the game mode."));
		return;
	}
	UGameplayStatics::OpenLevelBySoftObjectPtr(this, MainMenuLevel);
}
