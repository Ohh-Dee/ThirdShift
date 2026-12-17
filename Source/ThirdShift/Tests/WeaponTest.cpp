// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Components/BoxComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "GuardCharacter.h"
#include "TestWorld.h"
#include "Weapon.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWeaponTest, "ThirdShift.Weapon.Pistol", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FWeaponTest::RunTest(const FString&)
{
	FTestWorld World;
	APlayerController* Controller = World.Spawn<APlayerController>();
	Controller->SetAsLocalPlayerController();
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>();
	Guard->GetCharacterMovement()->GravityScale = 0.f;
	Guard->WeaponClasses = { AWeapon::StaticClass(), AWeapon::StaticClass() };

	// A second guard is the target: it already knows how to lose health.
	AGuardCharacter* Target = World.Spawn<AGuardCharacter>(FVector(600.f, 40.f, 70.f));
	Target->GetCharacterMovement()->GravityScale = 0.f;
	UBoxComponent* Body = NewObject<UBoxComponent>(Target);
	Body->SetBoxExtent(FVector(40.f));
	Body->SetCollisionProfileName(TEXT("BlockAll"));
	Body->SetupAttachment(Target->GetRootComponent());
	Body->RegisterComponent();

	World.BeginPlay();
	Controller->Possess(Guard);
	World.Advance(0.5f);

	AWeapon* Pistol = Guard->GetEquippedWeapon();
	if (!TestNotNull(TEXT("Has a weapon"), Pistol))
	{
		return false;
	}
	TestTrue(TEXT("Starts holstered"), Guard->IsHolstered());
	TestFalse(TEXT("Cannot fire without aiming"), Guard->CanFire());

	Guard->SetAiming(true);
	World.Advance(1.f);
	TestFalse(TEXT("Aiming draws the gun"), Guard->IsHolstered());
	Guard->Fire();
	TestEqual(TEXT("One round used"), Pistol->AmmoInMagazine, 6);
	TestEqual(TEXT("The target is hit"), Target->Health, 98.f);
	Guard->Fire();
	TestEqual(TEXT("Cannot fire again at once"), Pistol->AmmoInMagazine, 6);
	World.Advance(0.2f);
	TestTrue(TEXT("Ready after the fire delay"), Guard->CanFire());

	Guard->Reload();
	TestFalse(TEXT("Cannot fire while reloading"), Guard->CanFire());
	World.Advance(2.1f);
	TestEqual(TEXT("Magazine is full"), Pistol->AmmoInMagazine, 7);
	TestEqual(TEXT("One round came from the reserve"), Pistol->ReserveAmmo, 27);

	TestEqual(TEXT("Only what fits is picked up"), Pistol->AddReserveAmmo(100), 15);

	Guard->EquipWeapon(1);
	TestTrue(TEXT("Switched weapon"), Guard->GetEquippedWeapon() != Pistol);
	TestTrue(TEXT("Spare ammo is needed"), Guard->NeedsAmmo());
	TestTrue(TEXT("The ammo box fills it"), Guard->RefillReserveAmmo());
	TestEqual(TEXT("Every gun is full"), Guard->GetEquippedWeapon()->ReserveAmmo, 42);
	TestFalse(TEXT("Then nothing is needed"), Guard->RefillReserveAmmo());
	Guard->Fire();
	Guard->Reload();
	Guard->EquipWeapon(0);
	TestTrue(TEXT("No switching while reloading"), Guard->GetEquippedWeapon() != Pistol);

	const float Right = Guard->CameraArm->SocketOffset.Y;
	Guard->SwitchShoulder();
	World.Advance(0.6f);
	TestEqual(TEXT("Q moves the camera to the other shoulder"), (float)Guard->CameraArm->SocketOffset.Y, -Right);
	TestEqual(TEXT("Fully zoomed in"), Guard->CameraArm->TargetArmLength, 75.f);
	Guard->SetAiming(false);
	World.Advance(0.1f);
	TestEqual(TEXT("Half way back after 0.1 s"), Guard->CameraArm->TargetArmLength, 87.5f, 1.f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FShotgunTest, "ThirdShift.Weapon.Shotgun", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FShotgunTest::RunTest(const FString&)
{
	FTestWorld World;
	AWeapon* Shotgun = World.Spawn<AWeapon>();
	Shotgun->Data.MagazineSize = 6;
	Shotgun->Data.StartReserve = 2;
	Shotgun->Data.PelletCount = 8;
	Shotgun->Data.SpreadDegrees = 4.f;
	Shotgun->Data.ReloadTime = 0.85f;
	Shotgun->Data.FireDelay = 0.9f;
	Shotgun->Data.bLoadsOneAtATime = true;
	World.BeginPlay();

	for (int32 i = 0; i < 4; ++i)
	{
		TestTrue(TEXT("Fires"), Shotgun->Fire(FVector::ZeroVector, FVector::ForwardVector));
		World.Advance(1.f);
	}
	TestEqual(TEXT("Four shells used, not four times eight"), Shotgun->AmmoInMagazine, 2);

	Shotgun->StartReload();
	World.Advance(0.95f);
	TestEqual(TEXT("One shell after one reload time"), Shotgun->AmmoInMagazine, 3);
	TestTrue(TEXT("Keeps loading"), Shotgun->IsReloading());
	World.Advance(1.f);
	TestEqual(TEXT("Second shell"), Shotgun->AmmoInMagazine, 4);
	TestFalse(TEXT("Stops when the reserve is empty"), Shotgun->IsReloading());
	return true;
}

#endif
