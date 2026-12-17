// Third Shift

#include "RepairPanel.h"
#include "Components/LightComponent.h"
#include "GuardCharacter.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftRoom.h"
#include "SurfaceGlow.h"

ARepairPanel::ARepairPanel()
{
	// Tick is only switched on during a repair. The rest of the night this costs nothing.
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
}

void ARepairPanel::BeginPlay()
{
	Super::BeginPlay();
	if (const USceneComponent* Gate = FindComponentByTag<USceneComponent>(TEXT("Gate")))
	{
		ShutGate = Gate->GetRelativeRotation();
	}
	UpdateStatusLights();
}

void ARepairPanel::BreakPanel()
{
	if (bIsBroken)
	{
		return;
	}
	bIsBroken = true;
	RepairProgress = 0.f;
	UpdateStatusLights();
	UGameplayStatics::PlaySoundAtLocation(this, BreakSound, GetActorLocation());
	OnPanelStateChanged.Broadcast(true);
}

bool ARepairPanel::CanInteract_Implementation(const AActor* Interactor) const
{
	return bIsBroken && Interactor && GetDistanceTo(Interactor) <= MaxRepairDistance;
}

void ARepairPanel::Interact_Implementation(AActor* Interactor)
{
	if (bIsRepairing || !CanInteract_Implementation(Interactor))
	{
		return;
	}
	Repairer = Interactor;
	bIsRepairing = true;
	SetActorTickEnabled(true);
}

void ARepairPanel::StopInteract_Implementation(AActor* Interactor)
{
	if (Repairer == Interactor)
	{
		StopRepair();
	}
}

void ARepairPanel::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	// Stop when the player walked off, or no longer exists.
	if (!bIsRepairing || !CanInteract_Implementation(Repairer.Get()))
	{
		StopRepair();
		return;
	}

	// Beep each time the progress passes a multiple of BeepInterval.
	if (FMath::FloorToInt32(RepairProgress / BeepInterval) != FMath::FloorToInt32((RepairProgress + DeltaTime) / BeepInterval))
	{
		UGameplayStatics::PlaySoundAtLocation(this, RepairBeep, GetActorLocation());
	}

	RepairProgress += DeltaTime;
	if (RepairProgress >= RepairTime)
	{
		FinishRepair();
	}
}

void ARepairPanel::StopRepair()
{
	// RepairProgress is kept on purpose.
	bIsRepairing = false;
	Repairer.Reset();
	SetActorTickEnabled(false);
}

void ARepairPanel::FinishRepair()
{
	AGuardCharacter* Guard = Cast<AGuardCharacter>(Repairer.Get()); // StopRepair forgets who it was.
	StopRepair();
	bIsBroken = false;
	RepairProgress = 0.f;
	UpdateStatusLights();
	UGameplayStatics::PlaySoundAtLocation(this, RepairedSound, GetActorLocation());
	OnPanelStateChanged.Broadcast(false);

	// Last, while the player is still looking at the panel and not at the room behind them.
	if (ShiftRoomToTrigger)
	{
		ShiftRoomToTrigger->ShiftAround(Guard, GetActorTransform());
	}
}

void ARepairPanel::UpdateStatusLights()
{
	TInlineComponentArray<ULightComponent*> Lights(this);
	for (ULightComponent* Light : Lights)
	{
		Light->SetLightColor(bIsBroken ? BrokenColor : WorkingColor);
	}
	// The lamp in the model itself, so it glows in the same color as its light.
	SurfaceGlow::Set(this, TEXT("LightStatus"), 3.f, bIsBroken ? &BrokenColor : &WorkingColor);
	if (USceneComponent* Gate = FindComponentByTag<USceneComponent>(TEXT("Gate")))
	{
		Gate->SetRelativeRotation(ShutGate + FRotator(0.f, bIsBroken ? GateAngle : 0.f, 0.f));
	}
}
