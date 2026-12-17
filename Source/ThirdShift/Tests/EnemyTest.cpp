// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/DamageEvents.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GuardCharacter.h"
#include "Perception/AISense_Hearing.h"
#include "ShiftEnemy.h"
#include "ShiftEnemyController.h"
#include "EnemySpawner.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Mannequin.h"
#include "ShiftManager.h"
#include "Supervisor.h"
#include "TestWorld.h"

static FPointDamageEvent HitOnBone(FName Bone)
{
	FPointDamageEvent Event;
	Event.HitInfo.BoneName = Bone;
	return Event;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEnemyHealthTest, "ThirdShift.Enemy.Health", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FEnemyHealthTest::RunTest(const FString&)
{
	FTestWorld World;
	World.BeginPlay();

	AShiftEnemy* Enemy = World.Spawn<AShiftEnemy>();
	Enemy->TakeDamage(2.f, HitOnBone(TEXT("spine_03")), nullptr, nullptr);
	TestEqual(TEXT("A body shot does normal damage"), Enemy->Health, 4.f);
	TestFalse(TEXT("Still alive"), Enemy->IsDead());
	Enemy->TakeDamage(2.f, HitOnBone(TEXT("head")), nullptr, nullptr);
	TestTrue(TEXT("A headshot kills"), Enemy->IsDead());
	TestNull(TEXT("A dead enemy stops thinking"), Enemy->GetController());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEnemyBrainTest, "ThirdShift.Enemy.Brain", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FEnemyBrainTest::RunTest(const FString&)
{
	FTestWorld World;
	World.BeginPlay();

	// The guard stands behind the enemy, out of sight.
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(-600, 0, 0));
	Guard->GetCharacterMovement()->GravityScale = 0.f;
	AShiftEnemy* Enemy = World.Spawn<AShiftEnemy>();
	Enemy->GetCharacterMovement()->GravityScale = 0.f;
	AShiftEnemyController* Brain = Enemy->GetController<AShiftEnemyController>();
	if (!TestNotNull(TEXT("Has a brain"), Brain))
	{
		return false;
	}

	World.Advance(1.f);
	TestTrue(TEXT("Wanders when nothing happens"), Brain->State == EEnemyState::Wander);

	Brain->IgnoredNoises = { TEXT("Gunfire") };
	UAISense_Hearing::ReportNoiseEvent(World.Get(), Guard->GetActorLocation(), 1.f, Guard, 3500.f, TEXT("Gunfire"));
	World.Advance(0.5f);
	TestTrue(TEXT("Ignored noises do nothing (the Supervisor)"), Brain->State == EEnemyState::Wander);

	UAISense_Hearing::ReportNoiseEvent(World.Get(), Guard->GetActorLocation(), 1.f, Guard, 300.f, TEXT("Sprint"));
	World.Advance(0.5f);
	TestTrue(TEXT("Too far away to hear"), Brain->State == EEnemyState::Wander);

	UAISense_Hearing::ReportNoiseEvent(World.Get(), Guard->GetActorLocation(), 1.f, Guard, 900.f, TEXT("Sprint"));
	World.Advance(0.5f);
	TestTrue(TEXT("Hears sprinting and goes to look"), Brain->State == EEnemyState::Investigate);

	Guard->SetActorLocation(FVector(600, 0, 0));
	World.Advance(2.f);
	TestTrue(TEXT("Sees the guard and chases"), Brain->State == EEnemyState::Chase);

	Guard->SetActorLocation(FVector(100, 0, 0));
	World.Advance(0.3f);
	TestEqual(TEXT("The first swing has not landed yet"), Guard->Health, 100.f);
	World.Advance(0.6f);
	TestEqual(TEXT("The first hit"), Guard->Health, 80.f);
	World.Advance(10.f);
	TestTrue(TEXT("Keeps attacking until the guard is dead"), Guard->IsDead());
	World.Advance(1.f);
	TestTrue(TEXT("Then loses interest"), Brain->State != EEnemyState::Chase);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSupervisorTest, "ThirdShift.Enemy.Supervisor", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSupervisorTest::RunTest(const FString&)
{
	FTestWorld World;
	AShiftManager* Manager = World.Spawn<AShiftManager>();
	Manager->SupervisorClass = ASupervisor::StaticClass();
	Manager->SupervisorDelay = 3.f;
	AEnemySpawner* Spawner = World.Spawn<AEnemySpawner>(FVector(2000, 0, 0));
	Spawner->bSpawnOnTimer = false;
	Spawner->PowerOutExtra = 0;
	World.BeginPlay();

	Manager->Power = 0.f;
	World.Advance(1.f);
	TestNull(TEXT("Not right after the blackout"), Manager->Supervisor.Get());
	World.Advance(3.f);
	ASupervisor* Boss = Manager->Supervisor;
	if (!TestNotNull(TEXT("Then he comes"), Boss))
	{
		return false;
	}
	TestTrue(TEXT("At the spawner"), FVector::Dist2D(Boss->GetActorLocation(), Spawner->GetActorLocation()) < 200.f);
	const AShiftEnemyController* Brain = Boss->GetController<ASupervisorController>();
	TestTrue(TEXT("Gunfire does not attract him"), Brain && Brain->IgnoredNoises.Contains(TEXT("Gunfire")));

	for (int32 i = 0; i < 3; ++i)
	{
		Boss->TakeDamage(2.f, HitOnBone(TEXT("head")), nullptr, nullptr);
	}
	TestTrue(TEXT("Three headshots stun him"), Boss->IsStunned());
	TestFalse(TEXT("But do not kill him"), Boss->IsDead());
	World.Advance(Boss->StunTime + 0.5f);
	TestFalse(TEXT("He gets up again"), Boss->IsStunned());
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FClipboardTest, "ThirdShift.Enemy.Clipboard", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FClipboardTest::RunTest(const FString&)
{
	FTestWorld World;
	World.BeginPlay();

	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(1500, 0, 90));
	Guard->GetCharacterMovement()->GravityScale = 0.f;
	APlayerController* Player = World.Spawn<APlayerController>();
	Player->Possess(Guard);

	auto Make = [&World](float Y)
	{
		ASupervisor* Boss = World.Get()->SpawnActorDeferred<ASupervisor>(ASupervisor::StaticClass(), FTransform(FVector(0, Y, 90)));
		Boss->bClipboardRules = true;
		Boss->WritingTime = FVector2D(1.f, 1.f);
		Boss->LoweredTime = 2.f;
		Boss->FinishSpawning(FTransform(FVector(0, Y, 90)));
		Boss->GetCharacterMovement()->GravityScale = 0.f;
		return Boss;
	};

	ASupervisor* Calm = Make(0.f);
	TestTrue(TEXT("Starts writing"), Calm->GetMood() == ESupervisorMood::Writing);
	Calm->TakeDamage(2.f, HitOnBone(TEXT("head")), nullptr, nullptr);
	TestTrue(TEXT("Shot while writing: furious"), Calm->GetMood() == ESupervisorMood::Furious);
	TestFalse(TEXT("And not dazed"), Calm->IsStunned());
	Calm->Destroy();

	ASupervisor* Lowered = Make(400.f);
	World.Advance(1.5f);
	TestTrue(TEXT("Lowers the clipboard after writing"), Lowered->GetMood() == ESupervisorMood::Lowered);
	Lowered->TakeDamage(2.f, HitOnBone(TEXT("spine_03")), nullptr, nullptr);
	TestFalse(TEXT("A body shot does nothing then"), Lowered->IsStunned() || Lowered->GetMood() != ESupervisorMood::Lowered);
	Lowered->TakeDamage(2.f, HitOnBone(TEXT("head")), nullptr, nullptr);
	TestTrue(TEXT("A headshot dazes him"), Lowered->IsStunned());
	World.Advance(Lowered->StunTime + 0.5f);
	TestTrue(TEXT("Then he writes again"), !Lowered->IsStunned() && Lowered->GetMood() == ESupervisorMood::Writing);
	Lowered->Destroy();

	ASupervisor* Late = Make(-400.f);
	World.Advance(1.2f);
	TestTrue(TEXT("Lowered"), Late->GetMood() == ESupervisorMood::Lowered);
	World.Advance(2.5f);
	TestTrue(TEXT("Too slow: he comes running"), Late->GetMood() == ESupervisorMood::Furious);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FMannequinTest, "ThirdShift.Enemy.Mannequin", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FMannequinTest::RunTest(const FString&)
{
	FTestWorld World;
	World.BeginPlay();

	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(0, 0, 90));
	Guard->GetCharacterMovement()->GravityScale = 0.f;
	APlayerController* Player = World.Spawn<APlayerController>();
	Player->Possess(Guard);
	if (!Player->PlayerCameraManager)
	{
		Player->SpawnPlayerCameraManager();
	}
	AMannequin* Mannequin = World.Spawn<AMannequin>(FVector(100, 0, 90)); // Within reach of the guard.
	Mannequin->GetCharacterMovement()->GravityScale = 0.f;

	// No picture is drawn in a test, so point the camera by hand.
	auto Look = [&](float Yaw)
	{
		FMinimalViewInfo View;
		View.Location = FVector(0, 0, 160);
		View.Rotation = FRotator(0, Yaw, 0);
		Player->PlayerCameraManager->SetCameraCachePOV(View);
		Mannequin->Tick(0.01f);
	};
	Look(0);
	TestTrue(TEXT("It knows that the player looks"), Mannequin->bWatched);
	TestTrue(TEXT("So its time stands still"), Mannequin->CustomTimeDilation < 0.01f);
	TestFalse(TEXT("And its brain too, so it cannot attack"), Mannequin->GetController()->IsActorTickEnabled());
	Look(180);
	TestFalse(TEXT("The player looks away"), Mannequin->bWatched);
	TestEqual(TEXT("And it moves again"), Mannequin->CustomTimeDilation, 1.f);
	TestTrue(TEXT("And thinks again"), Mannequin->GetController()->IsActorTickEnabled());
	Look(0);
	Mannequin->TakeDamage(100.f, FDamageEvent(), nullptr, nullptr);
	TestTrue(TEXT("It can be destroyed while watched"), Mannequin->IsDead() && Mannequin->CustomTimeDilation == 1.f);
	return true;
}

#endif
