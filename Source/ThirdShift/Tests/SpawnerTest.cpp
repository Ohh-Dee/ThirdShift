// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/DamageEvents.h"
#include "EnemySpawner.h"
#include "EngineUtils.h"
#include "ShiftEnemy.h"
#include "ShiftManager.h"
#include "TestWorld.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpawnerTest, "ThirdShift.Enemy.Spawner", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSpawnerTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	AEnemySpawner* Spawner = World.Spawn<AEnemySpawner>();
	Spawner->SpawnInterval = 2.f;
	Spawner->PowerOutInterval = 1.f;
	World.BeginPlay();

	TestEqual(TEXT("Empty at the start"), Spawner->GetAliveCount(), 0);
	World.Advance(2.1f);
	TestEqual(TEXT("One after the first interval"), Spawner->GetAliveCount(), 1);
	World.Advance(10.f);
	TestEqual(TEXT("Never more than MaxAlive"), Spawner->GetAliveCount(), 2);

	TActorIterator<AShiftEnemy> First(World.Get());
	First->TakeDamage(1000.f, FDamageEvent(), nullptr, nullptr);
	TestEqual(TEXT("The dead do not count"), Spawner->GetAliveCount(), 1);
	World.Advance(2.1f);
	TestEqual(TEXT("And are replaced"), Spawner->GetAliveCount(), 2);

	Manager->Power = 0.001f;              // The base drain is tiny now: 0.02 per second.
	World.Advance(0.2f);
	TestEqual(TEXT("A blackout adds two at once"), Spawner->GetAliveCount(), 4);
	World.Advance(5.f);
	TestEqual(TEXT("And raises the limit by two"), Spawner->GetAliveCount(), 4);
	return true;
}

#endif
