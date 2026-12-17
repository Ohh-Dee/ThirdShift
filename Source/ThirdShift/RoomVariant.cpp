// Third Shift

#include "RoomVariant.h"
#include "Components/SceneComponent.h"

ARoomVariant::ARoomVariant()
{
	// Nothing here needs to run every frame, so Tick is off to save performance.
	PrimaryActorTick.bCanEverTick = false;

	// No root component is created here on purpose. The existing Blueprints have their own
	// DefaultSceneRoot, and a second root from C++ would get in its way when reparenting.
}

void ARoomVariant::SetVariantActive(bool bActive)
{
	bVariantActive = bActive;

	// Hiding alone is not enough: an invisible wall would still block the player.
	// Turning collision off also removes these walls from the NavMesh (the map enemies walk on).
	SetActorHiddenInGame(!bActive);
	SetActorEnableCollision(bActive);

	// Separate actors attached to the room (a desk, a repair panel) must switch with it.
	TArray<AActor*> AttachedActors;
	GetAttachedActors(AttachedActors, /*bResetArray=*/true, /*bRecursivelyIncludeAttachedActors=*/true);
	for (AActor* Attached : AttachedActors)
	{
		Attached->SetActorHiddenInGame(!bActive);
		Attached->SetActorEnableCollision(bActive);
	}

	ReceiveVariantActiveChanged(bActive);
}
