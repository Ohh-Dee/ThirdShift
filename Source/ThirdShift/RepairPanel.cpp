// Third Shift

#include "RepairPanel.h"

ARepairPanel::ARepairPanel()
{
	PrimaryActorTick.bCanEverTick = false;
}

void ARepairPanel::BreakPanel()
{
	bIsBroken = true;
}
