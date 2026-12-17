// Third Shift

#include "ExitDoor.h"
#include "Components/BoxComponent.h"
#include "GuardCharacter.h"
#include "LostPlace.h"

AExitDoor::AExitDoor()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
	RootComponent->SetMobility(EComponentMobility::Movable);

	Threshold = CreateDefaultSubobject<UBoxComponent>(TEXT("Threshold"));
	Threshold->SetupAttachment(RootComponent);
	Threshold->SetBoxExtent(FVector(20.f, 48.f, 100.f));
	Threshold->SetRelativeLocation(FVector(0.f, 0.f, 105.f));
	Threshold->SetCollisionProfileName(TEXT("OverlapOnlyPawn"));
	Threshold->SetCanEverAffectNavigation(false);
	Threshold->OnComponentBeginOverlap.AddDynamic(this, &AExitDoor::HandleOverlap);
}

void AExitDoor::HandleOverlap(UPrimitiveComponent* Component, AActor* Other, UPrimitiveComponent* OtherComponent, int32 BodyIndex, bool bFromSweep, const FHitResult& Hit)
{
	if (Place && Other && Other == Place->Visitor)
	{
		Place->Leave();
	}
}
