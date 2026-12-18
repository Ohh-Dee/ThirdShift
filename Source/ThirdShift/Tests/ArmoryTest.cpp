// Third Shift

#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "TestWorld.h"
#include "Weapon.h"
#include "WeaponWall.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FArmoryTest, "ThirdShift.Guard.ThirdWeaponAndWall", EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FArmoryTest::RunTest(const FString&)
{
	auto Load = [](const TCHAR* Name) { return LoadClass<AWeapon>(nullptr, *FString::Printf(TEXT("/Game/ThirdShift/Generated/Blueprints/%s.%s_C"), Name, Name)); };
	UClass* Pistol = Load(TEXT("BP_NightPistol"));
	UClass* Shotgun = Load(TEXT("BP_NightShotgun"));
	UClass* Smg = Load(TEXT("BP_NightSMG"));
	if (!TestTrue(TEXT("The guns exist"), Pistol && Shotgun && Smg))
	{
		return false;
	}
	TestTrue(TEXT("The SMG keeps firing"), GetDefault<AWeapon>(Smg)->Data.bAutomatic && GetDefault<AWeapon>(Smg)->Data.PoseIndex == 1);

	// Keep the player's real weapon wall as it is: put it back at the end.
	USaveGame* Real = UGameplayStatics::LoadGameFromSlot(AWeaponWall::SlotName, 0);
	AWeaponWall::ClearSaved();

	FTestWorld World;
	AGuardCharacter* Guard = World.Spawn<AGuardCharacter>(FVector(0, 0, 100));
	Guard->WeaponClasses = { Pistol, Shotgun, nullptr };
	AWeaponWall* Wall = World.Spawn<AWeaponWall>(FVector(100, 0, 0));
	Wall->Hooks.SetNum(4);
	World.BeginPlay();

	TestEqual(TEXT("Starts with two guns"), Guard->CountWeapons(), 2);
	TestTrue(TEXT("Picks up the SMG"), Guard->GiveWeapon(Smg));
	TestTrue(TEXT("In slot 3, in his hand"), Guard->GetEquippedIndex() == 2 && Guard->GetEquippedWeapon()->GetClass() == Smg);
	TestFalse(TEXT("No room for a fourth"), Guard->HasFreeSlot());
	AWeapon* SmgGun = Guard->GetEquippedWeapon();
	TestFalse(TEXT("The SMG shows in his hand"), SmgGun->IsHidden());
	Guard->EquipWeapon(0);
	TestTrue(TEXT("Holstered, the SMG is not drawn (Oscar: it went through the floor)"), SmgGun->IsHidden());
	TestFalse(TEXT("The pistol in his hand is drawn"), Guard->GetEquippedWeapon()->IsHidden());
	Guard->EquipWeapon(2);

	ISecurityInteractable::Execute_Interact(Wall, Guard);
	TestEqual(TEXT("The SMG hangs on the wall"), Wall->Stored.Num(), 1);
	TestFalse(TEXT("He has given it away"), Guard->HasWeapon(Smg));
	const UArmorySave* Saved = Cast<UArmorySave>(UGameplayStatics::LoadGameFromSlot(AWeaponWall::SlotName, 0));
	TestTrue(TEXT("Saved for the next night"), Saved && Saved->Weapons.Num() == 1 && Saved->Weapons[0] == FSoftClassPath(Smg));

	ISecurityInteractable::Execute_Interact(Wall, Guard);
	TestTrue(TEXT("Takes it back"), Guard->HasWeapon(Smg) && Wall->Stored.IsEmpty());

	Guard->EquipWeapon(0);
	ISecurityInteractable::Execute_Interact(Wall, Guard);
	TestTrue(TEXT("Hangs the pistol"), Guard->CountWeapons() == 2 && !Guard->HasWeapon(Pistol));
	ISecurityInteractable::Execute_Interact(Wall, Guard);
	TestTrue(TEXT("With room in his hands, E takes from the wall first"), Guard->HasWeapon(Pistol));
	TestTrue(TEXT("Gives away a second gun"), Guard->TakeEquippedWeapon() != nullptr);
	TestTrue(TEXT("And a third"), Guard->TakeEquippedWeapon() != nullptr);
	TestTrue(TEXT("But never the last one"), Guard->TakeEquippedWeapon() == nullptr && Guard->CountWeapons() == 1);

	AWeaponWall::ClearSaved();
	if (Real)
	{
		UGameplayStatics::SaveGameToSlot(Real, AWeaponWall::SlotName, 0);
	}
	return true;
}

#endif
