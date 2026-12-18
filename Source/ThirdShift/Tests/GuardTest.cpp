// Third Shift

#include "Misc/AutomationTest.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "Engine/DamageEvents.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Components/SpotLightComponent.h"
#include "GuardCharacter.h"
#include "RepairPanel.h"
#include "SecurityCamera.h"
#include "SecurityDesk.h"
#include "TestWorld.h"

/** Give an actor a solid box, so the guard's line can hit it. */
static void MakeSolid(AActor* Actor, const FVector& Location)
{
	UBoxComponent* Box = NewObject<UBoxComponent>(Actor);
	Box->SetBoxExtent(FVector(30.f, 60.f, 100.f));
	Box->SetCollisionProfileName(TEXT("BlockAll"));
	Actor->SetRootComponent(Box);
	Box->RegisterComponent();
	Actor->SetActorLocation(Location);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGuardTest, "ThirdShift.Guard.Basics", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FGuardTest::RunTest(const FString&)
{
	FTestWorld World;
	APlayerController* Controller = World.Spawn<APlayerController>();
	Controller->SetAsLocalPlayerController();
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>();
	Guard->GetCharacterMovement()->GravityScale = 0.f; // There is no floor in this world.

	ARepairPanel* Panel = World.Spawn<ARepairPanel>();
	MakeSolid(Panel, FVector(170.f, 40.f, 60.f));
	World.BeginPlay();
	Controller->Possess(Guard);
	World.Advance(0.2f);

	TestNull(TEXT("A working panel is not usable"), Guard->FindInteractable());
	Panel->BreakPanel();
	TestTrue(TEXT("Sees the broken panel"), Guard->FindInteractable() == Panel);
	Guard->StartInteract();
	World.Advance(1.f);
	TestTrue(TEXT("Holding E repairs"), Panel->bIsRepairing);
	Guard->StopInteract();
	TestFalse(TEXT("Letting go stops"), Panel->bIsRepairing);
	Panel->Destroy();

	Guard->SetAiming(true);
	TestEqual(TEXT("Aiming slows down"), Guard->GetCharacterMovement()->MaxWalkSpeed, 150.f);
	Guard->SetSprinting(true);
	TestEqual(TEXT("Aiming wins over sprinting"), Guard->GetCharacterMovement()->MaxWalkSpeed, 150.f);
	Guard->SetAiming(false);
	TestEqual(TEXT("Shift still held: sprint speed"), Guard->GetCharacterMovement()->MaxWalkSpeed, 650.f);
	TestFalse(TEXT("Standing still is not sprinting"), Guard->IsSprinting());

	ASecurityDesk* Desk = World.Spawn<ASecurityDesk>();
	MakeSolid(Desk, FVector(170.f, 40.f, 60.f));
	Desk->Cameras.Add(World.Spawn<ASecurityCamera>(FVector(0, 0, 500)));
	Guard->StartInteract();
	TestTrue(TEXT("E sits down at the desk"), Guard->IsAtDesk());
	Guard->StopInteract();
	TestTrue(TEXT("Releasing E stays at the desk"), Guard->IsAtDesk());
	Guard->StartInteract();
	TestFalse(TEXT("E again stands up"), Guard->IsAtDesk());

	Guard->StartInteract();
	Guard->TakeDamage(30.f, FDamageEvent(), nullptr, nullptr);
	TestEqual(TEXT("Damage lowers health"), Guard->Health, 70.f);
	TestFalse(TEXT("Being hit ends the camera view"), Guard->IsAtDesk());
	Guard->TakeDamage(500.f, FDamageEvent(), nullptr, nullptr);
	TestTrue(TEXT("Dead at zero"), Guard->IsDead());
	TestEqual(TEXT("Health stops at zero"), Guard->Health, 0.f);
	TestNull(TEXT("The dead use nothing"), Guard->FindInteractable());
	AGuardCharacter* WithLight = World.Spawn<AGuardCharacter>(FVector(0, 3000, 0));
	TestFalse(TEXT("The flashlight starts switched off"), WithLight->Flashlight->IsVisible());
	WithLight->ToggleFlashlight();
	TestTrue(TEXT("F switches it on"), WithLight->Flashlight->IsVisible());
	return true;
}

static void Block(FTestWorld& World, const FVector& Center, const FVector& Size)
{
	AStaticMeshActor* Box = World.Spawn<AStaticMeshActor>(Center);
	Box->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Box->SetActorScale3D(Size / 100.f);   // The cube is 100 cm.
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FGuardVaultTest, "ThirdShift.Guard.VaultAndClimb", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FGuardVaultTest::RunTest(const FString&)
{
	FTestWorld World;
	Block(World, FVector(0, 0, -50), FVector(4000, 4000, 100));         // The floor.
	Block(World, FVector(100, 0, 45), FVector(30, 300, 90));            // A low wall, 90 high, 30 thick.
	Block(World, FVector(150, 1000, 90), FVector(200, 300, 180));       // A high ledge, 180 high, with room on top.
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(0, 0, 92));
	World.BeginPlay();
	World.Advance(0.3f);

	TestTrue(TEXT("Vaults the low wall"), Guard->TryVault());
	TestFalse(TEXT("A vault, not a climb"), Guard->IsClimbing());
	World.Advance(Guard->VaultTime + 0.6f);
	TestTrue(TEXT("Lands behind the wall"), Guard->GetActorLocation().X > 130.f && !Guard->IsVaulting());

	Guard->TeleportTo(FVector(0, 1000, 92), FRotator::ZeroRotator);
	World.Advance(0.3f);
	TestTrue(TEXT("Climbs the high ledge"), Guard->TryVault() && Guard->IsClimbing());
	World.Advance(Guard->ClimbTime + 0.6f);
	TestTrue(TEXT("Stands on top"), Guard->GetActorLocation().Z > 180.f + 80.f && !Guard->IsVaulting());

	Guard->TeleportTo(FVector(-1000, -1000, 92), FRotator::ZeroRotator);
	World.Advance(0.3f);
	TestFalse(TEXT("Nothing to vault in the open"), Guard->TryVault());
	return true;
}

#endif
