// Third Shift

#include "ThirdShiftGameMode.h"
#include "Engine/Engine.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftManager.h"
#include "ThirdShift.h"
#include "TimerManager.h"

AThirdShiftGameMode::AThirdShiftGameMode()
{
	DefaultPawnClass = AGuardCharacter::StaticClass();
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
	OnNightEnded.Broadcast(Result);

	// The win and lose screens come in 4.3. Until then, a plain message on the screen.
	if (GEngine)
	{
		GEngine->AddOnScreenDebugMessage(INDEX_NONE, RestartDelay, FColor::White,
			Result == ENightResult::Won ? TEXT("6 AM - SHIFT SURVIVED") : TEXT("YOU DIED"), true, FVector2D(2.f, 2.f));
	}
	FTimerHandle Timer;
	GetWorldTimerManager().SetTimer(Timer, this, &AThirdShiftGameMode::RestartNight, RestartDelay, false);
}

void AThirdShiftGameMode::RestartNight()
{
	UGameplayStatics::OpenLevel(this, FName(*UGameplayStatics::GetCurrentLevelName(this)));
}
