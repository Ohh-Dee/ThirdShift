// Third Shift

#pragma once

#include "Components/BoxComponent.h"

/**
 * Make a box that only notices characters, and is nothing but air to everything else.
 *
 * The preset "OverlapOnlyPawn" sounds right, but it still blocks sight lines, bullets and dead bodies. In a doorway
 * that means: enemies cannot see the player inside, shots stop in mid-air and bodies pile up on the threshold.
 */
inline void MakePawnSensor(UBoxComponent* Box)
{
	Box->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
	Box->SetCollisionObjectType(ECC_WorldDynamic);
	Box->SetCollisionResponseToAllChannels(ECR_Ignore);
	Box->SetCollisionResponseToChannel(ECC_Pawn, ECR_Overlap);
	Box->SetGenerateOverlapEvents(true);
	Box->SetCanEverAffectNavigation(false);
}
