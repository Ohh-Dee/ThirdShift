// Third Shift

#include "AmmoBox.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"

AAmmoBox::AAmmoBox()
{
	PrimaryActorTick.bCanEverTick = false;
}

bool AAmmoBox::CanInteract_Implementation(const AActor* Interactor) const
{
	// With full pockets there is nothing to take, so no [E] hint either.
	const AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	return Guard && Guard->NeedsAmmo() && GetDistanceTo(Guard) <= UseDistance;
}

void AAmmoBox::Interact_Implementation(AActor* Interactor)
{
	AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor);
	if (Guard && Guard->RefillReserveAmmo())
	{
		Guard->ShowMessage(NSLOCTEXT("AmmoBox", "Full", "AMMO REFILLED"), 2.f);
		UGameplayStatics::PlaySoundAtLocation(this, RefillSound, GetActorLocation());
	}
}
