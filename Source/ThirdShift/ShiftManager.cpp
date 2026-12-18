// Third Shift

#include "ShiftManager.h"
#include "GuardCharacter.h"
#include "Components/CapsuleComponent.h"
#include "EnemySpawner.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/PlayerController.h"
#include "Kismet/GameplayStatics.h"
#include "RepairPanel.h"
#include "RoomVariant.h"
#include "SafeDoor.h"
#include "ShiftHUDWidget.h"
#include "ShiftLight.h"
#include "ShiftRoom.h"
#include "Supervisor.h"
#include "SurfaceGlow.h"
#include "SuspicionComponent.h"
#include "ThirdShift.h"
#include "TimerManager.h"

#define LOCTEXT_NAMESPACE "ShiftManager"

static constexpr int32 HoursInShift = 6;

AShiftManager::AShiftManager()
{
	PrimaryActorTick.bCanEverTick = true;
	HUDClass = UShiftHUDWidget::StaticClass();
	Suspicion = CreateDefaultSubobject<USuspicionComponent>(TEXT("Suspicion"));
}

AShiftManager* AShiftManager::GetShiftManager(const UObject* WorldContextObject)
{
	const UWorld* World = GEngine ? GEngine->GetWorldFromContextObject(WorldContextObject, EGetWorldErrorMode::ReturnNull) : nullptr;
	if (!World)
	{
		return nullptr;
	}
	TActorIterator<AShiftManager> First(World);
	return First ? *First : nullptr;
}

void AShiftManager::ApplyNight(int32 NewNight)
{
	Night = FMath::Clamp(NewNight, 1, 7);
	const float Later = Night - 1.f;
	// Night 7 with the defaults: breakers break and monsters come about twice as often, power drains 36 % faster.
	const float Sooner = 1.f / (1.f + HarderPerNight * Later * 2.f);
	BreakIntervalMin *= Sooner;
	BreakIntervalMax *= Sooner;
	BaseDrain *= 1.f + DrainPerNight * Later;
	for (TActorIterator<AEnemySpawner> It(GetWorld()); It; ++It)
	{
		It->SpawnInterval *= Sooner;
		It->MaxAlive += FMath::FloorToInt32(Later / 2.f); // One more monster at a time on nights 3, 5 and 7.
	}
	UE_LOG(LogThirdShift, Display, TEXT("Night %d: breakers every %.0f to %.0f s"), Night, BreakIntervalMin, BreakIntervalMax);
}

void AShiftManager::BeginPlay()
{
	Super::BeginPlay();

	// Seed 0 means "surprise me". The number we pick is kept and logged, so a good or
	// broken night can be replayed by typing it into Seed.
	// A seed from the menu goes before the one set in the level.
	const AGameModeBase* GameMode = GetWorld()->GetAuthGameMode();
	const int32 MenuSeed = GameMode ? UGameplayStatics::GetIntOption(GameMode->OptionsString, TEXT("Seed"), 0) : 0;
	const int32 WantedSeed = MenuSeed != 0 ? MenuSeed : Seed;
	ActiveSeed = WantedSeed != 0 ? WantedSeed : FMath::RandRange(1, 999999);
	UE_LOG(LogThirdShift, Display, TEXT("Shift started with seed %d"), ActiveSeed);
	ApplyNight(GameMode ? UGameplayStatics::GetIntOption(GameMode->OptionsString, TEXT("Night"), 1) : 1);
	// Tell the player which night it is, once he stands in the office.
	FTimerHandle NightMessage;
	GetWorldTimerManager().SetTimer(NightMessage, FTimerDelegate::CreateWeakLambda(this, [this]()
	{
		if (AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(this, 0)))
		{
			Guard->ShowMessage(FText::Format(NSLOCTEXT("ShiftManager", "Night", "NIGHT {0} OF 7"), Night), 4.f);
		}
	}), 1.5f, false);

	BreakStream.Initialize(ActiveSeed);
	for (TActorIterator<AShiftRoom> It(GetWorld()); It; ++It)
	{
		It->InitializeSeed(ActiveSeed);
	}

	if (RepairPanels.Num() == 0)
	{
		for (TActorIterator<ARepairPanel> It(GetWorld()); It; ++It)
		{
			RepairPanels.Add(*It);
		}
		// Actors are not always listed in the same order, and the seed picks by position in the list.
		RepairPanels.Sort([](const ARepairPanel& A, const ARepairPanel& B) { return A.GetName() < B.GetName(); });
	}

	Power = FMath::Clamp(Power, 0.f, MaxPower);
	ScheduleNextBreak();

	// A widget needs a real player on this PC to show it to. The automated tests have none.
	APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (HUDClass && Controller && Controller->GetLocalPlayer())
	{
		ShiftHUD = CreateWidget<UShiftHUDWidget>(Controller, HUDClass);
		ShiftHUD->AddToViewport();
	}
}

void AShiftManager::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	if (!bShiftOver)
	{
		TickPower(DeltaTime);
		TickClock(DeltaTime);
	}
}

float AShiftManager::GetDrainRate() const
{
	return BaseDrain + (bCamerasInUse ? CameraDrain : 0.f) + BrokenPanelDrain * GetBrokenPanelCount() + DoorDrain * GetClosedDoorCount();
}

int32 AShiftManager::GetClosedDoorCount() const
{
	int32 Count = 0;
	for (TActorIterator<ASafeDoor> It(GetWorld()); It; ++It)
	{
		Count += It->bClosed ? 1 : 0;
	}
	return Count;
}

int32 AShiftManager::GetBrokenPanelCount() const
{
	// Counted fresh each time, so the number can never get out of step with the real panels.
	int32 Count = 0;
	for (const ARepairPanel* Panel : RepairPanels)
	{
		Count += IsValid(Panel) && Panel->bIsBroken ? 1 : 0;
	}
	return Count;
}

void AShiftManager::TickPower(float DeltaTime)
{
	if (bPowerOut)
	{
		return;
	}

	// DeltaTime is the length of this frame. Multiplying by it drains the same amount per
	// second on a fast PC and on a slow one.
	Power = FMath::Max(0.f, Power - GetDrainRate() * DeltaTime);
	OnPowerChanged.Broadcast(Power, MaxPower);

	if (Power <= 0.f)
	{
		StartBlackout();
	}
}

void AShiftManager::StartBlackout()
{
	bPowerOut = true;
	GetWorldTimerManager().ClearTimer(BreakTimer); // With no power left, there is nothing more to break.
	UE_LOG(LogThirdShift, Display, TEXT("Power out at %s"), *GetClockText().ToString());
	UGameplayStatics::PlaySound2D(this, PowerOutSound);

	for (TActorIterator<ARoomVariant> It(GetWorld()); It; ++It)
	{
		SurfaceGlow::Set(*It, TEXT("Screen"), 0.f); // The monitors in the rooms.
	}
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (!It->ActorHasTag(BlackoutTag))
		{
			continue;
		}
		if (AShiftLight* Lamp = Cast<AShiftLight>(*It))
		{
			Lamp->SetPowered(Lamp->bEmergency); // Without power, a lamp also stops flickering and humming.
		}
		else
		{
			SurfaceGlow::SwitchOff(*It); // Normal lights and monitors.
		}
	}

	// The desk and the spawners listen to this.
	OnPowerOut.Broadcast();
	GetWorldTimerManager().SetTimer(SupervisorTimer, this, &AShiftManager::HandleSupervisorTimer, SupervisorDelay, false);
}

void AShiftManager::HandleSupervisorTimer()
{
	Suspicion->CalmDown(); // The demi-boss makes room for the real one.
	Supervisor = SpawnBoss(SupervisorClass);
	OnSupervisorSpawn.Broadcast();
}

ASupervisor* AShiftManager::SpawnBoss(TSubclassOf<ASupervisor> BossClass)
{
	if (!BossClass)
	{
		return nullptr;
	}

	// The farthest spawner, so he never appears in front of the player.
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	const AEnemySpawner* Best = nullptr;
	float BestDistance = -1.f;
	for (TActorIterator<AEnemySpawner> It(GetWorld()); It; ++It)
	{
		const float Distance = Player ? It->GetDistanceTo(Player) : 0.f;
		if (It->bBossesComeHere && Distance > BestDistance)
		{
			Best = *It;
			BestDistance = Distance;
		}
	}
	if (!Best)
	{
		UE_LOG(LogThirdShift, Warning, TEXT("The boss has no place to appear: this level has no enemy spawner."));
		return nullptr;
	}

	return SpawnBossAt(Best, BossClass);
}

ASupervisor* AShiftManager::SpawnBossAt(const AEnemySpawner* Spawner, TSubclassOf<ASupervisor> BossClass)
{
	// A spawner stands on the floor, a character's position is its middle.
	const float HalfHeight = GetDefault<ASupervisor>(BossClass)->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	ASupervisor* Boss = Spawner->GetWorld()->SpawnActor<ASupervisor>(BossClass, FTransform(Spawner->GetActorRotation(), Spawner->GetActorLocation() + FVector(0.f, 0.f, HalfHeight + 2.f)), Params);
	UE_LOG(LogThirdShift, Display, TEXT("%s is here"), *GetNameSafe(Boss));
	return Boss;
}

void AShiftManager::TickClock(float DeltaTime)
{
	ElapsedTime = FMath::Min(ElapsedTime + DeltaTime, ShiftLengthSeconds);

	const int32 Hour = GetHour();
	if (Hour != LastHour)
	{
		LastHour = Hour;
		OnClockChanged.Broadcast(GetClockText());
	}

	if (ElapsedTime >= ShiftLengthSeconds)
	{
		// The player can still win during a blackout. Only dying loses the game.
		EndShift();
		UE_LOG(LogThirdShift, Display, TEXT("6 AM: shift survived"));
		UGameplayStatics::PlaySound2D(this, WinSound);
		OnShiftWon.Broadcast();
	}
}

int32 AShiftManager::GetHour() const
{
	return FMath::Clamp(FMath::FloorToInt32(ElapsedTime / ShiftLengthSeconds * HoursInShift), 0, HoursInShift);
}

FText AShiftManager::GetClockText() const
{
	const int32 Hour = GetHour();
	return FText::Format(LOCTEXT("Clock", "{0} AM"), FText::AsNumber(Hour == 0 ? 12 : Hour));
}

void AShiftManager::EndShift()
{
	bShiftOver = true;
	GetWorldTimerManager().ClearTimer(BreakTimer);
	GetWorldTimerManager().ClearTimer(SupervisorTimer);
}

void AShiftManager::ScheduleNextBreak()
{
	const float Delay = BreakStream.FRandRange(BreakIntervalMin, FMath::Max(BreakIntervalMin, BreakIntervalMax));
	GetWorldTimerManager().SetTimer(BreakTimer, this, &AShiftManager::HandleBreakTimer, Delay, false);
}

void AShiftManager::HandleBreakTimer()
{
	BreakRandomPanel();
	ScheduleNextBreak();
}

void AShiftManager::BreakRandomPanel()
{
	TArray<ARepairPanel*> Working;
	for (ARepairPanel* Panel : RepairPanels)
	{
		if (IsValid(Panel) && !Panel->bIsBroken)
		{
			Working.Add(Panel);
		}
	}
	if (Working.Num() == 0)
	{
		return; // Everything is broken already.
	}

	// The moving room's breaker is the heart of the game, so it must break several times a night. Its turns are
	// spread over the night: the first a minute in, the last well before 6 AM. If it is due and still working, it goes now.
	const int32 Due = FMath::Clamp(FMath::FloorToInt32(ElapsedTime / (ShiftLengthSeconds * 0.9f) * MinRoomPanelBreaks + 0.6f), 0, MinRoomPanelBreaks);
	ARepairPanel* Panel = nullptr;
	for (ARepairPanel* Candidate : Working)
	{
		if (Candidate->ShiftRoomToTrigger && RoomPanelBreaks < Due)
		{
			Panel = Candidate;
		}
	}
	if (!Panel)
	{
		// Otherwise a weighted draw: imagine each panel as a slice of a wheel, the room's slice is wider.
		float Total = 0.f;
		for (const ARepairPanel* Candidate : Working)
		{
			Total += Candidate->ShiftRoomToTrigger ? RoomPanelWeight : 1.f;
		}
		float Pick = BreakStream.FRandRange(0.f, Total);
		for (ARepairPanel* Candidate : Working)
		{
			Pick -= Candidate->ShiftRoomToTrigger ? RoomPanelWeight : 1.f;
			Panel = Candidate;
			if (Pick <= 0.f)
			{
				break;
			}
		}
	}
	RoomPanelBreaks += Panel->ShiftRoomToTrigger ? 1 : 0;
	Panel->BreakPanel();
	OnPanelBroken.Broadcast(Panel);
}

#undef LOCTEXT_NAMESPACE
