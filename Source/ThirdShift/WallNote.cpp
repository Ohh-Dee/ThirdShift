// Third Shift

#include "WallNote.h"
#include "Components/SceneComponent.h"
#include "GuardCharacter.h"

AWallNote::AWallNote()
{
	PrimaryActorTick.bCanEverTick = false;
}

bool AWallNote::CanInteract_Implementation(const AActor* Interactor) const
{
	return Interactor && GetDistanceTo(Interactor) <= UseDistance;
}

void AWallNote::Interact_Implementation(AActor* Interactor)
{
	if (AGuardCharacter* Guard = Cast<AGuardCharacter>(Interactor))
	{
		Guard->ShowMessage(Text, ShowTime);
	}
}
