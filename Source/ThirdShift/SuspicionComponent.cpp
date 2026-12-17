// Third Shift

#include "SuspicionComponent.h"
#include "Kismet/GameplayStatics.h"
#include "ShiftManager.h"
#include "Supervisor.h"
#include "ThirdShift.h"

USuspicionComponent::USuspicionComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void USuspicionComponent::SetSuspicion(float NewSuspicion)
{
	NewSuspicion = FMath::Clamp(NewSuspicion, 0.f, MaxSuspicion);
	if (NewSuspicion != Suspicion)
	{
		Suspicion = NewSuspicion;
		OnSuspicionChanged.Broadcast(Suspicion, MaxSuspicion);
	}
}

void USuspicionComponent::AddSuspicion(float Amount)
{
	// In a blackout the real Supervisor comes. One boss at a time is enough.
	AShiftManager* Manager = GetOwner<AShiftManager>();
	if (!Manager || Manager->bPowerOut || Manager->bShiftOver || DemiBoss)
	{
		return;
	}
	UnseenFor = 0.f;
	SetSuspicion(Suspicion + Amount);
	if (Suspicion < MaxSuspicion || !DemiBossClass)
	{
		return;
	}

	DemiBoss = Manager->SpawnBoss(DemiBossClass);
	if (DemiBoss)
	{
		UE_LOG(LogThirdShift, Display, TEXT("Suspicion is full: the demi-boss is here"));
		UGameplayStatics::PlaySound2D(this, DemiBossSound);
		OnDemiBossChanged.Broadcast(true);
	}
}

void USuspicionComponent::CalmDown()
{
	SetSuspicion(0.f);
	if (DemiBoss)
	{
		DemiBoss->Destroy();
		DemiBoss = nullptr;
		UE_LOG(LogThirdShift, Display, TEXT("The demi-boss gave up"));
		OnDemiBossChanged.Broadcast(false);
	}
}

void USuspicionComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	UnseenFor += DeltaTime;
	if (!DemiBoss && UnseenFor > DecayDelay)
	{
		SetSuspicion(Suspicion - DecayPerSecond * DeltaTime);
	}
}
