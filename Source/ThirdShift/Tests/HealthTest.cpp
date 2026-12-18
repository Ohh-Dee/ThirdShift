// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/DamageEvents.h"
#include "GuardCharacter.h"
#include "HealthPickup.h"
#include "TestWorld.h"
#include "Weapon.h"

// 11.7: painkillers and medkits heal, only when he is hurt, and come back later. 10.6: the SMG carries 240 spare rounds.
IMPLEMENT_SIMPLE_AUTOMATION_TEST(FHealthPickupTest, "ThirdShift.Guard.HealthPickups", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FHealthPickupTest::RunTest(const FString&)
{
	UClass* Pills = LoadClass<AHealthPickup>(nullptr, TEXT("/Game/ThirdShift/Generated/Blueprints/BP_NightPills.BP_NightPills_C"));
	UClass* Medkit = LoadClass<AHealthPickup>(nullptr, TEXT("/Game/ThirdShift/Generated/Blueprints/BP_NightMedkit.BP_NightMedkit_C"));
	UClass* Smg = LoadClass<AWeapon>(nullptr, TEXT("/Game/ThirdShift/Generated/Blueprints/BP_NightSMG.BP_NightSMG_C"));
	if (!TestTrue(TEXT("The Blueprints exist"), Pills && Medkit && Smg))
	{
		return false;
	}
	TestEqual(TEXT("SMG spare rounds"), GetDefault<AWeapon>(Smg)->Data.MaxReserve, 240);
	TestTrue(TEXT("The medkit heals more"), GetDefault<AHealthPickup>(Medkit)->HealAmount > GetDefault<AHealthPickup>(Pills)->HealAmount);
	TestTrue(TEXT("Both have a model"), GetDefault<AHealthPickup>(Pills)->Model->GetStaticMesh() && GetDefault<AHealthPickup>(Medkit)->Model->GetStaticMesh());

	FTestWorld World;
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(0, 0, 100));
	AHealthPickup* Pickup = World.Spawn<AHealthPickup>(FVector(80, 0, 0));
	Pickup->SpawnChance = 1.f;
	Pickup->HealAmount = 25.f;
	Pickup->RespawnTime = 0.f;
	World.BeginPlay();

	TestFalse(TEXT("Not offered at full health"), ISecurityInteractable::Execute_CanInteract(Pickup, Guard));
	Guard->TakeDamage(60.f, FDamageEvent(), nullptr, nullptr);
	TestEqual(TEXT("Hurt"), Guard->Health, 40.f);
	TestEqual(TEXT("A hit shows red at the screen's edges"), Guard->GetHurtFlash(), 1.f);
	TestTrue(TEXT("Offered when hurt"), ISecurityInteractable::Execute_CanInteract(Pickup, Guard));
	ISecurityInteractable::Execute_Interact(Pickup, Guard);
	TestEqual(TEXT("Healed"), Guard->Health, 65.f);
	TestFalse(TEXT("Used up"), Pickup->IsAvailable());
	TestFalse(TEXT("Not offered twice"), ISecurityInteractable::Execute_CanInteract(Pickup, Guard));
	TestEqual(TEXT("Never above the maximum"), Guard->Heal(500.f), 35.f);
	TestEqual(TEXT("Full"), Guard->Health, Guard->MaxHealth);
	return true;
}

#endif
