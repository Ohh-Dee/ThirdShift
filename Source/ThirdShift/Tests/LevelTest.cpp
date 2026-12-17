// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS && WITH_EDITOR

#include "Engine/DamageEvents.h"
#include "EngineUtils.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "NavMesh/RecastNavMesh.h"
#include "NavigationPath.h"
#include "NavigationSystem.h"
#include "Perception/AISense_Hearing.h"
#include "RepairPanel.h"
#include "SecurityCamera.h"
#include "SecurityDesk.h"
#include "Components/AudioComponent.h"
#include "ShiftLight.h"
#include "ShiftEnemy.h"
#include "ShiftManager.h"
#include "ShiftRoom.h"
#include "Supervisor.h"
#include "Tests/AutomationCommon.h"
#include "Components/TextBlock.h"
#include "MenuWidget.h"
#include "ThirdShiftGameMode.h"
#include "ThirdShiftPlayerController.h"

/** Can something walk from A to B right now? */
static bool CanWalk(UWorld* World, const FVector& From, const FVector& To)
{
	const UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(World, From, To);
	return Path && Path->IsValid() && !Path->IsPartial();
}

template <typename T>
static T* FindFirst(UWorld* World)
{
	return Cast<T>(UGameplayStatics::GetActorOfClass(World, T::StaticClass()));
}

/** Where the player stands to repair the panel in the shift room. */
static const FVector AtShiftPanel(2000, 500, 0);

// Plays the real test level. Each step runs, then the game continues for a while before the next one.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSystemsLevelTest, "ThirdShift.Level.Systems", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSystemsLevelTest::RunTest(const FString&)
{
	// Places in L_Night_Systems, see Tools/Unreal/build_systems_level.py.
	static const FVector Hub(800, 600, 0), InShiftRoom(2000, 800, 0), Corridor(1500, 1350, 0);
	static TWeakObjectPtr<AShiftEnemy> Enemy;
	static float StartDistance = 0.f;
	static int32 StartVariant;
	static int32 EndedSeed = 0;
	StartVariant = INDEX_NONE;

	AutomationOpenMap(TEXT("/Game/ThirdShift/Maps/L_Night_Systems"));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(3.f));

	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		const AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(World, 0));
		const AShiftManager* Manager = AShiftManager::GetShiftManager(World);
		const ASecurityDesk* Desk = FindFirst<ASecurityDesk>(World);
		AShiftRoom* Room = FindFirst<AShiftRoom>(World);
		if (!TestNotNull(TEXT("Guard"), Guard) || !TestNotNull(TEXT("Manager"), Manager) || !TestNotNull(TEXT("Desk"), Desk) || !TestNotNull(TEXT("Shift room"), Room))
		{
			return true;
		}
		TestTrue(TEXT("The guard stands on the floor"), FMath::IsNearlyEqual(Guard->GetActorLocation().Z, 90.f, 5.f));
		TestNotNull(TEXT("The guard holds a weapon"), Guard->GetEquippedWeapon());
		TestTrue(TEXT("The guard has a body"), Guard->GetMesh()->GetSkeletalMeshAsset() != nullptr);
		TestNotNull(TEXT("HUD on screen"), Manager->ShiftHUD.Get());
		TestEqual(TEXT("Three panels"), Manager->RepairPanels.Num(), 3);
		TestEqual(TEXT("Three cameras"), Desk->Cameras.Num(), 3);
		TestEqual(TEXT("Four variants"), Room->Variants.Num(), 4);

		TestTrue(TEXT("The manager has its sounds"), Manager->PowerOutSound && Manager->WinSound);
		TestTrue(TEXT("The shift room has its sounds"), Room->ShiftSound && Room->DoorSound);
		TestTrue(TEXT("The panels have their sounds"), Manager->RepairPanels.Num() > 0 && Manager->RepairPanels[0]->BreakSound && Manager->RepairPanels[0]->RepairBeep && Manager->RepairPanels[0]->RepairedSound);
		TestNotNull(TEXT("The desk has its sound"), Desk->CameraSwitchSound.Get());
		const AShiftLight* Lamp = FindFirst<AShiftLight>(World);
		TestTrue(TEXT("The lamps hum"), Lamp && Lamp->Hum->Sound != nullptr);

		const ARecastNavMesh* NavMesh = FindFirst<ARecastNavMesh>(World);
		if (TestNotNull(TEXT("NavMesh"), NavMesh))
		{
			TestTrue(TEXT("NavMesh is dynamic"), NavMesh->GetRuntimeGenerationMode() == ERuntimeGenerationType::Dynamic);
		}
		TestTrue(TEXT("Normal room: the way back is open"), CanWalk(World, InShiftRoom, Hub));

		// Break and repair the panel in the shift room, as the player would.
		for (TActorIterator<ARepairPanel> It(World); It; ++It)
		{
			if (It->ShiftRoomToTrigger)
			{
				It->BreakPanel();
				It->RepairTime = 0.01f;
				It->MaxRepairDistance = 100000.f;
				ISecurityInteractable::Execute_Interact(*It, const_cast<AGuardCharacter*>(Guard));
			}
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.f)); // Time to rebuild the NavMesh.

	// "There is always a way back": check it in every version of the room, from the panel to the hub.
	// The last one shown is 1, the wrong office, which the next step needs.
	for (const int32 Index : { 0, 2, 3, 1 })
	{
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([Index]()
		{
			if (AShiftRoom* Room = FindFirst<AShiftRoom>(AutomationCommon::GetAnyGameWorld()))
			{
				StartVariant = StartVariant == INDEX_NONE ? Room->CurrentVariantIndex : StartVariant;
				Room->ShowVariant(Index);
			}
			return true;
		}));
		ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(2.f));
		ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this, Index]()
		{
			TestTrue(FString::Printf(TEXT("Way back from room version %d"), Index), CanWalk(AutomationCommon::GetAnyGameWorld(), AtShiftPanel, Hub));
			return true;
		}));
	}

	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		const AShiftRoom* Room = FindFirst<AShiftRoom>(World);
		if (!Room)
		{
			return true;
		}
		TestNotEqual(TEXT("The repair changed the room"), StartVariant, 0);
		TestTrue(TEXT("Wrong room: there is still a way back"), CanWalk(World, InShiftRoom, Hub));

		// Straight through the old door it is 400 cm. Now the way leads through the corridor.
		const UNavigationPath* Path = UNavigationSystemV1::FindPathToLocationSynchronously(World, InShiftRoom, FVector(1500, 800, 0));
		TestTrue(TEXT("The old door is a wall now"), Path && Path->GetPathLength() > 1000.f);

		FActorSpawnParameters Params;
		Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
		Enemy = World->SpawnActor<AShiftEnemy>(AShiftEnemy::StaticClass(), FTransform(Corridor + FVector(0, 0, 92)), Params);
		Enemy->WalkSpeed = 300.f;
		Enemy->SetChasing(false);
		StartDistance = FVector::Dist2D(Enemy->GetActorLocation(), Hub);
		UAISense_Hearing::ReportNoiseEvent(World, Hub, 1.f, UGameplayStatics::GetPlayerPawn(World, 0), 5000.f, TEXT("Sprint"));
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(4.f));

	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();

		// Pause and continue.
		if (AThirdShiftPlayerController* Controller = Cast<AThirdShiftPlayerController>(World->GetFirstPlayerController()); TestNotNull(TEXT("Our player controller"), Controller))
		{
			Controller->SetNightPaused(true);
			TestTrue(TEXT("Paused, with a menu"), World->IsPaused() && Controller->PauseMenu && Controller->bShowMouseCursor);
			Controller->SetNightPaused(false);
			TestTrue(TEXT("Running again"), !World->IsPaused() && !Controller->PauseMenu && !Controller->bShowMouseCursor);
		}

		if (TestTrue(TEXT("Enemy exists"), Enemy.IsValid()))
		{
			const float Distance = FVector::Dist2D(Enemy->GetActorLocation(), Hub);
			TestTrue(FString::Printf(TEXT("The enemy walks toward the noise (%.0f to %.0f)"), StartDistance, Distance), Distance < StartDistance - 200.f);
		}
		if (AGuardCharacter* Guard = Cast<AGuardCharacter>(UGameplayStatics::GetPlayerPawn(World, 0)))
		{
			Guard->TakeDamage(1000.f, FDamageEvent(), nullptr, nullptr);
			const AThirdShiftGameMode* GameMode = World->GetAuthGameMode<AThirdShiftGameMode>();
			TestTrue(TEXT("Dying loses the night"), GameMode && GameMode->Result == ENightResult::Lost);
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(3.5f));

	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		AThirdShiftGameMode* GameMode = World->GetAuthGameMode<AThirdShiftGameMode>();
		if (GameMode && TestNotNull(TEXT("End screen"), GameMode->EndScreen.Get()))
		{
			TestEqual(TEXT("It is the lose screen"), GameMode->EndScreen->TitleText->GetText().ToString(), FString(TEXT("YOU DIED")));
			TestFalse(TEXT("The main menu is set"), GameMode->MainMenuLevel.IsNull());
			EndedSeed = AShiftManager::GetShiftManager(World)->ActiveSeed;
			GameMode->RestartNight(true);
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(4.f));

	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		UWorld* World = AutomationCommon::GetAnyGameWorld();
		AShiftManager* Manager = AShiftManager::GetShiftManager(World);
		const AThirdShiftGameMode* GameMode = World->GetAuthGameMode<AThirdShiftGameMode>();
		if (TestNotNull(TEXT("The level started again"), Manager))
		{
			TestEqual(TEXT("The same night again has the same seed"), Manager->ActiveSeed, EndedSeed);
			TestTrue(TEXT("It is a fresh night"), GameMode && GameMode->Result == ENightResult::Playing && Manager->ElapsedTime < 10.f);
			Manager->SupervisorDelay = 0.1f;
			Manager->Power = 0.f;
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(1.f));

	// He is tall. Put him in the shift room and see if he fits through its door on his way to the player.
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		const AShiftManager* Manager = AShiftManager::GetShiftManager(AutomationCommon::GetAnyGameWorld());
		if (Manager && TestNotNull(TEXT("The Supervisor comes in the blackout"), Manager->Supervisor.Get()))
		{
			Manager->Supervisor->TeleportTo(InShiftRoom + FVector(-100, 0, 104), FRotator(0, 180, 0));
		}
		return true;
	}));
	ADD_LATENT_AUTOMATION_COMMAND(FWaitLatentCommand(12.f));
	ADD_LATENT_AUTOMATION_COMMAND(FFunctionLatentCommand([this]()
	{
		const AShiftManager* Manager = AShiftManager::GetShiftManager(AutomationCommon::GetAnyGameWorld());
		if (Manager && Manager->Supervisor)
		{
			const float X = Manager->Supervisor->GetActorLocation().X;
			TestTrue(FString::Printf(TEXT("The Supervisor fits through a door (he is at x = %.0f)"), X), X < 1500.f);
		}
		return true;
	}));
	return true;
}

#endif
