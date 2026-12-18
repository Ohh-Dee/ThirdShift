// Third Shift

#include "MainMenuGameMode.h"
#include "NightProgress.h"
#include "Camera/CameraActor.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "MenuWidget.h"
#include "ThirdShift.h"

AMainMenuGameMode::AMainMenuGameMode()
{
	DefaultPawnClass = nullptr;
	MenuClass = UMainMenuWidget::StaticClass();
}

void AMainMenuGameMode::BeginPlay()
{
	Super::BeginPlay();

	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (!Controller || !Controller->GetLocalPlayer() || !MenuClass)
	{
		return;
	}
	if (AActor* Camera = UGameplayStatics::GetActorOfClass(this, ACameraActor::StaticClass()))
	{
		Controller->SetViewTarget(Camera);
	}
	Menu = CreateWidget<UMainMenuWidget>(Controller, MenuClass);
	Menu->Open();
}

void AMainMenuGameMode::StartNight(int32 Seed)
{
	if (NightLevel.IsNull())
	{
		UE_LOG(LogThirdShift, Warning, TEXT("The menu does not know which level to start. Set Night Level in its game mode."));
		return;
	}
	if (APlayerController* Controller = GetWorld()->GetFirstPlayerController())
	{
		// The next level does not change this by itself, and the guard needs the mouse.
		Controller->SetInputMode(FInputModeGameOnly());
		Controller->SetShowMouseCursor(false);
	}
	const FString Options = FString::Printf(TEXT("%sNight=%d"), Seed > 0 ? *FString::Printf(TEXT("Seed=%d?"), Seed) : TEXT(""), UNightProgress::Load());
	UGameplayStatics::OpenLevelBySoftObjectPtr(this, NightLevel, true, Options);
}
