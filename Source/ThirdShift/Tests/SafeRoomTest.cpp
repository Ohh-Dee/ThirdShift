// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "AmmoBox.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnemySpawner.h"
#include "ExitDoor.h"
#include "EyeCarrier.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "LostPlace.h"
#include "ShiftEnemy.h"
#include "RoomVariant.h"
#include "SafeDoor.h"
#include "SafeRoom.h"
#include "ShiftEnemyController.h"
#include "ShiftManager.h"
#include "Supervisor.h"
#include "SuspicionComponent.h"
#include "TestWorld.h"

/** There is no floor in these tests, so nobody may fall. */
template <typename T>
static T* SpawnFloating(FTestWorld& World, const FVector& Location)
{
	T* Character = World.Spawn<T>(Location);
	Character->GetCharacterMovement()->GravityScale = 0.f;
	return Character;
}

/** The safe room asks for "the player", so the guard needs a player controller. */
static AGuardCharacter* SpawnPlayer(FTestWorld& World, const FVector& Location)
{
	AGuardCharacter* Guard = SpawnFloating<AGuardCharacter>(World, Location);
	World->GetFirstPlayerController() ? World->GetFirstPlayerController()->Possess(Guard) : World.Spawn<APlayerController>()->Possess(Guard);
	return Guard;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSafeRoomTest, "ThirdShift.SafeRoom.Doors", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSafeRoomTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	Manager->BreakIntervalMin = Manager->BreakIntervalMax = 1000.f;
	ASafeDoor* Door = World.Spawn<ASafeDoor>(FVector(300, 0, 0));
	ASafeRoom* Room = World.Spawn<ASafeRoom>(FVector(0, 0, 100));
	Room->Area->SetBoxExtent(FVector(290, 290, 150));
	Room->CalmTime = 2.f;
	World.BeginPlay();
	AGuardCharacter* Guard = SpawnPlayer(World, FVector(200, 0, 90));

	const float OpenDrain = Manager->GetDrainRate();
	TestTrue(TEXT("The button works from close by"), ISecurityInteractable::Execute_CanInteract(Door, Guard));
	ISecurityInteractable::Execute_Interact(Door, Guard);
	TestTrue(TEXT("A closed door costs power"), FMath::IsNearlyEqual(Manager->GetDrainRate(), OpenDrain + Manager->DoorDrain));
	World.Advance(1.f);
	TestTrue(TEXT("The door shuts"), Door->IsShut());
	TestTrue(TEXT("The slab is down"), FMath::IsNearlyZero(Door->Slab->GetRelativeLocation().Z));
	TestTrue(TEXT("Locked in"), ASafeRoom::IsPlayerLockedIn(World.Get()));
	TestFalse(TEXT("Not safe right away"), Room->bSafe);

	Manager->Suspicion->AddSuspicion(50.f);
	World.Advance(2.f);
	TestTrue(TEXT("Safe after the countdown"), Room->bSafe);
	TestEqual(TEXT("The suspicion is gone"), Manager->Suspicion->Suspicion, 0.f);

	// An enemy inside the room spoils it.
	AShiftEnemy* Enemy = SpawnFloating<AShiftEnemy>(World, FVector(-250, -250, 90));
	World.Advance(0.5f);
	TestFalse(TEXT("Not safe together with an enemy"), Room->bSafe);
	Enemy->Destroy();

	Manager->Power = 0.f;
	World.Advance(1.f);
	TestFalse(TEXT("A blackout opens the door"), Door->bClosed || Door->IsShut());
	TestFalse(TEXT("And the button is dead"), ISecurityInteractable::Execute_CanInteract(Door, Guard));
	TestFalse(TEXT("Not safe any more"), Room->bSafe);

	// The ammo box only offers itself when there is something to fill.
	AAmmoBox* Box = World.Spawn<AAmmoBox>(FVector(150, 0, 90));
	TestFalse(TEXT("No guns, so no ammo needed"), ISecurityInteractable::Execute_CanInteract(Box, Guard));
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSuspicionTest, "ThirdShift.Enemy.Suspicion", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSuspicionTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	Manager->Suspicion->DemiBossClass = ASupervisor::StaticClass();
	AEnemySpawner* Spawner = World.Spawn<AEnemySpawner>(FVector(5000, 0, 0));
	Spawner->bSpawnOnTimer = false;
	AEnemySpawner* Elsewhere = World.Spawn<AEnemySpawner>(FVector(50000, 0, 0));
	Elsewhere->bSpawnOnTimer = false;
	Elsewhere->bBossesComeHere = false;
	World.BeginPlay();

	AGuardCharacter* Guard = SpawnPlayer(World, FVector(400, 0, 90));
	AEyeCarrier* Carrier = SpawnFloating<AEyeCarrier>(World, FVector(0, 0, 90));
	const AShiftEnemyController* Brain = Carrier->GetController<AShiftEnemyController>();
	USuspicionComponent* Suspicion = Manager->Suspicion;

	World.Advance(3.f);
	TestTrue(TEXT("The eye stares at the player"), Carrier->bStaring);
	TestTrue(TEXT("The suspicion grows"), Suspicion->Suspicion > 10.f);
	TestEqual(TEXT("It does not hurt"), Guard->Health, 100.f);
	TestNull(TEXT("Nobody comes yet"), Suspicion->DemiBoss.Get());

	World.Advance(9.f);
	if (TestNotNull(TEXT("Full: the demi-boss comes"), Suspicion->DemiBoss.Get()))
	{
		TestTrue(TEXT("Not from a lost place"), FVector::Dist2D(Suspicion->DemiBoss->GetActorLocation(), Spawner->GetActorLocation()) < 400.f);
	}
	TestEqual(TEXT("The meter stays full while it hunts"), Suspicion->Suspicion, Suspicion->MaxSuspicion);

	Suspicion->CalmDown();
	TestNull(TEXT("Calm: it leaves"), Suspicion->DemiBoss.Get());
	TestEqual(TEXT("And the meter is empty"), Suspicion->Suspicion, 0.f);

	Carrier->GetController<AShiftEnemyController>()->Forget();
	TestTrue(TEXT("Forgetting ends the hunt"), Brain->State == EEnemyState::Wander && !Carrier->bStaring);
	Carrier->Destroy();
	Suspicion->AddSuspicion(30.f);
	World.Advance(Suspicion->DecayDelay + 5.f);
	TestTrue(TEXT("Unseen, the suspicion goes down"), Suspicion->Suspicion < 25.f);

	Manager->Power = 0.f;
	World.Advance(0.2f);
	Suspicion->AddSuspicion(200.f);
	TestNull(TEXT("No demi-boss in a blackout"), Suspicion->DemiBoss.Get());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FLostPlaceTest, "ThirdShift.Room.LostPlace", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FLostPlaceTest::RunTest(const FString&)
{
	FTestWorld World;
	ALostPlace* Place = World.Spawn<ALostPlace>(FVector(20000, 0, 140));
	Place->SetActorRotation(FRotator(0, 180, 0));
	AExitDoor* Exit = World.Spawn<AExitDoor>(FVector(20000, 500, 0));
	AActor* Spot = World.Spawn<AEnemySpawner>(FVector(21000, 300, 0)); // Any actor works as a spot.
	Cast<AEnemySpawner>(Spot)->bSpawnOnTimer = false;
	AEnemySpawner* Back = World.Spawn<AEnemySpawner>(FVector(-500, 200, 90));
	Back->bSpawnOnTimer = false;
	Place->ExitDoor = Exit;
	Place->ExitSpots = { Spot };
	Place->ReturnPoint = Back;
	Place->Spawners = { Back };
	Place->BossClass = ASupervisor::StaticClass();
	Place->BossDelay = 1.f;
	Place->ReinforceInterval = 0.8f;
	Back->MinPlayerDistance = 0.f;
	ARoomVariant* Room = World.Spawn<ARoomVariant>(FVector(390, 0, 0));
	World.BeginPlay();

	// The guard stands 150 cm in front of a panel that looks along +X.
	AGuardCharacter* Guard = SpawnPlayer(World, FVector(150, 20, 90));
	Place->Enter(Guard, FTransform(FVector(0, 0, 140)), 7, Room);
	TestNotNull(TEXT("The room came along"), Place->RoomCopy.Get());
	TestTrue(TEXT("Same spot in front of the other panel"), Guard->GetActorLocation().Equals(FVector(20000 - 150, -20, 90), 1.f));
	TestTrue(TEXT("The exit moved to its spot"), Exit->GetActorLocation().Equals(Spot->GetActorLocation(), 1.f));
	World.Advance(0.2f);
	TestTrue(TEXT("Still lost"), Place->Visitor == Guard);
	const TArray<AShiftEnemy*> Hunters = Back->GetAliveEnemies();
	TestTrue(TEXT("Somebody hunts"), Hunters.Num() > 0 && Hunters[0]->ChaseSpeed > 150.f);
	for (AShiftEnemy* Enemy : Hunters)
	{
		Enemy->Destroy();
	}
	TestNull(TEXT("No boss yet"), Place->Boss.Get());
	World.Advance(1.2f);
	TestNotNull(TEXT("Now he comes"), Place->Boss.Get());
	TestTrue(TEXT("New ones keep coming"), Back->GetAliveCount() > 0);

	Guard->SetActorLocation(Exit->GetActorLocation() + FVector(0, 0, 90));
	World.Advance(0.2f);
	TestNull(TEXT("Through the door, and out"), Place->Visitor.Get());
	TestNull(TEXT("The boss stays behind"), Place->Boss.Get());
	TestNull(TEXT("So does the copy of the room"), Place->RoomCopy.Get());
	TestTrue(TEXT("Back in the building"), Guard->GetActorLocation().Equals(Back->GetActorLocation(), 5.f));
	return true;
}

#endif
